import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from backend.database import db
from backend.agents.image_detective import analyze_image
from backend.agents.smart_matching import rank_matches
from backend.agents.ownership_verification import (
    generate_verification_question,
    verify_ownership_answer,
)
from backend.agents.recovery_coordinator import (
    create_notification,
    create_recovery_record,
)


class AgentCoordinator:
    """Central coordinator that invokes all 4 AI agents and tracks live monitor state."""

    def __init__(self) -> None:
        self.statuses: Dict[str, str] = {
            "Image Detective": "Ready",
            "Smart Matching": "Ready",
            "Ownership Verification": "Waiting",
            "Recovery Coordinator": "Ready",
        }

    def _log(self, agent_name: str, action: str, result: str) -> None:
        entry = {
            "id": f"log_{uuid.uuid4().hex[:8]}",
            "agent": agent_name,
            "action": action,
            "result": result,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
        db.insert_one("agent_logs", entry)

    def get_monitor_state(self) -> Dict[str, Any]:
        logs = db.find_all("agent_logs")
        logs_sorted = sorted(logs, key=lambda x: x.get("timestamp", ""), reverse=True)[:30]
        return {
            "statuses": dict(self.statuses),
            "logs": logs_sorted,
        }

    def run_image_detective(self, image_path: Optional[str], item_hint: Optional[str] = None) -> Dict[str, Any]:
        self.statuses["Image Detective"] = "Analysing"
        result = analyze_image(image_path, item_hint=item_hint)
        mode_label = "Gemini Vision" if result.get("ai_available") else "Metadata Fallback"
        self._log(
            "Image Detective",
            f"Analyzed image for '{item_hint or 'item'}'",
            f"{mode_label}: {result.get('object_type')} ({result.get('color')})",
        )
        self.statuses["Image Detective"] = "Ready"
        return result

    def run_smart_matching(self, lost_item: Dict[str, Any], found_items: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        self.statuses["Smart Matching"] = "Comparing"
        ranked = rank_matches(lost_item, found_items)
        top_conf = ranked[0]["confidence"] if ranked else 0
        self._log(
            "Smart Matching",
            f"Compared '{lost_item.get('name')}' against {len(found_items)} found item(s)",
            f"Top confidence: {top_conf}%",
        )
        self.statuses["Smart Matching"] = "Ready"
        return ranked

    def run_ownership_question(self, lost_item: Dict[str, Any]) -> str:
        self.statuses["Ownership Verification"] = "Generating Question"
        question = generate_verification_question(lost_item)
        self._log(
            "Ownership Verification",
            f"Generated private verification question for '{lost_item.get('name')}'",
            "Question ready for claimant",
        )
        self.statuses["Ownership Verification"] = "Waiting"
        return question

    def run_ownership_check(self, claimant_answer: str, protected_clue: str, item_name: str) -> Dict[str, Any]:
        self.statuses["Ownership Verification"] = "Verifying"
        res = verify_ownership_answer(claimant_answer, protected_clue)
        self._log(
            "Ownership Verification",
            f"Checked claimant answer for '{item_name}'",
            f"Status: {res['status']} ({res['match_score']}%)",
        )
        self.statuses["Ownership Verification"] = "Waiting"
        return res

    def run_recovery_notification(self, title: str, message: str, level: str = "info", related_item_id: str = "") -> Dict[str, Any]:
        self.statuses["Recovery Coordinator"] = "Notifying"
        notif = create_notification(title, message, level=level, related_item_id=related_item_id)
        db.insert_one("notifications", notif)
        self._log("Recovery Coordinator", title, message)
        self.statuses["Recovery Coordinator"] = "Ready"
        return notif

    def run_recovery_handover(
        self,
        lost_item: Dict[str, Any],
        found_item: Dict[str, Any],
        verification_id: str,
        approved_by: str,
    ) -> Dict[str, Any]:
        self.statuses["Recovery Coordinator"] = "Finalizing Handover"
        rec = create_recovery_record(lost_item, found_item, verification_id, approved_by)
        db.insert_one("recoveries", rec)
        self._log(
            "Recovery Coordinator",
            f"Completed handover for '{lost_item.get('name')}'",
            f"Approved by {approved_by}",
        )
        self.statuses["Recovery Coordinator"] = "Ready"
        return rec


coordinator = AgentCoordinator()
