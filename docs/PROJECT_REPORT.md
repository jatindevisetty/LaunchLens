# Academic project report outline

Use this as an accurate starting outline. Add your own student details, college
formatting, acknowledgements, screenshots and explanations. Do not invent user
research, production deployment results, measured cost savings or security guarantees.

## Abstract

LaunchLens is a local deployment preflight auditor that inspects application files
without executing submitted code. A deterministic engine analyses supported Docker,
Compose and GitHub Actions configurations for security, reliability, configuration
and resource-bound indicators. Findings include certainty, impact and remediation.
A versioned readiness policy, dashboard and redacted PDF reports
support an understandable developer workflow. Public GitHub and offline inputs are
supported within defined limits. No AWS account, paid API or Docker installation is
required. Analysis is bounded static inspection rather than runtime verification.

## Suggested chapters

1. **Introduction:** deployment misconfiguration problem; audience; objectives;
   relation to DevSecOps and cloud computing; individual project scope.
2. **Background:** containers, Compose, workflows, static analysis, least privilege,
   health/restart policies, resource bounds and deployment-readiness limitations.
3. **Requirements:** inputs, finding evidence, deterministic scoring, zero-cost local
   operation, no submitted-code execution, privacy, input budgets and usability.
4. **Design:** use docs/ARCHITECTURE.md; explain modules, trust boundary, data flow,
   in-memory result handling and why one Python application is appropriate.
5. **Implementation:** intake, bounded parsing, rule catalog, redaction, category
   deductions, Streamlit workflow and plain-language PDF rendering.
6. **Testing:** use docs/VERIFICATION.md; describe positive/negative rule fixtures,
   malicious inputs, output canaries, database isolation, mocked network responses,
   report text/render checks, real demo comparison and browser verification.
7. **Results:** risky demo 10 findings/64/NO-GO; improved demo 1/99/GO WITH CHECKS;
   comparison 9 absent/resolved, 0 added, 1 persisting. Explain why these controlled
   fixtures do not establish performance on arbitrary production applications.
8. **Limitations/future work:** false positives/negatives; partial schema/semantics;
   no runtime/CVE/usage measurement; no multi-user isolation;
   broader rule packs and independent evaluation as future work.
9. **Conclusion:** restate delivered behavior and practical learning; avoid claiming
   guaranteed security or actual cloud cost savings.
10. **References and appendices:** official references in docs/RULES.md, setup,
    test commands, scoring policy, rule IDs, screenshot captions and AI-use disclosure.

## Suggested screenshots

Capture only synthetic demos: input form, risky overview, expanded privileged finding,
score deductions, improved overview and downloaded PDF. The browser
walkthrough already verified the rendered risky finding and suggested fix; create
college-report screenshots at your preferred browser/window size from the same demo.

## Legacy SQLite schema (not used by the current app)

The save-to-history option and history page were removed. The application now
keeps results in memory and lets users download PDFs. The following schema only
describes older local data and separately tested legacy helpers.

```sql
CREATE TABLE scans (
    id TEXT PRIMARY KEY,
    created_at TEXT NOT NULL,
    label TEXT NOT NULL,
    payload TEXT NOT NULL
);
CREATE INDEX scans_created ON scans(created_at DESC);
```

payload contains the redacted scan record, not source text. PRAGMA user_version
tracks schema version 1. Tests use temporary databases, parameterized operations and
credential canaries. Deleting a result cannot erase copies in external backups.

## Honest evaluation table

| Evidence | What it supports | What it does not support |
| --- | --- | --- |
| Positive/negative rule tests | Implemented patterns behave as specified on fixtures | All real vulnerabilities are found |
| Malicious ZIP/YAML tests | Defined boundaries reject tested hostile inputs | Production multi-tenant sandbox security |
| Deterministic scoring tests | Repeatable documented deductions/decisions | Objective probability of deployment success |
| Risky/improved comparison | Intended changes affect actual findings | General effectiveness across all applications |
| PDF/UI parity and secret canaries | Tested redacted outputs remain consistent | Discovery of every possible secret |
| Live public GitHub smoke | Fixed-host adapter can fetch a public snapshot | All repository sizes/refs/private repos are supported |
