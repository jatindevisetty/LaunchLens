import json

import pytest

from launchlens.analysis import analyze
from launchlens.catalog import RULES
from launchlens.intake import ingest_files, ingest_text
from launchlens.models import InputRejected


def scan(filename, text):
    return analyze(ingest_text(filename, text))


def rule_ids(result):
    return {finding["rule_id"] for finding in result["findings"]}


@pytest.mark.parametrize("rule,filename,bad,good", [
    ("SEC001", "Dockerfile", "FROM scratch\nUSER root", "FROM scratch\nUSER 1001"),
    ("SEC002", "Dockerfile", "FROM scratch", "FROM scratch\nUSER 1001"),
    ("SEC003", "compose.yaml", "services: {web: {privileged: true}}", "services: {web: {privileged: false}}"),
    ("SEC004", "compose.yaml", "services: {web: {volumes: ['/:/host:ro']}}", "services: {web: {volumes: ['data:/data']}}"),
    ("SEC005", "compose.yaml", "services: {web: {network_mode: host}}", "services: {web: {network_mode: bridge}}"),
    ("SEC006", "app.py", "API_KEY='CANARY_SECRET_123'", "API_KEY=os.getenv('API_KEY')"),
    ("SEC007", ".github/workflows/test.yml", "permissions: write-all\njobs: {test: {steps: []}}", "permissions: {contents: read}\njobs: {test: {steps: []}}"),
    ("SEC008", ".github/workflows/test.yml", "on: pull_request_target\njobs: {test: {steps: [{uses: 'actions/checkout@v4', with: {ref: '${{ github.event.pull_request.head.sha }}'}}]}}", "on: pull_request\njobs: {test: {steps: []}}"),
    ("REL001", "Dockerfile", "FROM scratch", "FROM scratch\nHEALTHCHECK CMD /check"),
    ("REL002", "compose.yaml", "services: {web: {}}", "services: {web: {restart: unless-stopped}}"),
    ("EFF001", "compose.yaml", "services: {web: {}}", "services: {web: {cpus: 0.5, mem_limit: 256m}}"),
    ("CFG001", "Dockerfile", "FROM python:3.13", "FROM python@sha256:" + "a" * 64),
    ("CFG002", ".github/workflows/test.yml", "jobs: {test: {steps: [{uses: 'actions/checkout@v4'}]}}", "jobs: {test: {steps: [{uses: 'actions/checkout@" + "a" * 40 + "'}]}}"),
    ("APP001", "app.py", "app.run(debug=True)", "app.run(debug=False)"),
])
def test_every_rule_has_positive_and_negative_fixtures(rule, filename, bad, good):
    assert rule in rule_ids(scan(filename, bad))
    assert rule not in rule_ids(scan(filename, good))


def test_catalog_has_complete_fixture_coverage():
    assert len(RULES) == 14


def test_final_stage_and_local_inheritance():
    result = scan("Dockerfile", "FROM scratch AS base\nUSER 1001\nHEALTHCHECK CMD /ok\nFROM base\nUSER root\nFROM base")
    assert not {"SEC001", "SEC002", "REL001"} & rule_ids(result)


def test_confirmed_and_potential_are_not_confused():
    result = scan("compose.yaml", "services:\n  web:\n    privileged: true")
    findings = {finding["rule_id"]: finding for finding in result["findings"]}
    assert findings["SEC003"]["certainty"] == "confirmed configuration"
    assert findings["SEC003"]["line"] == 3
    assert findings["SEC002"]["certainty"] == "potential risk"
    assert findings["SEC002"]["line"] is None


def test_long_bind_mount_and_docker_socket():
    result = scan("compose.yaml", "services: {web: {volumes: [{type: bind, source: /var/run/docker.sock, target: /sock, read_only: true}]}}")
    assert "SEC004" in rule_ids(result)


def test_redacts_values_in_paths_subjects_and_labels():
    secret = "CANARY_SECRET_123"
    entries = [(f"demo/{secret}.py", f"API_KEY='{secret}'"), ("demo/compose.yaml", f"services: {{{secret}: {{privileged: true}}}}")]
    result = analyze(ingest_files([(p, s.encode()) for p, s in entries]), secret)
    assert secret not in json.dumps(result)
    assert "[REDACTED]" in json.dumps(result)
    assert "SEC006" in rule_ids(result)


def test_short_credential_cannot_corrupt_enum_values():
    result = scan("compose.yaml", "services: {web: {environment: {PASSWORD: high}, privileged: true}}")
    assert any(f["severity"] == "high" and f["rule_id"] == "SEC003" for f in result["findings"])


def test_findings_stable_across_line_moves_and_root_folder_names():
    first = scan("old/compose.yaml", "services: {web: {privileged: true}}")
    second = scan("new/compose.yaml", "# another comment\nservices: {web: {privileged: true}}")
    assert [f["id"] for f in first["findings"]] == [f["id"] for f in second["findings"]]


def test_detection_is_repeatable_and_evidence_based():
    intake = ingest_files([("app.py", b"pass"), ("requirements.txt", b"Flask\nfastapi==0.1")])
    first = analyze(intake)
    assert first == analyze(intake)
    assert {t["name"] for t in first["technologies"]} == {"Python", "Flask", "FastAPI"}


@pytest.mark.parametrize("text", [
    "services: {web: {privileged: 'true'}}",
    "services: {web: {restart: [], deploy: {restart_policy: {condition: []}}}}",
    "services: {web: {volumes: {}, mem_limit: {}}}",
    "services: {web: {extends: base}}",
    "include: other.yaml\nservices: {web: {}}",
])
def test_unsupported_compose_shapes_and_resolution_are_incomplete(text):
    result = scan("compose.yaml", text)
    assert result["coverage"]["complete"] is False
    assert result["warnings"]


def test_invalid_configuration_does_not_turn_into_a_pass():
    result = scan("compose.yaml", "services: [SECRET_CANARY")
    assert result["coverage"]["complete"] is False
    assert "SECRET_CANARY" not in json.dumps(result)


def test_yaml_date_and_standard_types_cannot_crash_the_engine():
    result = scan("compose.yaml", "services: {web: {environment: {CREATED: 2026-01-01, DATA: !!binary YWJj}}}")
    assert result["coverage"]["deployment_files"] == 1


def test_numeric_stage_inheritance_and_explicit_root_final_only():
    result = scan("Dockerfile", "FROM scratch AS base\nUSER 1001\nHEALTHCHECK CMD /ok\nFROM 0")
    assert not {"SEC001", "SEC002", "REL001"} & rule_ids(result)


def test_credential_and_rule_budgets_fail_closed():
    with pytest.raises(InputRejected, match="credential-like"):
        scan("app.py", "\n".join(f"API_KEY='CANARY_{i}'" for i in range(1001)))
    with pytest.raises(InputRejected, match="rule-check"):
        scan("Dockerfile", "FROM python:3.13\n" * 5001)


def test_multiple_short_secrets_do_not_expand_redaction_markers():
    result = analyze(ingest_text("REDAC.py", "\n".join(f"PASSWORD='{c}'" for c in "REDACTED")), "REDAC")
    assert len(result["label"]) < 100


def test_python_framework_import_is_evidence_not_execution():
    result = scan("app.py", "from fastapi import FastAPI\nraise RuntimeError('must not execute')")
    assert any(t["name"] == "FastAPI" and "not proven" in t["confidence"] for t in result["technologies"])


@pytest.mark.parametrize("key", ["privileged", "healthcheck", "volumes", "deploy", "restart", "image", "user", "cpus", "mem_limit", "network_mode"])
@pytest.mark.parametrize("value", ["null", "true", "[]", "{}", "42", "[foo]", "{x: y}"])
def test_hostile_nested_value_types_never_crash(key, value):
    result = scan("compose.yaml", f"services: {{web: {{{key}: {value}}}}}")
    assert result["engine_version"]
