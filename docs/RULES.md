# Rule catalog, engine 1.0.0

The authoritative explanations/snippets are in launchlens/catalog.py. All checks
are static, deterministic and limited to supported local configuration. A confirmed
finding confirms a setting, not a proven vulnerability. Potential findings require
manual context. Pattern checks can produce false positives and false negatives.

| ID | Check | Category / severity | Certainty and limitations |
| --- | --- | --- | --- |
| SEC001 | Explicit root / UID 0 in final Docker stage or Compose user | Security / high | Confirmed explicit local value; base image contents are not inspected |
| SEC002 | No declared runtime user | Security / medium | Potential: base image can already be non-root; variables cannot be resolved |
| SEC003 | Compose privileged true | Security / high | Confirmed boolean value; string booleans produce partial coverage |
| SEC004 | POSIX host root or Docker socket bind mount | Security / critical | Confirmed mount; read-only socket is still sensitive; does not enumerate all possible dangerous mounts |
| SEC005 | Compose host network mode | Security / medium | Confirmed request for host networking; actual platform behavior not tested |
| SEC006 | Credential-like literal/token/private-key pattern | Security / high | Potential; placeholder values can match; validity is never checked; values withheld |
| SEC007 | Workflow/job write-all permissions | Security / high | Confirmed declaration; inherited effective permissions not computed |
| SEC008 | pull_request_target with PR-head checkout or PR expression in run | Security / high | Potential; event policies/other platform safeguards are not inspected; all uses of pull_request_target require manual review |
| REL001 | Missing/disabled runtime health check | Reliability / medium | Potential if absent; confirmed if explicitly disabled; inherited image checks/batch jobs need review |
| REL002 | Missing/disabled service restart policy | Reliability / medium | Potential; recognises restart and deploy.restart_policy; one-shot jobs can be intentional |
| EFF001 | Missing CPU or memory bounds | Efficiency / medium | Potential; recognises cpus/mem_limit and deploy.resources.limits; no actual usage or cost measurement |
| CFG001 | Image not pinned to a full sha256 digest | Configuration / low | Confirmed reference syntax; version tags are mutable too; digest trust is not verified |
| CFG002 | Remote action not pinned to a full commit SHA | Configuration / medium | Confirmed reference syntax; action contents/trust are not inspected |
| APP001 | Source-text debug=True / DEBUG assignment | Configuration / medium | Potential; comments, unused paths or fixtures may match; this is not AST/data-flow analysis |

Language detection uses source suffixes. Framework evidence comes from selected
Python import statements and requirements.txt/pyproject.toml/package.json/Pipfile
patterns. Package names/imports do not prove production use. Database image names
are technology clues only; the application does not suggest cloud-provider services
or create cloud resources.

## Context and unsupported semantics

- Docker runtime USER/HEALTHCHECK checks apply to the final stage, including local
  named/numeric stage inheritance. Remote base settings and build arguments are not
  resolved. ONBUILD/custom unsupported syntax produces partial/incomplete coverage.
- Compose files are analysed independently. Includes, extends, env_file resolution,
  interpolation and override merging are not performed. Warnings withhold overall
  readiness; local confirmed settings are still reported.
- Resource quantities use a supported numeric/unit subset. CPU/memory sample fixes
  are illustrative and must be sized using load testing. A large image is not
  inferred from a name such as slim/alpine and no cloud expenditure is estimated.
- Workflow checks inspect local declaration patterns. Local actions, remote action
  contents and repository settings are not recursively audited. Reusable workflows
  produce a coverage warning.
- Generic YAML gets syntax parsing and credential patterns, not deployment rules.
  General source text gets only the documented patterns. “Unanalysed” in the parser
  column means no deployment parser, not that a language has been fully checked.
- Suggested snippets are examples, never automatic patches. A SHA placeholder must
  be replaced with a real reviewed digest/commit before deployment.

## References checked during implementation

- [Dockerfile reference](https://docs.docker.com/reference/dockerfile/)
- [Docker Compose services](https://docs.docker.com/reference/compose-file/services/)
- [GitHub Actions security hardening](https://docs.github.com/en/actions/security-for-github-actions/security-guides/security-hardening-for-github-actions)
- [Securely using pull_request_target](https://docs.github.com/en/actions/reference/security/securely-using-pull_request_target)
- [Public commit API](https://docs.github.com/en/rest/commits/commits#get-a-commit)

The running application does not fetch these references. A user may open them to
read more; service offerings and platform behavior can change independently of
this versioned rule catalog.
