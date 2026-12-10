import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

try:
    from pymongo import MongoClient
    from pymongo.errors import PyMongoError
except ImportError:
    MongoClient = None
    PyMongoError = Exception

_BASE_DB_DIR = Path("/tmp") if os.getenv("VERCEL") else Path(__file__).resolve().parent
LOCAL_DB_PATH = _BASE_DB_DIR / "local_db.json"

COLLECTIONS = [
    "users",
    "items",
    "matches",
    "verifications",
    "notifications",
    "recoveries",
    "agent_logs",
]


class DatabaseManager:
    """MongoDB manager with a clearly labelled local JSON development fallback."""

    def __init__(self) -> None:
        self.mode = "local_fallback"
        self.mongo_error: Optional[str] = None
        self.client = None
        self.db = None

        mongo_uri = os.getenv("MONGO_URI", "").strip()
        db_name = os.getenv("MONGO_DB_NAME", "lost_found_detective").strip()

        if mongo_uri and MongoClient is not None:
            try:
                self.client = MongoClient(mongo_uri, serverSelectionTimeoutMS=2500)
                self.client.admin.command("ping")
                self.db = self.client[db_name]
                self.mode = "mongodb"
            except Exception as exc:
                self.mongo_error = str(exc)
                self.mode = "local_fallback"

        if self.mode == "local_fallback":
            self._ensure_local_db()

    def _ensure_local_db(self) -> None:
        if not LOCAL_DB_PATH.exists():
            initial = {col: [] for col in COLLECTIONS}
            LOCAL_DB_PATH.write_text(json.dumps(initial, indent=2), encoding="utf-8")

    def _read_local(self) -> Dict[str, List[Dict[str, Any]]]:
        self._ensure_local_db()
        try:
            data = json.loads(LOCAL_DB_PATH.read_text(encoding="utf-8"))
            for col in COLLECTIONS:
                data.setdefault(col, [])
            return data
        except Exception:
            return {col: [] for col in COLLECTIONS}

    def _write_local(self, data: Dict[str, List[Dict[str, Any]]]) -> None:
        LOCAL_DB_PATH.write_text(json.dumps(data, indent=2, default=str), encoding="utf-8")

    def find_all(self, collection: str, query: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        query = query or {}
        if self.mode == "mongodb":
            docs = list(self.db[collection].find(query, {"_id": 0}))
            return docs
        data = self._read_local()
        rows = data.get(collection, [])
        if not query:
            return list(rows)
        return [r for r in rows if all(r.get(k) == v for k, v in query.items())]

    def find_one(self, collection: str, query: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        results = self.find_all(collection, query)
        return results[0] if results else None

    def insert_one(self, collection: str, doc: Dict[str, Any]) -> Dict[str, Any]:
        doc = dict(doc)
        doc.setdefault("created_at", datetime.now(timezone.utc).isoformat())
        if self.mode == "mongodb":
            self.db[collection].insert_one(dict(doc))
            return doc
        data = self._read_local()
        data.setdefault(collection, []).append(doc)
        self._write_local(data)
        return doc

    def update_one(self, collection: str, query: Dict[str, Any], updates: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        if self.mode == "mongodb":
            self.db[collection].update_one(query, {"$set": updates})
            return self.find_one(collection, query)
        data = self._read_local()
        rows = data.get(collection, [])
        updated_doc = None
        for row in rows:
            if all(row.get(k) == v for k, v in query.items()):
                row.update(updates)
                updated_doc = row
                break
        if updated_doc is not None:
            self._write_local(data)
        return updated_doc

    def clear_collection(self, collection: str) -> None:
        if self.mode == "mongodb":
            self.db[collection].delete_many({})
            return
        data = self._read_local()
        data[collection] = []
        self._write_local(data)

    def delete_where(self, collection: str, query: Dict[str, Any]) -> int:
        if self.mode == "mongodb":
            res = self.db[collection].delete_many(query)
            return res.deleted_count
        data = self._read_local()
        rows = data.get(collection, [])
        kept = [r for r in rows if not all(r.get(k) == v for k, v in query.items())]
        deleted = len(rows) - len(kept)
        data[collection] = kept
        self._write_local(data)
        return deleted


db = DatabaseManager()
