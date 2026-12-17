import streamlit as st
import plotly.graph_objects as go
import pandas as pd

from datetime import datetime, timezone, timedelta


# ==========================================
# 1. Link Status Distribution — Donut Chart
# ==========================================

def status_distribution_chart(analytics):

    labels = [
        "Active",
        "Expired",
        "Revoked",
        "Limit Reached"
    ]

    values = [
        analytics["active_links"],
        analytics["expired_links"],
        analytics["revoked_links"],
        analytics["limit_reached_links"]
    ]

    colors = [
        "#10B981",
        "#FBBF24",
        "#EF4444",
        "#F97316"
    ]

    if sum(values) == 0:
        st.info("No sharing data available.")
        return

    fig = go.Figure(
        data=[
            go.Pie(
                labels=labels,
                values=values,
                hole=0.65,
                marker=dict(colors=colors),
                textinfo="percent",
                sort=False,
                hovertemplate=(
                    "%{label}<br>"
                    "Links: %{value}<br>"
                    "%{percent}"
                    "<extra></extra>"
                )
            )
        ]
    )

    fig.update_layout(
        height=350,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(t=20, b=20, l=20, r=20),
        legend=dict(
            orientation="h",
            x=0.5,
            xanchor="center",
            y=-0.10
        ),
        annotations=[
            dict(
                text=f"<b>{sum(values)}</b><br>Links",
                x=0.5,
                y=0.5,
                font_size=20,
                showarrow=False
            )
        ]
    )

    st.plotly_chart(
        fig,
        width="stretch",
        config={"displayModeBar": False}
    )


# ==========================================
# 2. Recipient Views — Bar Chart
# ==========================================

def recipient_views_chart(user_shares):

    if not user_shares:
        st.info("No recipient data available.")
        return

    recipients = [
        f"{share['recipient_name']} ({share['copy_id']})"
        for share in user_shares
    ]

    views = [
        share["view_count"]
        for share in user_shares
    ]

    limits = [
        share["max_views"]
        for share in user_shares
    ]

    fig = go.Figure()

    fig.add_trace(
        go.Bar(
            x=recipients,
            y=views,
            name="Actual Views",
            marker_color="#6366F1",
            text=views,
            textposition="auto"
        )
    )

    fig.add_trace(
        go.Bar(
            x=recipients,
            y=limits,
            name="Maximum Views",
            marker_color="#64748B",
            text=limits,
            textposition="auto"
        )
    )

    fig.update_layout(
        barmode="group",
        height=350,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(t=20, b=20, l=20, r=20),
        yaxis_title="Number of Views",
        yaxis=dict(
            rangemode="tozero",
            dtick=1
        ),
        legend=dict(
            orientation="h",
            x=0.5,
            xanchor="center",
            y=1.15
        )
    )

    st.plotly_chart(
        fig,
        width="stretch",
        config={"displayModeBar": False}
    )


# ==========================================
# 3. Document Activity Timeline
# ==========================================

def activity_timeline_chart(user_logs):

    if not user_logs:
        st.info("No activity recorded yet.")
        return

    ist = timezone(timedelta(hours=5, minutes=30))

    activity_data = []

    seen_events = set()

    for event in user_logs:

        if event["event_id"] in seen_events:
            continue

        seen_events.add(event["event_id"])

        timestamp = datetime.fromisoformat(
            event["timestamp"]
        )

        local_time = timestamp.astimezone(ist)

        activity_data.append({
            "Time": local_time.replace(tzinfo=None),
            "Event": event["event_type"],
            "Copy ID": event["copy_id"]
        })

    df = pd.DataFrame(activity_data)

    df = df.sort_values("Time")

    event_colors = {
        "VIEW_SUCCESS": "#10B981",
        "ACCESS_EXPIRED": "#FBBF24",
        "ACCESS_REVOKED": "#EF4444",
        "LIMIT_REACHED": "#F97316",
        "SHARE_REVOKED": "#A855F7"
    }

    fig = go.Figure()

    for event_type in df["Event"].unique():

        filtered_data = df[
            df["Event"] == event_type
        ]

        fig.add_trace(
            go.Scatter(
                x=filtered_data["Time"],
                y=filtered_data["Copy ID"],
                mode="markers",
                name=event_type.replace("_", " ").title(),
                marker=dict(
                    size=14,
                    color=event_colors.get(
                        event_type,
                        "#6366F1"
                    )
                ),
                hovertemplate=(
                    "Copy: %{y}<br>"
                    "Time: %{x|%d %b, %H:%M:%S} IST"
                    "<extra>%{fullData.name}</extra>"
                )
            )
        )

    fig.update_layout(
        height=350,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        xaxis_title="Time (IST)",
        yaxis_title="Document Copy",
        margin=dict(t=20, b=30, l=20, r=20),
        legend=dict(
            orientation="h",
            x=0.5,
            xanchor="center",
            y=1.15
        )
    )

    st.plotly_chart(
        fig,
        width="stretch",
        config={"displayModeBar": False}
    )


# ==========================================
# 4. Display All Charts
# ==========================================

def show_charts(analytics, user_shares, user_logs):

    st.subheader("📊 Security Analytics")

    col1, col2 = st.columns(2)

    with col1:

        st.markdown("#### Link Status Distribution")

        status_distribution_chart(analytics)

    with col2:

        st.markdown("#### Views vs Allowed Views")

        recipient_views_chart(user_shares)

    st.markdown("#### Document Activity Timeline")

    activity_timeline_chart(user_logs)