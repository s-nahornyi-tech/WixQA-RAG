"""Reading the result of experiment 4 in `specs/007-exp-reranker/experiment.md` and the output
of `run report` for both lists, for the acceptance test of AC-010 of spec 7. Nothing here is
a test, and nothing here imports the package. The reading of `run compare` and of the
comparison table is that of tests/acceptance/_experiment_document.py (spec 4), used as it is.

**How section 7 is read.** The spec says that the numbers "in section 7 of `experiment.md`"
are "those that the comparison printed" and "those of its report", but neither the spec nor
the plan fixes the form of section 7. These helpers read it by the form that the project's
experiment template gives section 7 (`.specify/templates/overrides/experiment-template.md`),
with the rows of the retrieved list next to those of the generation list, as FR-021 asks:

- section 7 is every line after the heading that starts with `## 7.` and before the heading
  that starts with `## 8.`;
- the comparison of the experiment run is the comparison table (spec 4's reading: rows
  `Compared`, `Left out`, `Gained`, `Lost`; columns for all, single-article and
  multi-article questions) whose nearest line above it that is not empty names the
  experiment run after `--second`, as the template's line `**Comparison** (`python -m
  wixqa_rag run compare --first … --second …`):` does; exactly one table does;
- the side-by-side table is the Markdown table with a column whose header names `Baseline`
  and a column whose header names `Experiment`; a row is found by the words of its first
  cell: `all_found` and `generation list`, `all_found` and `retrieved list`, `share_found`
  and `generation list`, `share_found` and `retrieved list`, `status`, `cost of answering`,
  `latency`; a number of a run is found in the cell of its row and of the run's column,
  written as `run report` prints it: `118 of 200` for `all_found`, `0.6317` for a mean,
  `answered 167` for a status count, `0.03684222` for a cost, `1.445` for a latency.
"""

import re
from dataclasses import dataclass
from pathlib import Path

from _experiment_document import BREAKDOWNS, Comparison, comparison_tables

EXPERIMENT_DOCUMENT = Path("specs/007-exp-reranker/experiment.md")
LISTS = ("generation list", "retrieved list")


def _is_table_line(line: str) -> bool:
    return line.strip().startswith("|")


def _blocks_of_tables(lines: list[str]) -> list[tuple[int, list[str]]]:
    """Every Markdown table of the lines, with the number of its first line."""
    found: list[tuple[int, list[str]]] = []
    start, current = None, []
    for number, line in enumerate([*lines, ""]):
        if _is_table_line(line):
            if start is None:
                start = number
            current.append(line)
        elif start is not None:
            found.append((start, current))
            start, current = None, []
    return found


def comparison_of(lines: list[str], experiment_run: str) -> Comparison:
    """The comparison table of the experiment run; see the module's text."""
    found = []
    for start, block in _blocks_of_tables(lines):
        above = [line for line in lines[:start] if line.strip()]
        if not above or f"--second {experiment_run}" not in above[-1]:
            continue
        tables = comparison_tables(block)
        if tables:
            found.append(tables[0])
    assert len(found) == 1, (
        "section 7 holds one comparison table under a line that names "
        f"`--second {experiment_run}`; it holds {len(found)}"
    )
    return found[0]


def _label(cell: str) -> str:
    return cell.replace("*", "").replace("`", "").strip().lower()


def side_by_side_rows(lines: list[str]) -> dict[str, tuple[str, str]]:
    """Row label -> (cell of the baseline, cell of the experiment), from the tables whose
    header has one column that names `Baseline` and one that names `Experiment`."""
    rows: dict[str, tuple[str, str]] = {}
    for _, block in _blocks_of_tables(lines):
        cells = [
            [cell.strip() for cell in line.strip().strip("|").split("|")]
            for line in block
            if not all(
                re.fullmatch(r":?-+:?", cell.strip())
                for cell in line.strip().strip("|").split("|")
                if cell.strip()
            )
        ]
        header = [_label(cell) for cell in cells[0]]
        baseline = [number for number, cell in enumerate(header) if "baseline" in cell]
        experiment = [number for number, cell in enumerate(header) if "experiment" in cell]
        if len(baseline) != 1 or len(experiment) != 1:
            continue
        for row in cells[1:]:
            if row and max(baseline[0], experiment[0]) < len(row):
                rows[_label(row[0])] = (row[baseline[0]], row[experiment[0]])
    return rows


def row_cell(rows: dict[str, tuple[str, str]], words: tuple[str, ...], which: int) -> str:
    """The cell of the one row whose label holds every one of `words`; `which` 0 is the
    baseline, 1 the experiment."""
    found = [cells for label, cells in rows.items() if all(word in label for word in words)]
    assert len(found) == 1, (
        f"one row whose label holds {words} in the side-by-side table; got {list(rows)}"
    )
    return found[0][which]


@dataclass
class BothLists:
    """The numbers of `run report` that section 7 states for a run: for each list and each
    breakdown `all_found` (as `118 of 200`) and the mean `share_found`; the status counts, the
    total cost of answering and the latency, of all questions."""

    all_found: dict[tuple[str, str], str]
    share_found: dict[tuple[str, str], str]
    statuses: list[str]
    total_cost: str
    median: str
    p95: str


def read_report_of_both_lists(lines: list[str]) -> BothLists:
    """The lines of `run report` (spec 2's contracts/cli.md, as spec 3 edited it)."""
    all_found, share_found = {}, {}
    statuses: list[str] = []
    total = median = p95 = None
    for line in lines:
        for which in LISTS:
            for breakdown in BREAKDOWNS:
                match = re.fullmatch(
                    rf"{which}, {breakdown}: \d+ questions, mean share_found (\S+),"
                    r" all_found (\d+ of \d+) \(\S+\)",
                    line,
                )
                if match:
                    share_found[(which, breakdown)] = match.group(1)
                    all_found[(which, breakdown)] = match.group(2)
        match = re.fullmatch(r"status, all questions: \d+ questions, (.*)", line)
        if match:
            statuses = [part.strip() for part in match.group(1).split(",")]
        match = re.fullmatch(r"cost_usd answering, all questions: .*, total (\S+), .*", line)
        if match:
            total = match.group(1)
        match = re.fullmatch(r"latency_seconds, all questions: .*, median (\S+), p95 (\S+)", line)
        if match:
            median, p95 = match.groups()
    assert len(all_found) == 6 and statuses and total and median and p95, (
        f"the report prints the lines that section 7 states; got {lines}"
    )
    return BothLists(all_found, share_found, statuses, total, median, p95)


def assert_run_in_cells(rows, which: int, report: BothLists, label: str) -> None:
    """The numbers of a run's report stand in its column of the side-by-side table."""
    for of_list in LISTS:
        cell = row_cell(rows, ("all_found", of_list), which)
        for breakdown in BREAKDOWNS:
            value = report.all_found[(of_list, breakdown)]
            assert value in cell, (
                f"{label}: all_found on the {of_list}, {breakdown}, `{value}` in {cell!r}"
            )
        cell = row_cell(rows, ("share_found", of_list), which)
        for breakdown in BREAKDOWNS:
            value = report.share_found[(of_list, breakdown)]
            assert value in cell, (
                f"{label}: mean share_found on the {of_list}, {breakdown}, `{value}` in {cell!r}"
            )
    cell = row_cell(rows, ("status",), which)
    for status in report.statuses:
        assert status in cell, f"{label}: the status count `{status}` in {cell!r}"
    cell = row_cell(rows, ("cost of answering",), which)
    assert report.total_cost in cell, f"{label}: the cost `{report.total_cost}` in {cell!r}"
    cell = row_cell(rows, ("latency",), which)
    assert report.median in cell and report.p95 in cell, (
        f"{label}: the latency `{report.median}` and `{report.p95}` in {cell!r}"
    )
