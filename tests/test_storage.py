import json
import sqlite3
from copy import deepcopy
from pathlib import Path

from launchlens.intake import ingest_text, ingest_zip
from launchlens.scanner import scan
from launchlens.storage import compare_scans, delete_scan, list_scans, load_scan, save_scan


def test_round_trip_delete_no_sources_or_secrets(tmp_path):
    secret = "HISTORY_SECRET_CANARY_123"
    result = scan(ingest_text("app.py", f"# RAW_SOURCE_CANARY\nAPI_KEY='{secret}'"), secret)
    path = tmp_path / "history.db"
    save_scan(result, path)
    assert load_scan(result["id"], path) == result
    assert list_scans(path) == [result]
    payload = path.read_bytes()
    assert secret.encode() not in payload
    assert b"RAW_SOURCE_CANARY" not in payload
    assert load_scan("' OR 1=1 --", path) is None
    delete_scan("' OR 1=1 --", path)
    assert len(list_scans(path)) == 1
    delete_scan(result["id"], path)
    assert list_scans(path) == []
    with sqlite3.connect(path) as database:
        assert database.execute("PRAGMA user_version").fetchone()[0] == 1


def test_compare_resolved_added_persisting_and_moved_lines():
    root = Path(__file__).resolve().parents[1] / "sample_projects"
    before = scan(ingest_zip((root / "launchlens-demo.zip").read_bytes()))
    after = scan(ingest_zip((root / "launchlens-improved.zip").read_bytes()))
    comparison = compare_scans(before, after)
    assert comparison["comparable"]
    assert comparison["resolved"]
    assert not comparison["added"]
    assert {f["rule_id"] for f in comparison["persisting"]} == {"CFG001"}
    moved = deepcopy(before)
    for finding in moved["findings"]:
        finding["line"] = 100
    assert len(compare_scans(before, moved)["persisting"]) == len(before["findings"])
    moved["engine_version"] = "future"
    assert not compare_scans(before, moved)["comparable"]


def test_missing_file_cannot_silently_prove_remediation():
    before = scan(ingest_text("compose.yaml", "services: {web: {privileged: true}}"))
    after = scan(ingest_text("Dockerfile", "FROM scratch\nUSER 1001"))
    comparison = compare_scans(before, after)
    assert not comparison["comparable"]
    assert comparison["warning"]
