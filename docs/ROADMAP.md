# Implementation roadmap and completed gates

The original seven phases are complete for the local version 1 scope. Each phase
was implemented and checked before proceeding. These counts record the suite at
that gate, rather than claiming every later feature was already tested then.

| Phase | Delivered | Verification gate |
| --- | --- | --- |
| 1. Foundation | Spec, local environment, bounded ZIP/file/text intake, safe YAML/Dockerfile parsing, inspection UI | 72 tests; subsequent theme/sample update 73 |
| 2. Analysis | 14 versioned rules, certainty labels, source locations, redaction, technology evidence, risky/improved demo fixtures | 101 tests plus demo fixture checks |
| 3. Readiness | Applicable category scores, explicit deductions, Go/No-Go policy, generic safe fixes | 107 tests |
| 4. Dashboard | Navy/teal theme, real metrics/chart, filterable findings, coverage, recommendations, scoring explanation | 108 tests |
| 5. Records and inputs | Versioned SQLite, explicit deletion, stable comparisons, public GitHub default-branch adapter, built-in demos | 130 tests including UI comparison and mocked network cases |
| 6. Reporting/hardening | PDF export, text/secret checks, rendered-page review, malformed nested types, workload limits | 208 tests before final delivery checks; see VERIFICATION.md for final count |
| 7. Delivery | README, architecture, rule catalog, demo/viva guide, academic report outline, verification evidence | Full suite, dependency check, live browser walkthrough and public GitHub smoke check |

## Environment

Windows 11, Python 3.13.15, Git 2.55.0, about 15.7 GiB RAM. Docker and uv are not
required. `python` works; `py` does not discover the installed interpreter.

## Release boundaries

This is a local static auditor, not a runtime vulnerability detector. Deep rules
cover a supported subset of Dockerfile, Compose and GitHub Actions configurations.
Framework/import and application-code checks are conservative heuristics. See README
for exact input limits, skipped formats, unresolved features and decision semantics.

## Simplicity update

Cloud-service recommendations were removed at the user's request. Dashboard and
PDF exports now focus on findings, fixes, readiness and file coverage. Report format
2 uses plain-language issue titles, clear next steps and human-readable deduction
rows. Existing history remains compatible; the engine/scoring policy is unchanged.

A later simplification removes the save-to-history checkbox, automatic SQLite
saving and the History & compare page. Users retain results by downloading PDFs.
Existing local database files are not deleted or changed. Legacy storage utilities
remain separately tested; the active UI does not use them.

## Optional future work

The deployment profile adds `cloud/streamlit_app.py`, an entry-directory server
configuration and pinned runtime requirements for Community Cloud. Tests cover
session separation, no history writes, no shared PDF cache and the PDF font fallback.
Live deployment status is tracked separately from local test results.

Full Compose merge/interpolation/schema support; more framework-specific static
rules; import-aware dependency detection; richer deployment targets; independently
reviewed rule packs; translated PDF fonts; authenticated/team deployment with proper
isolation and quotas. None is a hidden requirement to run or demonstrate version 1.
