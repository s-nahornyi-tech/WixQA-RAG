"""Reading `specs/006-exp-hybrid-search/experiment.md` and `spec.md` for the acceptance tests of
AC-008, AC-009 and AC-012 of spec 006. Nothing here is a test, and nothing here imports the
package.

The tables of section 7 are read with the helpers of spec 004
(tests/acceptance/_experiment_document.py), which take lines and not a file. What differs
for this experiment:

- **Which comparison table is the experiment's.** The experiment template
  (`.specify/templates/overrides/experiment-template.md`) heads the comparison table of
  section 7 with the line `**Comparison** (`python -m wixqa_rag run compare --first [baseline
  run id] --second [experiment run id]`):`. Section 7 of this experiment may also hold the
  measured difference of spec 004's repeat run, copied with its own table (tasks.md, T052).
  So the comparison table of the experiment run is the first comparison table after the line
  of section 7 that names `--second <experiment run id>`.
- **The side-by-side table** is the one with the columns `Baseline` and `Experiment`, as the
  template has it.
- **The lines with *N*.** contracts/records.md, "the lines that the checks read": FR-002,
  step 1, of `spec.md` (the line that starts with `  1. **Dense list.**`) and step 1 of the
  recipe in section 2 of `experiment.md` (the line that starts with `1. **Dense list:**`)
  hold ``*N* = <whole number>, chosen by the owner on <YYYY-MM-DD> from the depth check
  `<id>` ``.
"""

import re
from dataclasses import dataclass
from pathlib import Path

from _experiment_document import Comparison, comparison_tables

EXPERIMENT_DOCUMENT = Path("specs/006-exp-hybrid-search/experiment.md")
SPEC = Path("specs/006-exp-hybrid-search/spec.md")
SPEC_004_DOCUMENT = Path("specs/004-exp-more-passages/experiment.md")

CHOSEN = re.compile(
    r"\*N\* = (?P<n>[0-9]+), chosen by the owner on (?P<day>[0-9]{4}-[0-9]{2}-[0-9]{2})"
    r" from the depth check `(?P<id>[0-9]{8}T[0-9]{6}Z-[a-z0-9]+(?:-[a-z0-9]+)*)`"
)


def section(text: str, number: int) -> list[str]:
    """The lines of section `number`: every line after the one heading that starts with
    `## <number>.` and before the next heading of the same level (a line that starts with
    `## `), or the end of the document. As in spec 004's `section_7`, sections 1 to 7 end at
    the heading `## <number + 1>.`, which is the next one; section 8 ends at `## Amendments`,
    which the experiment template puts after it."""
    lines = text.split("\n")
    starts = [at for at, line in enumerate(lines) if line.startswith(f"## {number}.")]
    assert len(starts) == 1, f"the document has one heading `## {number}.`"
    ends = [at for at, line in enumerate(lines) if at > starts[0] and line.startswith("## ")]
    return lines[starts[0] + 1 : ends[0] if ends else len(lines)]


def named_line(text: str, start: str) -> str:
    """The value of the one line ``<start>`<value>` ``."""
    lines = [line for line in text.split("\n") if line.startswith(start)]
    assert len(lines) == 1, f"one line that starts with `{start}`; got {lines}"
    line = lines[0]
    assert line.startswith(start + "`") and line.endswith("`"), (
        f"the line names its value between backticks; got {line!r}"
    )
    return line[len(start) + 1 : -1]


def experiment_comparison(lines: list[str], experiment_run: str) -> Comparison:
    anchors = [at for at, line in enumerate(lines) if f"--second {experiment_run}" in line]
    assert anchors, (
        f"section 7 has the line of the comparison that names `--second {experiment_run}`"
    )
    tables = comparison_tables(lines[anchors[0] :])
    assert tables, "a comparison table follows the line of the comparison"
    return tables[0]


@dataclass(frozen=True)
class Chosen:
    n: int
    day: str
    depth_check: str


def chosen_in(line: str, where: str) -> Chosen:
    assert "not chosen yet" not in line, f"FR-027: {where} still reads `*N* = not chosen yet`"
    matches = list(CHOSEN.finditer(line))
    assert len(matches) == 1, (
        f"{where} records *N* once in the words of contracts/records.md; got {line!r}"
    )
    match = matches[0]
    return Chosen(int(match.group("n")), match.group("day"), match.group("id"))


def chosen_in_spec(root: Path) -> Chosen:
    lines = [
        line
        for line in (root / SPEC).read_text(encoding="utf-8").split("\n")
        if line.startswith("  1. **Dense list.**")
    ]
    assert len(lines) == 1, f"spec.md has one line of FR-002, step 1; got {len(lines)}"
    return chosen_in(lines[0], "spec.md, FR-002, step 1,")


def chosen_in_experiment_document(root: Path) -> Chosen:
    lines = section((root / EXPERIMENT_DOCUMENT).read_text(encoding="utf-8"), 2)
    found = [line for line in lines if line.startswith("1. **Dense list:**")]
    assert len(found) == 1, f"section 2 of experiment.md has one step 1; got {len(found)}"
    return chosen_in(found[0], "experiment.md, section 2, step 1,")
