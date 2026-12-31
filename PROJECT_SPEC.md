# LaunchLens — project specification

Status: local version 1 implemented and tested. This document defines the product;
README.md and docs/ROADMAP.md record what has actually shipped.

## Purpose and constraints

Build an individual BCA final-year project that inspects application files before
cloud deployment and explains configuration risks. It must run locally on Windows,
cost nothing to operate, need no AWS account, Docker installation or paid API, and
never execute submitted code. “Intelligent” means explainable deterministic rules
and evidence-based recommendations, not a trained model or an AI vulnerability oracle.
No runtime testing, deployment, vulnerability exploitation, cryptanalysis, live AWS
inspection, dependency CVE service, actual cloud cost estimate or security certification
is included. A clean scan cannot establish that an application is secure.

## Product scope

All requested input methods are implemented: ZIP, multiple individual files, direct text
with a filename, bundled before/after demonstrations, and public GitHub repositories.
Offline inputs work without internet. Only the GitHub adapter requires a network.
Initial deep analysis targets Dockerfiles, Docker Compose and GitHub Actions YAML.
Application manifests and source filenames support conservative language/framework
detection; source-code security checks, where supported, are explicitly heuristic.
Unsupported formats must be reported as unanalysed, never counted as passed checks.

The final interface provides a project overview, detected technologies, intake and
coverage warnings, severity/category filters, findings, score breakdown, deployment
decision, remediation and PDF download. Local-history saving and comparison UI
are removed; a user keeps a result by downloading its PDF.
Only implemented features appear as working controls. Built-in examples use synthetic
placeholders and are labelled as demonstrations; results use the real analysis engine.

## Architecture

Streamlit UI -> bounded intake -> typed source files -> parsers -> rule engine ->
coverage and scoring -> redacted scan result -> dashboard / PDF.

Use one Python package, launchlens, and a thin streamlit_app.py entry point. Core
modules must not depend on Streamlit. Python dataclasses provide small, explicit data
contracts; no separate API server, task queue or microservices are needed. SQLite
is retained only in legacy helpers, not the active application. Plotly visualizes
actual results and ReportLab generates PDFs.
PyYAML uses SafeLoader-derived bounded parsing, never arbitrary YAML constructors.

Beginner explanation: intake decides which text is safe to read; parsers turn text
into structured data; rules inspect that data; scoring summarizes those findings.
Separating these steps lets us test them without running the dashboard.

## Input trust boundary

- Default limits: 10 MiB input/archive, 200 entries, 512 KiB per file, 20 MiB total
  uncompressed bytes, compression ratio <=100, YAML <=5,000 nodes and depth <=40.
  These are centralized and validated in tests. ZIP central-directory entries are
  bounded by archive size; inspect metadata before reading content.
- Read ZIP members in memory, never extract to disk. Reject absolute, traversal,
  drive/UNC, backslash, Windows reserved names, alternate streams, control characters,
  ambiguous trailing-dot/space names, case-insensitive duplicates, symlinks,
  non-regular files, encrypted entries, malformed archives and limit violations.
- Do not recurse into nested archives. Ignore dependency/vendor/build and VCS folders
  with visible skipped-file counts. Allowlist supported text filenames/extensions;
  report unsupported/binary/invalid UTF-8 inputs as unanalysed. Do not trust MIME types.
- YAML rejects aliases, anchors, custom tags, duplicate keys, multiple documents,
  excessive depth/nodes and unexpected top-level shapes. Preserve `on` as a string
  for GitHub workflows. Sanitize parser errors: never echo source text.
- Dockerfile parsing is static and deliberately partial. Preserve instruction line
  locations; reject unsupported constructs such as heredocs until implemented.
  Do not infer effective multi-stage runtime settings without stage-aware rules.
- Never import, eval, exec, install dependencies from, build, source, or run submitted
  files. Do not run git hooks, submodules, package scripts or Docker commands.
- Raw contents live only in process memory; no raw previews, persisted uploads,
  source excerpts, secrets, or raw parser exceptions in UI, logs, reports or history.
  A local dashboard is not an isolation boundary against a hostile local user.
  Current output includes redacted logical filenames and safe metadata, never source
  previews or raw credential values. Pattern matching cannot discover every secret.
- GitHub adapter: accept only canonical https://github.com/owner/repo URLs,
  public unauthenticated repositories; use fixed GitHub API/archive hosts, bounded
  downloads, timeouts and explicit redirect validation. No arbitrary URLs, local
  network destinations, credentials, clone commands or submodules. Record commit
  identity; explain rate limits and unsupported refs. Use the same ZIP validation.
- Secret rules return location/rule metadata, never secret values. Redact
  all output fields including paths and labels, not only snippets. Test with canary
  secrets across UI, SQLite, comparisons and PDF. No unredacted fallback on failure.

## Analysis contract

Every finding has stable rule ID and version, category (security, reliability,
efficiency, configuration), severity (critical/high/medium/low/info), certainty
(confirmed configuration or potential risk), safe path, line when accurate,
safe evidence summary, explanation, impact, remediation, references and a stable
identity based on rule, file and logical subject. Confirming `privileged: true`
confirms configuration, not exploitability. Missing Docker USER is a potential risk
because a base image may already supply a non-root user.

Implemented rule catalog (see docs/RULES.md): explicit root USER, privileged
Compose service, Docker socket/host-root mounts, host networking, literal credential
patterns, mutable image tags, missing runtime health checks, absent service restart
policy, absent resource constraints, workflow write-all permissions and unsafe
pull_request_target patterns. Missing optional settings are context-sensitive risks.
Do not treat slim/alpine labels as measured image size or recommend incompatible
image changes. Each rule documents applicability, limitations and a safe example fix.
Docker and Compose defaults, overrides, interpolation, includes and remote bases
affect certainty and coverage; unsupported resolution produces a warning.

Technology detection records evidence and confidence. Distinguish package presence
from actual framework use. The application focuses on deployment configuration
checks and fixes; cloud-provider service recommendations are out of scope.

## Explainable readiness policy (version 1)

Weights: security .40, reliability .30, configuration .20, efficiency .10. Each
applicable category starts at 100; deductions per distinct logical subject/rule are
critical 30, high 20, medium 10, low 3, info 0; floor at 0. Potential risks contribute
half the deduction, with a displayed rationale. Overall is the weighted mean of
applicable categories, rounded half-up to an integer. A category with no applicable
checks is N/A and its weight is redistributed. Deduplicate findings, not different
services with the same problem. Display deductions, policy version and coverage.

Decision order: INCOMPLETE if intake/parser failures or no applicable deployment
checks; NO-GO if any confirmed critical/high security finding, regardless of score;
REVIEW if any potential critical/high finding, any confirmed high finding elsewhere,
or score <80; otherwise GO WITH CHECKS. Show blockers even on an incomplete result.
No applicable deployment coverage or incomplete coverage means no numeric overall
readiness score. Partial category subtotals remain visible. GO WITH CHECKS is advisory
within supported static coverage, never permission to deploy or a security guarantee.
Parser failures cannot increase a result's apparent readiness.

## Reports and previous local data

The active application holds results in memory and does not save scans to SQLite.
Users download PDF reports to retain results. Older local database files are left
untouched and are no longer read by the UI. Legacy storage/comparison helpers remain
separately tested but are not application features.
PDF is generated from the same redacted result, with escaped report text, version,
coverage, decision, evidence, deductions, suggested fixes and limitations. Reports
use plain-language sections and clearly separate category deductions from the
overall readiness score. Older stored provider suggestions are not rendered/exported.

## Verification and acceptance

Each roadmap phase has its own passing tests before the next phase starts. Include
positive and negative rule fixtures, malicious ZIP/YAML cases, deterministic score
golden cases, redaction canaries, SQLite round trips, PDF generation and Streamlit
AppTest smoke/integration coverage. Network tests use mocked responses; live GitHub
checks are optional and never required for an offline viva.

Final acceptance: on Windows a documented clean venv install and one launch command
work; offline demo scans produce repeatable real findings; an improved example
reduces documented findings; redacted PDF downloads work; no AWS,
Docker, API key or paid service is required. README accurately identifies incomplete
features. A five-minute demo covers input, finding evidence, remediation, before/after reports,
score explanations and PDF. Academic report and viva notes explain decisions and limits.
