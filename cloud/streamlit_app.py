"""Community Cloud entry point for the trusted LaunchLens application."""

from pathlib import Path
import runpy
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

# This is our own fixed application entry point, never an uploaded file.
runpy.run_path(str(ROOT / "streamlit_app.py"), init_globals={"LAUNCHLENS_CLOUD_MODE": True})
