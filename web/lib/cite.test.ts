import assert from "node:assert/strict";
import test from "node:test";
import { findBestLine, findTerm, getLines } from "./cite.ts";

const answer = {
  answer: "It compares `age` with `max_age` in `src/b.py`, using `self.get_time()`.",
  sources: [
    { file: "a.py", start_line: 1, end_line: 1, text: "max_age = 1" },
    { file: "src/b.py", start_line: 9, end_line: 10, text: "if age > max_age:\n    stop()" },
    { file: "src/b.py", start_line: 1, end_line: 2, text: "import time\nget_time = time.time" },
  ],
};

test("only the files an answer names are shown, in order", () => {
  const lines = getLines(answer);
  assert.deepEqual(lines.map(({ number }) => number), [1, 2, 9, 10]);
});

test("every file is shown when the answer names none", () => {
  assert.equal(getLines({ ...answer, answer: "Yes." }).length, 5);
});

test("the listing opens where the answer's names are used together", () => {
  assert.equal(findBestLine(answer.answer, getLines(answer))?.number, 9);
  assert.equal(findBestLine("Yes.", getLines(answer)), undefined);
});

test("names in an answer lead to their code", () => {
  const lines = getLines(answer);
  assert.equal(findTerm("self.get_time()", lines)?.number, 2);
  assert.equal(findTerm("src/b.py", lines)?.number, 1);
  assert.equal(findTerm("missing", lines), undefined);
  assert.equal(findTerm("age", lines, lines[3])?.number, 9);
});
