import pytest

from app.chunker import Chunk
from app.review import Finding
from evals.run import find_rank
from evals.run_bugs import read_sample, score


def make_chunk(name, text=""):
    return Chunk(file="a.py", name=name, start_line=1, end_line=2, text=text)


@pytest.mark.parametrize(
    ("names", "rank"), [(["other", "add"], 2), (["other"], None), ([], None)]
)
def test_rank_is_the_position_of_the_right_chunk(names, rank):
    chunks = [make_chunk(name) for name in names]

    assert find_rank({"file": "a.py", "name": "add"}, chunks) == rank
    assert find_rank({"file": "b.py", "name": "add"}, chunks) is None


def test_rank_can_require_some_text():
    chunks = [make_chunk("add", "..."), make_chunk("add", "return a + b")]

    assert find_rank({"file": "a.py", "name": "add", "text": "a + b"}, chunks) == 2


def test_planted_bugs_are_hidden_from_gemini():
    assert read_sample("x = 1\ny = 2  # BUG\n") == ("x = 1\ny = 2\n", 2)
    assert read_sample("let x; // BUG") == ("let x;", 1)
    assert read_sample("x = 1") == ("x = 1", None)


@pytest.mark.parametrize(
    ("lines", "bug_line", "result"),
    [([5], 5, (True, 0)), ([6, 20], 5, (True, 1)), ([20], 5, (False, 1)), ([3], None, (False, 1))],
)
def test_findings_are_scored(lines, bug_line, result):
    findings = [Finding(file="a", line=n, title="", explanation="", fix="") for n in lines]

    assert score(findings, bug_line) == result
