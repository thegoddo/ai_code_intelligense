import pytest

from app.chunker import Chunk
from evals.run import is_hit


@pytest.mark.parametrize(
    ("names", "hit"), [(["other", "add"], True), (["other"], False), ([], False)]
)
def test_a_hit_needs_the_right_file_and_name(names, hit):
    chunks = [Chunk(file="a.py", name=name, start_line=1, end_line=2, text="") for name in names]

    assert is_hit({"file": "a.py", "name": "add"}, chunks) is hit
    assert not is_hit({"file": "b.py", "name": "add"}, chunks)
