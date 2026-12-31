"""Versioned local SQLite storage of redacted results, never application contents."""

import json
import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path


def default_database():
    directory = Path(os.environ.get("LAUNCHLENS_DATA_DIR", Path(__file__).resolve().parents[1] / "data"))
    return directory / "launchlens.sqlite3"


@contextmanager
def connect(path=None):
    target = Path(path) if path else default_database()
    target.parent.mkdir(parents=True, exist_ok=True)
    database = sqlite3.connect(target, timeout=10)
    database.execute("PRAGMA secure_delete = ON")
    try:
        version = database.execute("PRAGMA user_version").fetchone()[0]
        if version > 1:
            raise ValueError("History database was created by a newer version of LaunchLens.")
        if version == 0:
            database.execute("CREATE TABLE IF NOT EXISTS scans (id TEXT PRIMARY KEY, created_at TEXT NOT NULL, label TEXT NOT NULL, payload TEXT NOT NULL)")
            database.execute("CREATE INDEX IF NOT EXISTS scans_created ON scans(created_at DESC)")
            database.execute("PRAGMA user_version = 1")
            database.commit()
        yield database
        database.commit()
    finally:
        database.close()


def save_scan(result, path=None):
    payload = json.dumps(result, ensure_ascii=True, allow_nan=False)
    with connect(path) as database:
        database.execute("INSERT OR REPLACE INTO scans(id, created_at, label, payload) VALUES (?, ?, ?, ?)",
                         (result["id"], result["created_at"], result["label"], payload))


def list_scans(path=None, limit=100):
    with connect(path) as database:
        rows = database.execute("SELECT payload FROM scans ORDER BY created_at DESC, rowid DESC LIMIT ?", (max(1, min(limit, 1000)),)).fetchall()
    return [json.loads(row[0]) for row in rows]


def load_scan(scan_id, path=None):
    with connect(path) as database:
        row = database.execute("SELECT payload FROM scans WHERE id = ?", (scan_id,)).fetchone()
    return json.loads(row[0]) if row else None


def delete_scan(scan_id, path=None):
    with connect(path) as database:
        database.execute("DELETE FROM scans WHERE id = ?", (scan_id,))


def compare_scans(before, after):
    old = {f["id"]: f for f in before["findings"]}
    new = {f["id"]: f for f in after["findings"]}
    old_files = {(f["path"], f["kind"], f["status"]) for f in before["files"]}
    new_files = {(f["path"], f["kind"], f["status"]) for f in after["files"]}
    comparable = (before["engine_version"] == after["engine_version"]
                  and before["readiness"]["policy_version"] == after["readiness"]["policy_version"]
                  and old_files == new_files and before["coverage"]["complete"] and after["coverage"]["complete"]
                  and before["coverage"]["skipped"] == after["coverage"]["skipped"])
    return {"comparable": bool(comparable),
            "warning": "" if comparable else "Engine, policy or file coverage differs/is incomplete. An absent finding is not proof of remediation.",
            "resolved": [old[key] for key in sorted(old.keys() - new.keys())],
            "added": [new[key] for key in sorted(new.keys() - old.keys())],
            "persisting": [new[key] for key in sorted(new.keys() & old.keys())]}
