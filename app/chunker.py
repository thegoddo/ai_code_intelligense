from dataclasses import dataclass
from itertools import groupby
from pathlib import PurePosixPath

import tree_sitter_c
import tree_sitter_c_sharp
import tree_sitter_cpp
import tree_sitter_go
import tree_sitter_java
import tree_sitter_javascript
import tree_sitter_php
import tree_sitter_python
import tree_sitter_ruby
import tree_sitter_rust
import tree_sitter_typescript
from tree_sitter import Language, Node, Parser

MAX_CHARS = 1500
TOP_LEVEL = "<top level>"
COMMENT_STARTS = ("#", "//", "/*", "*", "@")

GRAMMARS = {
    ".c": tree_sitter_c.language,
    ".cpp": tree_sitter_cpp.language,
    ".cs": tree_sitter_c_sharp.language,
    ".go": tree_sitter_go.language,
    ".h": tree_sitter_cpp.language,
    ".java": tree_sitter_java.language,
    ".js": tree_sitter_javascript.language,
    ".jsx": tree_sitter_javascript.language,
    ".php": tree_sitter_php.language_php,
    ".py": tree_sitter_python.language,
    ".rb": tree_sitter_ruby.language,
    ".rs": tree_sitter_rust.language,
    ".ts": tree_sitter_typescript.language_typescript,
    ".tsx": tree_sitter_typescript.language_tsx,
}


@dataclass(frozen=True)
class Chunk:
    """A piece of a file. Line numbers start at 1 and include the last line."""

    file: str
    name: str
    start_line: int
    end_line: int
    text: str


def chunk_files(files: dict[str, str]) -> list[Chunk]:
    return [chunk for path, text in files.items() for chunk in chunk_file(path, text)]


def chunk_file(path: str, text: str) -> list[Chunk]:
    """Label every line with the function or section it belongs to, then group them."""
    lines = text.split("\n")
    extension = PurePosixPath(path).suffix.lower()
    if extension in GRAMMARS:
        labels = label_code(text, lines, Language(GRAMMARS[extension]()))
    elif extension == ".md":
        labels = label_markdown(lines)
    else:
        labels = [TOP_LEVEL] * len(lines)

    chunks = []
    numbered = zip(labels, enumerate(lines, start=1))
    for label, group in groupby(numbered, key=lambda item: item[0]):
        chunks += make_chunks(path, label, [line for _, line in group])
    return chunks


def label_code(text: str, lines: list[str], language: Language) -> list[str]:
    labels = [TOP_LEVEL] * len(lines)
    tree = Parser(language).parse(text.encode())

    # Visit each part of the code, from the whole file down to single functions.
    to_visit = [(tree.root_node, "")]
    while to_visit:
        node, parent_name = to_visit.pop()
        name = get_name(node)
        if name:
            name = f"{parent_name}.{name}" if parent_name else name
            first, last = get_lines(node, lines)
            labels[first : last + 1] = [name] * (last + 1 - first)
            if is_function(node):
                continue  # Keep functions whole, including any functions inside them.
        to_visit += [(child, name or parent_name) for child in node.children]
    return labels


def is_function(node: Node) -> bool:
    return any(word in node.type for word in ("function", "method", "constructor"))


def get_name(node: Node) -> str | None:
    """Return the name of a function or class, or None for any other code."""
    if node.child_by_field_name("body") is None:
        return None

    name = node.child_by_field_name("name")
    if name is None and node.type == "impl_item":  # Rust: impl User { ... }
        name = node.child_by_field_name("type")
    if name is None and node.type == "function_definition":  # C and C++: int add() { ... }
        name = node.child_by_field_name("declarator")
        while name and name.child_by_field_name("declarator"):
            name = name.child_by_field_name("declarator")
    # JavaScript: const add = () => { ... }
    if name is None and node.type in ("arrow_function", "function_expression"):
        name = node.parent.child_by_field_name("name")
    return name.text.decode() if name else None


def get_lines(node: Node, lines: list[str]) -> tuple[int, int]:
    """Return the first and last line, counting from 0, with any comments just above."""
    start = node.parent if node.parent and node.parent.type == "decorated_definition" else node
    first = start.start_point.row
    while first > 0 and lines[first - 1].strip().startswith(COMMENT_STARTS):
        first -= 1
    return first, node.end_point.row


def label_markdown(lines: list[str]) -> list[str]:
    labels = []
    heading = TOP_LEVEL
    in_code = False
    for line in lines:
        if line.startswith("```"):
            in_code = not in_code
        elif line.startswith("#") and not in_code:
            heading = line.strip("# \r")
        labels.append(heading)
    return labels


def make_chunks(file: str, name: str, lines: list[tuple[int, str]]) -> list[Chunk]:
    """Turn neighbouring lines into one chunk, or several if they are too long."""
    while lines and not lines[0][1].strip():
        lines = lines[1:]
    while lines and not lines[-1][1].strip():
        lines = lines[:-1]

    # Cut very long lines, so that no single line is over the limit.
    pieces = [
        (number, line[start : start + MAX_CHARS])
        for number, line in lines
        for start in range(0, max(len(line), 1), MAX_CHARS)
    ]

    batches: list[list[tuple[int, str]]] = [[]]
    size = 0
    for number, piece in pieces:
        if batches[-1] and size + len(piece) + 1 > MAX_CHARS:
            batches.append([])
            size = 0
        batches[-1].append((number, piece))
        size += len(piece) + 1

    chunks = []
    for batch in batches:
        text = "\n".join(piece for _, piece in batch)
        if any(character.isalnum() for character in text):  # Skip leftovers such as "}".
            chunks.append(Chunk(file, name, batch[0][0], batch[-1][0], text))
    return chunks
