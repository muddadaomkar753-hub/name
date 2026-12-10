import re
from datetime import datetime
from typing import Any, Dict, List


STOPWORDS = {
    "a", "an", "the", "in", "on", "at", "near", "with", "and", "or", "of", "to", "for", "is", "was", "found", "lost"
}


def _tokenize(text: str) -> set:
    words = re.findall(r"[a-z0-9]+", (text or "").lower())
    return {w for w in words if w not in STOPWORDS and len(w) > 1}


def _parse_date(date_str: str) -> datetime:
    for fmt in ("%Y-%m-%d", "%Y-%m-%dT%H:%M:%S", "%d-%m-%Y"):
        try:
            return datetime.strptime((date_str or "")[:19], fmt)
        except ValueError:
            continue
    return datetime.utcnow()


def compare_items(lost_item: Dict[str, Any], found_item: Dict[str, Any]) -> Dict[str, Any]:
    """
    Agent 2: Smart Matching.
    Compares descriptions, categories, locations, dates, and genuine image evidence (if available).
    Never fabricates visual similarity when AI vision is unavailable.
    """
    reasons: List[str] = []
    score = 0.0

    # 1. Category match (up to 20 pts)
    lost_cat = (lost_item.get("category") or "").strip().lower()
    found_cat = (found_item.get("category") or "").strip().lower()
    if lost_cat and found_cat and lost_cat == found_cat:
        score += 20.0
        reasons.append(f"Exact category match: '{lost_item.get('category')}'.")

    # 2. Location proximity (up to 25 pts)
    lost_loc = (lost_item.get("location") or "").strip().lower()
    found_loc = (found_item.get("location") or "").strip().lower()
    if lost_loc and found_loc:
        if lost_loc == found_loc:
            score += 25.0
            reasons.append(f"Exact location match: '{lost_item.get('location')}'.")
        elif lost_loc in found_loc or found_loc in lost_loc:
            score += 18.0
            reasons.append(f"Overlapping location: '{lost_item.get('location')}' vs '{found_item.get('location')}'.")
        elif _tokenize(lost_loc) & _tokenize(found_loc):
            score += 12.0
            reasons.append("Partial location keyword overlap.")

    # 3. Description + Title similarity (up to 35 pts)
    lost_tokens = _tokenize(f"{lost_item.get('name', '')} {lost_item.get('description', '')}")
    found_tokens = _tokenize(f"{found_item.get('name', '')} {found_item.get('description', '')}")
    overlap = lost_tokens & found_tokens
    union = lost_tokens | found_tokens
    jaccard = (len(overlap) / len(union)) if union else 0.0
    desc_points = min(35.0, round(jaccard * 55.0, 1))
    if desc_points > 0:
        score += desc_points
        reasons.append(
            f"Text & attribute overlap ({', '.join(sorted(overlap)[:6])}) contributed +{desc_points:.1f}%."
        )

    # 4. Date proximity (up to 10 pts)
    d_lost = _parse_date(lost_item.get("date", ""))
    d_found = _parse_date(found_item.get("date", ""))
    days_diff = abs((d_found - d_lost).days)
    if days_diff == 0:
        score += 10.0
        reasons.append("Reported on the same date.")
    elif days_diff <= 2:
        score += 7.0
        reasons.append(f"Reported within {days_diff} day(s) of each other.")
    elif days_diff <= 7:
        score += 3.0
        reasons.append(f"Reported within {days_diff} days.")

    # 5. Image evidence (up to 10 pts ONLY if genuine Gemini Vision analysis is available on both)
    lost_img = lost_item.get("image_analysis") or {}
    found_img = found_item.get("image_analysis") or {}
    visual_matching_used = False

    if lost_img.get("ai_available") and found_img.get("ai_available"):
        visual_matching_used = True
        lost_vis = _tokenize(
            f"{lost_img.get('object_type', '')} {lost_img.get('color', '')} {lost_img.get('material', '')}"
        )
        found_vis = _tokenize(
            f"{found_img.get('object_type', '')} {found_img.get('color', '')} {found_img.get('material', '')}"
        )
        vis_overlap = lost_vis & found_vis
        if vis_overlap:
            score += 10.0
            reasons.append(f"Gemini Vision attributes aligned: {', '.join(sorted(vis_overlap))}.")
    else:
        reasons.append(
            "Visual similarity not scored (fallback mode: Gemini Vision API not configured; "
            "two distinct sample images are not assumed identical)."
        )

    confidence = min(98, max(5, round(score)))
    return {
        "lost_item_id": lost_item["id"],
        "found_item_id": found_item["id"],
        "lost_item_name": lost_item.get("name"),
        "found_item_name": found_item.get("name"),
        "confidence": confidence,
        "visual_matching_used": visual_matching_used,
        "reasons": reasons,
        "evidence": {
            "category_match": lost_cat == found_cat,
            "location_lost": lost_item.get("location"),
            "location_found": found_item.get("location"),
            "days_apart": days_diff,
            "shared_keywords": sorted(overlap),
        },
    }


def rank_matches(lost_item: Dict[str, Any], found_items: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Rank all candidate found items for a given lost item by confidence descending."""
    results = [compare_items(lost_item, f) for f in found_items]
    results.sort(key=lambda r: r["confidence"], reverse=True)
    return results
