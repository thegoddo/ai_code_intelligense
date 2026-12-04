/** Connects an answer to the lines of code it talks about. */
import type { Answer, Line, Source } from "./api";

const NEARBY = 3;

/** Put the code Gemini read in order, keeping only the files its answer names, if any. */
export function getLines({ answer, sources }: Answer): Line[] {
  const isNamed = (source: Source) => answer.includes(source.file);
  const named = sources.filter(isNamed);

  const lines = new Map<string, Line>();
  for (const { file, start_line, text } of named.length ? named : sources) {
    text.split("\n").forEach((line, index) => {
      const number = start_line + index;
      lines.set(`${file}:${number}`, { file, number, kind: "same", text: line });
    });
  }
  return [...lines.values()].sort((a, b) =>
    a.file === b.file ? a.number! - b.number! : a.file < b.file ? -1 : 1,
  );
}

/** Find the line where most of the names in an answer are used together. */
export function findBestLine(answer: string, lines: Line[]): Line | undefined {
  const names = [...answer.matchAll(/`([^`\n]+)`/g)].map((match) => clean(match[1]));
  const matchers = [...new Set(names)].map(getMatcher);
  const found = lines.map(({ text }) => matchers.map((matcher) => matcher.test(text)));

  let best: Line | undefined;
  let bestScore = 0;
  lines.forEach((line, index) => {
    const nearby = found.slice(Math.max(0, index - NEARBY), index + NEARBY + 1);
    const together = matchers.filter((_, name) => nearby.some((row) => row[name])).length;
    const here = found[index].filter(Boolean).length;
    const score = (here && together * 10 + here) * (isSupporting(line) ? 0.5 : 1);
    if (score > bestScore) [best, bestScore] = [line, score];
  });
  return best;
}

/** Find the line a name in an answer refers to, as close as possible to another line. */
export function findTerm(term: string, lines: Line[], near?: Line): Line | undefined {
  if (near?.file === term) return near;
  const start = lines.find(({ file }) => file === term);
  if (start) return start;

  const matcher = getMatcher(clean(term));
  const found = lines.filter(({ text }) => matcher.test(text));
  const inCode = found.filter((line) => !isSupporting(line));
  const matches = inCode.length ? inCode : found;
  if (!near) return matches[0];

  const middle = lines.indexOf(near);
  const getDistance = (line: Line) => Math.abs(lines.indexOf(line) - middle);
  return matches.sort((a, b) => getDistance(a) - getDistance(b))[0];
}

/** Documentation and tests mention the code, but aren't the code that does the work. */
function isSupporting({ file }: Line) {
  return /\.(md|rst|txt)$|(^|\/)tests?\/|[._]test\./i.test(file);
}

/** Turn "self.unsign()" into "unsign". */
function clean(term: string) {
  return term.replace(/\(.*\)$/, "").replace(/^(self|this)\./, "");
}

/** Match whole names, so that "age" doesn't match "max_age". */
function getMatcher(name: string) {
  const escaped = name.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  return new RegExp(`(?<!\\w)${escaped}(?!\\w)`);
}
