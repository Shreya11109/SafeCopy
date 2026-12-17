from backend.access_control import get_share_status


def calculate_analytics(shares, now_utc):

    analytics = {
        "total_shared": len(shares),
        "active_links": 0,
        "expired_links": 0,
        "revoked_links": 0,
        "limit_reached_links": 0,
        "total_views": 0
    }

    for share in shares:

        status = get_share_status(share, now_utc)

        analytics["total_views"] += share["view_count"]

        if status == "ACTIVE":
            analytics["active_links"] += 1

        elif status == "EXPIRED":
            analytics["expired_links"] += 1

        elif status == "REVOKED":
            analytics["revoked_links"] += 1

        elif status == "LIMIT_REACHED":
            analytics["limit_reached_links"] += 1

    return analytics