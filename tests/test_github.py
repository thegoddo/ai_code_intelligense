import io
import zipfile

import httpx2
import pytest

from app import github
from app.errors import AppError


def fake_github(monkeypatch, status=200, files=None):
    """Replace GitHub with a fake that returns these files as a zip."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as zipped:
        for path, content in (files or {}).items():
            zipped.writestr(f"o-n-1a2b3c/{path}", content)

    response = httpx2.Response(status, content=buffer.getvalue())
    monkeypatch.setattr(github.httpx2, "get", lambda url, **options: response)


@pytest.mark.parametrize(
    "url",
    [
        "https://github.com/o/n",
        "github.com/o/n",
        "https://github.com/o/n.git",
        "https://github.com/o/n/",
        "https://github.com/o/n/tree/main",
        "https://github.com/O/N",
    ],
)
def test_repo_links_are_understood(url):
    assert github.parse_repo_url(url) == "o/n"


@pytest.mark.parametrize("url", ["hello", "https://example.com/o/n"])
def test_other_links_are_rejected(url):
    with pytest.raises(AppError) as caught:
        github.parse_repo_url(url)

    assert caught.value.status == 400


def test_text_files_in_any_language_are_kept(monkeypatch):
    text_files = {"a.py": "x = 1", "web/b.js": "let x", "Dockerfile": "FROM x", "docs/c.md": "# Hi"}
    skipped = {"logo.png": b"\x89PNG\0", "uv.lock": "x", "big.json": "x" * 200_001}
    fake_github(monkeypatch, files=text_files | skipped)

    assert github.download_repo("o/n") == text_files


def test_unusual_characters_do_not_crash(monkeypatch):
    fake_github(monkeypatch, files={"a.py": b"name = '\xff'"})

    assert github.download_repo("o/n")["a.py"].startswith("name = ")


@pytest.mark.parametrize(("github_status", "our_status"), [(404, 404), (403, 429), (429, 429)])
def test_github_errors_are_explained(monkeypatch, github_status, our_status):
    fake_github(monkeypatch, status=github_status)

    with pytest.raises(AppError) as caught:
        github.download_repo("o/n")

    assert caught.value.status == our_status


def test_repo_without_text_is_rejected(monkeypatch):
    fake_github(monkeypatch, files={"logo.png": b"\x89PNG\0"})

    with pytest.raises(AppError) as caught:
        github.download_repo("o/n")

    assert caught.value.status == 400


def test_changes_in_a_pull_request_are_downloaded(monkeypatch):
    response = httpx2.Response(200, text="+x = 1", headers={"content-type": "text/plain"})
    urls = []
    monkeypatch.setattr(github.httpx2, "get", lambda url, **options: urls.append(url) or response)

    assert github.download_diff("o/n", 5) == "+x = 1"
    assert urls == ["https://github.com/o/n/pull/5.diff"]


def test_issue_numbers_are_not_pull_requests(monkeypatch):
    # GitHub redirects these to the issue's web page.
    response = httpx2.Response(200, html="<html>")
    monkeypatch.setattr(github.httpx2, "get", lambda url, **options: response)

    with pytest.raises(AppError) as caught:
        github.download_diff("o/n", 5)

    assert caught.value.status == 404
