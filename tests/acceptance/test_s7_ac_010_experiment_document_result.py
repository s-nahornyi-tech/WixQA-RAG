"""Acceptance test of check AC-010 (specs/007-exp-reranker/spec.md, "Acceptance Checks").

    the commands of AC-009,
    && python -m wixqa_rag run report --run "$b" && python -m wixqa_rag run report --run "$e"

(one line)

→ exit code 0; in section 7 of `experiment.md`, the counts of compared, left out, gained and
lost over all questions and the identifiers under gained and lost are those that the
comparison printed; gained and lost among the single-article and the multi-article questions
add up to those over all questions; and for each run, the `all_found` and mean `share_found`
of the generation list and of the retrieved list in the three breakdowns, the status counts,
the total cost of answering and the median and 95th percentile of the latency are those of
its report.

Covers US3, FR-020, FR-021 and SC-005.

How section 7 is read is set out in tests/acceptance/_rerank_document.py: the spec does not
fix its form, so the test reads it by the tables of the project's experiment template, with
rows for both lists: the comparison table under the line that names the experiment run after
`--second`, and the side-by-side table with the columns `Baseline` and `Experiment`.

The command reads the registry of the study and writes nothing. Until the run is recorded and
section 7 is written (tasks.md, T046 and T047), `experiment.md` names no experiment run and
the command ends with exit code 1. The test carries the marker `experiment` and is left out
of every tier until T048.

Since 2026-12-04 (issue #37) the check reads the former baseline, the baseline accepted on
2026-11-30, from `evals/baseline.json` and no longer from the line `- Former baseline run:` of
`PROJECT.md`; `python -m wixqa_rag baseline check` confirms that the file and the line agree.
"""

import pytest
from _experiment_document import read_compare, section_7
from _rerank_document import (
    EXPERIMENT_DOCUMENT,
    assert_run_in_cells,
    comparison_of,
    read_report_of_both_lists,
    side_by_side_rows,
)

pytestmark = pytest.mark.experiment

AC_009 = (
    "b=$(jq -r '.baselines[] | select(.accepted == \"2026-11-30\") | .run' evals/baseline.json)"
    " && e=$(sed -n 's/^- Experiment run: `\\([^`]*\\)`$/\\1/p'"
    " specs/007-exp-reranker/experiment.md)"
    ' && test "$b" = 20261129T223523Z-baseline && test -n "$e"'
    ' && python -m wixqa_rag run check && python -m wixqa_rag run check --run "$e"'
    ' && python -m wixqa_rag run compare --first "$b" --second "$e"'
)
COMMAND = (
    f'{AC_009} && python -m wixqa_rag run report --run "$b"'
    ' && python -m wixqa_rag run report --run "$e"'
)


def experiment_run(text: str) -> str:
    lines = [line for line in text.split("\n") if line.startswith("- Experiment run: `")]
    assert len(lines) == 1 and lines[0].endswith("`"), (
        f"experiment.md names the experiment run once, between backticks; got {lines}"
    )
    return lines[0][len("- Experiment run: `") : -1]


def test_ac_010_section_7_holds_the_numbers_of_the_comparison_and_of_both_reports(
    run_command, repository_root
):
    """AC-010: the comparison with the baseline run, and the numbers of both lists of both
    runs, stand in section 7 as the commands printed them."""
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
    of_baseline = read_report_of_both_lists(blocks[3])
    of_experiment = read_report_of_both_lists(blocks[4])

    text = (repository_root / EXPERIMENT_DOCUMENT).read_text(encoding="utf-8")
    lines = section_7(text)
    table = comparison_of(lines, experiment_run(text))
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

    rows = side_by_side_rows(lines)
    assert rows, "section 7 has a table with the columns `Baseline` and `Experiment`"
    assert_run_in_cells(rows, 0, of_baseline, "the baseline run")
    assert_run_in_cells(rows, 1, of_experiment, "the experiment run")
