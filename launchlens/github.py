"""Public GitHub default-branch intake with fixed hosts and bounded downloads."""

import json
import re
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener

from launchlens.intake import ingest_zip
from launchlens.models import DEFAULT_LIMITS, InputRejected

API = "api.github.com"
ARCHIVE = "codeload.github.com"


def repository_slug(url):
    match = re.fullmatch(r"https://github\.com/([A-Za-z0-9](?:[A-Za-z0-9-]{0,38}))/([A-Za-z0-9_.-]{1,100})/?", url.strip())
    if not match:
        raise InputRejected("Use a public repository URL: https://github.com/owner/repository (no branch, query, credentials or fragment).")
    owner, repository = match.groups()
    if repository.endswith(".git"):
        repository = repository[:-4]
    if not repository or repository in {".", ".."}:
        raise InputRejected("Invalid GitHub repository name.")
    return f"{owner}/{repository}"


def validate_remote_url(url):
    parsed = urlsplit(url)
    if parsed.scheme != "https" or parsed.netloc not in {API, ARCHIVE} or parsed.username or parsed.password:
        raise InputRejected("Repository download destination was rejected.")
    if parsed.query or parsed.fragment:
        raise InputRejected("Unexpected repository download parameters.")


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise InputRejected("Repository redirect was rejected. Use the repository's canonical URL.")


def download(url, max_bytes):
    validate_remote_url(url)
    opener = build_opener(ProxyHandler({}), NoRedirect())
    request = Request(url, headers={"User-Agent": "LaunchLens-local-auditor/1.0", "Accept": "application/vnd.github+json" if urlsplit(url).netloc == API else "application/zip", "Accept-Encoding": "identity"})
    try:
        deadline = time.monotonic() + 30
        with opener.open(request, timeout=10) as response:
            validate_remote_url(response.geturl())
            length = response.headers.get("Content-Length")
            if length and (not length.isdigit() or int(length) > max_bytes):
                raise InputRejected("Repository response exceeds the download limit.")
            chunks = []
            size = 0
            while True:
                if time.monotonic() > deadline:
                    raise InputRejected("Repository download timed out.")
                chunk = response.read(min(65536, max_bytes + 1 - size))
                if not chunk:
                    break
                size += len(chunk)
                if size > max_bytes:
                    raise InputRejected("Repository response exceeds the download limit.")
                chunks.append(chunk)
            return b"".join(chunks)
    except InputRejected:
        raise
    except HTTPError as error:
        if error.code in {403, 429}:
            raise InputRejected("GitHub rate limit or access restriction. Try later or upload a ZIP; no token is required.") from None
        if error.code == 404:
            raise InputRejected("Public repository/default branch not found. Private repositories are unsupported.") from None
        raise InputRejected("GitHub could not provide this repository. Try a ZIP upload.") from None
    except (URLError, OSError, ValueError):
        raise InputRejected("Could not reach GitHub within the download limits. Check connectivity or use a ZIP.") from None


def _json(url):
    try:
        result = json.loads(download(url, 256 * 1024))
        if not isinstance(result, dict):
            raise ValueError
        return result
    except (ValueError, UnicodeError):
        raise InputRejected("GitHub returned unexpected repository metadata.") from None


def fetch_repository(url):
    slug = repository_slug(url)
    metadata = _json(f"https://{API}/repos/{slug}")
    if metadata.get("private") is not False:
        raise InputRejected("Only public unauthenticated repositories are supported.")
    branch = metadata.get("default_branch")
    if not isinstance(branch, str) or not branch:
        raise InputRejected("Repository has no supported default branch.")
    # GitHub's commit endpoint accepts default-branch names as encoded path segments.
    from urllib.parse import quote
    commit = _json(f"https://{API}/repos/{slug}/commits/{quote(branch, safe='')}")
    sha = commit.get("sha")
    if not isinstance(sha, str) or not re.fullmatch(r"[a-f0-9]{40}", sha):
        raise InputRejected("GitHub returned an invalid commit identity.")
    content = download(f"https://{ARCHIVE}/{slug}/zip/{sha}", DEFAULT_LIMITS.max_input_bytes)
    return ingest_zip(content), sha, slug
