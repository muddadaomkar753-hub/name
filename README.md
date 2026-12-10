# The Lost & Found Detective
**"Lost Something? Let AI Find It."**

A full-stack, multi-agent AI Lost & Found platform built with **React + Vite**, **Python FastAPI**, and **MongoDB** (with a transparent local JSON fallback for rapid hackathon demos).

## Architecture
- **Agent 1 — Image Detective (`backend/agents/image_detective.py`)**: Analyzes uploaded images via Gemini Vision API (`GEMINI_API_KEY`), or activates a transparent PIL metadata fallback when credentials are missing.
- **Agent 2 — Smart Matching (`backend/agents/smart_matching.py`)**: Compares descriptions, categories, locations, dates, and genuine image evidence to compute explainable match confidence.
- **Agent 3 — Ownership Verification (`backend/agents/ownership_verification.py`)**: Generates private ownership questions, checks claimant answers against protected clues, flags uncertain results, and enforces human admin approval.
- **Agent 4 — Recovery Coordinator (`backend/agents/recovery_coordinator.py`)**: Dispatches notifications, tracks handover status, and records recovery history.
- **Central Coordinator (`backend/agents/coordinator.py`)**: Orchestrates all 4 agents and powers the live AI Agent Monitor.

## Quick Start

### 1. Backend (FastAPI)
```bash
pip install -r backend/requirements.txt
uvicorn backend.main:app --reload --port 8000
```

### 2. Frontend (React + Vite)
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173` and click **START LIVE DEMO** to walk through the 10-step College Library Black Leather Wallet scenario.
