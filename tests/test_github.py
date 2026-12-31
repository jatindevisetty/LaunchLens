import io
import json
import zipfile

import pytest

from launchlens import github
from launchlens.models import InputRejected


@pytest.mark.parametrize("url", [
    "http://github.com/a/b", "https://localhost/a/b", "https://github.com.evil/a/b",
    "https://github.com/a/b?token=secret", "https://user:password@github.com/a/b",
    "https://github.com/a/b/tree/main", "file:///a/b", "https://127.0.0.1/a/b",
    "https://github.com/a/..", "https://github.com/a/b#fragment",
])
def test_rejects_arbitrary_urls(url):
    with pytest.raises(InputRejected):
        github.repository_slug(url)


@pytest.mark.parametrize("url", ["https://localhost/", "https://api.github.com:443/repos/a/b", "https://api.github.com.evil/", "http://codeload.github.com/a/b", "https://codeload.github.com/a/b?x=y"])
def test_remote_destination_allowlist(url):
    with pytest.raises(InputRejected):
        github.validate_remote_url(url)


def test_public_repository_uses_validated_commit_and_same_zip_intake(monkeypatch):
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w") as archive:
        archive.writestr("repo-commit/Dockerfile", "FROM scratch\nUSER 1001")
    calls = []
    sha = "a" * 40
    def fake_download(url, maximum):
        calls.append(url)
        if "/commits/" in url:
            return json.dumps({"sha": sha}).encode()
        if "api.github.com" in url:
            return json.dumps({"private": False, "default_branch": "main"}).encode()
        return stream.getvalue()
    monkeypatch.setattr(github, "download", fake_download)
    intake, revision, slug = github.fetch_repository("https://github.com/owner/repo.git")
    assert slug == "owner/repo"
    assert revision == sha
    assert len(intake.files) == 1
    assert calls[-1] == f"https://codeload.github.com/owner/repo/zip/{sha}"


def test_rejects_redirect_and_private_or_invalid_metadata(monkeypatch):
    with pytest.raises(InputRejected, match="redirect"):
        github.NoRedirect().redirect_request(None, None, 302, "", {}, "https://localhost/")
    for content in [b"not json", b"[]", b'{"private": true}', b'{"private": false, "default_branch": ""}']:
        monkeypatch.setattr(github, "download", lambda *args: content)
        with pytest.raises(InputRejected):
            github.fetch_repository("https://github.com/a/b")


def test_stream_download_limits_and_safe_network_errors(monkeypatch):
    class Response:
        headers = {}
        def __init__(self):
            self.stream = io.BytesIO(b"CANARY_RESPONSE_SECRET")
        def __enter__(self): return self
        def __exit__(self, *args): pass
        def geturl(self): return "https://api.github.com/repos/a/b"
        def read(self, size): return self.stream.read(size)
    class Opener:
        def open(self, *args, **kwargs): return Response()
    monkeypatch.setattr(github, "build_opener", lambda *args: Opener())
    with pytest.raises(InputRejected, match="limit") as caught:
        github.download("https://api.github.com/repos/a/b", 5)
    assert "CANARY_RESPONSE_SECRET" not in str(caught.value)
