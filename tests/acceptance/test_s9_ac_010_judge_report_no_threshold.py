"""Acceptance test of check AC-010 (specs/009-judge-and-calibration/spec.md, "Acceptance
Checks").

    the command of AC-004
    && python -m wixqa_rag judge report --run 20261101T100000Z-example-a
       --judging "$(ls data/runs-judge/20261101T100000Z-example-a/judgings)"
       --calibration-dir data/calibration --runs-dir data/runs-judge --sets-dir tests/data/sets
       --data-dir tests/data/harness --threshold none

(one line)

→ exit code 0; the report contains `calibration set: example`,
`correct, all items: TPR 1.0000 (4 of 4), TNR 0.7500 (3 of 4)`,
`grounded, all items: TPR 0.7500 (3 of 4), TNR 1.0000 (4 of 4)`, a line for the single-article
and the multi-article items of each criterion and a line for each kind, with the values the
plan computes from `harness-s7.json`, the calibration note, `calibration threshold: none`,
`correct: withheld: no calibration threshold is set`,
`grounded: withheld: no calibration threshold is set` and `judge report: done`.

Covers US3, FR-020, FR-021, FR-024, FR-025, FR-012, SC-002 and SC-004. Task T038: the lines of
the breakdowns and kinds with the values of data-model.md, "The report of the complete
judging". The second test reads the whole report against contracts/cli.md, "`judge report`",
output of AC-010.

Workspace tier.
"""

from _judge_checks import AC_010, NOTE, block_ending_with, failure_text

LINES_OF_THE_SPEC = (
    "calibration set: example",
    "correct, all items: TPR 1.0000 (4 of 4), TNR 0.7500 (3 of 4)",
    "grounded, all items: TPR 0.7500 (3 of 4), TNR 1.0000 (4 of 4)",
    NOTE,
    "calibration threshold: none",
    "correct: withheld: no calibration threshold is set",
    "grounded: withheld: no calibration threshold is set",
    "judge report: done",
)
# data-model.md, "The report of the complete judging", in the words of contracts/cli.md.
LINES_OF_THE_PLAN = (
    "correct, single-article items: TPR 1.0000 (2 of 2), TNR 0.5000 (1 of 2)",
    "correct, multi-article items: TPR 1.0000 (2 of 2), TNR 1.0000 (2 of 2)",
    "correct, kind gold: 4 of 4 decided as known",
    "correct, kind step_removed: 0 of 0 decided as known",
    "correct, kind fact_changed: 1 of 2 decided as known",
    "correct, kind other_answer: 2 of 2 decided as known",
    "grounded, single-article items: TPR 0.5000 (1 of 2), TNR 1.0000 (2 of 2)",
    "grounded, multi-article items: TPR 1.0000 (2 of 2), TNR 1.0000 (2 of 2)",
    "grounded, kind gold_with_articles: 3 of 4 decided as known",
    "grounded, kind statement_added: 2 of 2 decided as known",
    "grounded, kind other_context: 2 of 2 decided as known",
)

# contracts/cli.md, "`judge report`", output of AC-010, without the line `judging:`.
OUTPUT_OF_THE_CONTRACT = [
    "run: 20261101T100000Z-example-a",
    "calibration set: example",
    "judge config: harness",
    "judge model: stand-in-judge",
    "items: 16, judged 16, error 0, timeout 0, call_limit 0, not_judged 0",
    "questions: 8, judged 4, not_answered 4, error 0, timeout 0, call_limit 0, not_judged 0",
    "judging complete: yes",
    "cost of judging the answers: 0.00576000 total, 0.00072000 per question",
    "cost of judging the calibration set: 0.00608000 total, 0.00038000 per item",
    "correct, all items: TPR 1.0000 (4 of 4), TNR 0.7500 (3 of 4)",
    *LINES_OF_THE_PLAN[:6],
    "grounded, all items: TPR 0.7500 (3 of 4), TNR 1.0000 (4 of 4)",
    *LINES_OF_THE_PLAN[6:],
    NOTE,
    "calibration threshold: none",
    "correct: withheld: no calibration threshold is set",
    "grounded: withheld: no calibration threshold is set",
    "judge report: done",
]


def test_ac_010_the_report_gives_the_rates_and_withholds_every_figure(
    run_command, judge_check_data
):
    """AC-010: TPR and TNR of each criterion with numerators and denominators, in the three
    breakdowns and for each kind; the note; no threshold, so both figures are withheld."""
    result = run_command(AC_010)

    assert result.exit_code == 0, (
        f"AC-010: exit code 0 expected, got {result.exit_code}. {failure_text(result)}"
    )
    report = block_ending_with(result, "judge report:")
    for line in LINES_OF_THE_SPEC + LINES_OF_THE_PLAN:
        assert line in report, f"AC-010: the report contains `{line}`; got {report}"
    assert report[-1] == "judge report: done"
    figures = [
        line
        for line in report
        if line.startswith(("correct, all questions", "grounded, all questions"))
    ]
    assert figures == [], "SC-004: without a recorded threshold no figure of the judge is printed"


def test_ac_010_the_report_is_that_of_the_contract(run_command, judge_check_data):
    """contracts/cli.md, "`judge report`", output of AC-010, line by line.

    Changed after the code (2026-12-01): AC-010 is the command of AC-004 followed by the
    report, and AC-004 ends with `sha256sum -c`, whose `<path>: OK` lines stand in the same
    block of the output as the report. They are left out here, as the test of AC-006 does; the
    lines of the report are compared as before."""
    result = run_command(AC_010)
    assert result.exit_code == 0, failure_text(result)
    report = block_ending_with(result, "judge report:")
    report = [line for line in report if not line.endswith(": OK")]  # `sha256sum -c` before it
    assert report[0] == "run: 20261101T100000Z-example-a"
    assert report[1].startswith("judging: ") and report[1].endswith("Z-harness"), report[1]
    assert [report[0], *report[2:]] == OUTPUT_OF_THE_CONTRACT
