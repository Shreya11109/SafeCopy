from datetime import datetime, timezone, timedelta

now = datetime.now(timezone.utc)

shares = [
    {
        "document_id": "DOC-101",
        "copy_id": "COPY-001",
        "owner_id": "USER-001",
        "recipient_name": "ABC Hostel",
        "purpose": "PG Verification",
        "s3_key": "protected/USER-001/COPY-001.png",
        "masked_fields": ["aadhaar", "dob", "phone"],
        "created_at": (now - timedelta(hours=2)).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "expires_at": (now + timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "max_views": 5,
        "view_count": 2,
        "revoked": False
    },
    {
        "document_id": "DOC-102",
        "copy_id": "COPY-002",
        "owner_id": "USER-001",
        "recipient_name": "XYZ Bank",
        "purpose": "KYC Verification",
        "s3_key": "protected/USER-001/COPY-002.png",
        "masked_fields": ["phone"],
        "created_at": (now - timedelta(days=2)).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "expires_at": (now - timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "max_views": 5,
        "view_count": 3,
        "revoked": False
    },
    {
        "document_id": "DOC-103",
        "copy_id": "COPY-003",
        "owner_id": "USER-001",
        "recipient_name": "Hotel Sunrise",
        "purpose": "Hotel Check-in",
        "s3_key": "protected/USER-001/COPY-003.png",
        "masked_fields": ["aadhaar", "pan"],
        "created_at": (now - timedelta(hours=5)).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "expires_at": (now + timedelta(days=2)).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "max_views": 4,
        "view_count": 1,
        "revoked": True
    },
    {
        "document_id": "DOC-104",
        "copy_id": "COPY-004",
        "owner_id": "USER-001",
        "recipient_name": "Campus Library",
        "purpose": "Membership",
        "s3_key": "protected/USER-001/COPY-004.png",
        "masked_fields": ["dob"],
        "created_at": (now - timedelta(hours=3)).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "expires_at": (now + timedelta(days=3)).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "max_views": 3,
        "view_count": 3,
        "revoked": False
    }
]
def get_share_status(share, now_utc):

    if share["revoked"]:
        return "REVOKED"

    if now_utc >= datetime.fromisoformat(share["expires_at"]):
        return "EXPIRED"

    if share["view_count"] >= share["max_views"]:
        return "LIMIT_REACHED"

    return "ACTIVE"
access_logs = [
    {
        "event_id": "EVT-001",
        "copy_id": "COPY-004",
        "timestamp": (now - timedelta(seconds=50)).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "event_type": "VIEW_SUCCESS"
    },
    {
        "event_id": "EVT-002",
        "copy_id": "COPY-004",
        "timestamp": (now - timedelta(seconds=30)).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "event_type": "VIEW_SUCCESS"
    },
    {
        "event_id": "EVT-003",
        "copy_id": "COPY-004",
        "timestamp": (now - timedelta(seconds=10)).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "event_type": "VIEW_SUCCESS"
    },
    {
        "event_id": "EVT-004",
        "copy_id": "COPY-002",
        "timestamp": (now - timedelta(seconds=8)).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "event_type": "ACCESS_EXPIRED"
    },
    {
        "event_id": "EVT-005",
        "copy_id": "COPY-003",
        "timestamp": (now - timedelta(seconds=5)).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "event_type": "ACCESS_REVOKED"
    },
    {
        "event_id": "EVT-006",
        "copy_id": "COPY-004",
        "timestamp": (now - timedelta(seconds=2)).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "event_type": "LIMIT_REACHED"
    }
]