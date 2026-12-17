
import streamlit as st

from datetime import datetime, timezone, timedelta
from copy import deepcopy
from uuid import uuid4

from dashboard.mock_data import shares, get_share_status, access_logs
from dashboard.analytics import calculate_analytics
from dashboard.alerts import detect_suspicious_activity
from dashboard.charts import show_charts
from dashboard.receipts import show_receipts


# ==========================================
# 1. Common Configuration
# ==========================================

IST = timezone(timedelta(hours=5, minutes=30))

status_icons = {
    "ACTIVE": "🟢",
    "EXPIRED": "🟡",
    "REVOKED": "🔴",
    "LIMIT_REACHED": "🟠"
}

alert_messages = {
    "RAPID_VIEWS":
        "Multiple views detected within 60 seconds.",

    "ACCESS_EXPIRED":
        "Someone attempted to access an expired link.",

    "ACCESS_REVOKED":
        "Someone attempted to access a revoked link.",

    "LIMIT_REACHED":
        "Access attempted after reaching the view limit."
}


# ==========================================
# 2. Initialize Session Data
# ==========================================

def get_demo_data(owner_id):

    key = f"demo_data_{owner_id}"

    if key not in st.session_state:

        user_shares = [
            share for share in shares
            if share["owner_id"] == owner_id
        ]

        user_copy_ids = {
            share["copy_id"] for share in user_shares
        }

        user_logs = [
            event for event in access_logs
            if event["copy_id"] in user_copy_ids
        ]

        st.session_state[key] = deepcopy(
            (user_shares, user_logs)
        )

    return st.session_state[key]


# ==========================================
# 3. Revoke Access
# ==========================================

def revoke_share(owner_id, copy_id):

    user_shares, user_logs = get_demo_data(owner_id)

    for share in user_shares:

        if (
            share["copy_id"] == copy_id
            and share["owner_id"] == owner_id
        ):

            if share["revoked"]:
                return True

            share["revoked"] = True

            user_logs.append({
                "event_id": str(uuid4()),
                "copy_id": copy_id,
                "timestamp": datetime.now(
                    timezone.utc
                ).isoformat(),
                "event_type": "SHARE_REVOKED"
            })

            return True

    return False


# ==========================================
# 4. Main Dashboard
# ==========================================

def show_dashboard(owner_id):

    st.title("🛡️ SafeCopy")

    st.subheader("Document Security Dashboard")

    st.caption(
        "Monitor your shared documents and manage access."
    )

    st.caption("Demo Mode • Simulated document records")

    st.divider()

    now_utc = datetime.now(timezone.utc)

    user_shares, user_logs = get_demo_data(owner_id)

    pending_key = f"pending_revoke_{owner_id}"

    success_key = f"success_message_{owner_id}"

    if success_key in st.session_state:

        st.success(
            st.session_state.pop(success_key)
        )

    # ==========================================
    # 5. Calculate Analytics and Alerts
    # ==========================================

    analytics = calculate_analytics(
        user_shares,
        now_utc
    )

    alerts = detect_suspicious_activity(user_logs)

    # ==========================================
    # 6. Metric Cards
    # ==========================================

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric(
            "Total Shared",
            analytics["total_shared"],
            border=True
        )

    with col2:
        st.metric(
            "Active Links",
            analytics["active_links"],
            border=True
        )

    with col3:
        st.metric(
            "Total Views",
            analytics["total_views"],
            border=True
        )

    col4, col5, col6 = st.columns(3)

    with col4:
        st.metric(
            "Expired Links",
            analytics["expired_links"],
            border=True
        )

    with col5:
        st.metric(
            "Revoked Links",
            analytics["revoked_links"],
            border=True
        )

    with col6:
        st.metric(
            "View Limit Reached",
            analytics["limit_reached_links"],
            border=True
        )

    st.divider()

    # ==========================================
    # 7. Interactive Charts
    # ==========================================

    show_charts(
        analytics,
        user_shares,
        user_logs
    )

    st.divider()

    # ==========================================
    # 8. Sharing History
    # ==========================================

    st.subheader("📋 Sharing History")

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

    history = []

    active_shares = {}

    for share in user_shares:

        status = get_share_status(
            share,
            now_utc
        )

        if (
            selected_status != "ALL"
            and status != selected_status
        ):
            continue

        history.append({
            "Copy ID": share["copy_id"],
            "Recipient": share["recipient_name"],
            "Purpose": share["purpose"],
            "Views": (
                f"{share['view_count']}/"
                f"{share['max_views']}"
            ),
            "Status": f"{status_icons[status]} {status}"
        })

        if status == "ACTIVE":

            active_shares[share["copy_id"]] = (
                share["recipient_name"]
            )

    if history:

        st.dataframe(
            history,
            hide_index=True,
            width="stretch"
        )

    else:

        st.info("No matching documents found.")

    st.divider()

    # ==========================================
    # 9. Manage Access
    # ==========================================

    st.subheader("🔐 Manage Access")

    st.caption(
        "Manage and revoke access to active documents."
    )

    if st.session_state.get(pending_key) not in active_shares:

        st.session_state.pop(pending_key, None)

    if not active_shares:

        st.info("No active documents in this view.")

    for copy_id, recipient in active_shares.items():

        with st.container(border=True):

            col1, col2 = st.columns([3, 1])

            with col1:

                st.text(recipient)
                st.caption(f"Copy ID: {copy_id}")
                st.success("Active")

            with col2:

                if st.button(
                    "Revoke Access",
                    key=f"revoke_{copy_id}",
                    type="primary"
                ):

                    st.session_state[pending_key] = copy_id

                    st.rerun()

            if st.session_state.get(pending_key) == copy_id:

                st.warning(
                    "Are you sure you want to revoke "
                    "access to this document?"
                )

                confirm_col, cancel_col = st.columns(2)

                with confirm_col:

                    if st.button(
                        "Confirm Revoke",
                        key=f"confirm_{copy_id}",
                        type="primary"
                    ):

                        success = revoke_share(
                            owner_id,
                            copy_id
                        )

                        if success:

                            st.session_state.pop(
                                pending_key,
                                None
                            )

                            st.session_state[success_key] = (
                                f"{copy_id} revoked successfully "
                                "in demo mode."
                            )

                            st.rerun()

                        else:

                            st.error(
                                "Unable to revoke access."
                            )

                with cancel_col:

                    if st.button(
                        "Cancel",
                        key=f"cancel_{copy_id}"
                    ):

                        st.session_state.pop(
                            pending_key,
                            None
                        )

                        st.rerun()

    st.divider()

    # ==========================================
    # 10. Security Alerts
    # ==========================================

    st.subheader("🚨 Security Alerts")

    if alerts:

        st.caption(
            f"{len(alerts)} security alerts detected"
        )

        for alert in reversed(alerts):

            copy_id = alert["copy_id"]

            alert_type = alert["alert_type"]

            timestamp = datetime.fromisoformat(
                alert["timestamp"]
            )

            local_time = timestamp.astimezone(IST)

            formatted_time = local_time.strftime(
                "%d %b %Y, %I:%M:%S %p"
            )

            message = alert_messages.get(
                alert_type,
                "Unusual activity detected."
            )

            if alert_type == "RAPID_VIEWS":

                st.error(
                    f"**{copy_id} — Rapid Activity**\n\n"
                    f"{message}\n\n"
                    f"🕒 {formatted_time} IST"
                )

            else:

                st.warning(
                    f"**{copy_id} — "
                    f"{alert_type.replace('_', ' ')}**\n\n"
                    f"{message}\n\n"
                    f"🕒 {formatted_time} IST"
                )

    else:

        st.success("No suspicious activity detected.")

    st.divider()

    # ==========================================
    # 11. Sharing Receipts
    # ==========================================

    show_receipts(user_shares)

    st.divider()

    # ==========================================
    # 12. Dashboard Controls
    # ==========================================

    col1, col2 = st.columns(2)

    with col1:

        if st.button("🔄 Refresh Dashboard"):

            st.rerun()

    with col2:

        if st.button("Reset Demo Data"):

            st.session_state.pop(
                f"demo_data_{owner_id}",
                None
            )

            st.session_state.pop(pending_key, None)

            st.session_state.pop(success_key, None)

            st.rerun()