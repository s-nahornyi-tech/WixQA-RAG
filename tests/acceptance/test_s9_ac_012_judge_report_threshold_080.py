"""Acceptance test of check AC-012 (specs/009-judge-and-calibration/spec.md, "Acceptance
Checks").

    the command of AC-010 with --threshold tests/data/calibration/threshold-080.json

→ the report contains `correct: withheld: TNR 0.7500 is below 0.8000` and
`grounded: withheld: TPR 0.7500 is below 0.8000`, and no line that starts with
`correct, all questions: 3 of 8` or `grounded, all questions: 3 of 4`.

Covers US3, FR-021 and FR-022. Task T040. The second test reads the lines from
`calibration threshold:` on against contracts/cli.md.

Workspace tier.
"""

from _judge_checks import AC_012, NOTE, block_ending_with, failure_text

FROM_THE_THRESHOLD = [
    "calibration threshold: TPR 0.8000, TNR 0.8000",
    "correct: withheld: TNR 0.7500 is below 0.8000",
    "grounded: withheld: TPR 0.7500 is below 0.8000",
    "judge report: done",
]


def test_ac_012_each_figure_is_withheld_naming_the_rate_below_the_threshold(
    run_command, judge_check_data
):
    result = run_command(AC_012)

    assert result.exit_code == 0, (
        f"AC-012: exit code 0 expected, got {result.exit_code}. {failure_text(result)}"
    )
    report = block_ending_with(result, "judge report:")
    assert "correct: withheld: TNR 0.7500 is below 0.8000" in report, report
    assert "grounded: withheld: TPR 0.7500 is below 0.8000" in report, report
    for start in ("correct, all questions: 3 of 8", "grounded, all questions: 3 of 4"):
        assert not [line for line in report if line.startswith(start)], (
            f"AC-012: no line starts with `{start}`; got {report}"
        )
    assert NOTE in report, "FR-012: every report that prints a rate carries the note"


def test_ac_012_the_lines_from_the_threshold_on_are_those_of_the_contract(
    run_command, judge_check_data
):
    result = run_command(AC_012)
    assert result.exit_code == 0, failure_text(result)
    report = block_ending_with(result, "judge report:")
    at = report.index(FROM_THE_THRESHOLD[0])
    assert report[at - 1] == NOTE
    assert report[at:] == FROM_THE_THRESHOLD
