"""Acceptance test of check AC-010 (specs/005-exp-title-in-passage/spec.md, "Acceptance Checks").

    the commands of AC-009,
    && q=$(sed -n 's/^- Repeat run: `\\([^`]*\\)`$/\\1/p' specs/004-exp-more-passages/experiment.md)
    && test -n "$q"
    && grep -qx -- "- Repeat run (spec 004): \\`$q\\`" specs/005-exp-title-in-passage/experiment.md
    && python -m wixqa_rag run report --run "$b" && python -m wixqa_rag run report --run "$e"

(one line)

→ exit code 0; in section 7 of `experiment.md`, the counts of compared, left out, gained and
lost over all questions and the identifiers under gained and lost are those that the
comparison printed; gained and lost among the single-article and the multi-article questions
add up to those over all questions; for each run, the `all_found` and mean `share_found` of
the generation list in the three breakdowns, the status counts, the total cost of answering
and the median and 95th percentile of the latency are those of its report; and the measured
difference that section 7 gives for the repeat run is the one recorded in spec 004's
experiment document.

Covers US4, FR-017, FR-019 and SC-006.

**How section 7 is read.** Neither the spec nor the plan fixes the form of section 7. The test
reads it with the helpers of tests/acceptance/_experiment_document.py, by the tables of the
project's experiment template, in the order that section 7 of this feature's
`experiment.md` announces ("1. The index ... 2. The result of the title before each passage
... 3. The measured difference between two runs of one config, copied from spec 004's
experiment document"):

- section 7 holds exactly two comparison tables (rows `Compared`, `Left out`, `Gained`,
  `Lost`; columns for all, single-article and multi-article questions): the first is that of
  the experiment run, the second that of the repeat run of spec 004;
- the numbers of each run stand in a side-by-side table with a column `Baseline` and a column
  `Experiment`, written as `run report` prints them;
- "the measured difference ... is the one recorded in spec 004's experiment document" is read
  as: the comparison table of the repeat run holds, in every cell, the counts and the
  identifiers of the first comparison table of section 7 of spec 004's `experiment.md`, and a
  side-by-side table with the columns `Baseline` and `Repeat` holds, in the column of the
  repeat run, the numbers of the rows for the status counts, the cost of answering and the
  latency of spec 004's table with the same columns.

The command reads the registry of the study and the two experiment documents, and writes
nothing. Until the run is recorded and section 7 is written (tasks.md, T037 to T039),
`experiment.md` names no experiment run and the command ends with exit code 1. The test
carries the marker `experiment` and is left out of every tier until T040.

Since 2026-12-04 (issue #37) the check reads the former baseline, the baseline accepted on
2026-11-30, from `evals/baseline.json` and no longer from the line `- Former baseline run:` of
`PROJECT.md`; `python -m wixqa_rag baseline check` confirms that the file and the line agree.
"""

import re
from pathlib import Path

import pytest
from _experiment_document import (
    BREAKDOWNS,
    assert_run_in_cells,
    cell_of,
    comparison_tables,
    read_compare,
    read_report,
    section_7,
    side_by_side,
)

pytestmark = pytest.mark.experiment

THIS_DOCUMENT = Path("specs/005-exp-title-in-passage/experiment.md")
SPEC_004_DOCUMENT = Path("specs/004-exp-more-passages/experiment.md")

AC_009 = (
    "b=$(jq -r '.baselines[] | select(.accepted == \"2026-11-30\") | .run' evals/baseline.json)"
    " && e=$(sed -n 's/^- Experiment run: `\\([^`]*\\)`$/\\1/p'"
    " specs/005-exp-title-in-passage/experiment.md)"
    ' && test "$b" = 20261129T223523Z-baseline && test -n "$e"'
    ' && python -m wixqa_rag run check && python -m wixqa_rag run check --run "$e"'
    ' && python -m wixqa_rag run compare --first "$b" --second "$e"'
)
COMMAND = (
    f"{AC_009}"
    " && q=$(sed -n 's/^- Repeat run: `\\([^`]*\\)`$/\\1/p'"
    " specs/004-exp-more-passages/experiment.md)"
    ' && test -n "$q"'
    ' && grep -qx -- "- Repeat run (spec 004): \\`$q\\`"'
    " specs/005-exp-title-in-passage/experiment.md"
    ' && python -m wixqa_rag run report --run "$b"'
    ' && python -m wixqa_rag run report --run "$e"'
)

ROWS = ("compared", "left out", "gained", "lost")


def numbers(cell: str) -> list[str]:
    return re.findall(r"\d+(?:\.\d+)?", cell)


def test_ac_010_section_7_holds_the_comparison_both_reports_and_the_repeat_run(
    run_command, repository_root
):
    """AC-010: the comparison of the experiment run with the baseline run and the numbers of
    both runs stand in section 7 as the commands printed them, and the measured difference of
    the repeat run is that of spec 004's experiment document."""
    result = run_command(COMMAND)

    assert result.exit_code == 0, (
        f"AC-010: exit code 0 expected, got {result.exit_code}. Standard output:\n"
        f"{result.stdout}\nStandard error:\n{result.stderr}"
    )
    blocks = result.blocks()
    assert len(blocks) == 5, (
        "AC-010: two checks, a comparison and two reports, each with its verdict line; got "
        f"{blocks}"
    )
    compared = read_compare(blocks[2])
    of_baseline, of_experiment = read_report(blocks[3]), read_report(blocks[4])

    lines = section_7((repository_root / THIS_DOCUMENT).read_text(encoding="utf-8"))
    tables = comparison_tables(lines)
    assert len(tables) == 2, (
        "section 7 holds two comparison tables, the experiment run first and the repeat run of "
        f"spec 004 second; it holds {len(tables)}"
    )
    table, repeat = tables

    assert table.count("compared") == compared.compared
    assert table.count("left out") == len(compared.left_out)
    assert table.count("gained") == len(compared.gained)
    assert table.count("lost") == len(compared.lost)
    assert sorted(table.questions("gained")) == sorted(compared.gained), (
        "AC-010: the identifiers under gained are those that the comparison printed"
    )
    assert sorted(table.questions("lost")) == sorted(compared.lost), (
        "AC-010: the identifiers under lost are those that the comparison printed"
    )
    for row in ("gained", "lost"):
        assert table.count(row, "single-article") + table.count(row, "multi-article") == (
            table.count(row)
        ), f"AC-010: {row} among single- and multi-article questions add up to all questions"

    rows = side_by_side(lines, "Experiment")
    assert rows, "section 7 has a table with the columns `Baseline` and `Experiment`"
    assert_run_in_cells(rows, 0, of_baseline, "the baseline run", with_lists=True)
    assert_run_in_cells(rows, 1, of_experiment, "the experiment run", with_lists=True)

    # The measured difference of the repeat run, against spec 004's experiment document.
    of_004 = section_7((repository_root / SPEC_004_DOCUMENT).read_text(encoding="utf-8"))
    recorded = comparison_tables(of_004)[0]
    for row in ROWS:
        for breakdown in BREAKDOWNS:
            assert repeat.count(row, breakdown) == recorded.count(row, breakdown), (
                f"AC-010: the repeat run, {row}, {breakdown}: the count of spec 004's document"
            )
            assert sorted(repeat.questions(row, breakdown)) == sorted(
                recorded.questions(row, breakdown)
            ), f"AC-010: the repeat run, {row}, {breakdown}: the questions of spec 004"

    here, there = side_by_side(lines, "Repeat"), side_by_side(of_004, "Repeat")
    assert here, "section 7 has a table with the columns `Baseline` and `Repeat`"
    for word in ("status", "cost of answering", "latency"):
        assert numbers(cell_of(here, word, 1)) == numbers(cell_of(there, word, 1)), (
            f"AC-010: the repeat run's `{word}` is that of spec 004's experiment document"
        )
