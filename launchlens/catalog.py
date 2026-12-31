"""Versioned explanations and generic, reviewed remediation examples."""

from dataclasses import dataclass


DOCKER = "https://docs.docker.com/reference/dockerfile/"
COMPOSE = "https://docs.docker.com/reference/compose-file/services/"
ACTIONS = "https://docs.github.com/en/actions/security-for-github-actions/security-guides/security-hardening-for-github-actions"


@dataclass(frozen=True)
class Rule:
    title: str
    category: str
    severity: str
    explanation: str
    impact: str
    remediation: str
    snippet: str
    reference: str
    version: str = "1"


RULES = {
    "SEC001": Rule("Container explicitly runs as root", "security", "high",
        "The runtime configuration explicitly selects UID 0 or root.",
        "A compromised process has more privileges inside the container.",
        "Create a dedicated user, grant only necessary file access and select that user. Verify compatibility.",
        "# Dockerfile example, after creating the user\nUSER 10001:10001\n# Compose alternative\n# user: '10001:10001'", DOCKER),
    "SEC002": Rule("Runtime user is not declared", "security", "medium",
        "No explicit non-root user was found in the final stage or service configuration. The image may supply one.",
        "Inherited defaults may grant unnecessary privileges; this is a potential risk, not proof of root execution.",
        "Inspect the base image runtime user and explicitly set a compatible non-root user where needed.",
        "# After creating the user and setting file permissions\nUSER 10001:10001", DOCKER),
    "SEC003": Rule("Privileged container enabled", "security", "high",
        "The Compose service sets privileged to true.", "Privileged containers weaken isolation from the host.",
        "Remove privileged mode. Add only individually justified capabilities or device access.",
        "privileged: false\ncap_drop:\n  - ALL", COMPOSE),
    "SEC004": Rule("Sensitive host mount", "security", "critical",
        "A bind mount exposes the Docker socket or host root filesystem.",
        "The application may gain control of the host or access sensitive host data; read-only does not make the Docker socket safe.",
        "Remove the host root/socket mount and use a narrowly scoped named volume for application data.",
        "volumes:\n  - app_data:/app/data\n# Define app_data under top-level volumes.", COMPOSE),
    "SEC005": Rule("Host network mode enabled", "security", "medium",
        "The Compose service requests the host network namespace.", "Host networking reduces network isolation.",
        "Use the default Compose network and explicitly publish only required ports.",
        "ports:\n  - '127.0.0.1:8000:8000'\n# Remove network_mode: host.", COMPOSE),
    "SEC006": Rule("Potential hardcoded credential", "security", "high",
        "A credential-like literal or private-key marker was detected. Its value is intentionally withheld.",
        "A real committed credential could be disclosed. Pattern matching cannot establish whether it is valid.",
        "Review locally; if real, revoke/rotate the credential and remove it from source and repository history. Use runtime secrets.",
        "# Compose environment example; provision securely outside the repository\nenvironment:\n  API_TOKEN: ${API_TOKEN:?Set at runtime}", ACTIONS),
    "SEC007": Rule("Workflow grants broad write permissions", "security", "high",
        "A workflow or job declares permissions: write-all.", "Compromised actions could write to more repository resources than necessary.",
        "Default to read permissions and grant individual write scopes only to jobs that require them.",
        "permissions:\n  contents: read", ACTIONS),
    "SEC008": Rule("Privileged pull-request workflow needs review", "security", "high",
        "pull_request_target is combined with a PR-head checkout or dynamic shell expression.",
        "Running untrusted pull-request content in this context can expose privileged tokens or secrets; platform controls are not evaluated.",
        "Use pull_request for untrusted builds and keep privileged automation separate. Do not execute PR-head content with privileged access.",
        "on: pull_request\npermissions:\n  contents: read", ACTIONS),
    "REL001": Rule("Health check is missing or disabled", "reliability", "medium",
        "No active local runtime health check was found. The base image may provide a check.",
        "Orchestration may not detect an unhealthy process. Missing checks can be intentional for batch jobs.",
        "For a long-running service, add a check that reflects actual readiness. Adjust port/path to the application.",
        'HEALTHCHECK --interval=30s --timeout=3s CMD \\\n  python -c "import urllib.request as u; \\\n  u.urlopen(\'http://127.0.0.1:8000/health\', timeout=2)"', DOCKER),
    "REL002": Rule("Restart policy is absent or disabled", "reliability", "medium",
        "No active service restart policy was found in Compose or deploy.restart_policy.",
        "A crashed long-running service may remain down. One-shot jobs may intentionally have no restart.",
        "For a persistent service, choose an appropriate restart policy and test failure handling.",
        "restart: unless-stopped", COMPOSE),
    "EFF001": Rule("CPU or memory bounds are missing", "efficiency", "medium",
        "The service does not declare both CPU and memory limits through supported local keys.",
        "Unbounded resource consumption can affect neighbouring workloads; this does not measure actual usage or cost.",
        "Set workload-appropriate CPU and memory limits, then validate under load. These numbers are examples only.",
        "cpus: 0.5\nmem_limit: 256m", COMPOSE),
    "CFG001": Rule("Image reference is mutable", "configuration", "low",
        "The image reference is not pinned by a SHA-256 digest. Version tags are mutable too.",
        "A later build or pull may use different image contents.",
        "Resolve a trusted image digest outside LaunchLens and pin it. Review updates deliberately.",
        "# Replace DIGEST with the verified 64-character image digest\nFROM python:3.13-slim@sha256:DIGEST", DOCKER),
    "CFG002": Rule("Third-party action is not pinned to a commit", "configuration", "medium",
        "A remote action uses a tag/branch instead of a full 40-character commit SHA.",
        "Upstream tags can change the code executed by a future workflow run.",
        "Pin the action to a reviewed full commit SHA and track upstream security updates.",
        "# Replace REVIEWED_COMMIT_SHA with the full 40-character SHA\nuses: actions/checkout@REVIEWED_COMMIT_SHA", ACTIONS),
    "APP001": Rule("Potential debug mode in application code", "configuration", "medium",
        "A source-text pattern enables debug mode. The active production code path is not established.",
        "Development error details may expose application internals if this setting reaches production.",
        "Disable debug mode for deployment and configure the framework's recommended production server.",
        "# Flask configuration example\napp.config['DEBUG'] = False", "https://flask.palletsprojects.com/en/stable/deploying/"),
}
