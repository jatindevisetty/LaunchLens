from copy import deepcopy
from pathlib import Path

from launchlens.analysis import analyze
from launchlens.intake import ingest_text, ingest_zip
from launchlens.scanner import scan
from launchlens.scoring import score_analysis


def test_explainable_golden_score_and_blocker():
    result = scan(ingest_text("compose.yaml", "services: {web: {privileged: true}}"))
    readiness = result["readiness"]
    assert readiness["categories"] == {"security": 75.0, "reliability": 90.0, "configuration": None, "efficiency": 95.0}
    assert readiness["overall"] == 83
    assert readiness["decision"] == "NO-GO"
    assert readiness["blockers"]
    assert {d["points"] for d in readiness["deductions"]} == {20.0, 5.0}


def test_no_configuration_does_not_get_a_score():
    result = scan(ingest_text("app.py", "password='SYNTHETIC_CANARY'"))
    assert result["readiness"]["overall"] is None
    assert result["readiness"]["decision"] == "INCOMPLETE"
    assert result["findings"]


def test_partial_configuration_withholds_score_and_keeps_blockers():
    result = scan(ingest_text("compose.yaml", "services: {web: {privileged: true, extends: base}}"))
    assert result["readiness"]["overall"] is None
    assert result["readiness"]["blockers"]


def test_deduplication_floor_and_distinct_subjects():
    analysis = analyze(ingest_text("compose.yaml", "services: {one: {privileged: true}, two: {privileged: true}}"))
    score = score_analysis(analysis)
    duplicate = deepcopy(analysis)
    duplicate["findings"] *= 5
    assert score_analysis(duplicate) == score
    assert score["categories"]["security"] == 50
    for index in range(10):
        finding = dict(analysis["findings"][0], id=f"unique-{index}")
        duplicate["findings"].append(finding)
    assert score_analysis(duplicate)["categories"]["security"] == 0


def test_risky_to_improved_demo_is_real_and_repeatable():
    root = Path(__file__).resolve().parents[1] / "sample_projects"
    risky = scan(ingest_zip((root / "launchlens-demo.zip").read_bytes()))
    improved = scan(ingest_zip((root / "launchlens-improved.zip").read_bytes()))
    assert risky["readiness"]["decision"] == "NO-GO"
    assert improved["readiness"]["decision"] == "GO WITH CHECKS"
    assert improved["readiness"]["overall"] > risky["readiness"]["overall"]
    assert {f["rule_id"] for f in improved["findings"]} == {"CFG001"}
    assert "recommendations" not in risky
    assert risky["readiness"] == scan(ingest_zip((root / "launchlens-demo.zip").read_bytes()))["readiness"]


def test_high_potential_risk_triggers_review():
    result = scan(ingest_text("Dockerfile", "FROM scratch\nUSER 1001\nHEALTHCHECK CMD /check\nENV API_KEY=SYNTHETIC_CANARY"))
    assert result["readiness"]["decision"] == "REVIEW"
