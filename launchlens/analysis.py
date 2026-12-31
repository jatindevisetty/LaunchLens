"""Deterministic static rules. Only sanitized metadata crosses this module's boundary."""

import hashlib
import json
import re
from pathlib import PurePosixPath

from launchlens.catalog import RULES
from launchlens.models import InputRejected, IntakeResult
from launchlens.parsing import parse_source
from launchlens.redaction import Redactor, credential_candidates

ENGINE_VERSION = "1.0.0"
SEVERITIES = ("critical", "high", "medium", "low", "info")


def mapping(value):
    return value if isinstance(value, dict) else {}


def line_of(data, key):
    return getattr(data, "lines", {}).get(key)


def digest(*parts):
    return hashlib.sha256(json.dumps(parts, ensure_ascii=True).encode()).hexdigest()[:24]


def is_pinned(image):
    return bool(re.search(r"@sha256:[a-fA-F0-9]{64}$", str(image)))


def canonical_paths(files):
    paths = [source.path.split("/") for source in files]
    strip = bool(paths) and all(len(p) > 1 and p[0] == paths[0][0] for p in paths) and not paths[0][0].startswith(".")
    return ["/".join(parts[1:] if strip else parts) for parts in paths]


class FileAudit:
    def __init__(self, path, redactor):
        self.path = path
        self.redactor = redactor
        self.findings = []
        self.checks = []
        self.warnings = []

    def warn(self, message):
        if message not in self.warnings:
            self.warnings.append(message)

    def check(self, rule_id, subject, failed, certainty="potential risk", line=None):
        if len(self.checks) >= 5000:
            raise InputRejected("Per-file rule-check budget exceeded. Submit a smaller project.")
        rule = RULES[rule_id]
        identity = digest(rule_id, self.path, subject)
        self.checks.append({"id": identity, "rule_id": rule_id, "category": rule.category,
                            "path": self.path, "subject": subject, "finding": bool(failed)})
        if not failed:
            return
        self.findings.append({
            "id": identity, "rule_id": rule_id, "rule_version": rule.version,
            "category": rule.category, "severity": rule.severity, "certainty": certainty,
            "path": self.path, "subject": subject, "line": line,
            "title": rule.title, "evidence": rule.explanation,
            "explanation": rule.explanation, "impact": rule.impact,
            "remediation": rule.remediation, "snippet": rule.snippet, "reference": rule.reference,
        })

    def docker(self, instructions):
        stages = {}
        state = {}
        stage_index = -1
        for instruction in instructions:
            argument = instruction.argument
            if instruction.keyword == "FROM":
                stage_index += 1
                fields = argument.split()
                fields = [field for field in fields if not field.startswith("--")]
                if not fields:
                    self.warn("Unresolved Dockerfile FROM instruction.")
                    continue
                base = fields[0]
                alias = fields[2].lower() if len(fields) == 3 and fields[1].upper() == "AS" else str(stage_index)
                inherited = stages.get(base.lower())
                state = dict(inherited) if inherited else {"user": None, "health": None}
                if alias in stages:
                    self.warn("Duplicate Docker stage aliases cannot be resolved reliably.")
                stages[str(stage_index)] = state
                stages[alias] = state
                if "$" in argument or base.startswith("--"):
                    self.warn("Docker build arguments/platform expressions are not resolved.")
                elif inherited is None and base.lower() != "scratch":
                    self.check("CFG001", f"base image stage {stage_index + 1}", not is_pinned(base), "confirmed configuration", instruction.line)
                if len(fields) not in {1, 3} or (len(fields) == 3 and fields[1].upper() != "AS"):
                    self.warn("Dockerfile FROM syntax is outside the supported subset.")
            elif instruction.keyword == "USER":
                state["user"] = (argument, instruction.line)
            elif instruction.keyword == "HEALTHCHECK":
                state["health"] = (argument, instruction.line)
            elif instruction.keyword == "ONBUILD":
                self.warn("ONBUILD trigger effects are not resolved.")
        user = state.get("user")
        if user and "$" in user[0]:
            self.warn("Variable runtime user cannot be resolved statically.")
        self.check("SEC001", "final runtime", bool(user and user[0].split(":")[0].strip().lower() in {"root", "0"}),
                   "confirmed configuration", user[1] if user else None)
        self.check("SEC002", "final runtime", user is None or "$" in user[0])
        health = state.get("health")
        disabled = bool(health and health[0].upper() == "NONE")
        self.check("REL001", "final runtime", health is None or disabled,
                   "confirmed configuration" if disabled else "potential risk", health[1] if health else None)

    def compose(self, data):
        if "include" in data:
            self.warn("Compose includes are not fetched or merged.")
        for name, service in data["services"].items():
            subject = f"service {name}"
            if "user" in service and (isinstance(service["user"], bool) or not isinstance(service["user"], (str, int))):
                self.warn("Compose runtime user must be a string or numeric ID.")
            if "network_mode" in service and not isinstance(service["network_mode"], str):
                self.warn("Compose network_mode must be a string.")
            for key in ("privileged", "read_only"):
                if key in service and not isinstance(service[key], bool):
                    self.warn("A Compose boolean field has an unsupported value type.")
            for key in ("healthcheck", "deploy"):
                if key in service and not isinstance(service[key], dict):
                    self.warn("A Compose object field has an unsupported value type.")
            for key in ("volumes", "ports"):
                if key in service and not isinstance(service[key], list):
                    self.warn("A Compose sequence field has an unsupported value type.")
            if "extends" in service or "env_file" in service:
                self.warn("Compose extends/env_file values are not resolved; findings describe only local settings.")
            if "${" in json.dumps(service, default=str):
                self.warn("Compose interpolation is not evaluated; runtime settings may differ.")
            self.check("SEC003", subject, service.get("privileged") is True, "confirmed configuration", line_of(service, "privileged"))
            user = service.get("user")
            self.check("SEC001", subject, user is not None and str(user).split(":")[0].strip().lower() in {"root", "0"},
                       "confirmed configuration", line_of(service, "user"))
            self.check("SEC002", subject, user is None or "$" in str(user))
            self.check("SEC005", subject, service.get("network_mode") == "host", "confirmed configuration", line_of(service, "network_mode"))
            sensitive_mount = False
            mounts = service.get("volumes", [])
            for mount in mounts if isinstance(mounts, list) else []:
                if isinstance(mount, str):
                    source = mount.split(":", 1)[0]
                elif isinstance(mount, dict) and mount.get("type") == "bind":
                    source = mount.get("source", "")
                else:
                    source = ""
                sensitive_mount |= str(source).rstrip("/") in {"", "/var/run/docker.sock", "/run/docker.sock"} and str(source).startswith("/")
            self.check("SEC004", subject, sensitive_mount, "confirmed configuration", line_of(service, "volumes"))
            health = mapping(service.get("healthcheck"))
            test = health.get("test")
            if ("disable" in health and not isinstance(health["disable"], bool)) or (test is not None and not isinstance(test, (str, list))):
                self.warn("Compose healthcheck fields have unsupported value types.")
            if isinstance(test, list) and (not test or str(test[0]) not in {"CMD", "CMD-SHELL", "NONE"} or any(not isinstance(part, str) for part in test)):
                self.warn("Compose healthcheck command uses an unsupported shape.")
            disabled = health.get("disable") is True or test == ["NONE"] or test == "NONE"
            self.check("REL001", subject, not test or disabled, "confirmed configuration" if disabled else "potential risk", line_of(service, "healthcheck"))
            deploy = mapping(service.get("deploy"))
            restart = service.get("restart")
            deploy_restart = mapping(deploy.get("restart_policy"))
            active_restart = isinstance(restart, str) and restart not in {"no", ""}
            active_restart |= str(deploy_restart.get("condition", "")) in {"any", "on-failure"}
            if restart is not None and not isinstance(restart, str):
                self.warn("Compose restart policy must be a string.")
            elif restart is not None and not re.fullmatch(r"no|always|unless-stopped|on-failure(?::[0-9]+)?", restart):
                self.warn("Compose restart policy is not recognized.")
            self.check("REL002", subject, not active_restart, line=line_of(service, "restart"))
            resources = mapping(mapping(deploy.get("resources")).get("limits"))
            memory = service.get("mem_limit", resources.get("memory"))
            cpu = service.get("cpus", resources.get("cpus"))
            if any(isinstance(v, (list, dict, bool)) for v in (memory, cpu) if v is not None):
                self.warn("Compose resource bounds must be scalar quantities.")
            bounded = all(v is not None and str(v).strip().lower() not in {"0", "0.0", "", "none"} for v in (memory, cpu))
            for quantity in (memory, cpu):
                if quantity is not None and not re.fullmatch(r"[0-9]+(?:\.[0-9]+)?(?:[bkmg]b?)?", str(quantity).strip().lower()):
                    self.warn("Resource quantity is outside the supported numeric/unit subset.")
            self.check("EFF001", subject, not bounded)
            image = service.get("image")
            if image is not None:
                if not isinstance(image, str):
                    self.warn("Compose image value must be a string.")
                elif "$" not in image:
                    self.check("CFG001", subject, not is_pinned(image), "confirmed configuration", line_of(service, "image"))

    def workflow(self, data):
        self.check("SEC007", "workflow", data.get("permissions") == "write-all", "confirmed configuration", line_of(data, "permissions"))
        triggers = data.get("on", {})
        pr_target = (isinstance(triggers, dict) and "pull_request_target" in triggers) or (isinstance(triggers, list) and "pull_request_target" in triggers) or triggers == "pull_request_target"
        for name, job in data["jobs"].items():
            subject = f"job {name}"
            self.check("SEC007", subject, job.get("permissions") == "write-all", "confirmed configuration", line_of(job, "permissions"))
            if "uses" in job:
                self.warn("Reusable workflow contents are not fetched.")
            steps = job.get("steps", [])
            if not isinstance(steps, list):
                self.warn("Workflow steps must be a sequence.")
                continue
            occurrences = {}
            for step in steps:
                if not isinstance(step, dict):
                    self.warn("Workflow step must be a mapping.")
                    continue
                uses = step.get("uses", "")
                if isinstance(uses, str) and uses and not uses.startswith(("./", "docker://")):
                    action = uses.split("@", 1)[0]
                    occurrences[action] = occurrences.get(action, 0) + 1
                    self.check("CFG002", f"{subject} action {action} occurrence {occurrences[action]}",
                               not bool(re.search(r"@[a-fA-F0-9]{40}$", uses)), "confirmed configuration", line_of(step, "uses"))
                checkout_ref = mapping(step.get("with")).get("ref", "")
                risky_checkout = isinstance(uses, str) and uses.lower().startswith("actions/checkout@") and "pull_request.head" in str(checkout_ref)
                dynamic_run = "${{" in str(step.get("run", "")) and "github.event.pull_request" in str(step.get("run", ""))
                if pr_target and (risky_checkout or dynamic_run):
                    self.check("SEC008", subject, True, line=line_of(step, "uses") or line_of(step, "run"))
            if pr_target:
                self.warn("pull_request_target context requires manual trust review; repository event policies are not inspected.")


def detect_technologies(files, paths):
    evidence = []
    languages = {".py": "Python", ".js": "JavaScript", ".jsx": "JavaScript", ".ts": "TypeScript", ".tsx": "TypeScript", ".java": "Java", ".go": "Go", ".rb": "Ruby", ".php": "PHP", ".cs": "C#"}
    frameworks = {"flask": "Flask", "django": "Django", "fastapi": "FastAPI", "streamlit": "Streamlit", "express": "Express", "react": "React", "next": "Next.js"}
    for source, path in zip(files, paths):
        suffix = PurePosixPath(path).suffix.lower()
        if suffix in languages:
            evidence.append({"name": languages[suffix], "kind": "language", "confidence": "filename evidence", "path": path})
        if suffix == ".py":
            for package, display in frameworks.items():
                if re.search(r"(?m)^\s*(?:from\s+" + re.escape(package) + r"(?:\.|\s)|import\s+" + re.escape(package) + r"(?:\s|\.|$))", source.text):
                    evidence.append({"name": display, "kind": "framework", "confidence": "import statement; runtime usage not proven", "path": path})
        if source.kind in {"dockerfile", "compose", "workflow"}:
            evidence.append({"name": {"dockerfile": "Docker", "compose": "Docker Compose", "workflow": "GitHub Actions"}[source.kind], "kind": "deployment", "confidence": "configuration present", "path": path})
        if source.kind == "compose":
            parsed = parse_source(source)
            if parsed.status == "parsed":
                for service in parsed.data["services"].values():
                    image = str(service.get("image", "")).rsplit("/", 1)[-1].split(":", 1)[0]
                    database = {"postgres": "PostgreSQL", "mysql": "MySQL", "mariadb": "MariaDB", "redis": "Redis"}.get(image)
                    if database:
                        evidence.append({"name": database, "kind": "database", "confidence": "service image declaration", "path": path})
        if PurePosixPath(path).name.lower() in {"requirements.txt", "pyproject.toml", "package.json", "pipfile"}:
            for package, display in frameworks.items():
                if re.search(r"(?im)(?:^\s*|[\"'])" + re.escape(package) + r"(?:[\"'\s=<>~!\[]|$)", source.text):
                    evidence.append({"name": display, "kind": "framework", "confidence": "dependency declared; usage not proven", "path": path})
    return evidence


def analyze(intake: IntakeResult, label="Untitled project") -> dict:
    paths = canonical_paths(intake.files)
    redactor = Redactor([source.text for source in intake.files] + [source.path for source in intake.files] + [label])
    findings, checks, files, warnings = [], [], [], []
    deployment_files = 0
    for source, path in zip(intake.files, paths):
        parsed = parse_source(source)
        audit = FileAudit(path, redactor)
        files.append({"path": path, "kind": source.kind, "status": parsed.status, "message": parsed.message})
        # One finding per file/line; multiple credential patterns on one line are deduplicated.
        for line in sorted({source.text.count("\n", 0, offset) + 1 for offset, _ in credential_candidates(source.text)}):
            audit.check("SEC006", f"credential occurrence {sum(1 for f in audit.findings if f['rule_id'] == 'SEC006') + 1}", True, line=line)
        if parsed.status == "parsed" and source.kind in {"dockerfile", "compose", "workflow"}:
            deployment_files += 1
            getattr(audit, {"dockerfile": "docker", "compose": "compose", "workflow": "workflow"}[source.kind])(parsed.data)
        if source.kind == "text" and PurePosixPath(path).suffix.lower() in {".py", ".js", ".ts"}:
            match = re.search(r"(?i)\bdebug\s*=\s*true\b|[\"']DEBUG[\"']\s*\]\s*=\s*True", source.text)
            audit.check("APP001", "application debug configuration", bool(match), line=source.text.count("\n", 0, match.start()) + 1 if match else None)
        if audit.warnings:
            files[-1]["status"] = "partial"
            warnings.extend(f"{path}: {message}" for message in audit.warnings)
        if parsed.status == "incomplete":
            warnings.append(f"{path}: {parsed.message}")
        findings.extend(audit.findings)
        checks.extend(audit.checks)
        if len(checks) > 10000:
            raise InputRejected("Project rule-check budget exceeded. Submit a smaller project.")
        if len(findings) > 500:
            raise InputRejected("Project exceeds the 500-finding report budget. Submit a smaller project.")
    if intake.skipped_files:
        warnings.append("Unsupported, ignored or binary files were skipped; their content was not assessed.")
    compose_count = sum(source.kind == "compose" for source in intake.files)
    if compose_count > 1:
        warnings.append("Multiple Compose files were checked independently; override merging was not performed.")
    findings = list({finding["id"]: finding for finding in findings}.values())
    findings.sort(key=lambda f: (SEVERITIES.index(f["severity"]), f["path"], f["rule_id"], f["subject"]))
    complete = deployment_files > 0 and not any(file["status"] in {"incomplete", "partial"} for file in files) and compose_count <= 1
    result = {
        "engine_version": ENGINE_VERSION, "label": label or "Untitled project", "findings": findings,
        "checks": list({check["id"]: check for check in checks}.values()), "files": files,
        "technologies": detect_technologies(intake.files, paths), "warnings": warnings,
        "coverage": {"accepted": len(files), "skipped": intake.skipped_files,
                     "deployment_files": deployment_files, "bytes": intake.total_bytes,
                     "incomplete": sum(file["status"] in {"incomplete", "partial"} for file in files),
                     "complete": complete},
    }
    # Only input-derived strings need literal replacement. Never corrupt static enum
    # values (for example a password equal to 'high') or hashes with replacement.
    result["label"] = redactor.safe(result["label"])
    result["warnings"] = [redactor.safe(message) for message in result["warnings"]]
    for collection in (result["findings"], result["checks"], result["files"], result["technologies"]):
        for entry in collection:
            for key in ("path", "subject"):
                if key in entry:
                    entry[key] = redactor.safe(entry[key])
    return result
