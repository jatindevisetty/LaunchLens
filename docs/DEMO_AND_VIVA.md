# Five-minute demonstration and viva notes

## Prepare before the viva

Run `.\.venv\Scripts\python.exe -m pytest -q` and start the app. Leave internet off
if you want to demonstrate offline operation. Use only the bundled synthetic demos.
Download the risky report before scanning the improved demo. Have the risky/improved ZIPs ready
as an alternative input. Avoid a live GitHub dependency in the timed presentation.

## Timed script

| Time | Action | What to say |
| --- | --- | --- |
| 0:00-0:35 | Open LaunchLens | “This is a local cloud deployment preflight auditor. It reads files without executing code and uses deterministic rules.” |
| 0:35-1:10 | Run Risky application | “These 10 findings and the 64 score come from actual configuration checks. Three confirmed high-security settings produce NO-GO.” |
| 1:10-2:05 | Open Findings & fixes; expand privileged finding | “This is confirmed because privileged is explicitly true. Here is the file/line, why it matters and a generic fix.” |
| 2:05-2:40 | Show missing user or health check and Score breakdown | “Absence is a potential risk because an image may supply a default. Potential findings use half deductions. The scoring policy is visible.” |
| 2:40-3:25 | Run Improved application | “The same engine finds one remaining mutable-image reference: 99/100, GO WITH CHECKS. This is advisory, not a security certificate.” |
| 3:25-4:15 | Compare the two downloaded PDF reports | “The improved configuration has one remaining finding and a higher readiness score. Results are not saved to a history database.” |
| 4:15-5:00 | Download PDF; show the score explanation and file notes | “This report explains what was found, what to fix and why the score changed. It contains the same redacted results as the dashboard.” |

If asked to show malformed input: use Direct text, filename `compose.yaml`, content
`services: [`, then run. The result is INCOMPLETE and has no overall numeric score.

## Common viva questions

**What makes it intelligent?**
Rule-based reasoning with applicability, severity, certainty, technology evidence,
explanations and traceable recommendations. No paid AI model is used at runtime.

**What is static analysis?**
Reading source/configuration without running the application. It can identify
explicit patterns but cannot establish actual runtime behavior or exploitability.

**How is this related to cloud computing?**
It checks container, orchestration and CI/CD settings that affect the security,
availability and resource predictability of applications being prepared for cloud
deployment. It runs without needing a cloud account.

**Why Streamlit?**
It provides a manageable local UI. Core analysis is ordinary Python, so it can be
tested independently of Streamlit. The current app does not save scans to a database;
users download a PDF to keep a result.

**How do you protect the host from uploaded applications?**
Never execute/import/build them. Reject unsafe archive metadata, bound expanded
bytes and YAML structures, and never extract ZIP files. This is a local app, not a
production multi-tenant isolation service.

**Why use SafeLoader?**
It avoids arbitrary Python object construction from YAML. Additional limits reject
aliases/anchors, duplicate keys, deep structures and excessive nodes. GitHub's `on`
key is preserved as text instead of YAML 1.1's boolean interpretation.

**Are all findings vulnerabilities?**
No. Confirmed means a configuration was observed; potential means additional
context is needed. A missing restart policy can be correct for a one-shot job.

**Can an attacker hide a secret?**
Yes. Credential detection is pattern-based and cannot find every possible secret.
Detected values are withheld from derived outputs; raw input is not persisted.
The application never verifies whether a detected credential works.

**How does scoring work?**
Applicable categories start at 100 with fixed severity deductions; potential risks
use half weight. Weighted mean uses documented weights and half-up rounding. A
confirmed critical/high security issue blocks deployment even at a high score.

**Why does the improved demo score 99 rather than 100?**
The version-tagged base image is still mutable. A verified digest pin would address
that rule. Even 100 would only mean no issue was found by supported checks.

**How do you know the findings are real?**
Every rule has positive/negative fixtures. The demonstrations use the same engine
as uploads, and tests verify the expected findings, scores and changes. There are
no hardcoded demo result cards or fake statistics.

**Does it calculate cloud costs?**
No. Resource limits are configuration indicators, not usage measurements. Actual
costs depend on pricing, deployment size, region and observed consumption.

**How can users keep a scan result?**
They download its PDF before starting another scan. Local-history saving and its
comparison page were removed to keep the application simple.

**What would you improve next?**
Compose merging/interpolation and full schemas, more context-aware rules, richer
framework parsing, independent validation and isolated multi-user deployment.

**How did you use Codex?**
“I used Codex for architecture, implementation and test assistance. The project
documents its rule logic, evidence, limitations and tests, which I can explain.”
Only claim personal understanding you can demonstrate; review each core module
before the viva and acknowledge AI assistance according to your college's rules.

## Resume wording

“Built LaunchLens, a local Python/Streamlit deployment preflight auditor with 14
deterministic rules for Docker, Compose and GitHub Actions, explainable readiness
scoring, safe ZIP/GitHub intake, credential-safe output and PDF reports.”
