import os
import uuid
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from backend.agents.coordinator import coordinator
from backend.database import db
from backend.security import (
    hash_password,
    sanitize_public_item,
    validate_image_bytes,
    verify_password,
)

BASE_DIR = Path(__file__).resolve().parent
UPLOAD_DIR = Path("/tmp/uploads") if os.getenv("VERCEL") else (BASE_DIR / "uploads")
SAMPLE_DIR = BASE_DIR / "samples"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
SAMPLE_DIR.mkdir(parents=True, exist_ok=True)

app = FastAPI(
    title="The Lost & Found Detective API",
    description="AI-powered Lost & Found platform with 4 specialized agents.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static/uploads", StaticFiles(directory=str(UPLOAD_DIR)), name="uploads")
app.mount("/static/samples", StaticFiles(directory=str(SAMPLE_DIR)), name="samples")


class AuthRequest(BaseModel):
    email: str
    password: str
    name: Optional[str] = "Student User"
    role: Optional[str] = "user"


class MatchRunRequest(BaseModel):
    lost_item_id: Optional[str] = None


class VerificationGenerateRequest(BaseModel):
    match_id: str


class VerificationSubmitRequest(BaseModel):
    verification_id: str
    claimant_answer: str


class AdminApproveRequest(BaseModel):
    verification_id: str
    admin_name: str = "Campus Admin"
    decision: str = "approved"  # approved | rejected


class NotificationReadRequest(BaseModel):
    notification_id: str


@app.get("/api/health")
def health_check():
    return {
        "status": "ok",
        "database_mode": db.mode,
        "gemini_configured": bool(os.getenv("GEMINI_API_KEY", "").strip()),
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@app.post("/api/auth/register")
def register_user(req: AuthRequest):
    existing = db.find_one("users", {"email": req.email.lower()})
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered.")
    user = {
        "id": f"usr_{uuid.uuid4().hex[:8]}",
        "email": req.email.lower(),
        "name": req.name,
        "role": req.role,
        "password_hash": hash_password(req.password),
    }
    db.insert_one("users", user)
    return {"id": user["id"], "email": user["email"], "name": user["name"], "role": user["role"]}


@app.post("/api/auth/login")
def login_user(req: AuthRequest):
    user = db.find_one("users", {"email": req.email.lower()})
    if not user or not verify_password(req.password, user.get("password_hash", "")):
        raise HTTPException(status_code=401, detail="Invalid email or password.")
    return {"id": user["id"], "email": user["email"], "name": user["name"], "role": user["role"]}


@app.get("/api/dashboard/stats")
def get_dashboard_stats():
    items = db.find_all("items")
    lost_items = [i for i in items if i.get("type") == "lost"]
    found_items = [i for i in items if i.get("type") == "found"]
    matches = db.find_all("matches")
    recoveries = db.find_all("recoveries")
    notifications = db.find_all("notifications")
    monitor = coordinator.get_monitor_state()

    return {
        "total_lost": len(lost_items),
        "total_found": len(found_items),
        "potential_matches": len(matches),
        "recovered_items": len(recoveries),
        "recent_reports": [sanitize_public_item(i) for i in sorted(items, key=lambda x: x.get("created_at", ""), reverse=True)[:6]],
        "latest_matches": sorted(matches, key=lambda x: x.get("confidence", 0), reverse=True)[:5],
        "agent_monitor": monitor,
        "unread_notifications": len([n for n in notifications if not n.get("read")]),
        "database_mode": db.mode,
        "gemini_configured": bool(os.getenv("GEMINI_API_KEY", "").strip()),
    }


@app.get("/api/items")
def list_items(item_type: Optional[str] = None):
    items = db.find_all("items")
    if item_type:
        items = [i for i in items if i.get("type") == item_type]
    items_sorted = sorted(items, key=lambda x: x.get("created_at", ""), reverse=True)
    return {"items": [sanitize_public_item(i) for i in items_sorted]}


async def _save_and_analyze_upload(image: Optional[UploadFile], item_name: str):
    if not image or not image.filename:
        return None, coordinator.run_image_detective(None, item_hint=item_name)
    raw = await image.read()
    try:
        validate_image_bytes(raw, image.filename)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    ext = os.path.splitext(image.filename)[1].lower()
    fname = f"{uuid.uuid4().hex[:10]}{ext}"
    fpath = UPLOAD_DIR / fname
    fpath.write_bytes(raw)
    analysis = coordinator.run_image_detective(str(fpath), item_hint=item_name)
    return f"/static/uploads/{fname}", analysis


@app.post("/api/items/lost")
async def report_lost_item(
    name: str = Form(...),
    category: str = Form(...),
    location: str = Form(...),
    description: str = Form(...),
    date_reported: str = Form(default_factory=lambda: date.today().isoformat()),
    private_clue: str = Form(...),
    image: Optional[UploadFile] = File(None),
):
    image_url, analysis = await _save_and_analyze_upload(image, name)
    item = {
        "id": f"lost_{uuid.uuid4().hex[:8]}",
        "type": "lost",
        "name": name,
        "category": category,
        "location": location,
        "description": description,
        "date": date_reported,
        "private_clue": private_clue,
        "image_url": image_url,
        "image_analysis": analysis,
        "status": "Open",
    }
    db.insert_one("items", item)
    coordinator.run_recovery_notification(
        "New Lost Item Reported",
        f"'{name}' reported lost at {location}. AI Detective is scanning for matches.",
        level="info",
        related_item_id=item["id"],
    )
    found_items = db.find_all("items", {"type": "found"})
    new_matches = []
    if found_items:
        ranked = coordinator.run_smart_matching(item, found_items)
        for m in ranked[:3]:
            m["id"] = f"match_{uuid.uuid4().hex[:8]}"
            m["status"] = "Pending Verification"
            db.insert_one("matches", m)
            new_matches.append(m)
    return {"item": sanitize_public_item(item), "matches": new_matches}


@app.post("/api/items/found")
async def report_found_item(
    name: str = Form(...),
    category: str = Form(...),
    location: str = Form(...),
    description: str = Form(...),
    date_reported: str = Form(default_factory=lambda: date.today().isoformat()),
    image: Optional[UploadFile] = File(None),
):
    image_url, analysis = await _save_and_analyze_upload(image, name)
    item = {
        "id": f"found_{uuid.uuid4().hex[:8]}",
        "type": "found",
        "name": name,
        "category": category,
        "location": location,
        "description": description,
        "date": date_reported,
        "image_url": image_url,
        "image_analysis": analysis,
        "status": "Unclaimed",
    }
    db.insert_one("items", item)
    coordinator.run_recovery_notification(
        "New Found Item Logged",
        f"'{name}' logged as found at {location}. Running Smart Matching against lost reports.",
        level="info",
        related_item_id=item["id"],
    )
    lost_items = db.find_all("items", {"type": "lost"})
    new_matches = []
    for lost in lost_items:
        ranked = coordinator.run_smart_matching(lost, [item])
        if ranked:
            m = ranked[0]
            m["id"] = f"match_{uuid.uuid4().hex[:8]}"
            m["status"] = "Pending Verification"
            db.insert_one("matches", m)
            new_matches.append(m)
    return {"item": sanitize_public_item(item), "matches": new_matches}


@app.post("/api/matches/run")
def run_matching(req: MatchRunRequest):
    lost_items = (
        [db.find_one("items", {"id": req.lost_item_id})]
        if req.lost_item_id
        else db.find_all("items", {"type": "lost"})
    )
    lost_items = [i for i in lost_items if i]
    found_items = db.find_all("items", {"type": "found"})
    if not lost_items or not found_items:
        return {"matches": [], "message": "Need at least one lost and one found item to run matching."}

    all_new = []
    for lost in lost_items:
        ranked = coordinator.run_smart_matching(lost, found_items)
        for m in ranked[:3]:
            existing = db.find_one(
                "matches",
                {"lost_item_id": m["lost_item_id"], "found_item_id": m["found_item_id"]},
            )
            if existing:
                db.update_one("matches", {"id": existing["id"]}, m)
                m["id"] = existing["id"]
            else:
                m["id"] = f"match_{uuid.uuid4().hex[:8]}"
                m["status"] = "Pending Verification"
                db.insert_one("matches", m)
            all_new.append(m)
    return {"matches": all_new}


@app.get("/api/matches")
def get_matches():
    matches = db.find_all("matches")
    return {"matches": sorted(matches, key=lambda x: x.get("confidence", 0), reverse=True)}


@app.post("/api/verifications/generate")
def generate_verification(req: VerificationGenerateRequest):
    match = db.find_one("matches", {"id": req.match_id})
    if not match:
        raise HTTPException(status_code=404, detail="Match not found.")
    lost_item = db.find_one("items", {"id": match["lost_item_id"]})
    if not lost_item:
        raise HTTPException(status_code=404, detail="Lost item not found.")

    question = coordinator.run_ownership_question(lost_item)
    verif = {
        "id": f"ver_{uuid.uuid4().hex[:8]}",
        "match_id": match["id"],
        "lost_item_id": lost_item["id"],
        "found_item_id": match["found_item_id"],
        "item_name": lost_item.get("name"),
        "question": question,
        "claimant_answer": "",
        "status": "awaiting_answer",
        "match_score": 0,
        "flagged_for_review": False,
        "requires_admin_approval": True,
        "reason": "",
    }
    db.insert_one("verifications", verif)
    return {"verification": verif}


@app.post("/api/verifications/submit")
def submit_verification(req: VerificationSubmitRequest):
    verif = db.find_one("verifications", {"id": req.verification_id})
    if not verif:
        raise HTTPException(status_code=404, detail="Verification record not found.")
    lost_item = db.find_one("items", {"id": verif["lost_item_id"]})
    if not lost_item:
        raise HTTPException(status_code=404, detail="Lost item not found.")

    protected_clue = lost_item.get("private_clue", "")
    result = coordinator.run_ownership_check(req.claimant_answer, protected_clue, lost_item.get("name", "item"))
    updates = {
        "claimant_answer": req.claimant_answer,
        "status": result["status"],
        "match_score": result["match_score"],
        "flagged_for_review": result["flagged_for_review"],
        "requires_admin_approval": result["requires_admin_approval"],
        "reason": result["reason"],
    }
    updated = db.update_one("verifications", {"id": verif["id"]}, updates)
    coordinator.run_recovery_notification(
        "Ownership Verification Submitted",
        f"Verification for '{lost_item.get('name')}' scored {result['match_score']}% ({result['status']}). Awaiting admin approval.",
        level="warning" if result["flagged_for_review"] else "success",
        related_item_id=lost_item["id"],
    )
    return {"verification": updated}


@app.get("/api/verifications")
def list_verifications():
    return {"verifications": db.find_all("verifications")}


@app.post("/api/admin/approve")
def admin_approve_handover(req: AdminApproveRequest):
    verif = db.find_one("verifications", {"id": req.verification_id})
    if not verif:
        raise HTTPException(status_code=404, detail="Verification not found.")
    lost_item = db.find_one("items", {"id": verif["lost_item_id"]})
    found_item = db.find_one("items", {"id": verif["found_item_id"]})
    if not lost_item or not found_item:
        raise HTTPException(status_code=404, detail="Related items not found.")

    if req.decision == "rejected":
        db.update_one("verifications", {"id": verif["id"]}, {"status": "rejected_by_admin"})
        coordinator.run_recovery_notification(
            "Claim Rejected by Admin",
            f"Admin {req.admin_name} rejected the claim for '{lost_item.get('name')}'.",
            level="error",
            related_item_id=lost_item["id"],
        )
        return {"status": "rejected"}

    db.update_one("verifications", {"id": verif["id"]}, {"status": "approved_by_admin"})
    db.update_one("matches", {"id": verif["match_id"]}, {"status": "Verified & Approved"})
    db.update_one("items", {"id": lost_item["id"]}, {"status": "Recovered"})
    db.update_one("items", {"id": found_item["id"]}, {"status": "Handed Over"})

    recovery = coordinator.run_recovery_handover(lost_item, found_item, verif["id"], req.admin_name)
    coordinator.run_recovery_notification(
        "Item Successfully Recovered!",
        f"'{lost_item.get('name')}' handover approved by {req.admin_name}.",
        level="success",
        related_item_id=lost_item["id"],
    )
    return {"status": "approved", "recovery": recovery}


@app.get("/api/recoveries")
def list_recoveries():
    return {"recoveries": db.find_all("recoveries")}


@app.get("/api/notifications")
def list_notifications():
    notifs = db.find_all("notifications")
    return {"notifications": sorted(notifs, key=lambda x: x.get("created_at", ""), reverse=True)}


@app.post("/api/notifications/read")
def mark_notification_read(req: NotificationReadRequest):
    updated = db.update_one("notifications", {"id": req.notification_id}, {"read": True})
    return {"notification": updated}


@app.get("/api/agents/status")
def get_agent_status():
    return coordinator.get_monitor_state()


@app.post("/api/demo/reset")
def reset_demo():
    for col in ["items", "matches", "verifications", "notifications", "recoveries", "agent_logs"]:
        db.clear_collection(col)
    return {"status": "reset_complete"}


@app.post("/api/demo/start")
def start_live_demo():
    # Reset previous demo state for a clean presentation
    for col in ["items", "matches", "verifications", "notifications", "recoveries", "agent_logs"]:
        db.clear_collection(col)

    today_str = date.today().isoformat()
    lost_img_path = SAMPLE_DIR / "lost_wallet.png"
    found_img_path = SAMPLE_DIR / "found_wallet.png"

    lost_analysis = coordinator.run_image_detective(str(lost_img_path), item_hint="Black Leather Wallet")
    found_analysis = coordinator.run_image_detective(str(found_img_path), item_hint="Black Wallet")

    lost_item = {
        "id": "demo_lost_wallet",
        "type": "lost",
        "name": "Black Leather Wallet",
        "category": "Personal Accessories",
        "location": "College Library",
        "description": "Black leather wallet with a small scratch on the right side.",
        "date": today_str,
        "private_clue": "Contains a blue student ID card for Rahul Sharma and a silver library locker key",
        "image_url": "/static/samples/lost_wallet.png",
        "image_analysis": lost_analysis,
        "status": "Open",
    }
    found_item = {
        "id": "demo_found_wallet",
        "type": "found",
        "name": "Black Wallet",
        "category": "Personal Accessories",
        "location": "College Library",
        "description": "A black wallet found near the library entrance.",
        "date": today_str,
        "image_url": "/static/samples/found_wallet.png",
        "image_analysis": found_analysis,
        "status": "Unclaimed",
    }

    db.insert_one("items", lost_item)
    db.insert_one("items", found_item)

    ranked = coordinator.run_smart_matching(lost_item, [found_item])
    match = ranked[0]
    match["id"] = "demo_match_wallet"
    match["status"] = "Pending Verification"
    db.insert_one("matches", match)

    coordinator.run_recovery_notification(
        "Live Demo Initialized",
        "College Library Black Leather Wallet scenario loaded. Smart Matching found a candidate.",
        level="info",
        related_item_id=lost_item["id"],
    )

    return {
        "lost_item": sanitize_public_item(lost_item),
        "found_item": sanitize_public_item(found_item),
        "match": match,
        "agent_monitor": coordinator.get_monitor_state(),
    }
