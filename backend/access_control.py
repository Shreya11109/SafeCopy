"""The rules that decide whether a document may be shown right now."""
import hashlib
import hmac
import logging
import uuid
from datetime import datetime, timezone

from backend import database

log = logging.getLogger(__name__)
TIME_FORMAT = "%Y-%m-%dT%H:%M:%SZ"

DENIED_EVENTS = {
    "REVOKED": "ACCESS_REVOKED",
    "EXPIRED": "ACCESS_EXPIRED",
    "LIMIT_REACHED": "LIMIT_REACHED",
}


def utc_now():
    return datetime.now(timezone.utc)


def to_utc_string(moment):
    return moment.astimezone(timezone.utc).strftime(TIME_FORMAT)


def parse_utc(text):
    return datetime.strptime(text, TIME_FORMAT).replace(tzinfo=timezone.utc)


def hash_token(token):
    return hashlib.sha256(token.encode()).hexdigest()


def get_share_status(share, now_utc):
    """REVOKED, EXPIRED, LIMIT_REACHED or ACTIVE. The first match wins."""
    if isinstance(now_utc, str):
        now_utc = parse_utc(now_utc)
    if share["revoked"]:
        return "REVOKED"
    if now_utc >= parse_utc(share["expires_at"]):
        return "EXPIRED"
    if share["view_count"] >= share["max_views"]:
        return "LIMIT_REACHED"
    return "ACTIVE"


def find_share(copy_id, token):
    """The share if the private token matches, otherwise None."""
    if not isinstance(copy_id, str) or not isinstance(token, str) or not copy_id or not token:
        return None
    share = database.get_share_internal(copy_id)
    if share and hmac.compare_digest(share["token_hash"], hash_token(token)):
        return share
    return None


def new_request():
    """One reveal click. Reusing the same request never uses up a second view."""
    return {"event_id": f"EVT-{uuid.uuid4()}", "timestamp": to_utc_string(utc_now())}


def reveal(copy_id, token, request, fetch_png):
    """Try to release the document for one click. Returns (result, png_or_None).

    result: SUCCESS, INVALID, REVOKED, EXPIRED, LIMIT_REACHED or ERROR.
    The PNG is loaded before the view is counted, so a storage failure does not
    cost the recipient a view. It is returned only once the view is recorded.
    """
    share = find_share(copy_id, token)
    if not share:
        return "INVALID", None

    def event(event_type):
        return database.make_event(
            copy_id, event_type, request["timestamp"], request["event_id"]
        )

    def deny(status):
        database.record_event(event(DENIED_EVENTS[status]))
        return status, None

    def load():
        try:
            return fetch_png(share["s3_key"])
        except Exception as exc:  # any storage failure must end as a safe denial
            log.error("Could not load copy %s (%s)", copy_id, type(exc).__name__)
            database.record_event(event("ERROR"))
            return None

    status = get_share_status(share, utc_now())

    # Streamlit re-ran the same click after its view was already counted.
    earlier = database.get_event(copy_id, event("VIEW_SUCCESS")["event_key"])
    already_counted = bool(earlier) and earlier["event_type"] == "VIEW_SUCCESS"
    if already_counted and status in ("ACTIVE", "LIMIT_REACHED"):
        png = load()
        return ("SUCCESS", png) if png else ("ERROR", None)

    if status != "ACTIVE":
        return deny(status)

    png = load()
    if not png:
        return "ERROR", None

    now = to_utc_string(utc_now())
    if database.reserve_view(copy_id, share["token_hash"], now, event("VIEW_SUCCESS")):
        return "SUCCESS", png

    # Something changed between the check and the update, e.g. someone took the last view.
    status = get_share_status(database.get_share_internal(copy_id), utc_now())
    return deny(status) if status != "ACTIVE" else ("ERROR", None)
