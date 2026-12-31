"""Bounded text intake. ZIP members are never extracted to the filesystem."""

import io
import stat
import zipfile
import zlib
from pathlib import PurePosixPath

from launchlens.models import DEFAULT_LIMITS, InputRejected, IntakeResult, Limits, SourceFile

_IGNORED = {".git", ".venv", "venv", "node_modules", "vendor", "__pycache__", "dist", "build"}
_RESERVED = {"con", "prn", "aux", "nul", "conin$", "conout$"} | {
    f"{prefix}{number}" for prefix in ("com", "lpt") for number in "123456789¹²³"
}
_EXTENSIONS = {".py", ".js", ".jsx", ".ts", ".tsx", ".java", ".go", ".rb", ".php", ".cs", ".json", ".toml", ".yaml", ".yml", ".env", ".txt"}


def validate_path(name: str) -> str:
    """Reject Windows/POSIX ambiguity even though paths are never written."""
    if not name or len(name) > 240 or "\\" in name or ":" in name:
        raise InputRejected("Unsafe or overlong input path.")
    if any(ord(character) < 32 or ord(character) == 127 for character in name):
        raise InputRejected("Control characters are not allowed in input paths.")
    if name.startswith("/"):
        raise InputRejected("Absolute input paths are not allowed.")
    parts = name.split("/")
    if any(part in {"", ".", ".."} or part.endswith((".", " ")) for part in parts):
        raise InputRejected("Ambiguous or traversing input path.")
    for part in parts:
        if any(character in part for character in '<>"|?*'):
            raise InputRejected("Invalid characters in input path.")
        if part.split(".", 1)[0].casefold() in _RESERVED:
            raise InputRejected("Reserved Windows device name in input path.")
    return "/".join(parts)


def classify(path: str) -> str | None:
    parts = PurePosixPath(path).parts
    if any(part.casefold() in _IGNORED for part in parts[:-1]):
        return None
    name = parts[-1].casefold()
    if name == "dockerfile" or name.startswith("dockerfile.") or name.endswith(".dockerfile"):
        return "dockerfile"
    if name in {"docker-compose.yml", "docker-compose.yaml", "compose.yml", "compose.yaml"}:
        return "compose"
    if len(parts) >= 3 and tuple(p.casefold() for p in parts[-3:-1]) == (".github", "workflows") and PurePosixPath(name).suffix in {".yml", ".yaml"}:
        return "workflow"
    if PurePosixPath(name).suffix in {".yml", ".yaml"}:
        return "yaml"
    if name in {".env", "requirements.txt", "pipfile", "gemfile", "procfile", ".dockerignore"} or name.startswith(".env.") or PurePosixPath(name).suffix in _EXTENSIONS:
        return "text"
    return None


def _decode(path: str, content: bytes) -> SourceFile | None:
    kind = classify(path)
    if kind is None or b"\x00" in content:
        return None
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError:
        return None
    return SourceFile(path, kind, text)


def ingest_files(entries: list[tuple[str, bytes]], limits: Limits = DEFAULT_LIMITS) -> IntakeResult:
    if len(entries) > limits.max_files:
        raise InputRejected("Too many input files.")
    total = 0
    seen: set[str] = set()
    files = []
    skipped = 0
    for name, content in entries:
        path = validate_path(name)
        identity = path.casefold()
        if identity in seen:
            raise InputRejected("Duplicate or case-colliding input paths.")
        seen.add(identity)
        if len(content) > limits.max_file_bytes:
            raise InputRejected("An input file exceeds the per-file size limit.")
        total += len(content)
        if total > min(limits.max_input_bytes, limits.max_total_bytes):
            raise InputRejected("Combined input exceeds the size limit.")
        source = _decode(path, content)
        if source is None:
            skipped += 1
        else:
            files.append(source)
    return IntakeResult(tuple(files), skipped, total)


def ingest_text(filename: str, text: str, limits: Limits = DEFAULT_LIMITS) -> IntakeResult:
    return ingest_files([(filename, text.encode("utf-8"))], limits)


def ingest_zip(content: bytes, limits: Limits = DEFAULT_LIMITS) -> IntakeResult:
    if len(content) > limits.max_input_bytes:
        raise InputRejected("ZIP exceeds the upload size limit.")
    try:
        return _read_zip(content, limits)
    except InputRejected:
        raise
    except (zipfile.BadZipFile, zipfile.LargeZipFile, RuntimeError, NotImplementedError, OSError, ValueError, EOFError, zlib.error):
        raise InputRejected("ZIP is invalid, corrupt, encrypted or unsupported.") from None


def _read_zip(content: bytes, limits: Limits) -> IntakeResult:
    with zipfile.ZipFile(io.BytesIO(content)) as archive:
        members = archive.infolist()
        if len(members) > limits.max_files:
            raise InputRejected("ZIP contains too many entries.")
        seen: set[str] = set()
        total = 0
        # Validate the entire metadata set before decompressing any member.
        for member in members:
            # orig_filename exposes embedded NULs that ZipInfo.filename truncates.
            original = member.orig_filename
            path = validate_path(original[:-1] if member.is_dir() else original)
            if path.casefold() in seen:
                raise InputRejected("ZIP contains duplicate or case-colliding paths.")
            seen.add(path.casefold())
            mode = member.external_attr >> 16
            file_type = stat.S_IFMT(mode)
            expected_type = stat.S_IFDIR if member.is_dir() else stat.S_IFREG
            if file_type not in {0, expected_type}:
                raise InputRejected("ZIP links and special files are not allowed.")
            if member.flag_bits & 1:
                raise InputRejected("Encrypted ZIP entries are not supported.")
            if member.compress_type not in {zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED}:
                raise InputRejected("ZIP compression method is unsupported.")
            if member.file_size > limits.max_file_bytes:
                raise InputRejected("A ZIP entry exceeds the per-file size limit.")
            total += member.file_size
            if total > limits.max_total_bytes:
                raise InputRejected("ZIP exceeds the uncompressed size limit.")
            if member.file_size / max(member.compress_size, 1) > limits.max_compression_ratio:
                raise InputRejected("ZIP compression ratio exceeds the safety limit.")
        files = []
        skipped = 0
        for member in members:
            if member.is_dir():
                continue
            if classify(member.filename) is None:
                skipped += 1
                continue
            with archive.open(member) as stream:
                data = stream.read(limits.max_file_bytes + 1)
            if len(data) > limits.max_file_bytes or len(data) != member.file_size:
                raise InputRejected("ZIP entry size did not match validated metadata.")
            source = _decode(member.filename, data)
            if source is None:
                skipped += 1
            else:
                files.append(source)
        return IntakeResult(tuple(files), skipped, total)
