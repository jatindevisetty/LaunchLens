"""Synthetic source fixture. LaunchLens only reads this file as text."""

from flask import Flask

app = Flask(__name__)


@app.get("/")
def index():
    return {"project": "LaunchLens demo", "purpose": "static inspection fixture"}
