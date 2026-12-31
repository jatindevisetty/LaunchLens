from dataclasses import replace

import pytest

from launchlens.intake import ingest_text
from launchlens.models import DEFAULT_LIMITS, InputRejected
from launchlens.parsing import parse_dockerfile, parse_source, parse_yaml


def test_workflow_on_is_preserved_and_boolean_values_work():
    data = parse_yaml("on: push\npermissions: read-all\nflag: true\nother: false")
    assert data["on"] == "push"
    assert data["flag"] is True
    assert data["other"] is False


@pytest.mark.parametrize("text", [
    "thing: &anchor abc\ncopy: *anchor", "thing: *missing", "thing: 1\nthing: 2",
    "1: abc", "true: abc", "[one, two]", "---\na: b\n---\nc: d", "",
    "thing: !!python/object/apply:os.system ['echo MUST_NOT_RUN']",
    "thing: [unfinished SECRET_CANARY", "thing: \x01SECRET_CANARY",
    "? [one, two]\n: value", "a: {<<: {b: 1}}",
])
def test_rejects_unsafe_or_unsupported_yaml_without_source_leak(text):
    with pytest.raises(InputRejected) as caught:
        parse_yaml(text)
    assert "SECRET_CANARY" not in str(caught.value)


def test_yaml_limits():
    for text, limits in [
        ("a: {b: {c: value}}", replace(DEFAULT_LIMITS, max_yaml_depth=3)),
        ("a: one\nb: two", replace(DEFAULT_LIMITS, max_yaml_nodes=3)),
        ("a: value", replace(DEFAULT_LIMITS, max_file_bytes=3)),
    ]:
        with pytest.raises(InputRejected):
            parse_yaml(text, limits)


def test_dockerfile_continuations_lines_and_multiple_stages():
    text = "\n".join([
        "# comment", "ARG PY=3.13", "FROM python:${PY} AS build",
        "RUN echo hello " + chr(92), "  && echo world", "FROM scratch",
        "COPY --from=build /app /app", "",
    ])
    instructions = parse_dockerfile(text)
    assert [item.keyword for item in instructions] == ["ARG", "FROM", "RUN", "FROM", "COPY"]
    assert instructions[2].line == 4
    assert "&& echo world" in instructions[2].argument


@pytest.mark.parametrize("text", [
    "", "RUN echo before FROM", "FROM scratch\nRUN echo \\", "FROM scratch\nUNKNOWN value",
    "FROM scratch\nRUN <<EOF\necho hello\nEOF", "# escape=`\nFROM scratch",
    "# escape = `\nFROM scratch",
    "USER root\nFROM scratch", "FROM", "SECRET_CANARY abc",
])
def test_dockerfile_incomplete_syntax_is_safe(text):
    with pytest.raises(InputRejected) as caught:
        parse_dockerfile(text)
    assert "SECRET_CANARY" not in str(caught.value)


@pytest.mark.parametrize("filename, text, status", [
    ("compose.yaml", "services: {web: {image: nginx}}", "parsed"),
    ("compose.yaml", "services: []", "incomplete"),
    ("compose.yaml", "services: {web: null}", "incomplete"),
    (".github/workflows/test.yml", "on: push\njobs: {test: {runs-on: ubuntu-latest}}", "parsed"),
    (".github/workflows/test.yml", "on: push", "incomplete"),
    ("app.py", "raise RuntimeError('never execute')", "unanalysed"),
    ("other.yaml", "hello: world", "parsed"),
])
def test_parse_source_status_is_honest(filename, text, status):
    source = ingest_text(filename, text).files[0]
    assert parse_source(source).status == status


def test_parsed_data_never_appears_in_repr():
    source = ingest_text("Dockerfile", "FROM scratch\nENV PASSWORD=SECRET_CANARY").files[0]
    result = parse_source(source)
    assert "SECRET_CANARY" not in repr(result)
    assert "SECRET_CANARY" not in repr(result.data)
