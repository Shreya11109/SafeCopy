import streamlit as st
from datetime import datetime, timezone

from dashboard.mock_data import shares, get_share_status
from dashboard.analytics import calculate_analytics


def show_dashboard(owner_id):

    st.title("🛡️ SafeCopy")
    st.subheader("Document Security Dashboard")

    st.caption(
        "Monitor your shared documents and manage access."
    )

    st.divider()

    now_utc = datetime.now(timezone.utc)

    user_shares = [
        share for share in shares
        if share["owner_id"] == owner_id
    ]

    analytics = calculate_analytics(user_shares, now_utc)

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

    st.subheader("Sharing History")

    selected_status = st.selectbox(
        "Filter by status",
        ["ALL", "ACTIVE", "EXPIRED",
         "REVOKED", "LIMIT_REACHED"]
    )

    status_icons = {
        "ACTIVE": "🟢",
        "EXPIRED": "🟡",
        "REVOKED": "🔴",
        "LIMIT_REACHED": "🟠"
    }

    history = []

    for share in user_shares:

        status = get_share_status(share, now_utc)

        if selected_status != "ALL" and status != selected_status:
            continue

        history.append({
            "Copy ID": share["copy_id"],
            "Recipient": share["recipient_name"],
            "Purpose": share["purpose"],
            "Views": f"{share['view_count']}/{share['max_views']}",
            "Status": f"{status_icons[status]} {status}"
        })

    if history:
        st.dataframe(
            history,
            hide_index=True,
            use_container_width=True
        )
    else:
        st.info("No matching documents found.")

    if st.button("Refresh Dashboard"):
        st.rerun()