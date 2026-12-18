"""
SafeCopy M3 + M4 Integration Demo
Development only. Uses simulated AWS.
"""

import io
import os
import sys

from datetime import timedelta
from pathlib import Path


sys.path.insert(
    0,
    str(Path(__file__).resolve().parent.parent)
)


import streamlit as st

from PIL import Image, ImageDraw

from botocore.exceptions import ClientError, BotoCoreError

import frontend.s3_storage as s3_storage

from backend import auth, database, sharing

from backend.access_control import (
    get_share_status,
    to_utc_string,
    utc_now
)

from backend.recipient import show_recipient_page

from config import settings

from dashboard.analytics import calculate_analytics
from dashboard.alerts import detect_suspicious_activity
from dashboard.receipts import show_receipts

from dashboard.dashboard import (
    apply_styles,
    show_overview,
    show_security
)


# ==========================================
# 1. Streamlit Configuration
# ==========================================

st.set_page_config(
    page_title="SafeCopy",
    page_icon="🛡️",
    layout="wide"
)

apply_styles()


# ==========================================
# 2. Initialize Simulated AWS
# ==========================================

@st.cache_resource
def start_pretend_aws():

    from argon2 import PasswordHasher
    from moto import mock_aws

    from scripts.create_tables import create_tables

    os.environ.pop("AWS_PROFILE", None)

    mock = mock_aws()

    mock.start()

    database._dynamodb.cache_clear()

    create_tables()

    settings.OWNER_USERNAME = "riya"

    settings.OWNER_PASSWORD_HASH = (
        PasswordHasher().hash("demo-pass")
    )

    return mock


start_pretend_aws()


# ==========================================
# 3. Temporary Sample Document
# ==========================================

def sample_png(s3_key):

    image = Image.new(
        "RGB",
        (640, 360),
        "#eef2f7"
    )

    draw = ImageDraw.Draw(image)

    draw.text(
        (30, 30),
        "FICTIONAL SAMPLE ID\nName: Riya Example",
        fill="black",
        font_size=26
    )

    draw.rectangle(
        (30, 120, 420, 160),
        fill="black"
    )

    draw.rectangle(
        (30, 180, 420, 220),
        fill="black"
    )

    draw.text(
        (30, 310),
        s3_key.split("/")[-1],
        fill="#b00020",
        font_size=18
    )

    output = io.BytesIO()

    image.save(output, "PNG")

    return output.getvalue()


s3_storage.get_from_s3 = sample_png


# ==========================================
# 4. Recipient Routing
# ==========================================

if "copy_id" in st.query_params:

    show_recipient_page(
        st.query_params["copy_id"],
        st.query_params.get("token", "")
    )

    st.stop()


# ==========================================
# 5. Owner Authentication
# ==========================================

try:

    owner_id = auth.require_owner()

except PermissionError:

    auth.show_login_page()

    st.info("Demo Login: riya / demo-pass")

    st.stop()


def logout_owner():

    st.session_state.pop("integration_link", None)
    st.session_state.pop("integration_notice", None)

    auth.logout()


# ==========================================
# 6. Sidebar Navigation
# ==========================================

with st.sidebar:

    with st.container(key="safecopy_nav"):

        st.subheader("🛡️ SafeCopy")

        st.caption("OWNER WORKSPACE")

        st.divider()

        page = st.radio(
            "Navigation",
            [
                "Overview",
                "Create Share",
                "Shared Documents",
                "Security Center",
                "Receipts"
            ],
            label_visibility="collapsed"
        )

    st.divider()

    st.button(
        "Refresh Dashboard",
        width="stretch"
    )

    st.button(
        "Log out",
        on_click=logout_owner,
        width="stretch"
    )

    st.divider()

    st.caption("M3 + M4 Integration")

    st.caption("Simulated DynamoDB")


# ==========================================
# 7. Create Share Page
# ==========================================

def create_share_page(owner_id):

    st.caption(
        "Generate a protected sharing link."
    )

    with st.form("new_share"):

        recipient = st.text_input(
            "Recipient",
            placeholder="Enter recipient name"
        )

        purpose = st.text_input(
            "Purpose",
            value="PG Verification"
        )

        minutes = st.number_input(
            "Expires in minutes",
            min_value=1,
            max_value=1440,
            value=15
        )

        views = st.number_input(
            "Maximum views",
            min_value=1,
            max_value=50,
            value=5
        )

        submitted = st.form_submit_button(
            "Create Share",
            type="primary"
        )

        if submitted:

            try:

                copy_id = sharing.generate_copy_id()

                share_data = {
                    "document_id": "DOC-1001",
                    "copy_id": copy_id,
                    "recipient_name": recipient,
                    "purpose": purpose,

                    "s3_key":
                        f"protected/{owner_id}/{copy_id}.png",

                    "masked_fields": [
                        "dob",
                        "address"
                    ],

                    "expires_at": to_utc_string(
                        utc_now() + timedelta(
                            minutes=int(minutes)
                        )
                    ),

                    "max_views": int(views)
                }

                link = sharing.create_share(share_data)

                st.session_state["integration_link"] = {
                    "recipient": recipient,
                    "link": link
                }

                st.success(
                    "Sharing link generated successfully!"
                )

            except ValueError as error:

                st.error(str(error))

            except sharing.ShareNotSaved:

                st.error("Share could not be saved.")

            except sharing.ShareStateUnknown:

                st.warning(
                    "Unable to confirm whether the share was saved."
                )

    if "integration_link" in st.session_state:

        latest = st.session_state["integration_link"]

        st.text(
            f"Latest link for {latest['recipient']}"
        )

        st.code(
            latest["link"],
            language=None
        )

        st.info(
            "Open this link in an Incognito window."
        )


# ==========================================
# 8. Fetch Access Logs
# ==========================================

def fetch_access_logs(owner_id, user_shares):

    all_logs = []

    for share in user_shares:

        copy_id = share["copy_id"]

        logs = database.get_access_logs(
            owner_id,
            copy_id
        )

        all_logs.extend(logs)

    return all_logs


# ==========================================
# 9. Shared Documents
# ==========================================

def shared_documents_page(owner_id, user_shares):

    st.caption(
        "Manage your shared documents and access permissions."
    )

    col1, col2 = st.columns([2, 1])

    with col1:

        search_query = st.text_input(
            "Search documents",
            placeholder="Recipient, purpose or copy ID"
        ).strip().lower()

    with col2:

        selected_status = st.selectbox(
            "Filter by status",
            [
                "ALL",
                "ACTIVE",
                "EXPIRED",
                "REVOKED",
                "LIMIT_REACHED"
            ]
        )

    now_utc = utc_now()

    active_count = sum(
        get_share_status(share, now_utc) == "ACTIVE"
        for share in user_shares
    )

    if active_count > 0:

        with st.popover("Revoke All Active Links"):

            st.warning(
                "This will revoke all active sharing links, "
                "including links hidden by filters."
            )

            if st.button(
                "Confirm Revoke All",
                type="primary"
            ):

                result = sharing.revoke_all(owner_id)

                revoked_count = len(result["revoked"])

                failed_count = len(result["failed"])

                st.session_state["integration_notice"] = (
                    f"{revoked_count} links revoked. "
                    f"{failed_count} failed."
                )

                st.rerun()

    st.divider()

    found = 0

    for share in user_shares:

        copy_id = share["copy_id"]

        status = get_share_status(
            share,
            now_utc
        )

        searchable_text = (
            f"{share['recipient_name']} "
            f"{share['purpose']} "
            f"{copy_id}"
        ).lower()

        if search_query not in searchable_text:
            continue

        if selected_status not in ("ALL", status):
            continue

        found += 1

        with st.container(border=True):

            col1, col2, col3 = st.columns([3, 1, 1])

            with col1:

                st.text(share["recipient_name"])

                st.caption(
                    f"{share['purpose']} · {copy_id}"
                )

                st.caption(
                    f"{share['view_count']} of "
                    f"{share['max_views']} views"
                )

            with col2:

                colors = {
                    "ACTIVE": "green",
                    "EXPIRED": "orange",
                    "REVOKED": "red",
                    "LIMIT_REACHED": "orange"
                }

                color = colors[status]

                st.markdown(
                    f":{color}-badge["
                    f"{status.replace('_', ' ')}]"
                )

            with col3:

                if status == "ACTIVE":

                    with st.popover("Revoke"):

                        st.text(
                            f"Revoke access for "
                            f"{share['recipient_name']}?"
                        )

                        if st.button(
                            "Confirm Revoke",
                            key=f"revoke_{copy_id}",
                            type="primary"
                        ):

                            success = sharing.revoke_share(
                                owner_id,
                                copy_id
                            )

                            if success:

                                st.session_state[
                                    "integration_notice"
                                ] = "Access revoked successfully."

                                st.rerun()

                            else:

                                st.error(
                                    "Unable to revoke access."
                                )

                else:

                    st.caption("Inactive")

    if found == 0:

        st.info("No matching documents found.")


# ==========================================
# 10. Main Integration Controller
# ==========================================

st.caption("SAFECOPY / OWNER DASHBOARD / SIMULATED AWS")

st.title(page)

notice = st.session_state.pop(
    "integration_notice",
    None
)

if notice:

    st.info(notice)


try:

    if page == "Create Share":

        create_share_page(owner_id)

    else:

        user_shares = database.get_all_shares(
            owner_id
        )

        if page == "Shared Documents":

            shared_documents_page(
                owner_id,
                user_shares
            )

        elif page == "Receipts":

            show_receipts(user_shares)

        elif page in ("Overview", "Security Center"):

            user_logs = fetch_access_logs(
                owner_id,
                user_shares
            )

            alerts = detect_suspicious_activity(
                user_logs
            )

            if page == "Overview":

                analytics = calculate_analytics(
                    user_shares,
                    utc_now()
                )

                show_overview(
                    analytics,
                    user_shares,
                    user_logs,
                    alerts
                )

            else:

                show_security(
                    user_shares,
                    user_logs,
                    alerts
                )


except PermissionError:

    st.error(
        "Your session has expired or access was denied."
    )

    st.stop()


except (ClientError, BotoCoreError):

    st.error(
        "Database operation failed. Please refresh and try again."
    )

    st.stop()