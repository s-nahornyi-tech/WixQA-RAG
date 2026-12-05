"""Acceptance test of check AC-011 (specs/004-exp-more-passages/spec.md, "Acceptance Checks").

    the commands of AC-010,
    && python -m wixqa_rag run report --run "$b" && python -m wixqa_rag run report --run "$e"

(one line)

→ exit code 0; in section 7 of `experiment.md`, the counts of compared, left out, gained and
lost over all questions and the identifiers under gained and lost are those that the
comparison printed; gained and lost among the single-article and the multi-article questions
add up to those over all questions; and for each run, the `all_found` and mean `share_found`
of the generation list in the three breakdowns, the status counts, the total cost of
answering and the median and 95th percentile of the latency are those of its report.

Covers US3, FR-014, FR-015 and SC-005.

How section 7 is read is set out in tests/acceptance/_experiment_document.py: the spec does
not fix its form, so the test reads it by the tables of the project's experiment template and
by the order that section 7 announces; the result of k = 10 is the second comparison table and
the side-by-side table with the columns `Baseline` and `Experiment`.

The command reads the registry of the study and writes nothing. Until the runs are recorded
and section 7 is written (tasks.md, T034 to T036), `experiment.md` names no experiment run and
the command ends with exit code 1. The test carries the marker `experiment` and is left out of
every tier until T037.

Since 2026-12-04 (issue #37) the check reads the former baseline, the baseline accepted on
2026-11-30, from `evals/baseline.json` and no longer from the line `- Former baseline run:` of
`PROJECT.md`; `python -m wixqa_rag baseline check` confirms that the file and the line agree.
"""

import pytest
from _experiment_document import (
    EXPERIMENT_DOCUMENT,
    assert_run_in_cells,
    comparison_tables,
    read_compare,
    read_report,
    section_7,
    side_by_side,
)

pytestmark = pytest.mark.experiment

AC_010 = (
    "b=$(jq -r '.baselines[] | select(.accepted == \"2026-11-30\") | .run' evals/baseline.json)"
    " && e=$(sed -n 's/^- Experiment run: `\\([^`]*\\)`$/\\1/p'"
    " specs/004-exp-more-passages/experiment.md)"
    ' && test "$b" = 20261129T223523Z-baseline && test -n "$e"'
    ' && python -m wixqa_rag run check && python -m wixqa_rag run check --run "$e"'
    ' && python -m wixqa_rag run compare --first "$b" --second "$e"'
)
COMMAND = (
    f'{AC_010} && python -m wixqa_rag run report --run "$b"'
    ' && python -m wixqa_rag run report --run "$e"'
)


def test_ac_011_section_7_holds_the_numbers_of_the_comparison_and_of_both_reports(
    run_command, repository_root
):
    """AC-011: the comparison of k = 10 with the baseline run, and the numbers of both runs,
    stand in section 7 as the commands printed them."""
    result = run_command(COMMAND)

    assert result.exit_code == 0, (
        f"AC-011: exit code 0 expected, got {result.exit_code}. Standard output:\n"
        f"{result.stdout}\nStandard error:\n{result.stderr}"
    )
    blocks = result.blocks()
    assert len(blocks) == 5, (
        "AC-011: two checks, a comparison and two reports, each with its verdict line; got "
        f"{blocks}"
    )
    compared = read_compare(blocks[2])
    of_baseline, of_experiment = read_report(blocks[3]), read_report(blocks[4])

    lines = section_7((repository_root / EXPERIMENT_DOCUMENT).read_text(encoding="utf-8"))
    tables = comparison_tables(lines)
    assert len(tables) == 2, (
        "section 7 holds two comparison tables, the repeat run first and the run of k = 10 "
        f"second; it holds {len(tables)}"
    )
    table = tables[1]
    assert table.count("compared") == compared.compared
    assert table.count("left out") == len(compared.left_out)
    assert table.count("gained") == len(compared.gained)
    assert table.count("lost") == len(compared.lost)
    assert sorted(table.questions("gained")) == sorted(compared.gained), (
        "AC-011: the identifiers under gained are those that the comparison printed"
    )
    assert sorted(table.questions("lost")) == sorted(compared.lost), (
        "AC-011: the identifiers under lost are those that the comparison printed"
    )
    for row in ("gained", "lost"):
        assert table.count(row, "single-article") + table.count(row, "multi-article") == (
            table.count(row)
        ), f"AC-011: {row} among single- and multi-article questions add up to all questions"

    rows = side_by_side(lines, "Experiment")
    assert rows, "section 7 has a table with the columns `Baseline` and `Experiment`"
    assert_run_in_cells(rows, 0, of_baseline, "the baseline run", with_lists=True)
    assert_run_in_cells(rows, 1, of_experiment, "the experiment run", with_lists=True)
