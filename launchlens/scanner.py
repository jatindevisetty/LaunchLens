"""Application service: intake objects in, redacted scan records out."""

from datetime import datetime, timezone
from uuid import uuid4

from launchlens.analysis import analyze
from launchlens.scoring import score_analysis


def scan(intake, label="Untitled project", source_kind="local", revision=None):
    analysis = analyze(intake, label)
    return {"id": str(uuid4()), "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "source_kind": source_kind, "revision": revision,
            **analysis, "readiness": score_analysis(analysis)}
