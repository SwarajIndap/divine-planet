"""Saved birth profiles in a local SQLite file (data/profiles.db). Deleting a profile removes it permanently."""
from __future__ import annotations

import json
import sqlite3
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path

DB = Path(__file__).resolve().parent.parent / "data" / "profiles.db"
_lock = threading.Lock()
FIELDS = ("name", "local_datetime", "timezone", "latitude", "longitude", "place",
          "gender", "ayanamsa", "node", "house_system")


def _conn():
    DB.parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(DB)
    c.execute("CREATE TABLE IF NOT EXISTS profiles (id TEXT PRIMARY KEY, data TEXT NOT NULL, created TEXT NOT NULL)")
    return c


def list_profiles() -> list[dict]:
    with _lock, _conn() as c:
        rows = c.execute("SELECT id, data, created FROM profiles ORDER BY created DESC").fetchall()
    return [{"id": i, "created": cr, **json.loads(d)} for i, d, cr in rows]


def get_profile(pid: str) -> dict | None:
    with _lock, _conn() as c:
        row = c.execute("SELECT data FROM profiles WHERE id=?", (pid,)).fetchone()
    return {"id": pid, **json.loads(row[0])} if row else None


def save_profile(data: dict) -> dict:
    clean = {k: data.get(k) for k in FIELDS if data.get(k) not in (None, "")}
    if not clean.get("name") or not clean.get("local_datetime"):
        raise ValueError("A profile needs a name and a birth date/time.")
    pid = data.get("id") or uuid.uuid4().hex[:12]
    with _lock, _conn() as c:
        c.execute("INSERT OR REPLACE INTO profiles (id, data, created) VALUES (?, ?, ?)",
                  (pid, json.dumps(clean, ensure_ascii=False), datetime.now(timezone.utc).isoformat()))
    return {"id": pid, **clean}


def delete_profile(pid: str) -> bool:
    with _lock:
        c = _conn()
        try:
            n = c.execute("DELETE FROM profiles WHERE id=?", (pid,)).rowcount
            c.commit()
            if n:
                c.execute("VACUUM")   # overwrite freed pages so deleted data does not linger in the file
        finally:
            c.close()
    return bool(n)
