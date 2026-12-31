from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parents[1] / "streamlit_app.py")


def test_demo_end_to_end_and_filtering():
    app = AppTest.from_file(APP, default_timeout=30).run()
    assert not app.exception
    assert app.title[0].value == "LaunchLens"
    app.button[0].click().run()
    assert not app.exception
    assert app.metric[1].value != "0"
    assert any("NO-GO" in error.value for error in app.error)
    assert app.session_state["scan"]["findings"]
    assert [tab.label for tab in app.tabs] == ["Overview", "Findings & fixes", "Files & coverage", "Score breakdown"]
    assert "recommendations" not in app.session_state["scan"]
    app.multiselect[0].set_value([]).run()
    assert any("Showing 0" in item.value for item in app.caption)
    assert not app.exception


def test_direct_text_real_findings_and_no_source_echo():
    app = AppTest.from_file(APP, default_timeout=30).run()
    app.radio(key="input_method").set_value("Direct text").run()
    app.text_input(key="filename").set_value("compose.yaml")
    app.text_area[0].set_value("services:\n  web:\n    privileged: true\n    environment:\n      PASSWORD: SECRET_CANARY")
    app.button[0].click().run()
    assert not app.exception
    result = app.session_state["scan"]
    assert any(f["rule_id"] == "SEC003" for f in result["findings"])
    assert all("SECRET_CANARY" not in item.value for item in app.markdown)
    assert all("SECRET_CANARY" not in item.value for item in app.caption)
    app.text_area[0].set_value("services: [SECRET_CANARY")
    app.button[0].click().run()
    assert not app.exception
    assert app.session_state["scan"]["readiness"]["decision"] == "INCOMPLETE"
    assert app.metric[0].value == "Not scored"


def test_empty_zip_and_guide():
    app = AppTest.from_file(APP, default_timeout=30).run()
    app.radio(key="input_method").set_value("ZIP archive").run()
    app.button[0].click().run()
    assert app.error[0].value == "Choose a ZIP archive first."
    app.radio(key="workspace").set_value("Guide").run()
    assert not app.exception
    assert app.subheader[0].value == "How to use LaunchLens"


def test_scans_are_not_saved_and_pdf_download_remains(tmp_path, monkeypatch):
    history_directory = tmp_path / "unused-history"
    monkeypatch.setenv("LAUNCHLENS_DATA_DIR", str(history_directory))
    app = AppTest.from_file(APP, default_timeout=30).run()
    assert [item.options for item in app.radio if item.key == "workspace"] == [["New scan", "Guide"]]
    assert not app.checkbox
    app.button[0].click().run()
    assert any(button.label == "Download PDF report" for button in app.get("download_button"))
    app.selectbox[0].set_value("Improved application").run()
    app.button[0].click().run()
    assert app.session_state["scan"]["readiness"]["decision"] == "GO WITH CHECKS"
    assert not app.exception
    assert not history_directory.exists()
    assert not app.checkbox


def test_legacy_result_displays_without_cloud_tab():
    app = AppTest.from_file(APP, default_timeout=30).run()
    app.button[0].click().run()
    legacy = app.session_state["scan"]
    legacy["recommendations"] = [{"service": "Amazon ECS with AWS Fargate"}]
    app.session_state["scan"] = legacy
    app.run()
    assert not app.exception
    assert all("AWS" not in tab.label for tab in app.tabs)
    assert all("Amazon ECS" not in item.value for item in app.markdown)
