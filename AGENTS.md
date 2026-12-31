# Instructions for LaunchLens contributors

Read PROJECT_SPEC.md, docs/ROADMAP.md and README.md before changing behavior.
Work incrementally on the current phase. Finish its acceptance checks and update
the status before starting the next phase. Do not implement the entire roadmap in
one change. Explain major decisions in plain language for the student's viva.

## Commands (Windows PowerShell)

- Create environment: `python -m venv .venv`
- Install: `.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt`
- Test: `.\.venv\Scripts\python.exe -m pytest -q`
- Run: `.\.venv\Scripts\python.exe -m streamlit run streamlit_app.py`
- Check dependencies: `.\.venv\Scripts\python.exe -m pip check`

Use the project environment, not global package installation. Keep dependency bounds
in pyproject.toml; requirements.txt delegates to it and requirements-dev.txt adds
test dependencies. Record a verified lock snapshot after installation.

## Design and safety

- Keep UI thin and the core deterministic, typed and independently testable.
- No paid services, AWS credentials, mandatory Docker or submitted code execution.
- Treat every filename, byte and repository response as hostile input. Preserve
  input bounds, safe YAML parsing and in-memory ZIP reading. Never extract uploads.
- Never put submitted text or secrets into logs, UI, reports, exceptions or SQLite.
  In-memory parser structures may contain secrets; do not render or serialize them.
- Use safe static fixtures with synthetic placeholders; never real credentials.
- Findings need evidence, certainty and limitations. Do not invent scores, scan
  statistics, cloud prices or successful checks. Unsupported means unanalysed.
- Add meaningful tests for new rules, parsers, boundaries and regressions. Run the
  full suite after security-boundary changes. Do not weaken tests to make them pass.
- Keep documentation and feature-status claims aligned with implemented behavior.
- Do not deploy, publish, push, send messages or add accounts unless requested.

## Phase discipline

The local version 1 application is implemented: intake, rules/redaction, scoring,
dashboard, GitHub input, PDF and viva documentation. Local-history saving and its
UI were removed at the user's request; do not restore them without a new request.
Leave existing database files untouched. Legacy storage helpers are not used by the
application. Preserve
the per-phase verification record in docs/ROADMAP.md. Any safety shortcut or scoring
policy change requires an explicit documented rationale and tests. Changes to rule
meaning or finding identity must bump engine/rule versions so comparisons can flag
incompatibility. Test database paths must be isolated with LAUNCHLENS_DATA_DIR;
never alter the student's real history while testing.
