from pathlib import Path
import tomllib

from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
CLOUD_APP = str(ROOT / "cloud" / "streamlit_app.py")


def test_cloud_sessions_do_not_share_scan_results_or_history(tmp_path, monkeypatch):
    history = tmp_path / "no-history"
    monkeypatch.setenv("LAUNCHLENS_DATA_DIR", str(history))
    first = AppTest.from_file(CLOUD_APP, default_timeout=30).run()
    assert not first.exception
    assert any("hosting server" in item.value for item in first.info)
    assert not any("Runs on your computer" in item.value for item in first.caption)
    first.button[0].click().run()
    assert not first.exception
    assert first.session_state["scan"]["readiness"]["overall"] == 64
    assert any(button.label == "Download PDF report" for button in first.get("download_button"))
    second = AppTest.from_file(CLOUD_APP, default_timeout=30).run()
    assert not second.exception
    assert not second.metric
    assert "scan" not in second.session_state
    assert not history.exists()


def test_cloud_does_not_use_shared_pdf_cache(monkeypatch):
    import launchlens.ui as ui
    def reject_cache(*args, **kwargs):
        raise AssertionError("Hosted scans must not use a shared PDF cache")
    monkeypatch.setattr(ui, "report_bytes", reject_cache)
    app = AppTest.from_file(CLOUD_APP, default_timeout=30).run()
    app.button[0].click().run()
    assert not app.exception


def test_cloud_profile_only_changes_hosted_bind_address():
    local = tomllib.loads((ROOT / ".streamlit/config.toml").read_text(encoding="utf-8"))
    hosted = tomllib.loads((ROOT / "cloud/.streamlit/config.toml").read_text(encoding="utf-8"))
    assert local["server"]["address"] == "127.0.0.1"
    assert hosted["server"]["address"] == "0.0.0.0"


def test_pdf_font_fallback_without_windows_fonts(monkeypatch):
    from io import BytesIO
    from pypdf import PdfReader
    import launchlens.reports as reports
    from launchlens.intake import ingest_text
    from launchlens.scanner import scan
    monkeypatch.setattr(reports, "register_fonts", lambda: ("Helvetica", "Helvetica-Bold"))
    pdf = reports.generate_pdf(scan(ingest_text("Dockerfile", "FROM scratch\nUSER root")))
    text = "\n".join(page.extract_text() for page in PdfReader(BytesIO(pdf)).pages)
    assert "NO-GO" in text
    assert "administrator" in text
