import uuid
from datetime import datetime, timezone
from typing import Any, Dict


def create_notification(
    title: str,
    message: str,
    level: str = "info",
    related_item_id: str = "",
) -> Dict[str, Any]:
    """Agent 4: Recovery Coordinator — build a structured notification record."""
    return {
        "id": f"notif_{uuid.uuid4().hex[:8]}",
        "title": title,
        "message": message,
        "level": level,
        "related_item_id": related_item_id,
        "read": False,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }


def create_recovery_record(
    lost_item: Dict[str, Any],
    found_item: Dict[str, Any],
    verification_id: str,
    approved_by: str,
) -> Dict[str, Any]:
    """Create a recovery & handover tracking record."""
    now = datetime.now(timezone.utc).isoformat()
    return {
        "id": f"rec_{uuid.uuid4().hex[:8]}",
        "lost_item_id": lost_item["id"],
        "found_item_id": found_item["id"],
        "item_name": lost_item.get("name"),
        "location": found_item.get("location"),
        "verification_id": verification_id,
        "approved_by": approved_by,
        "status": "Recovered",
        "handover_notes": "Admin approved ownership verification. Item handed over to verified owner.",
        "history": [
            {"stage": "Reported Lost", "timestamp": lost_item.get("created_at", now)},
            {"stage": "Matched & Verified", "timestamp": now},
            {"stage": "Admin Approved & Handed Over", "timestamp": now},
        ],
        "recovered_at": now,
    }
