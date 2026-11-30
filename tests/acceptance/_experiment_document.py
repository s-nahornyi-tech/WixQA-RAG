"""Reading the result of an experiment in `specs/004-exp-more-passages/experiment.md` and the
output of `run compare` and `run report`, for the acceptance tests of AC-011 and AC-013 of
spec 4. Nothing here is a test, and nothing here imports the package.

**How section 7 is read.** The spec says that the numbers "in section 7 of `experiment.md`"
are "those that the comparison printed" and "those of its report", but neither the spec nor
the plan fixes the form of section 7. These helpers read it by the form that the project's
experiment template gives section 7 (`.specify/templates/overrides/experiment-template.md`)
and by the order that section 7 of `experiment.md` itself announces ("1. The measured
difference between two runs of one config ... 2. The result of k = 10"):

- section 7 is every line after the heading that starts with `## 7.` and before the heading
  that starts with `## 8.`;
- a *comparison table* is a Markdown table whose rows, by their first cell, are `Compared`,
  `Left out`, `Gained` and `Lost`, with columns whose headers name all, single-article and
  multi-article questions; in a cell the count is the first whole number, and the questions
  are the identifiers that stand in it (`wixqa_expertwritten-004`, in backticks or not);
- section 7 holds exactly two comparison tables: the first is that of the repeat run, the
  second that of the run of k = 10;
- a *side-by-side table* is a Markdown table with a column whose header names `Baseline`
  and a column whose header names `Experiment` (the run of k = 10) or `Repeat` (the repeat
  run); a number of a run is found in the cell of its row and of the run's column, written as
  `run report` prints it: `118 of 200` for `all_found`, `0.6317` for a mean, `answered 167`
  for a status count, `0.03684222` for a cost, `1.445` for a latency.
"""

import re
from dataclasses import dataclass, field
from pathlib import Path

EXPERIMENT_DOCUMENT = Path("specs/004-exp-more-passages/experiment.md")
QUESTION_ID = re.compile(r"(?<![\w-])([a-z][a-z0-9_]*-[0-9]{3})(?![\w-])")
BREAKDOWNS = ("all questions", "single-article", "multi-article")


def section_7(text: str) -> list[str]:
    lines = text.split("\n")
    starts = [number for number, line in enumerate(lines) if line.startswith("## 7.")]
    ends = [number for number, line in enumerate(lines) if line.startswith("## 8.")]
    assert len(starts) == 1 and len(ends) == 1 and starts[0] < ends[0], (
        "experiment.md has one heading `## 7.` and, after it, one heading `## 8.`"
    )
    return lines[starts[0] + 1 : ends[0]]


def tables(lines: list[str]) -> list[list[list[str]]]:
    """Every Markdown table of the lines: its rows, each a list of cells, without the line of
    dashes under the header."""
    found: list[list[list[str]]] = []
    current: list[list[str]] = []
    for line in [*lines, ""]:
        stripped = line.strip()
        if stripped.startswith("|"):
            cells = [cell.strip() for cell in stripped.strip("|").split("|")]
            if not all(re.fullmatch(r":?-+:?", cell) for cell in cells if cell):
                current.append(cells)
        elif current:
            found.append(current)
            current = []
    return found


def _label(cell: str) -> str:
    return cell.replace("*", "").replace("`", "").strip().lower()


@dataclass
class Comparison:
    """A comparison table: for each row (`compared`, `left out`, `gained`, `lost`) and each
    breakdown, the cell."""

    cells: dict[str, dict[str, str]] = field(default_factory=dict)

    def count(self, row: str, breakdown: str = "all questions") -> int:
        cell = self.cells[row][breakdown]
        number = re.search(r"\d+", cell)
        assert number, f"the cell of {row}, {breakdown} holds a count; got {cell!r}"
        return int(number.group())

    def questions(self, row: str, breakdown: str = "all questions") -> list[str]:
        return QUESTION_ID.findall(self.cells[row][breakdown])


def comparison_tables(lines: list[str]) -> list[Comparison]:
    found = []
    for table in tables(lines):
        header, rows = table[0], table[1:]
        by_label = {_label(row[0]): row for row in rows if row}
        if not all(name in by_label for name in ("compared", "left out", "gained", "lost")):
            continue
        columns = {}
        for breakdown, word in zip(BREAKDOWNS, ("all", "single", "multi"), strict=True):
            at = [number for number, cell in enumerate(header) if word in _label(cell)]
            assert len(at) == 1, (
                f"a comparison table has one column for {breakdown}; its header is {header}"
            )
            columns[breakdown] = at[0]
        comparison = Comparison()
        for name in ("compared", "left out", "gained", "lost"):
            row = by_label[name]
            comparison.cells[name] = {
                breakdown: row[column] if column < len(row) else ""
                for breakdown, column in columns.items()
            }
        found.append(comparison)
    return found


def side_by_side(lines: list[str], run_column: str) -> dict[str, tuple[str, str]]:
    """Row label -> (cell of the baseline, cell of the run), from the side-by-side tables
    whose header has a column that names `Baseline` and one that names `run_column`."""
    rows: dict[str, tuple[str, str]] = {}
    for table in tables(lines):
        header = [_label(cell) for cell in table[0]]
        baseline = [number for number, cell in enumerate(header) if "baseline" in cell]
        run = [number for number, cell in enumerate(header) if run_column.lower() in cell]
        if len(baseline) != 1 or len(run) != 1:
            continue
        for row in table[1:]:
            if row and max(baseline[0], run[0]) < len(row):
                rows[_label(row[0])] = (row[baseline[0]], row[run[0]])
    return rows


def cell_of(rows: dict[str, tuple[str, str]], word: str, which: int) -> str:
    """The cell of the one row whose label holds `word`; `which` 0 is the baseline, 1 the
    run."""
    found = [cells for label, cells in rows.items() if word in label]
    assert len(found) == 1, (
        f"one row whose label holds `{word}` in the side-by-side table; got {list(rows)}"
    )
    return found[0][which]


# --- The output of the commands -----------------------------------------------------------------


@dataclass
class Compared:
    compared: int
    left_out: list[str]
    gained: list[str]
    lost: list[str]
    counts: dict[str, int]


def read_compare(lines: list[str]) -> Compared:
    """The lines of `run compare` (spec 2's contracts/cli.md): `compared: N`, then `left
    out:`, `gained:` and `lost:`, each followed by its questions on lines of their own that
    start with two spaces."""
    counts: dict[str, int] = {}
    listed: dict[str, list[str]] = {}
    current = None
    for line in lines:
        match = re.fullmatch(r"(compared|left out|gained|lost): (\d+)", line)
        if match:
            current = match.group(1)
            counts[current] = int(match.group(2))
            listed[current] = []
        elif line.startswith("  ") and current is not None:
            listed[current].append(line.strip())
        else:
            current = None
    assert set(counts) == {"compared", "left out", "gained", "lost"}, lines
    for name in ("left out", "gained", "lost"):
        assert len(listed[name]) == counts[name], f"{name}: {counts[name]} and {listed[name]}"
    return Compared(
        counts["compared"], listed["left out"], listed["gained"], listed["lost"], counts
    )


@dataclass
class Report:
    all_found: dict[str, str]
    share_found: dict[str, str]
    statuses: list[str]
    total_cost: str
    median: str
    p95: str


def read_report(lines: list[str]) -> Report:
    """The numbers of `run report` (spec 2's contracts/cli.md, as spec 3 edited it) that
    section 7 states for a run: the generation list in the three breakdowns, the status
    counts, the total cost of answering and the latency, of all questions."""
    all_found, share_found = {}, {}
    statuses: list[str] = []
    total = median = p95 = None
    for line in lines:
        for breakdown in BREAKDOWNS:
            match = re.fullmatch(
                rf"generation list, {breakdown}: \d+ questions, mean share_found (\S+),"
                r" all_found (\d+ of \d+) \(\S+\)",
                line,
            )
            if match:
                share_found[breakdown], all_found[breakdown] = match.group(1), match.group(2)
        match = re.fullmatch(r"status, all questions: \d+ questions, (.*)", line)
        if match:
            statuses = [part.strip() for part in match.group(1).split(",")]
        match = re.fullmatch(r"cost_usd answering, all questions: .*, total (\S+), .*", line)
        if match:
            total = match.group(1)
        match = re.fullmatch(r"latency_seconds, all questions: .*, median (\S+), p95 (\S+)", line)
        if match:
            median, p95 = match.groups()
    assert len(all_found) == 3 and statuses and total and median and p95, (
        f"the report prints the lines that section 7 states; got {lines}"
    )
    return Report(all_found, share_found, statuses, total, median, p95)


def assert_run_in_cells(rows, which: int, report: Report, label: str, with_lists: bool) -> None:
    """The numbers of a run's report stand in its column of the side-by-side table."""
    if with_lists:
        cell = cell_of(rows, "all_found", which)
        for breakdown, value in report.all_found.items():
            assert value in cell, f"{label}: all_found {breakdown} `{value}` in {cell!r}"
        cell = cell_of(rows, "share_found", which)
        for breakdown, value in report.share_found.items():
            assert value in cell, f"{label}: mean share_found {breakdown} `{value}` in {cell!r}"
    cell = cell_of(rows, "status", which)
    for status in report.statuses:
        assert status in cell, f"{label}: the status count `{status}` in {cell!r}"
    cell = cell_of(rows, "cost of answering", which)
    assert report.total_cost in cell, f"{label}: the cost `{report.total_cost}` in {cell!r}"
    cell = cell_of(rows, "latency", which)
    assert report.median in cell and report.p95 in cell, (
        f"{label}: the latency `{report.median}` and `{report.p95}` in {cell!r}"
    )
