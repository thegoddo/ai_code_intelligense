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
  assert.equal(findTerm("src/b.py", lines, lines[2])?.number, 9);
  const all = getLines({ ...answer, answer: "Yes." });
  assert.equal(findTerm("src/b.py", all, all[0])?.number, 1);
  assert.equal(findTerm("a.py", all, all[4])?.number, 1);
  assert.equal(findTerm("missing", lines), undefined);
  assert.equal(findTerm("age", lines, lines[3])?.number, 9);
});

test("code is preferred to documentation and tests", () => {
  const text = "`sign` uses `Signer`.";
  const lines = getLines({
    answer: text,
    sources: [
      { file: "docs/a.rst", start_line: 1, end_line: 1, text: "Signer has sign" },
      { file: "tests/a.py", start_line: 1, end_line: 1, text: "Signer().sign()" },
      { file: "src/a.py", start_line: 5, end_line: 5, text: "def sign(self):" },
    ],
  });
  assert.equal(findBestLine(text, lines)?.file, "src/a.py");
  assert.equal(findTerm("sign", lines, lines[0])?.file, "src/a.py");
  assert.equal(findTerm("Signer", lines)?.file, "docs/a.rst");
});
