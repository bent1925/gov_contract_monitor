"""Transactional SQLite cache; repeated scans upsert by notice ID."""
from dataclasses import asdict
from datetime import datetime, timezone
import json
import sqlite3
from pathlib import Path
from .model import Notice

def connect(path):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path)
    db.execute("CREATE TABLE IF NOT EXISTS notices (id TEXT PRIMARY KEY, data TEXT NOT NULL, last_seen TEXT NOT NULL)")
    return db

def save(path, notices):
    now = datetime.now(timezone.utc).isoformat()
    with connect(path) as db:
        for n in notices:
            prev = db.execute("SELECT data FROM notices WHERE id=?", (n.notice_id,)).fetchone()
            # Preserve fetched description only if the posted date is unchanged.
            if prev and not n.description:
                p = json.loads(prev[0])
                if p["posted"] == n.posted:
                    n.description = p["description"]
            db.execute("INSERT INTO notices VALUES (?, ?, ?) ON CONFLICT(id) DO UPDATE SET data=excluded.data,last_seen=excluded.last_seen",
                       (n.notice_id, json.dumps(asdict(n)), now))

def load(path):
    with connect(path) as db:
        return [Notice(**json.loads(data)) for (data,) in db.execute("SELECT data FROM notices ORDER BY id")]
