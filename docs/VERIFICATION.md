# Version 1 verification

Verified on 31 December 2026 using the project-local .venv on Windows 11,
Python 3.13.15, about 15.7 GiB RAM. No AWS account, API key or Docker was used.
Runtime: Streamlit 1.69.0, PyYAML 6.0.5, Plotly 6.9.0, ReportLab 4.5.1.
Tests: Pytest 9.2.0, pypdf 7.4.2, pypdfium2 5.16.1. The complete installed
dependency snapshot is requirements-lock.txt; the editable package is LaunchLens 1.0.0.

## Final automated checks

| Check | Observed result |
| --- | --- |
| `.venv\Scripts\python.exe -m pytest -q` | **214 passed in 23.79 seconds** after adding the hosting profile |
| `.venv\Scripts\python.exe -m pip check` | No broken requirements found |
| Risky demo through real intake/analysis/scoring | 10 findings, 64/100, NO-GO, 3 confirmed security blockers |
| Improved demo through the same pipeline | 1 finding, 99/100, GO WITH CHECKS |
| Demo comparison | 9 absent/resolved, 0 added, 1 persisting, comparable coverage |
| 400 KB adversarial keyword-only text | Completed in 0.079 seconds on this machine; not a general performance guarantee |
| PDF generation and text extraction | Valid PDF, expected findings/decision present, XML-like labels escaped, credential canary absent |
| SQLite round trip / injection-shaped IDs / deletion | Passed using isolated temporary databases |

The suite covers the original archive/YAML boundaries; one positive and negative
fixture per rule; local Docker stage inheritance; certainty and YAML key lines;
raw-source non-execution; secret redaction across metadata/history/PDF; deterministic
scores, deduplication, floors, N/A and incomplete decisions; malformed nested Compose
types; candidate/check budgets; mocked GitHub URL/redirect/size/metadata cases; and
Streamlit demo, direct text, empty input, filtering, guide and PDF availability.
Pytest's autouse fixture isolates LAUNCHLENS_DATA_DIR so tests cannot change real history.

## Live checks

### Hosted website

Deployment URL: https://launchlens-jatin.streamlit.app/ . Community Cloud logs
confirmed the cloud entry point, Python 3.13.18, installed pinned runtime packages
and Uvicorn listening on 0.0.0.0:8501. The actual hosted UI returned the expected
risky (64/10/NO-GO) and improved (99/1/GO WITH CHECKS) results. Its downloaded PDF
was opened with pypdf and checked for the expected score/decision, simplified
sections, no AWS section and no exposed synthetic credential. A fresh tab showed
the initial form without the first tab's scan. Automated hosted-profile tests also
cover separate sessions, no database writes and avoiding the shared PDF cache.

### Earlier local checks

- Started Streamlit on loopback at temporary port 8502. Opened the actual local
  dashboard in the in-app browser and ran the risky demo. The rendered UI showed
  64/100, 10 findings and 3 blockers, matching the core result.
- Opened Findings & fixes and expanded the privileged-container finding. Verified
  displayed file/line, certainty, impact and suggested fix, including the code block.
  Reviewed the dark theme visually at the available narrow browser width; no
  assertion of exhaustive mobile/desktop browser compatibility is made.
- Downloaded public GitHub example `octocat/Hello-World` through the implemented
  adapter, resolving commit `7fd1a60b01f91b314f59955a4e4d4e80d8edf11d`.
  It contained 0 supported files and 1 skipped README, correctly providing no
  deployment coverage. No credentials or local source were transmitted.
- Generated output/pdf/launchlens-demo-report.pdf from the risky scan and rendered
  its pages with PDFium for visual inspection. Findings stay grouped; snippets use
  a monospace font and retain indentation; tables wrap with repeated headers and
  numbered footers. PDF text tests verify report parity/redaction separately.
- Earlier foundation checks returned HTTP 200 for the local health and HTML page;
  the final live browser check verifies real application rendering, not just HTTP.
- The temporary verification server was stopped. Restart the normal app using
  the README command; no test server is intentionally left running.

## Verification limits

The later history-removal update removes the save checkbox, automatic database
writes and history navigation. Its UI regression test runs both demos, checks PDF
download availability and verifies that no history directory/database is created.
Existing local database files are left untouched. Storage/comparison tests now
cover legacy utilities rather than active application features.

The simplicity update removes cloud-service recommendation generation and the AWS
dashboard tab. New records contain no provider suggestions; legacy-shaped result
objects still render/export without that older optional field being displayed. Report
format 2 uses plain-language titles, issue-by-issue fixes and category-specific
deduction rows. Tests check the absence of AWS sections in both current and legacy
exports, the four remaining dashboard tabs, unchanged real scoring, escaping and
credential redaction. The updated sample PDF was rendered and visually reviewed.

No submitted application was built, executed or deployed. Credential validity,
CVE feeds and full schema validation are outside product scope. LaunchLens itself
was deployed and checked on Community Cloud's Linux environment as recorded above.
No clean Windows-machine install, macOS run, independent security review or
exhaustive browser matrix has been verified. The local dependency snapshot records
versions without asserting cross-platform reproducibility or wheel hashes; hosted
runtime packages are separately pinned in cloud/requirements.txt.

Initial UI tests encountered a short cold-import timeout; AppTest now allows 30
seconds and retains the behavioral assertions. Restricted-context networking could
not reach a separately launched server; the approved loopback server and actual
browser walkthrough succeeded. GitHub failure paths remain covered with mocks so
the suite and five-minute demonstration work offline.

The repository was uploaded to GitHub and the tested hosting update was committed
and pushed before deployment. The live URL and verification notes were also
published to the repository. `git diff --check` checks whitespace and is not an
independent code/security audit.
