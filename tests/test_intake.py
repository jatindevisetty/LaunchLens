"""Adversarial boundaries matter: these fixtures must never reach disk or execution."""

import io
import stat
import zipfile
from dataclasses import replace

import pytest

from launchlens.intake import ingest_files, ingest_text, ingest_zip, validate_path
from launchlens.models import DEFAULT_LIMITS, InputRejected


def make_zip(entries, compression=zipfile.ZIP_STORED):
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w", compression=compression) as archive:
        for name, data in entries:
            archive.writestr(name, data)
    return stream.getvalue()


@pytest.mark.parametrize("path", [
    "../Dockerfile", "/Dockerfile", "C:/Dockerfile", "a/../b.py", "a\\b.py",
    "a//b.py", "./b.py", "NUL.txt", "aux/Dockerfile", "a:stream", "a./b.py",
    "a /b.py", "a\x00.py", "a\n.py", "a?.py", "COM¹.txt", "conin$",
])
def test_unsafe_paths_rejected(path):
    with pytest.raises(InputRejected):
        validate_path(path)


def test_accepts_known_formats_and_skips_unsupported_binary_and_vendor():
    result = ingest_zip(make_zip([
        ("demo/Dockerfile", "FROM python:3.13\n"),
        ("demo/compose.yaml", "services: {}"),
        ("demo/.github/workflows/check.yml", "on: push\njobs: {}"),
        ("demo/app.py", "print('must never execute')"),
        ("demo/image.png", b"PNG"), ("demo/node_modules/main.js", "ignored"),
        ("demo/binary.py", b"\x00"), ("demo/invalid.py", b"\xff"),
    ]))
    assert [file.kind for file in result.files] == ["dockerfile", "compose", "workflow", "text"]
    assert result.skipped_files == 4


def test_intake_does_not_execute_or_extract(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    data = make_zip([("app.py", "raise RuntimeError('must not execute')")])
    assert len(ingest_zip(data).files) == 1
    assert list(tmp_path.iterdir()) == []


def test_direct_text_and_multiple_files():
    assert ingest_text("Dockerfile", "\ufeffFROM scratch").files[0].text == "FROM scratch"
    result = ingest_files([("app.py", b"pass"), ("package.json", b"{}")])
    assert len(result.files) == 2
    assert result.total_bytes == 6


@pytest.mark.parametrize("names", [["app.py", "APP.py"], ["app.py", "app.py"]])
def test_duplicate_files_rejected(names):
    with pytest.raises(InputRejected, match="Duplicate"):
        ingest_files([(name, b"pass") for name in names])
    with pytest.warns(UserWarning) if names[0] == names[1] else _no_warning():
        data = make_zip([(name, "pass") for name in names])
    with pytest.raises(InputRejected, match="duplicate"):
        ingest_zip(data)


def _no_warning():
    from contextlib import nullcontext
    return nullcontext()


def test_zip_symlink_and_special_files_rejected():
    for mode in [stat.S_IFLNK, stat.S_IFIFO, stat.S_IFCHR]:
        member = zipfile.ZipInfo("app.py")
        member.create_system = 3
        member.external_attr = (mode | 0o777) << 16
        with pytest.raises(InputRejected, match="links and special"):
            ingest_zip(make_zip([(member, "target")]))


def test_zip_traversal_rejected_before_decoding():
    with pytest.raises(InputRejected, match="traversing"):
        ingest_zip(make_zip([("../image.png", b"anything")]))


def test_zip_entry_count_includes_directories():
    with pytest.raises(InputRejected, match="too many"):
        ingest_zip(make_zip([("folder/", ""), ("app.py", "pass")]), replace(DEFAULT_LIMITS, max_files=1))


@pytest.mark.parametrize("limit, message", [
    ({"max_input_bytes": 1}, "upload"),
    ({"max_file_bytes": 2}, "per-file"),
    ({"max_total_bytes": 2}, "uncompressed"),
])
def test_zip_size_limits(limit, message):
    with pytest.raises(InputRejected, match=message):
        ingest_zip(make_zip([("app.py", "pass")]), replace(DEFAULT_LIMITS, **limit))


def test_zip_bomb_ratio_rejected():
    with pytest.raises(InputRejected, match="compression ratio"):
        ingest_zip(make_zip([("app.py", "a" * 100_000)], zipfile.ZIP_DEFLATED))


def test_unsupported_compression_and_nested_zip():
    with pytest.raises(InputRejected, match="compression method"):
        ingest_zip(make_zip([("app.py", "pass")], zipfile.ZIP_BZIP2))
    assert ingest_zip(make_zip([("inner.zip", b"not inspected")])).skipped_files == 1


def test_encrypted_flag_rejected():
    data = bytearray(make_zip([("app.py", "pass")]))
    central = data.index(b"PK\x01\x02")
    data[central + 8] |= 1
    with pytest.raises(InputRejected, match="Encrypted"):
        ingest_zip(bytes(data))


def test_bad_crc_is_safe_error():
    data = bytearray(make_zip([("app.py", "SECRET_CANARY")]))
    position = data.index(b"SECRET_CANARY")
    data[position] ^= 1
    with pytest.raises(InputRejected) as caught:
        ingest_zip(bytes(data))
    assert "SECRET_CANARY" not in str(caught.value)


def test_embedded_nul_in_archive_path_is_rejected():
    data = make_zip([("appx.py", "pass")]).replace(b"appx.py", b"app\x00.py")
    with pytest.raises(InputRejected, match="Control characters"):
        ingest_zip(data)


def test_corrupt_deflate_is_safe_error():
    data = bytearray(make_zip([("app.py", "pass\n" * 10)], zipfile.ZIP_DEFLATED))
    # The local header is 30 bytes followed by its filename; corrupt the payload.
    data[30 + len("app.py")] = 255
    with pytest.raises(InputRejected):
        ingest_zip(bytes(data))


def test_file_limits_and_safe_error():
    for limits, entries in [
        (replace(DEFAULT_LIMITS, max_files=1), [("a.py", b"a"), ("b.py", b"b")]),
        (replace(DEFAULT_LIMITS, max_file_bytes=1), [("a.py", b"ab")]),
        (replace(DEFAULT_LIMITS, max_total_bytes=1), [("a.py", b"ab")]),
    ]:
        with pytest.raises(InputRejected):
            ingest_files(entries, limits)
    with pytest.raises(InputRejected) as caught:
        ingest_zip(b"SECRET_CANARY invalid zip")
    assert "SECRET_CANARY" not in str(caught.value)


def test_sensitive_internal_models_hide_source_in_repr():
    source = ingest_text("SECRET_CANARY.py", "SECRET_CANARY").files[0]
    assert "SECRET_CANARY" not in repr(source)
