"""Creating and revoking share links."""
import secrets
import uuid
from urllib.parse import urlencode

from botocore.exceptions import BotoCoreError, ClientError

from backend import database
from backend.access_control import get_share_status, hash_token, parse_utc, to_utc_string, utc_now
from backend.cognito_auth import require_owner, verify_owner
from config import settings

ALLOWED_FIELDS = {"aadhaar", "pan", "phone", "dob", "email", "address", "manual"}


class ShareNotSaved(RuntimeError):
    """The share does not exist. M1 can safely delete the uploaded PNG."""


class ShareStateUnknown(RuntimeError):
    """AWS did not answer, so the share may exist. M1 must NOT delete the PNG."""


def generate_copy_id():
    return f"COPY-{uuid.uuid4()}"


def _validated(data, owner_id, now):
    """Build the record to save, or raise ValueError."""
    item = {}
    for name in ("document_id", "copy_id", "recipient_name", "purpose", "s3_key", "expires_at"):
        value = data.get(name)
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{name} is required.")
        item[name] = value.strip()

    if item["s3_key"] != f"protected/{owner_id}/{item['copy_id']}.png":
        raise ValueError("s3_key does not match this owner and copy.")
    try:
        expiry = parse_utc(item["expires_at"])
    except ValueError:
        raise ValueError("expires_at must look like 2026-12-18T10:00:00Z.") from None
    if expiry <= now:
        raise ValueError("expires_at must be in the future.")

    max_views = data.get("max_views")
    if type(max_views) is not int or max_views < 1:
        raise ValueError("max_views must be a whole number of 1 or more.")

    fields = data.get("masked_fields")
    if not isinstance(fields, list) or not set(fields) <= ALLOWED_FIELDS:
        raise ValueError("masked_fields must be a list of allowed field types.")

    item.update(
        owner_id=owner_id,
        masked_fields=sorted(set(fields)),
        max_views=max_views,
        view_count=0,
        revoked=False,
        created_at=to_utc_string(now),
    )
    return item


def create_share(share_data):
    """Save an approved copy and return its private link. The link is shown only once."""
    owner_id = require_owner()
    item = _validated(share_data, owner_id, utc_now())
    token = secrets.token_urlsafe(32)
    item["token_hash"] = hash_token(token)
    link = f"{settings.APP_BASE_URL}/?{urlencode({'copy_id': item['copy_id'], 'token': token})}"

    try:
        database.insert_share(item)
        return link
    except (ClientError, BotoCoreError) as error:
        # The reply may have been lost after the save worked, so look before deciding.
        try:
            saved = database.get_share_internal(item["copy_id"])
        except (ClientError, BotoCoreError):
            raise ShareStateUnknown("Could not confirm whether the share was saved.") from error
        if saved and saved["token_hash"] == item["token_hash"]:
            return link
        if saved:
            raise ValueError("This copy_id already has a share. Generate a new one.") from error
        raise ShareNotSaved("The share was not saved.") from error


def revoke_share(owner_id, copy_id):
    """True if revoked (now or earlier). False if missing or not this owner's."""
    try:
        verify_owner(owner_id)
    except PermissionError:
        return False
    event = database.make_event(
        copy_id, "SHARE_REVOKED", to_utc_string(utc_now()), f"EVT-{uuid.uuid4()}"
    )
    if database.mark_revoked(owner_id, copy_id, event):
        return True
    share = database.get_share_internal(copy_id)
    return bool(share and share["owner_id"] == owner_id and share["revoked"])


def revoke_all(owner_id):
    """Revoke every ACTIVE share. Returns {"revoked": [copy_ids], "failed": [copy_ids]}."""
    verify_owner(owner_id)
    result = {"revoked": [], "failed": []}
    for share in database.get_all_shares(owner_id):
        if get_share_status(share, utc_now()) != "ACTIVE":
            continue
        try:
            done = revoke_share(owner_id, share["copy_id"])
        except (ClientError, BotoCoreError):
            done = False
        result["revoked" if done else "failed"].append(share["copy_id"])
    return result
def get_owner_protected_copy(owner_id, copy_id):
    """Allow an authenticated owner to preview their protected copy."""

    from frontend.s3_storage import get_from_s3

    verify_owner(owner_id)

    share = database.get_share_internal(copy_id)

    if not share or share.get("owner_id") != owner_id:
        raise PermissionError("Document access denied.")

    expected_key = f"protected/{owner_id}/{copy_id}.png"

    if share.get("s3_key") != expected_key:
        raise PermissionError("Invalid document storage path.")

    return get_from_s3(expected_key)
