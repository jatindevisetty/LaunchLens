"""Verify the downloadable artifact through the real intake/parsing pipeline."""

from collections import Counter
from pathlib import Path

from launchlens.intake import ingest_zip
from launchlens.parsing import parse_source


def test_bundled_zip_matches_demonstration_instructions():
    root = Path(__file__).resolve().parents[1]
    result = ingest_zip((root / "sample_projects" / "launchlens-demo.zip").read_bytes())
    assert len(result.files) == 5
    assert result.skipped_files == 1
    assert Counter(parse_source(source).status for source in result.files) == {
        "parsed": 3, "unanalysed": 2,
    }
    assert Counter(source.kind for source in result.files) == {
        "dockerfile": 1, "compose": 1, "workflow": 1, "text": 2,
    }
