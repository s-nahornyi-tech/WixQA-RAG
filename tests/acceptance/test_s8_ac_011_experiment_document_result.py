"""Acceptance test of check AC-011 (specs/008-exp-combination/spec.md, "Acceptance Checks").

    the commands of AC-010,
    && python -m wixqa_rag run report --run "$b" && python -m wixqa_rag run report --run "$c"

(one line)

→ exit code 0; in section 7 of `experiment.md`, the counts of compared, left out, gained and
lost over all questions and the identifiers under gained and lost are those that the
comparison with the baseline run printed, and those of the comparison with
`20261130T004700Z-exp-k10` are those that it printed; gained and lost among the
single-article and the multi-article questions add up to those over all questions; for each
run, `all_found` and mean `share_found` of the generation list and of the retrieved list in
the three breakdowns, the status counts, the total cost of answering and the median and 95th
percentile of the latency are those of its report; section 7 states that the verdict is about
the four changes taken together and that the comparison with `20261130T004700Z-exp-k10`
decides nothing; and section 8 names the baseline run, the four measuring runs and spec 004's
repeat run.

Covers US4, FR-023, FR-024, FR-025, FR-026 and SC-005.

How section 7 is read is set out in tests/acceptance/_combination_document.py: the spec does
not fix its form, so the test reads it by the tables of the project's experiment template,
each comparison found by the line above it that names its two runs after `--first` and
`--second`, and the side-by-side table by its columns `Baseline` and `Combination`. "Gained
and lost among the single-article and the multi-article questions add up" is read for the
comparison with the baseline run, which FR-023 asks to break down, and for the comparison with
the k = 10 run where its table has those columns. "Spec 004's repeat run" is the run that the
line ``- Repeat run: `<id>` `` of `specs/004-exp-more-passages/experiment.md` names, as for
spec 006's AC-009. Section 8 is every line after the heading `## 8.` and before the next
heading `## ` (spec 6's reading). The four measuring runs are those of AC-009 and
contracts/records.md.

The command reads the registry of the study and writes nothing. Until the run is recorded and
sections 7 and 8 are written (tasks.md, T041 to T044), `experiment.md` names no combination
run and the command ends with exit code 1. The test carries the marker `experiment` and is
left out of every tier until T045.

Since 2026-12-04 (issue #37) the check reads the former baseline, the baseline accepted on
2026-11-30, from `evals/baseline.json` and no longer from the line `- Former baseline run:` of
`PROJECT.md`; `python -m wixqa_rag baseline check` confirms that the file and the line agree.
"""

import pytest
from _combination_document import (
    EXPERIMENT_DOCUMENT,
    SPEC_004_DOCUMENT,
    comparison_under,
    side_by_side_rows,
    states_four_changes_together,
    states_k10_decides_nothing,
)
from _experiment_document import read_compare
from _experiment_document_006 import named_line, section
from _rerank_document import assert_run_in_cells, read_report_of_both_lists

pytestmark = pytest.mark.experiment

BASELINE = "20261129T223523Z-baseline"
K10 = "20261130T004700Z-exp-k10"
MEASURING_RUNS = (
    "20261130T085525Z-exp-title",
    "20261130T080441Z-exp-rerank-n50",
    "20261130T093313Z-exp-hybrid",
    K10,
)

AC_010 = (
    "b=$(jq -r '.baselines[] | select(.accepted == \"2026-11-30\") | .run' evals/baseline.json)"
    " && c=$(sed -n 's/^- Combination run: `\\([^`]*\\)`$/\\1/p'"
    " specs/008-exp-combination/experiment.md)"
    ' && test "$b" = 20261129T223523Z-baseline && test -n "$c"'
    " && printf '%s\\n'"
    " '1e8cead7eb80a3151e5b05d4c3b2e1dc4e926ae3d9b8267f8631d4e960741903"
    "  evals/runs/20261129T223523Z-baseline/run.json'"
    " 'fcc4c47a881572178b653b22b1a8883397a63ecf8aa09597bc48d2373721c0f5"
    "  evals/runs/20261130T004700Z-exp-k10/run.json'"
    " 'b3c2c46fad1c6fa11414b9c8784204b0cf2f3526a9e0879cea65012e213ec5d8"
    "  evals/runs/20261130T085525Z-exp-title/run.json'"
    " '8313b9144cbd79eddbb821337ed57669f0cf8120e9a89c8752188130b040100e"
    "  evals/runs/20261130T093313Z-exp-hybrid/run.json'"
    " '5daff944e5bc623209cd0c45421d7d92744db9c4300b2ae4739f303c8bed6b92"
    "  evals/runs/20261130T080441Z-exp-rerank-n50/run.json'"
    " | sha256sum --check"
    ' && python -m wixqa_rag run check && python -m wixqa_rag run check --run "$c"'
    ' && python -m wixqa_rag run compare --first "$b" --second "$c"'
    ' && python -m wixqa_rag run compare --first 20261130T004700Z-exp-k10 --second "$c"'
)
COMMAND = (
    f'{AC_010} && python -m wixqa_rag run report --run "$b"'
    ' && python -m wixqa_rag run report --run "$c"'
)


def assert_table_holds(table, compared, label: str, breakdowns_required: bool) -> None:
    """The counts over all questions and the identifiers under gained and lost are those
    that the comparison printed; gained and lost of the breakdowns add up."""
    assert table.count("compared") == compared.compared, f"AC-011: {label}, compared"
    assert table.count("left out") == len(compared.left_out), f"AC-011: {label}, left out"
    assert table.count("gained") == len(compared.gained), f"AC-011: {label}, gained"
    assert table.count("lost") == len(compared.lost), f"AC-011: {label}, lost"
    assert sorted(table.questions("gained")) == sorted(compared.gained), (
        f"AC-011: {label}, the identifiers under gained are those that the comparison printed"
    )
    assert sorted(table.questions("lost")) == sorted(compared.lost), (
        f"AC-011: {label}, the identifiers under lost are those that the comparison printed"
    )
    has_breakdowns = table.has("single-article") and table.has("multi-article")
    if breakdowns_required:
        assert has_breakdowns, (
            f"FR-023: {label} has columns for single-article and multi-article questions"
        )
    if has_breakdowns:
        for row in ("gained", "lost"):
            assert table.count(row, "single-article") + table.count(row, "multi-article") == (
                table.count(row)
            ), f"AC-011: {label}, {row} among single- and multi-article questions add up"


def test_ac_011_sections_7_and_8_hold_the_numbers_of_the_commands(run_command, repository_root):
    """AC-011, every result that the check names."""
    result = run_command(COMMAND)

    assert result.exit_code == 0, (
        f"AC-011: exit code 0 expected, got {result.exit_code}. Standard output:\n"
        f"{result.stdout}\nStandard error:\n{result.stderr}"
    )
    blocks = result.blocks()
    assert len(blocks) == 6, (
        "AC-011: two checks, two comparisons and two reports, each with its verdict line; got "
        f"{blocks}"
    )
    with_baseline, with_k10 = read_compare(blocks[2]), read_compare(blocks[3])
    of_baseline = read_report_of_both_lists(blocks[4])
    of_combination = read_report_of_both_lists(blocks[5])

    text = (repository_root / EXPERIMENT_DOCUMENT).read_text(encoding="utf-8")
    run = named_line(text, "- Combination run: ")
    lines = section(text, 7)

    assert_table_holds(
        comparison_under(lines, BASELINE, run),
        with_baseline,
        "the comparison with the baseline run",
        breakdowns_required=True,
    )
    assert_table_holds(
        comparison_under(lines, K10, run),
        with_k10,
        f"the comparison with {K10}",
        breakdowns_required=False,
    )

    rows = side_by_side_rows(lines)
    assert rows, "section 7 has a table with the columns `Baseline` and `Combination`"
    assert_run_in_cells(rows, 0, of_baseline, "the baseline run")
    assert_run_in_cells(rows, 1, of_combination, "the combination run")

    assert states_four_changes_together(lines), (
        "AC-011 and FR-025: section 7 states that the verdict is about the four changes taken "
        "together"
    )
    assert states_k10_decides_nothing(lines, K10), (
        f"AC-011 and FR-024: section 7 states that the comparison with {K10} decides nothing"
    )

    decision = "\n".join(section(text, 8))
    repeat = named_line(
        (repository_root / SPEC_004_DOCUMENT).read_text(encoding="utf-8"), "- Repeat run: "
    )
    for named, what in (
        (BASELINE, "the baseline run"),
        *((measuring, "a measuring run") for measuring in MEASURING_RUNS),
        (repeat, "spec 004's repeat run"),
    ):
        assert named in decision, f"AC-011 and FR-026: section 8 names {what} `{named}`"
