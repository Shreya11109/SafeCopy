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
        "created_at": (now - timedelta(hours=2)).isoformat(),
        "expires_at": (now + timedelta(days=1)).isoformat(),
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
        "created_at": (now - timedelta(days=2)).isoformat(),
        "expires_at": (now - timedelta(days=1)).isoformat(),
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
        "created_at": (now - timedelta(hours=5)).isoformat(),
        "expires_at": (now + timedelta(days=2)).isoformat(),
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
        "created_at": (now - timedelta(hours=3)).isoformat(),
        "expires_at": (now + timedelta(days=3)).isoformat(),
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