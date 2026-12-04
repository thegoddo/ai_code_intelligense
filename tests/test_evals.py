import pytest

from app.chunker import Chunk
from evals.run import find_rank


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
