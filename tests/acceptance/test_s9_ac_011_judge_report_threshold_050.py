"""Acceptance test of check AC-011 (specs/009-judge-and-calibration/spec.md, "Acceptance
Checks").

    the command of AC-010 with --threshold tests/data/calibration/threshold-050.json

→ the report contains `calibration threshold: TPR 0.5000, TNR 0.5000`,
`correct, all questions: 3 of 8 (0.3750)`, a line for each of the two other breakdowns of
`correct`, `grounded, all questions: 3 of 4 (0.7500)`, and the calibration note.

Covers US3, FR-021, FR-022, FR-023 and SC-004. Task T039: the three breakdowns of each figure
with the values of data-model.md, "The report of the complete judging": `correct` 2 of 4 and
1 of 4, `grounded` 2 of 2 and 1 of 2. The second test reads the lines from
`calibration threshold:` on against contracts/cli.md, with the line
`correct, no_answer of the run: 1 of 8 questions` after the three lines of `correct`, added by
amendment C of specs/010-baseline-k10-judged/spec.md (its contracts/commands.md).

Workspace tier.
"""

from _judge_checks import AC_011, NOTE, block_ending_with, failure_text

# contracts/cli.md, "`judge report`", with `threshold-050.json`, from `calibration threshold:`.
FROM_THE_THRESHOLD = [
    "calibration threshold: TPR 0.5000, TNR 0.5000",
    "correct, all questions: 3 of 8 (0.3750)",
    "correct, single-article questions: 2 of 4 (0.5000)",
    "correct, multi-article questions: 1 of 4 (0.2500)",
    "correct, no_answer of the run: 1 of 8 questions",
    "grounded, all questions: 3 of 4 (0.7500)",
    "grounded, single-article questions: 2 of 2 (1.0000)",
    "grounded, multi-article questions: 1 of 2 (0.5000)",
    "judge report: done",
]


def test_ac_011_both_figures_are_printed_when_both_rates_reach_the_threshold(
    run_command, judge_check_data
):
    """AC-011: with a threshold of 0.5 for both rates, both criteria reach it, and each
    figure is printed in its three breakdowns with its denominators."""
    result = run_command(AC_011)

    assert result.exit_code == 0, (
        f"AC-011: exit code 0 expected, got {result.exit_code}. {failure_text(result)}"
    )
    report = block_ending_with(result, "judge report:")
    for line in FROM_THE_THRESHOLD[:-1] + [NOTE]:
        assert line in report, f"AC-011: the report contains `{line}`; got {report}"
    assert not [line for line in report if "withheld" in line], report
    # FR-021: the figures stand next to the rates they rest on.
    assert "correct, all items: TPR 1.0000 (4 of 4), TNR 0.7500 (3 of 4)" in report


def test_ac_011_the_lines_from_the_threshold_on_are_those_of_the_contract(
    run_command, judge_check_data
):
    """contracts/cli.md: "The calibration note stands before `calibration threshold:` in
    every report"; the lines from the threshold on."""
    result = run_command(AC_011)
    assert result.exit_code == 0, failure_text(result)
    report = block_ending_with(result, "judge report:")
    at = report.index("calibration threshold: TPR 0.5000, TNR 0.5000")
    assert report[at - 1] == NOTE
    assert report[at:] == FROM_THE_THRESHOLD
