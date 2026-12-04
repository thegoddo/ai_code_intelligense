import pytest

from app.chunker import MAX_CHARS, TOP_LEVEL, chunk_file

PYTHON = """import os

class A:
    x = 1

    @property
    def b(self):
        return 1

# Adds things.
def c():
    pass
"""


def test_python_is_split_by_function():
    chunks = chunk_file("a.py", PYTHON)

    places = [(chunk.name, chunk.start_line, chunk.end_line) for chunk in chunks]
    assert places == [(TOP_LEVEL, 1, 1), ("A", 3, 4), ("A.b", 6, 8), ("c", 10, 12)]


@pytest.mark.parametrize(
    ("path", "code", "name"),
    [
        ("a.js", "const add = () => {\n  return 1\n}", "add"),
        ("a.ts", "function add(): number { return 1 }", "add"),
        ("a.tsx", "function Add() { return <p>1</p> }", "Add"),
        ("A.java", "class A {\n  int add() { return 1; }\n}", "A.add"),
        ("a.go", "package a\n\nfunc add() int { return 1 }", "add"),
        ("a.c", "int *add(void) { return 0; }", "add"),
        ("a.cpp", "int add() { return 1; }", "add"),
        ("a.cs", "class A {\n  int Add() { return 1; }\n}", "A.Add"),
        ("a.rb", "def add\n  1\nend", "add"),
        ("a.php", "<?php\nfunction add() { return 1; }", "add"),
        ("a.rs", "impl A {\n  fn add() -> i32 { 1 }\n}", "A.add"),
    ],
)
def test_other_languages_are_split_by_function(path, code, name):
    assert name in [chunk.name for chunk in chunk_file(path, code)]


def test_markdown_is_split_by_heading():
    text = "# One\nhi\n```\n# not a heading\n```\n## Two\nbye"

    assert [chunk.name for chunk in chunk_file("a.md", text)] == ["One", "Two"]


def test_long_functions_are_split_without_losing_text():
    code = "def a():\n" + "    x = 1\n" * 1000

    chunks = chunk_file("a.py", code)

    assert len(chunks) > 1
    assert all(len(chunk.text) <= MAX_CHARS for chunk in chunks)
    assert "\n".join(chunk.text for chunk in chunks) == code.strip()


def test_long_lines_are_split():
    text = "x" * (MAX_CHARS * 2 + 1)

    assert "".join(chunk.text for chunk in chunk_file("a.txt", text)) == text
    assert len(chunk_file("a.txt", text)) == 3


@pytest.mark.parametrize(("path", "text"), [("Dockerfile", "FROM x"), ("a.py", "def a(:\n  pass")])
def test_unknown_and_broken_files_still_give_chunks(path, text):
    assert chunk_file(path, text)


def test_empty_files_give_no_chunks():
    assert chunk_file("a.py", "") == []
