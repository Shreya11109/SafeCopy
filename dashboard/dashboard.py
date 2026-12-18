
import streamlit as st

from datetime import datetime, timezone, timedelta
from backend import database, sharing
from backend.access_control import get_share_status, utc_now
from botocore.exceptions import BotoCoreError, ClientError

from dashboard.analytics import calculate_analytics
from dashboard.alerts import detect_suspicious_activity
from dashboard.charts import show_charts
from dashboard.receipts import show_receipts


# ==========================================
# 1. Common Configuration
# ==========================================

IST = timezone(timedelta(hours=5, minutes=30))

PAGES = [
    "Overview",
    "Shared Documents",
    "Security Center",
    "Receipts"
]

ALERT_MESSAGES = {
    "RAPID_VIEWS":
        "3 or more views within 60 seconds",

    "ACCESS_EXPIRED":
        "Expired link access attempted",

    "ACCESS_REVOKED":
        "Revoked link access attempted",

    "LIMIT_REACHED":
        "View limit exceeded"
}


# ==========================================
# 2. Custom CSS
# ==========================================

def apply_styles():

    st.markdown("""
    <style>

    .st-key-safecopy_nav {
        background: #151F38;
        padding: 18px;
        border-radius: 16px;
        border: 1px solid #314064;
    }

    .st-key-safecopy_metrics [data-testid="stMetric"] {
        background: linear-gradient(
            120deg,
            #172441,
            #111B31
        );

        border: 1px solid #324265;
        border-radius: 14px;
        padding: 18px;
        transition: all 0.25s ease;
    }

    .st-key-safecopy_metrics [data-testid="stMetric"]:hover {
        transform: translateY(-3px);
        border-color: #6366F1;
        box-shadow: 0 6px 20px rgba(99,102,241,0.15);
    }

    .st-key-safecopy_metrics [data-testid="stMetricValue"] {
        color: #F1F5F9;
        font-weight: 700;
    }

    .st-key-safecopy_metrics [data-testid="stMetricLabel"] {
        color: #94A3B8;
    }

    .st-key-safecopy_nav [role="radiogroup"] {
        gap: 14px;
    }

    </style>
    """, unsafe_allow_html=True)


  # ==========================================
# 3. Backend Data Integration
# ==========================================

def get_dashboard_data(owner_id):

    user_shares = database.get_all_shares(owner_id)

    user_logs = []

    for share in user_shares:

        copy_id = share["copy_id"]

        logs = database.get_access_logs(
            owner_id,
            copy_id
        )

        user_logs.extend(logs)

    return user_shares, user_logs


# ==========================================
# 4. Revoke Access
# ==========================================

def revoke_share(owner_id, copy_id):

    try:

        success = sharing.revoke_share(
            owner_id,
            copy_id
        )

        if success:
            return True

        st.warning("Unable to revoke this link.")
        st.stop()

    except PermissionError:

        st.error("Your session has expired. Please log in again.")
        st.stop()

    except (ClientError, BotoCoreError):

        st.error("Unable to update access. Please try again.")
        st.stop()  

# ==========================================
# 5. Sidebar Navigation
# ==========================================

def show_sidebar(owner_id, analytics, alerts):

    with st.sidebar:

        with st.container(key="safecopy_nav"):

            st.subheader("🛡️ SafeCopy")

            st.caption("OWNER WORKSPACE")

            st.divider()

            page = st.radio(
                "Dashboard navigation",
                PAGES,
                key="safecopy_page",
                label_visibility="collapsed"
            )

            st.divider()

            st.caption("SECURITY SUMMARY")

            st.write(
                f"Active links · {analytics['active_links']}"
            )

            st.write(
                f"Security alerts · {len(alerts)}"
            )

        st.divider()

        st.button(
            "Refresh Dashboard",
            key="sc_refresh",
            width="stretch"
        )

        st.divider()

        st.caption("SafeCopy • Privacy First")

    return page


# ==========================================
# 6. Overview Page
# ==========================================

def show_overview(analytics, user_shares, user_logs, alerts):

    st.caption(
        "Monitor your document activity and security."
    )

    with st.container(key="safecopy_metrics"):

        col1, col2, col3, col4 = st.columns(4)

        with col1:
            st.metric(
                "Shared Copies",
                analytics["total_shared"]
            )

        with col2:
            st.metric(
                "Active Links",
                analytics["active_links"]
            )

        with col3:
            st.metric(
                "Total Views",
                analytics["total_views"]
            )

        with col4:
            st.metric(
                "Security Alerts",
                len(alerts)
            )

    st.write("")

    col1, col2, col3 = st.columns(3)

    with col1:
        st.caption(
            f"🟡 Expired · {analytics['expired_links']}"
        )

    with col2:
        st.caption(
            f"🔴 Revoked · {analytics['revoked_links']}"
        )

    with col3:
        st.caption(
            f"🟠 Limit Reached · "
            f"{analytics['limit_reached_links']}"
        )

    st.divider()

    show_charts(
        analytics,
        user_shares,
        user_logs
    )


# ==========================================
# 7. Shared Documents Page
# ==========================================

def show_documents(owner_id, user_shares, now_utc):

    st.caption(
        "Search your shared copies and manage access."
    )

    col1, col2 = st.columns([2, 1])

    with col1:

        search_query = st.text_input(
            "Search documents",
            placeholder="Search recipient, purpose or copy ID"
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

                status_colors = {
                    "ACTIVE": "green",
                    "EXPIRED": "orange",
                    "REVOKED": "red",
                    "LIMIT_REACHED": "orange"
                }

                color = status_colors[status]

                display_status = status.replace("_", " ")

                st.markdown(
                    f":{color}-badge[{display_status}]"
                )

            with col3:

                if status == "ACTIVE":

                    with st.popover("Revoke"):

                        st.text(
                            f"Revoke access for "
                            f"{share['recipient_name']}?"
                        )

                        st.caption(
                            "Click outside to cancel."
                        )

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

                                st.session_state[
                                    f"notice_{owner_id}"
                                ] = copy_id

                                st.rerun()

                            else:

                                st.error(
                                    "Unable to revoke access."
                                )

                else:

                    st.caption("Access inactive")

    if found == 0:

        st.info(
            "No matching documents found."
        )


# ==========================================
# 8. Timestamp Formatting
# ==========================================

def get_local_time(event):

    timestamp = datetime.fromisoformat(
        event["timestamp"]
    )

    return timestamp.astimezone(IST).strftime(
        "%d %b %Y, %I:%M:%S %p IST"
    )


# ==========================================
# 9. Security Center
# ==========================================

def show_security(user_shares, user_logs, alerts):

    st.caption(
        "Review unusual activity and document access events."
    )

    recipient_names = {
        share["copy_id"]: share["recipient_name"]
        for share in user_shares
    }

    st.subheader(f"Security Alerts ({len(alerts)})")

    if not alerts:

        st.success("No suspicious activity detected.")

    for alert in reversed(alerts):

        alert_type = alert["alert_type"]

        copy_id = alert["copy_id"]

        message = ALERT_MESSAGES.get(
            alert_type,
            "Unusual activity detected"
        )

        recipient = recipient_names.get(
            copy_id,
            "Unknown recipient"
        )

        with st.container(border=True):

            col1, col2 = st.columns([2, 1])

            with col1:

                if alert_type == "RAPID_VIEWS":

                    st.markdown(
                        f":red-badge[{message}]"
                    )

                else:

                    st.markdown(
                        f":orange-badge[{message}]"
                    )

                st.text(
                    f"{recipient} · {copy_id}"
                )

            with col2:

                st.caption(
                    get_local_time(alert)
                )

    st.divider()

    st.subheader("Access History")

    if user_logs:

        history = []

        sorted_logs = sorted(
            user_logs,
            key=lambda event: datetime.fromisoformat(
                event["timestamp"]
            ),
            reverse=True
        )

        for event in sorted_logs:

            history.append({
                "Copy ID": event["copy_id"],

                "Activity": event["event_type"].replace(
                    "_", " "
                ).title(),

                "Time": get_local_time(event)
            })

        st.dataframe(
            history,
            hide_index=True,
            width="stretch"
        )

    else:

        st.info("No activity recorded.")


# ==========================================
# 10. Main Dashboard Controller
# ==========================================

def show_dashboard(owner_id):

    apply_styles()

    if not owner_id:

        st.error("Please log in to access your dashboard.")
        st.stop()

    try:

        user_shares, user_logs = get_dashboard_data(
            owner_id
        )

    except PermissionError:

        st.error("Session expired. Please log in again.")
        st.stop()

    except (ClientError, BotoCoreError):

        st.error(
            "Unable to load dashboard data. "
            "Please check your AWS configuration."
        )
        st.stop()

    now_utc = utc_now()

    analytics = calculate_analytics(
        user_shares,
        now_utc
    )

    alerts = detect_suspicious_activity(
        user_logs
    )

    page = show_sidebar(
        owner_id,
        analytics,
        alerts
    )

    st.caption(
        "SAFECOPY / OWNER DASHBOARD"
    )

    st.title(page)

    notice = st.session_state.pop(
        f"notice_{owner_id}",
        None
    )

    if notice:

        st.success(
            f"{notice} access revoked successfully."
        )

    if page == "Overview":

        show_overview(
            analytics,
            user_shares,
            user_logs,
            alerts
        )

    elif page == "Shared Documents":

        show_documents(
            owner_id,
            user_shares,
            now_utc
        )

    elif page == "Security Center":

        show_security(
            user_shares,
            user_logs,
            alerts
        )

    elif page == "Receipts":

        show_receipts(user_shares)