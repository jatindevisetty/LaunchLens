# LaunchLens

**Live website:** https://launchlens-jatin.streamlit.app/

**Intelligent Cloud Deployment Preflight Auditor** — an individual BCA Cloud
Computing project. Inspect applications before deployment, understand configuration
risks, and track improvements. Runs locally on Windows with no AWS account, paid API
or Docker installation. Submitted application code is never executed.

## Run

Open PowerShell in this project directory. The environment in this workspace is
already installed; launch with:

```powershell
.\.venv\Scripts\python.exe -m streamlit run streamlit_app.py
```

Open http://127.0.0.1:8501 if the browser does not open. Keep the terminal open;
Ctrl+C stops the application. Restart after theme/configuration changes. If you
selected a personal Streamlit theme, choose the app's custom theme in Settings.

For the hosted website, use **`cloud/streamlit_app.py`** as the Streamlit Community
Cloud main file, branch `main`, Python **3.13**, with no secrets. See the
[deployment guide](docs/DEPLOYMENT.md). The cloud entry point shows accurate
server-upload wording, keeps results in each visitor's session and avoids the
shared PDF cache. The ordinary local command above retains its local configuration.
The hosted website has been checked with both demos and a downloaded PDF report.

For a fresh installation (Python 3.11 or newer):

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m streamlit run streamlit_app.py
```

Use `python` on this machine; its `py` launcher does not discover the installed
interpreter. No environment activation or PowerShell policy change is needed.
Downloading packages needs internet once. Normal local scans, demos, tests
and reports work offline afterward. Public GitHub scans require internet.

## What is implemented

| Area | Functionality |
| --- | --- |
| Inputs | ZIP, multiple files, direct code/configuration text, public GitHub default branch, built-in risky/improved demos |
| Detection | Filename language evidence, Python framework imports, selected manifest dependencies, Compose database image evidence |
| Analysis | 14 versioned rules across security, reliability, configuration and resource bounds |
| Findings | Severity, certainty, logical file/subject, exact line where supported, impact, explanation, remediation and reference |
| Readiness | Deterministic category deductions, weighted overall score, INCOMPLETE / NO-GO / REVIEW / GO WITH CHECKS |
| Dashboard | Dark navy/teal design, severity chart, priority fixes, finding filters and pagination, technology/coverage panels |
| Reports | Plain-language PDF with a result summary, priority fixes, score explanation and file-check notes |

This is a complete local version 1 within the documented static-analysis scope.
It is not a general source-code vulnerability scanner, CVE database, runtime test,
full configuration schema validator, actual cloud cost calculator or security
certification. Findings and statistics come from implemented rules, never mock data.

## First demonstration

1. In **New scan**, leave **Demo project** selected and choose **Risky application**.
2. Click **Run preflight audit**. Expect **10 findings, 64/100, NO-GO**, with three
   confirmed high-security blockers. Open **Findings & fixes** to see real suggestions.
3. Choose **Improved application** and run again. Expect **1 finding, 99/100,
   GO WITH CHECKS**. The mutable image reference deliberately remains.
4. Use **Download PDF report** to keep a result before starting another scan.
   Compare the two downloaded reports to see the improvement from 64 to 99.

Reports use four sections: **Your result at a glance**, **Issues and how to fix
them**, **Why you received this score**, and **What was checked**. Each issue shows
where it was found, why it matters and what to change. Score deductions identify
the area they affect, so category points are not confused with overall points.
Cloud-service suggestions have been removed to keep the application focused.
Local-history saving and its navigation have also been removed. Existing downloaded PDFs must be
downloaded again to receive the new format.

The demos are synthetic, not production deployment templates. The improved fixture
still uses a development server and unpinned application dependencies, which need
manual production review beyond the current rules. No fixture is executed.

For manual upload use [the risky ZIP](sample_projects/launchlens-demo.zip) or
[the improved ZIP](sample_projects/launchlens-improved.zip); both are also available
in the sidebar. Each has five accepted files, one skipped Markdown README, and
zero incomplete parses. Source files are under `sample_projects/`. Rebuild ZIPs:

```powershell
.\.venv\Scripts\python.exe scripts/create_demo_zip.py
```

Individual browser uploads lose directory paths. Use ZIP or direct text named
`.github/workflows/check.yml` to recognize a workflow. Only canonical public URLs
such as `https://github.com/owner/repository` are accepted for GitHub. The default
branch is resolved to a commit SHA and that snapshot is scanned. Private repos,
tokens, arbitrary URLs, branches, submodules, redirected/renamed repositories and
repositories over the intake limits are unsupported. Use a small ZIP if rate-limited.

## Scoring and evidence

Applicable categories start at 100. Each distinct logical rule/subject deducts
critical 30, high 20, medium 10, low 3, info 0; potential risks deduct half. Categories
floor at zero. Overall weights: security 40%, reliability 30%, configuration 20%,
efficiency 10%. N/A weights are redistributed, then the result is rounded half-up.

Incomplete or absent supported deployment coverage withholds the overall score.
Confirmed high/critical security configurations cause NO-GO regardless of the
number; high potential risks or scores below 80 cause REVIEW. Otherwise the result
is GO WITH CHECKS within supported coverage. Category subtotals remain visible as
partial information. Unsupported files are never counted as successfully analysed.

“Confirmed” confirms a setting, not exploitability. Missing USER or HEALTHCHECK can
be inherited from a base image, so these are potential risks. See
[the rule catalog](docs/RULES.md) and [architecture](docs/ARCHITECTURE.md).

## Input and output safety

ZIPs are read in memory and never extracted. No submitted imports, package scripts,
builds, workflows, git hooks or application commands are run. YAML uses a bounded
SafeLoader derivative that rejects aliases, anchors, duplicate/non-string keys,
multiple documents and unsafe constructors. `on` remains a string for workflows.
Parsing rejects unsupported Dockerfile heredocs/custom escapes and reports partial
coverage for unresolved interpolation/includes/extends and malformed supported fields.
Multiple Compose files are checked independently, with no overall score because
override merging is not performed. This is conservative static coverage, not full
Docker/Compose/GitHub schema validation.

Defaults: **10 MiB input, 200 entries, 512 KiB/file, 20 MiB uncompressed ZIP,
compression ratio 100, YAML depth 40/nodes 5,000**. ZIP count includes directories.
Unsafe Windows/POSIX paths, collisions, symlinks/special files, encryption and corrupt
selected entries are rejected. Unsupported/binary/invalid UTF-8 files, nested ZIPs
and vendor/build/VCS folders are skipped and counted. Skipped members are not
decompressed or CRC-checked. Analysis also has limits: 1,000 credential candidates,
8 KiB per candidate/256 KiB combined, 5,000 checks/file, 10,000 checks/project and
500 findings/project. Excessive inputs fail closed with an actionable message.

Detected credential-like values are withheld, including from output paths, labels
and subjects. Scan results stay in memory; the app does not write them to a history
database. Detection is pattern-based and may have false positives/negatives; do not
use this application as a guarantee of secret discovery. Use synthetic credentials
in a demonstration. The editor and browser upload controls necessarily contain the
input you supplied; derived results do not echo source content. Memory is not
securely erased. In the local version, processing stays on your computer except
explicit GitHub downloads from fixed HTTPS hosts. In the hosted demo, uploads are
sent to the server; use synthetic or non-sensitive material. Redirects are rejected,
and byte/time budgets are enforced. The local server binds to loopback with
telemetry disabled. Hosted settings are controlled in part by Community Cloud.
Neither version provides authentication or a production isolation boundary.

There is no save-to-history checkbox or history page. Download a PDF if you want to
keep a result. Previous local database files are left untouched, but the application
no longer opens or updates them. `data/` remains Git-ignored. Legacy storage and
comparison helpers remain in the codebase for compatibility and their own tests;
they are not called by the dashboard.

## Development and documentation

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m pip check
```

Tests are offline; network tests use mocks. Database tests use a temporary directory
and never alter real history. `requirements.txt` installs runtime dependencies;
`requirements-dev.txt` also installs Pytest and PDF inspection tools. A tested
Windows/Python 3.13 dependency snapshot is in `requirements-lock.txt`. For pinned
reproduction install it first, then `python -m pip install --no-deps -e .` using the
virtual environment interpreter. Build tooling can require an initial download.

- [Project specification](PROJECT_SPEC.md) and [Codex contributor instructions](AGENTS.md)
- [Phases and verification gates](docs/ROADMAP.md)
- [Verification record](docs/VERIFICATION.md)
- [Five-minute demo and viva questions](docs/DEMO_AND_VIVA.md)
- [Academic report outline](docs/PROJECT_REPORT.md)
- [Architecture](docs/ARCHITECTURE.md) and [rule reference](docs/RULES.md)

Python + Streamlit + PyYAML + SQLite + Plotly + ReportLab + Pytest. PDF text/render
checks use pypdf/pypdfium2 as development-only dependencies. Reports embed system
Arial when available, otherwise use Helvetica; unavailable glyphs are replaced with
`?`, rather than silently rendering invalid characters.
