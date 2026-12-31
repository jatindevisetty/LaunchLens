"""One output boundary: detected secret values never leave the analysis core."""

import re
from itertools import islice

from launchlens.models import InputRejected

# Candidate credential literals, not proof that a value is an active credential.
ASSIGNMENT = re.compile(
    r'''(?im)["']?\b([\w.-]{0,128}(?:password|passwd|secret|api[_-]?key|access[_-]?token|auth[_-]?token|private[_-]?key)[\w.-]{0,128})["']?\s*[:=]\s*(?:["']([^"'\r\n]+)["']|([^\s,#}\]\r\n]+))'''
)
TOKEN = re.compile(r"(?:AKIA[0-9A-Z]{16}|gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|sk-[A-Za-z0-9_-]{24,})")
PRIVATE_KEY = re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----[\s\S]*?-----END (?:RSA |EC |OPENSSH )?PRIVATE KEY-----")
DOCKER_SECRET = re.compile(r"(?im)^\s*(?:ENV|ARG)\s+[\w.-]{0,128}(?:password|passwd|secret|api[_-]?key|access[_-]?token)[\w.-]{0,128}\s+([^\r\n]+)")


def is_literal(value: str) -> bool:
    lower = value.strip().lower()
    return bool(lower) and not (
        lower.startswith(("$", "{{", "<", "os.environ", "os.getenv", "process.env", "getenv("))
        or lower in {"null", "none", "false", "true", "***", "redacted"}
    )


def credential_candidates(text: str):
    for match in ASSIGNMENT.finditer(text):
        value = match.group(2) or match.group(3)
        if is_literal(value):
            yield match.start(), value
    for pattern in (TOKEN, PRIVATE_KEY):
        for match in pattern.finditer(text):
            yield match.start(), match.group(0)
    for match in DOCKER_SECRET.finditer(text):
        if is_literal(match.group(1)):
            yield match.start(), match.group(1).strip().strip("\"'")


class Redactor:
    def __init__(self, texts=()):
        candidates = list(islice((value for text in texts for _, value in credential_candidates(text)), 1001))
        if len(candidates) > 1000:
            raise InputRejected("Too many credential-like literals for a bounded scan. Submit a smaller project.")
        if sum(map(len, candidates)) > 256 * 1024 or any(len(value) > 8192 for value in candidates):
            raise InputRejected("Credential-like content exceeds the safe analysis budget. Submit a smaller project.")
        self.values = sorted(set(candidates), key=len, reverse=True)
        self.pattern = re.compile("|".join(re.escape(value) for value in self.values)) if self.values else None

    def safe(self, value: str) -> str:
        result = str(value)
        if self.pattern is not None:
            result = self.pattern.sub("[REDACTED]", result)
        result = PRIVATE_KEY.sub("[REDACTED]", result)
        result = TOKEN.sub("[REDACTED]", result)
        result = ASSIGNMENT.sub(lambda m: m.group(1) + "=[REDACTED]", result)
        result = "".join(c for c in result if c.isprintable() or c in "\n\t")
        return result[:2000]

    def tree(self, value):
        if isinstance(value, str):
            return self.safe(value)
        if isinstance(value, dict):
            return {self.safe(str(key)): self.tree(item) for key, item in value.items()}
        if isinstance(value, (list, tuple)):
            return [self.tree(item) for item in value]
        return value
