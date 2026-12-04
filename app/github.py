import io
import re
import zipfile

import httpx2

from app.errors import AppError

MAX_FILE_BYTES = 200_000


def parse_repo_url(url: str) -> str:
    """Turn a GitHub link into "owner/name"."""
    match = re.match(r"(?:https?://)?(?:www\.)?github\.com/([\w.-]+)/([\w.-]+)", url.strip(), re.I)
    if not match:
        raise AppError("That isn't a GitHub repo link. Try https://github.com/owner/name", 400)

    owner, name = match.groups()
    return f"{owner}/{name.removesuffix('.git')}".lower()


def download_repo(repo: str) -> dict[str, str]:
    """Download a public repo and return its text files as {path: text}."""
    response = fetch(f"https://github.com/{repo}/archive/HEAD.zip", repo)
    files = read_files(response.content)
    if not files:
        raise AppError(f"{repo} has no text files.", 400)
    return files


def download_diff(repo: str, number: int) -> str:
    """Download the changes in a public pull request."""
    name = f"Pull request {number} in {repo}"
    response = fetch(f"https://github.com/{repo}/pull/{number}.diff", name)
    # For an issue number, GitHub sends the issue's web page instead.
    if not response.headers.get("content-type", "").startswith("text/plain"):
        raise AppError(f"{name} wasn't found.", 404)
    return response.text


def fetch(url: str, name: str) -> httpx2.Response:
    try:
        response = httpx2.get(url, follow_redirects=True, timeout=30)
    except httpx2.TransportError:
        raise AppError("Couldn't reach GitHub. Check your connection and try again.", 504)

    if response.status_code == 404:
        raise AppError(f"{name} wasn't found. It may be private or misspelled.", 404)
    if response.status_code in (403, 429):
        raise AppError("GitHub is limiting downloads right now. Try again later.", 429)
    if not response.is_success:
        raise AppError(f"GitHub returned an error ({response.status_code}).", 502)
    return response


def read_files(archive: bytes) -> dict[str, str]:
    files = {}
    with zipfile.ZipFile(io.BytesIO(archive)) as zipped:
        for entry in zipped.infolist():
            # GitHub puts everything in one top folder, such as "owner-name-1a2b3c/".
            path = entry.filename.partition("/")[2]
            if entry.is_dir() or entry.file_size > MAX_FILE_BYTES or is_lock_file(path):
                continue

            content = zipped.read(entry)
            is_binary = b"\0" in content  # Images and programs contain zero bytes; text doesn't.
            if not is_binary:
                files[path] = content.decode("utf-8-sig", errors="replace")
    return files


def is_lock_file(path: str) -> bool:
    return path.endswith((".lock", "package-lock.json", "pnpm-lock.yaml", "go.sum"))
