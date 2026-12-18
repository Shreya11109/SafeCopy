"""The page a recipient sees when they open a private link."""
from datetime import timedelta
from zoneinfo import ZoneInfo

import streamlit as st
from botocore.exceptions import BotoCoreError, ClientError

from backend.access_control import find_share, get_share_status, new_request, parse_utc, reveal, utc_now

MESSAGES = {
    "INVALID": "This link is not valid. Please ask the sender for a new one.",
    "REVOKED": "The sender has turned off access to this document.",
    "EXPIRED": "This link has expired.",
    "LIMIT_REACHED": "This link has no views left.",
    "ERROR": "The document could not be loaded. Please try again.",
}
REQUEST_LIFETIME = timedelta(seconds=30)


def _fetch_png(s3_key):
    from frontend.s3_storage import get_from_s3  # M1's function
    return get_from_s3(s3_key)


def _current_request(key):
    """Reuse the request if a double-click interrupted it, otherwise start a new one."""
    request = st.session_state.get(key)
    if not request or utc_now() - parse_utc(request["timestamp"]) > REQUEST_LIFETIME:
        request = st.session_state[key] = new_request()
    return request


def show_recipient_page(copy_id, token):
    """Opening or refreshing this page uses no views. Only the button does."""
    from frontend.theme import apply_theme
    apply_theme()
    st.markdown("<div class='sc-brand'>🔒 SafeCopy</div><div class='sc-tagline'>Private document delivery</div>", unsafe_allow_html=True)
    st.markdown("<div class='sc-eyebrow'>SECURE RECIPIENT ACCESS</div>", unsafe_allow_html=True)
    st.title("A document was shared with you")
    try:
        share = find_share(copy_id, token)
        if not share:
            st.error(MESSAGES["INVALID"])
            return
        status = get_share_status(share, utc_now())
        expiry = parse_utc(share["expires_at"]).astimezone(ZoneInfo("Asia/Kolkata"))
        with st.container(border=True):
            st.markdown(f"**Shared with**  {share['recipient_name']}")
            st.markdown(f"**Purpose**  {share['purpose']}")
            st.caption(f"Available until {expiry:%d %b %Y, %I:%M %p} IST · Each explicit reveal uses one view.")
        if status != "ACTIVE":
            st.warning(MESSAGES[status])

        # The button stays visible after access ends, so a denied attempt reaches the owner's log.
        if not st.button("Reveal document", type="primary"):
            return
        request_key = f"reveal_request_{copy_id}"
        result, png = reveal(copy_id, token, _current_request(request_key), _fetch_png)
    except (ClientError, BotoCoreError):
        st.error(MESSAGES["ERROR"])
        return

    if result == "SUCCESS":
        st.image(png)
    elif result != status:  # do not repeat the warning shown above
        st.error(MESSAGES[result])
    st.session_state.pop(request_key, None)  # this click is finished
