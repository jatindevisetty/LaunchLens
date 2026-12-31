import pytest


@pytest.fixture(autouse=True)
def isolated_history(tmp_path, monkeypatch):
    """Tests must never alter a student's real scan history."""
    monkeypatch.setenv("LAUNCHLENS_DATA_DIR", str(tmp_path / "history"))
