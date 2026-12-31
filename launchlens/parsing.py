"""Conservative static parsing; never return raw parser exceptions to the UI."""

import re

import yaml
from yaml.events import AliasEvent
from yaml.nodes import MappingNode, ScalarNode

from launchlens.models import DEFAULT_LIMITS, InputRejected, Instruction, Limits, ParsedFile, SourceFile


class LocatedMap(dict):
    """Internal YAML mapping with one-based key locations, never source excerpts."""

    def __init__(self):
        super().__init__()
        self.lines = {}


class BoundedSafeLoader(yaml.SafeLoader):
    """Reject graph features and bound construction before building Python objects."""

    # Avoid YAML 1.1 interpreting GitHub's `on` key as True.
    yaml_implicit_resolvers = {
        key: [(tag, regex) for tag, regex in rules if tag != "tag:yaml.org,2002:bool"]
        for key, rules in yaml.SafeLoader.yaml_implicit_resolvers.items()
    }

    def __init__(self, stream: str, limits: Limits):
        self.limits = limits
        self.nodes_seen = 0
        self.depth = 0
        super().__init__(stream)

    def compose_node(self, parent, index):
        event = self.peek_event()
        if isinstance(event, AliasEvent) or getattr(event, "anchor", None):
            raise InputRejected("YAML aliases and anchors are unsupported.")
        self.nodes_seen += 1
        self.depth += 1
        try:
            if self.nodes_seen > self.limits.max_yaml_nodes or self.depth > self.limits.max_yaml_depth:
                raise InputRejected("YAML structure exceeds the safety limits.")
            return super().compose_node(parent, index)
        finally:
            self.depth -= 1

    def construct_mapping(self, node, deep=False):
        if not isinstance(node, MappingNode):
            raise InputRejected("Invalid YAML mapping.")
        seen = set()
        for key_node, _ in node.value:
            if not isinstance(key_node, ScalarNode) or key_node.tag != "tag:yaml.org,2002:str":
                raise InputRejected("YAML mapping keys must be strings.")
            key = self.construct_object(key_node, deep=deep)
            if key in seen:
                raise InputRejected("Duplicate YAML mapping keys are unsupported.")
            seen.add(key)
        return super().construct_mapping(node, deep=deep)

    def construct_located_map(self, node):
        result = LocatedMap()
        yield result
        result.update(self.construct_mapping(node))
        result.lines = {key.value: key.start_mark.line + 1 for key, _ in node.value}


BoundedSafeLoader.add_implicit_resolver(
    "tag:yaml.org,2002:bool", re.compile(r"^(?:true|false|True|False|TRUE|FALSE)$"), list("tTfF")
)
BoundedSafeLoader.add_constructor("tag:yaml.org,2002:map", BoundedSafeLoader.construct_located_map)


def parse_yaml(text: str, limits: Limits = DEFAULT_LIMITS) -> dict:
    if len(text.encode("utf-8")) > limits.max_file_bytes:
        raise InputRejected("YAML exceeds the per-file size limit.")
    loader = None
    try:
        loader = BoundedSafeLoader(text, limits)
        value = loader.get_single_data()
        if not isinstance(value, dict):
            raise InputRejected("YAML must contain one top-level mapping.")
        return value
    except InputRejected:
        raise
    except (yaml.YAMLError, ValueError, TypeError, RecursionError, OverflowError):
        raise InputRejected("YAML is malformed or uses unsupported syntax.") from None
    finally:
        if loader is not None:
            loader.dispose()


_INSTRUCTIONS = {
    "FROM", "RUN", "CMD", "LABEL", "MAINTAINER", "EXPOSE", "ENV", "ADD", "COPY",
    "ENTRYPOINT", "VOLUME", "USER", "WORKDIR", "ARG", "ONBUILD", "STOPSIGNAL",
    "HEALTHCHECK", "SHELL",
}


def parse_dockerfile(text: str, limits: Limits = DEFAULT_LIMITS) -> tuple[Instruction, ...]:
    if len(text.encode("utf-8")) > limits.max_file_bytes:
        raise InputRejected("Dockerfile exceeds the per-file size limit.")
    instructions = []
    pending = ""
    start = 0
    for number, raw_line in enumerate(text.splitlines(), 1):
        line = raw_line.strip()
        if not line or line.startswith("#"):
            directive = re.match(r"#\s*escape\s*=\s*(.*)$", line, re.IGNORECASE)
            if directive and directive.group(1).strip() != "\\":
                raise InputRejected("Custom Dockerfile escape directives are unsupported.")
            continue
        if "<<" in line:
            raise InputRejected("Dockerfile heredocs are unsupported; parsing is incomplete.")
        if not pending:
            start = number
        if line.endswith("\\"):
            pending += line[:-1] + " "
            continue
        statement = pending + line
        pending = ""
        fields = statement.split(None, 1)
        keyword = fields[0].upper()
        if keyword not in _INSTRUCTIONS or len(fields) != 2:
            raise InputRejected("Dockerfile has an unsupported or malformed instruction.")
        instructions.append(Instruction(keyword, fields[1], start))
    if pending:
        raise InputRejected("Dockerfile ends with an unfinished continuation.")
    if not instructions or not any(item.keyword == "FROM" for item in instructions):
        raise InputRejected("Dockerfile needs at least one FROM instruction.")
    # ARG may precede the first FROM, other runtime instructions cannot.
    for instruction in instructions:
        if instruction.keyword == "FROM":
            break
        if instruction.keyword != "ARG":
            raise InputRejected("Dockerfile instruction appears before the first FROM.")
    return tuple(instructions)


def parse_source(source: SourceFile, limits: Limits = DEFAULT_LIMITS) -> ParsedFile:
    try:
        if source.kind == "dockerfile":
            return ParsedFile(source, "parsed", "Instructions parsed; build semantics are not validated.", parse_dockerfile(source.text, limits))
        if source.kind in {"compose", "workflow", "yaml"}:
            data = parse_yaml(source.text, limits)
            required = {"compose": "services", "workflow": "jobs"}.get(source.kind)
            if required and (not isinstance(data.get(required), dict) or not data[required]):
                raise InputRejected("Configuration requires a nonempty services/jobs mapping.")
            if required and any(not isinstance(value, dict) for value in data[required].values()):
                raise InputRejected("Each service/job must be a mapping.")
            return ParsedFile(source, "parsed", "YAML structure parsed; full schema and semantics are not validated.", data)
        return ParsedFile(source, "unanalysed", "No deployment parser for this text; only supported credential/debug patterns and technology evidence apply.")
    except InputRejected as error:
        return ParsedFile(source, "incomplete", str(error))
