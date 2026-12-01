"""Reading the result of the combination run in `specs/008-exp-combination/experiment.md`, for
the acceptance test of AC-011 of spec 8. Nothing here is a test, and nothing here imports the
package. The output of `run compare` is read with tests/acceptance/_experiment_document.py
(spec 4), that of `run report` for both lists with tests/acceptance/_rerank_document.py
(spec 7), and a section of the document with tests/acceptance/_experiment_document_006.py
(spec 6), each used as it is.

**How section 7 is read.** The spec says that the numbers "in section 7 of `experiment.md`"
are "those that the comparison ... printed" and "those of its report", but neither the spec
nor the plan fixes the form of section 7. These helpers read it by the form that the
project's experiment template gives section 7 (`.specify/templates/overrides/
experiment-template.md`), with what this document adds (spec, FR-023 to FR-025):

- section 7 is every line after the heading that starts with `## 7.` and before the next
  heading `## ` (spec 6's `section`);
- a *comparison table* is a Markdown table whose rows, by their first cell, are `Compared`,
  `Left out`, `Gained` and `Lost`, with a column whose header names all questions (`all`)
  and, where present, one for single-article (`single`) and one for multi-article (`multi`)
  questions; in a cell the count is the first whole number, and the questions are the
  identifiers that stand in it (spec 4's reading);
- section 7 holds two comparisons that AC-011 reads, each found by the line above its table:
  the comparison table whose nearest line above it that is not empty names `--first
  <first run> --second <second run>`, as the template's line `**Comparison** (`python -m
  wixqa_rag run compare --first … --second …`):` does. The comparison with the baseline run
  is the one under `--first 20261129T223523Z-baseline --second <combination run>`, and it has
  the three columns (FR-023: "gained and lost among the single-article and among the
  multi-article questions"); the comparison with the k = 10 run is the one under `--first
  20261130T004700Z-exp-k10 --second <combination run>`, and FR-024 asks of it gained and lost
  with their questions, so its columns for single- and multi-article questions are read only
  where it has them. Exactly one table stands under each such line. A further comparison,
  such as the measured difference of spec 004's repeat run, stands under a line that names
  other runs and is not read;
- the side-by-side table is the Markdown table with a column whose header names `Baseline`
  and a column whose header names `Combination`, the template's table with the column of the
  run named for a combination run (its column `Experiment` names an experiment run, which
  this run is not; FR-028); other columns are not read. A row is found by the words of its
  first cell, as for spec 7: `all_found` and `generation list`, `all_found` and `retrieved
  list`, `share_found` and `generation list`, `share_found` and `retrieved list`, `status`,
  `cost of answering`, `latency`; a number of a run is found in the cell of its row and of
  the run's column, written as `run report` prints it;
- "section 7 states that the verdict is about the four changes taken together" is read as: a
  line of section 7 holds the words `verdict`, `four changes` and `together`; "and that the
  comparison with `20261130T004700Z-exp-k10` decides nothing" as: a line of section 7 names
  `20261130T004700Z-exp-k10` and holds `decides nothing` or `no decision` (the words of
  AC-011 and of FR-024, "information that no decision rests on"). Case, `*` and backticks
  are not read.
"""

import re
from dataclasses import dataclass, field
from pathlib import Path

from _experiment_document import BREAKDOWNS, QUESTION_ID
from _rerank_document import _blocks_of_tables

EXPERIMENT_DOCUMENT = Path("specs/008-exp-combination/experiment.md")
SPEC_004_DOCUMENT = Path("specs/004-exp-more-passages/experiment.md")
ROWS = ("compared", "left out", "gained", "lost")


def _plain(text: str) -> str:
    return text.replace("*", "").replace("`", "").strip().lower()


def _cells(block: list[str]) -> list[list[str]]:
    """The rows of a table, each a list of cells, without the line of dashes."""
    rows = []
    for line in block:
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if all(re.fullmatch(r":?-+:?", cell) for cell in cells if cell):
            continue
        rows.append(cells)
    return rows


@dataclass
class Comparison:
    """A comparison table: for each row and each breakdown that it has, the cell."""

    cells: dict[str, dict[str, str]] = field(default_factory=dict)

    def has(self, breakdown: str) -> bool:
        return all(breakdown in self.cells[row] for row in ROWS)

    def count(self, row: str, breakdown: str = "all questions") -> int:
        cell = self.cells[row][breakdown]
        number = re.search(r"\d+", cell)
        assert number, f"the cell of {row}, {breakdown} holds a count; got {cell!r}"
        return int(number.group())

    def questions(self, row: str, breakdown: str = "all questions") -> list[str]:
        return QUESTION_ID.findall(self.cells[row][breakdown])


def _comparison(block: list[str]) -> Comparison | None:
    table = _cells(block)
    if not table:
        return None
    header, rows = table[0], table[1:]
    by_label = {_plain(row[0]): row for row in rows if row}
    if not all(name in by_label for name in ROWS):
        return None
    comparison = Comparison()
    columns = {}
    for breakdown, word in zip(BREAKDOWNS, ("all", "single", "multi"), strict=True):
        at = [number for number, cell in enumerate(header) if word in _plain(cell)]
        assert len(at) <= 1, f"a comparison table has one column for {breakdown}; {header}"
        if at:
            columns[breakdown] = at[0]
    assert "all questions" in columns, (
        f"a comparison table has a column for all questions; {header}"
    )
    for name in ROWS:
        row = by_label[name]
        comparison.cells[name] = {
            breakdown: row[column] if column < len(row) else ""
            for breakdown, column in columns.items()
        }
    return comparison


def comparison_under(lines: list[str], first: str, second: str) -> Comparison:
    """The one comparison table whose nearest line above it that is not empty names
    `--first <first> --second <second>`."""
    anchor = f"--first {first} --second {second}"
    found = []
    for start, block in _blocks_of_tables(lines):
        above = [line for line in lines[:start] if line.strip()]
        if not above or anchor not in above[-1]:
            continue
        comparison = _comparison(block)
        if comparison is not None:
            found.append(comparison)
    assert len(found) == 1, (
        f"section 7 holds one comparison table under a line that names `{anchor}`; it holds "
        f"{len(found)}"
    )
    return found[0]


def side_by_side_rows(lines: list[str]) -> dict[str, tuple[str, str]]:
    """Row label -> (cell of the baseline, cell of the combination run), from the tables whose
    header has one column that names `Baseline` and one that names `Combination`."""
    rows: dict[str, tuple[str, str]] = {}
    for _, block in _blocks_of_tables(lines):
        table = _cells(block)
        if not table:
            continue
        header = [_plain(cell) for cell in table[0]]
        baseline = [number for number, cell in enumerate(header) if "baseline" in cell]
        combination = [number for number, cell in enumerate(header) if "combination" in cell]
        if len(baseline) != 1 or len(combination) != 1:
            continue
        for row in table[1:]:
            if row and max(baseline[0], combination[0]) < len(row):
                rows[_plain(row[0])] = (row[baseline[0]], row[combination[0]])
    return rows


def states_four_changes_together(lines: list[str]) -> bool:
    return any(
        "verdict" in line and "four changes" in line and "together" in line
        for line in map(_plain, lines)
    )


def states_k10_decides_nothing(lines: list[str], k10_run: str) -> bool:
    return any(
        k10_run.lower() in line and ("decides nothing" in line or "no decision" in line)
        for line in map(_plain, lines)
    )
