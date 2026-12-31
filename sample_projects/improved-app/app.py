"""Synthetic static-inspection fixture; not a production deployment template."""

from flask import Flask

app = Flask(__name__)


@app.get("/")
def index():
    return {"project": "LaunchLens demo"}


@app.get("/health")
def health():
    return {"status": "ok"}
