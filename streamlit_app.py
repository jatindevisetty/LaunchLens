"""LaunchLens local web application. Never execute submitted code."""

from pathlib import Path

import streamlit as st

from launchlens.intake import ingest_files, ingest_text, ingest_zip
from launchlens.github import fetch_repository
from launchlens.models import InputRejected
from launchlens.scanner import scan
from launchlens.ui import render_dashboard

ROOT = Path(__file__).resolve().parent
CLOUD_MODE = globals().get("LAUNCHLENS_CLOUD_MODE", False)
st.set_page_config(page_title="LaunchLens | Deployment preflight", page_icon="🔎", layout="wide")
st.html("<style>" + (ROOT / "assets/dashboard.css").read_text(encoding="utf-8") + "</style><p class='launchlens-kicker'>CLOUD DEPLOYMENT / PREFLIGHT WORKSPACE</p>")
st.title("LaunchLens")
st.caption("Understand deployment risks. Fix the important things first.")

with st.sidebar:
    st.header("Deployment workspace")
    page = st.radio("Workspace", ["New scan", "Guide"], key="workspace")
    st.divider()
    if CLOUD_MODE:
        st.caption("HOSTED DEMO\nFiles are processed on this server without running submitted code. No API key.")
    else:
        st.caption("LOCAL & PRIVATE\nRuns on your computer. No submitted code execution or API key.")
    st.caption("10 MiB input · 200 entries · 512 KiB per file")
    st.subheader("Demo ZIPs")
    for name, filename in [("Risky sample", "launchlens-demo.zip"), ("Improved sample", "launchlens-improved.zip")]:
        st.download_button(name, (ROOT / "sample_projects" / filename).read_bytes(), file_name=filename, mime="application/zip")

if CLOUD_MODE:
    st.info("Hosted demonstration: uploads are sent to the hosting server for scanning. Use the built-in demos or non-sensitive files. Scans are not saved to a history database; download a PDF to keep a result.")

if page == "Guide":
    st.subheader("How to use LaunchLens")
    st.write("1. Choose a sample or supply your own files.\n2. Run a preflight audit.\n3. Open Findings & fixes to review evidence and suggested changes.\n4. Check coverage and scoring assumptions before making a deployment decision.\n5. Download the PDF report if you want to keep the result. Scans are not saved to local history.")
    st.info("Confirmed configuration findings describe observed settings. Potential risks need context. Neither proves exploitability, and a clean scan cannot establish security.")
    st.write("Supported deep checks: Dockerfile final runtime stage, Compose service settings, and GitHub Actions YAML. Source files receive limited credential/debug patterns and technology detection.")
    st.caption("Use ZIP for folder paths. Individual browser uploads lose directories; use direct text with .github/workflows/name.yml for one workflow.")
else:
    st.subheader("Start a preflight audit")
    label = st.text_input("Project name", value="My application", max_chars=120, key="project_name")
    mode = st.radio("Input method", ["Demo project", "ZIP archive", "Public GitHub", "Individual files", "Direct text"], horizontal=True, key="input_method")
    uploaded_zip, uploaded_files, filename, text = None, [], "Dockerfile", ""
    demo = "Risky application"
    if mode == "Demo project":
        demo = st.selectbox("Choose a demo", ["Risky application", "Improved application"])
        st.caption("Synthetic fixtures run through the real rules. Compare the two to see what changed; they are not production deployment templates.")
    elif mode == "ZIP archive":
        uploaded_zip = st.file_uploader("Project ZIP", type=["zip"])
    elif mode == "Individual files":
        uploaded_files = st.file_uploader("Configuration and source files", accept_multiple_files=True)
    elif mode == "Public GitHub":
        repository_url = st.text_input("Public repository URL", placeholder="https://github.com/owner/repository", max_chars=250)
        st.caption("Public default branch only, pinned to its commit. Small repositories only: 10 MiB ZIP, 200 entries. Private repos, arbitrary URLs and branch URLs are unsupported. GitHub rate limits may apply.")
    else:
        filename = st.text_input("Relative filename", value="Dockerfile", max_chars=240, key="filename")
        text = st.text_area("Code or configuration", height=220)
    st.caption("Submit files you are authorized to inspect. Credential values are withheld from derived results; source contents are never saved.")
    if st.button("Run preflight audit", type="primary"):
        st.session_state.pop("scan", None)
        try:
            with st.spinner("Inspecting files and evaluating rules…"):
                revision = None
                if mode == "Demo project":
                    fixture = "launchlens-demo.zip" if demo == "Risky application" else "launchlens-improved.zip"
                    intake = ingest_zip((ROOT / "sample_projects" / fixture).read_bytes())
                    label = demo
                elif mode == "ZIP archive":
                    if uploaded_zip is None:
                        raise InputRejected("Choose a ZIP archive first.")
                    intake = ingest_zip(uploaded_zip.getvalue())
                elif mode == "Individual files":
                    if not uploaded_files:
                        raise InputRejected("Choose one or more files first.")
                    intake = ingest_files([(file.name, file.getvalue()) for file in uploaded_files])
                elif mode == "Public GitHub":
                    intake, revision, slug = fetch_repository(repository_url)
                else:
                    if not text.strip():
                        raise InputRejected("Enter configuration text first.")
                    intake = ingest_text(filename, text)
                result = scan(intake, label, "demo" if mode == "Demo project" else "github" if mode == "Public GitHub" else "local", revision)
                st.session_state["scan"] = result
        except InputRejected as error:
            st.error(str(error))
    if "scan" in st.session_state:
        render_dashboard(st.session_state["scan"], cache_report=not CLOUD_MODE)
    else:
        st.info("Choose a demonstration and run your first audit. Findings, explanations and suggested fixes will appear here.")
