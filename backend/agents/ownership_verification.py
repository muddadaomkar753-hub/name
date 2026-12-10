import re
from typing import Any, Dict


def generate_verification_question(lost_item: Dict[str, Any]) -> str:
    """
    Agent 3: Ownership Verification.
    Generates a private ownership question without exposing the protected clue.
    """
    item_name = lost_item.get("name", "item")
    return (
        f"To verify ownership of '{item_name}', please describe a unique internal detail, "
        "hidden mark, or specific contents that only the true owner would know."
    )


def verify_ownership_answer(claimant_answer: str, protected_clue: str) -> Dict[str, Any]:
    """
    Check claimant answer against the protected ownership clue.
    Flags uncertain results and always requires human admin approval before recovery.
    """
    answer_tokens = set(re.findall(r"[a-z0-9]+", (claimant_answer or "").lower()))
    clue_tokens = set(re.findall(r"[a-z0-9]+", (protected_clue or "").lower()))
    clue_tokens -= {"a", "an", "the", "with", "and", "or", "in", "on", "inside", "has", "is"}

    if not answer_tokens or not clue_tokens:
        return {
            "status": "uncertain",
            "match_score": 0,
            "flagged_for_review": True,
            "requires_admin_approval": True,
            "reason": "Insufficient details provided to verify against protected ownership clue.",
        }

    overlap = answer_tokens & clue_tokens
    ratio = len(overlap) / max(1, len(clue_tokens))
    score = round(ratio * 100)

    if ratio >= 0.45:
        return {
            "status": "passed_pending_admin",
            "match_score": min(99, max(65, score)),
            "flagged_for_review": False,
            "requires_admin_approval": True,
            "reason": f"Claimant answer matched key protected ownership details ({len(overlap)} clue token(s) aligned).",
        }
    elif ratio >= 0.2:
        return {
            "status": "uncertain",
            "match_score": score,
            "flagged_for_review": True,
            "requires_admin_approval": True,
            "reason": "Partial overlap with protected clue; flagged as uncertain for manual admin review.",
        }
    else:
        return {
            "status": "failed",
            "match_score": score,
            "flagged_for_review": True,
            "requires_admin_approval": True,
            "reason": "Claimant answer did not match the protected ownership clue.",
        }
