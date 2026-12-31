"""Internal contracts. SourceFile content is sensitive and must not be displayed."""

from dataclasses import dataclass, field


class InputRejected(ValueError):
    """A safe, source-free validation message suitable for the interface."""


@dataclass(frozen=True)
class Limits:
    max_input_bytes: int = 10 * 1024 * 1024
    max_files: int = 200
    max_file_bytes: int = 512 * 1024
    max_total_bytes: int = 20 * 1024 * 1024
    max_compression_ratio: int = 100
    max_yaml_nodes: int = 5000
    max_yaml_depth: int = 40


DEFAULT_LIMITS = Limits()


@dataclass(frozen=True)
class SourceFile:
    path: str = field(repr=False)
    kind: str
    text: str = field(repr=False)


@dataclass(frozen=True)
class IntakeResult:
    files: tuple[SourceFile, ...]
    skipped_files: int
    total_bytes: int


@dataclass(frozen=True)
class Instruction:
    keyword: str
    argument: str = field(repr=False)
    line: int


@dataclass(frozen=True)
class ParsedFile:
    source: SourceFile = field(repr=False)
    status: str
    message: str
    # Both the original text and parsed data can contain credentials.
    data: object = field(default=None, repr=False)
