from datetime import datetime, timedelta
from collections import defaultdict, deque


def detect_suspicious_activity(access_logs):

    alerts = []

    windows = defaultdict(deque)

    seen_events = set()

    active_bursts = set()

    denied_events = {
        "ACCESS_EXPIRED",
        "ACCESS_REVOKED",
        "LIMIT_REACHED"
    }

    sorted_logs = sorted(
        access_logs,
        key=lambda event: datetime.fromisoformat(
            event["timestamp"]
        )
    )

    for event in sorted_logs:

        event_id = event["event_id"]
        copy_id = event["copy_id"]
        event_type = event["event_type"]

        timestamp = datetime.fromisoformat(
            event["timestamp"]
        )

        if event_id in seen_events:
            continue

        seen_events.add(event_id)

        if event_type in denied_events:

            alerts.append({
                "copy_id": copy_id,
                "alert_type": event_type,
                "timestamp": event["timestamp"]
            })

            continue

        if event_type == "VIEW_SUCCESS":

            window = windows[copy_id]

            while (
                window
                and timestamp - window[0] > timedelta(seconds=60)
            ):
                window.popleft()

            if len(window) < 2:
                active_bursts.discard(copy_id)

            window.append(timestamp)

            if len(window) >= 3 and copy_id not in active_bursts:

                alerts.append({
                    "copy_id": copy_id,
                    "alert_type": "RAPID_VIEWS",
                    "timestamp": event["timestamp"]
                })

                active_bursts.add(copy_id)

    return alerts