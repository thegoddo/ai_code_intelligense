"""Measure how many planted bugs are found, and how many reports are false alarms.

Run with: python -m evals.run_bugs
"""

import re
from pathlib import Path

from app import llm, review
from app.review import Finding

SAMPLES = Path(__file__).with_name("bugs")
MARKER = re.compile(r"\s*(?:#|//) BUG\b")
NEARBY = 2


def read_sample(text: str) -> tuple[str, int | None]:
    """Remove the marker that shows where the bug is, and return its line."""
    match = MARKER.search(text)
    if not match:
        return text, None
    return MARKER.sub("", text), text.count("\n", 0, match.start()) + 1


def score(findings: list[Finding], bug_line: int | None) -> tuple[bool, int]:
    """Return whether the planted bug was found, and the number of false alarms."""
    hits = [f for f in findings if bug_line and abs(f.line - bug_line) <= NEARBY]
    return bool(hits), len(findings) - len(hits)


def main() -> None:
    planted = 0
    totals = {"One call": [0, 0], "With double-check": [0, 0]}
    for path in sorted(SAMPLES.iterdir()):
        text, bug_line = read_sample(path.read_text(encoding="utf-8"))
        planted += bug_line is not None
        code, places = review.number_file(path.name, text)

        suggested = llm.patiently(review.suggest, review.FILE_TASK, code, places)
        checked = suggested and llm.patiently(
            review.double_check, code, suggested, lambda text: "Nothing new was found."
        )
        for name, findings in zip(totals, (suggested, checked)):
            found, false_alarms = score(findings, bug_line)
            totals[name][0] += found
            totals[name][1] += false_alarms
            print(f"{path.name:18} {name:18} found: {found!s:6} false alarms: {false_alarms}")

    for name, (found, false_alarms) in totals.items():
        print(f"{name}: found {found}/{planted}, {false_alarms} false alarms")


if __name__ == "__main__":
    main()
