import pytest

from app import github, llm, review
from app.chunker import Chunk
from app.errors import AppError
from app.review import Finding, Findings, RealFindings
from app.store import MemoryStore

DIFF = """diff --git a/a.sql b/a.sql
--- a/a.sql
+++ b/a.sql
@@ -10,3 +10,3 @@ some context
 SELECT 1;
--- old comment
+++ new code
 SELECT 2;
diff --git a/uv.lock b/uv.lock
--- a/uv.lock
+++ b/uv.lock
@@ -1 +1 @@
-old
+new
diff --git a/gone.py b/gone.py
--- a/gone.py
+++ /dev/null
@@ -1 +0,0 @@
-x = 1
"""


def make_finding(line, file="a.py"):
    return Finding(file=file, line=line, title="Crash", explanation="Why", fix="How")


@pytest.fixture
def store():
    store = MemoryStore()
    store.replace("o/n", [Chunk("b.py", "use", 1, 1, "use(x)")], [[1.0, 0.0]])
    return store


def fake_gemini(monkeypatch, findings, real):
    """Replace Gemini, and return a list that records each prompt."""
    prompts = []

    def generate_as(schema, prompt, find_text=None):
        prompts.append(prompt)
        if schema is Findings:
            return Findings(findings=findings)
        assert "use(x)" in find_text("use")
        return RealFindings(numbers=real)

    monkeypatch.setattr(llm, "generate_as", generate_as)
    monkeypatch.setattr(llm, "embed_query", lambda question: [1.0, 0.0])
    return prompts


def test_only_bugs_that_survive_the_double_check_are_returned(monkeypatch, store):
    monkeypatch.setattr(github, "download_repo", lambda repo: {"a.py": "x = 1\ny = 2"})
    prompts = fake_gemini(monkeypatch, [make_finding(1), make_finding(2)], real=[2, 99])

    result = review.find_bugs("o/n", "a.py", store)

    assert result.findings == [make_finding(2)]
    assert [line.text for line in result.lines] == ["x = 1", "y = 2"]
    assert "2: y = 2" in prompts[0]


def test_bugs_on_lines_that_do_not_exist_are_dropped(monkeypatch, store):
    monkeypatch.setattr(github, "download_repo", lambda repo: {"a.py": "x = 1"})
    prompts = fake_gemini(monkeypatch, [make_finding(7), make_finding(1, "z.py")], real=[1])

    assert review.find_bugs("o/n", "a.py", store).findings == []
    assert len(prompts) == 1  # With nothing left to check, Gemini isn't asked again.


def test_unknown_files_are_explained(monkeypatch, store):
    monkeypatch.setattr(github, "download_repo", lambda repo: {"a.py": "x = 1"})

    with pytest.raises(AppError) as caught:
        review.find_bugs("o/n", "missing.py", store)

    assert caught.value.status == 404


def test_pull_requests_are_reviewed(monkeypatch, store):
    monkeypatch.setattr(github, "download_diff", lambda repo, number: DIFF)
    fake_gemini(monkeypatch, [make_finding(11, "a.sql"), make_finding(1, "uv.lock")], real=[1])

    result = review.review_pull("o/n", 5, store)

    assert result.findings == [make_finding(11, "a.sql")]


def test_changes_are_numbered_like_the_new_file():
    lines = review.number_diff(DIFF)

    assert [(line.file, line.number, line.kind, line.text) for line in lines] == [
        ("a.sql", 10, "same", "SELECT 1;"),
        ("a.sql", None, "removed", "-- old comment"),
        ("a.sql", 11, "added", "++ new code"),
        ("a.sql", 12, "same", "SELECT 2;"),
        ("gone.py", None, "removed", "x = 1"),
    ]
    assert review.format_lines(lines).startswith(
        "File: a.sql\n10: SELECT 1;\nremoved: -- old comment\n11 added: ++ new code"
    )


def test_pull_requests_without_text_changes_are_explained(monkeypatch, store):
    monkeypatch.setattr(github, "download_diff", lambda repo, number: "Binary files differ")

    with pytest.raises(AppError) as caught:
        review.review_pull("o/n", 5, store)

    assert caught.value.status == 400


def test_very_large_changes_are_refused(monkeypatch, store):
    big = f"+++ b/a.py\n@@ -0,0 +1 @@\n+{'x' * review.MAX_CHARS}"
    monkeypatch.setattr(github, "download_diff", lambda repo, number: big)

    with pytest.raises(AppError) as caught:
        review.review_pull("o/n", 5, store)

    assert caught.value.status == 400


def test_repos_must_be_indexed_first():
    for check in (
        lambda: review.find_bugs("o/n", "a.py", MemoryStore()),
        lambda: review.review_pull("o/n", 5, MemoryStore()),
    ):
        with pytest.raises(AppError) as caught:
            check()
        assert caught.value.status == 404
