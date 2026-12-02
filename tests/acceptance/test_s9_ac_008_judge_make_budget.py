"""Acceptance test of check AC-008 (specs/009-judge-and-calibration/spec.md, "Acceptance
Checks").

    <the build of AC-001> && <the copy of AC-004>
    && env -u OPENAI_API_KEY python -m wixqa_rag judge make --run 20261101T100000Z-example-a
       --calibration-set example --calibration-dir data/calibration
       --judge-config tests/data/judges/harness.json --name budget --budget-usd B
       --stand-in tests/data/stand-in --data-dir tests/data/harness --sets-dir tests/data/sets
       --runs-dir data/runs-judge; test $? -eq 3

(one line, B = 0.015)

→ exit code 0; the output contains `items judged: 16`, `questions judged: 2`,
`not_judged: 2`, `judging complete: no`, a `reason:` line that names the budget and
`judge make: stopped`; a `judge report` of that judging withholds every figure with the reason
that the judging is incomplete and prints no rate.

Covers US1, FR-017 and SC-005. Task T024: B = 0.015 (data-model.md, "The budget B of
AC-008"): before `hxa-003` the judging has spent 0.00896000 and that answer can cost 0.00735800,
so it stops; `spent_usd: 0.00896000`. The report is typed with the options of AC-010 and
`--judging` naming the judging; it prints no line that starts with `correct, ` or `grounded, `.

Workspace tier.
"""

from _judge_checks import (
    AC_008,
    NOTE,
    RUN,
    block_ending_with,
    failure_text,
    judgings_of,
    read_lines,
    value_of,
)

LINES_OF_THE_SPEC = (
    "items judged: 16",
    "questions judged: 2",
    "not_judged: 2",
    "judging complete: no",
    "judge make: stopped",
)
# contracts/cli.md, "`judge make`", output of AC-008.
REASON = (
    "the judging stopped at its budget of 0.01500000 before hxa-003: 0.00896000 spent, and this"
    " answer can cost 0.00735800"
)


def report_line(judging: str) -> str:
    return (
        f"python -m wixqa_rag judge report --run {RUN} --judging {judging}"
        " --calibration-dir data/calibration --runs-dir data/runs-judge"
        " --sets-dir tests/data/sets --data-dir tests/data/harness --threshold none"
    )


def test_ac_008_the_judging_stops_at_its_budget_and_is_never_reported(
    run_command, judge_check_data
):
    """AC-008: the judging stops before the answer that could pass the budget, is recorded as
    incomplete, and its report withholds every figure and prints no rate."""
    result = run_command(AC_008)

    assert result.exit_code == 0, (
        f"AC-008: exit code 0 expected (`judge make` ends with 3), got {result.exit_code}. "
        f"{failure_text(result)}"
    )
    make = block_ending_with(result, "judge make:")
    for line in LINES_OF_THE_SPEC:
        assert line in make, f"AC-008: the output contains `{line}`; got {make}"
    assert make[-1] == "judge make: stopped"
    reasons = [line for line in make if line.startswith("reason: ")]
    assert len(reasons) == 1 and "budget" in reasons[0], f"a reason names the budget: {reasons}"
    assert make[-2] == reasons[0], "the `reason:` line stands before `stopped`"
    assert value_of(make, "spent_usd") == "0.00896000"

    judgings = judgings_of(judge_check_data / "runs-judge")
    assert len(judgings) == 1 and judgings[0].endswith("Z-budget"), judgings
    folder = judge_check_data / "runs-judge" / RUN / "judgings" / judgings[0]
    statuses = {e["question_id"]: e["status"] for e in read_lines(folder / "questions.jsonl")}
    assert statuses == {
        "hxa-001": "judged",
        "hxa-002": "judged",
        "hxa-003": "not_judged",
        "hxa-004": "not_answered",
        "hxa-005": "not_answered",
        "hxb-001": "not_answered",
        "hxb-002": "not_answered",
        "hxb-003": "not_judged",
    }, "plan.md, point 4: a question whose run entry is not answered keeps `not_answered`"
    assert {e["status"] for e in read_lines(folder / "items.jsonl")} == {"judged"}

    report = run_command(report_line(judgings[0]))
    assert report.exit_code == 0, failure_text(report)
    assert "correct: withheld: the judging is incomplete" in report.lines, report.lines
    assert "grounded: withheld: the judging is incomplete" in report.lines, report.lines
    rates = [line for line in report.lines if line.startswith(("correct, ", "grounded, "))]
    assert rates == [], f"AC-008: the report prints no rate; got {rates}"
    assert NOTE in report.lines, "User Story 3: every report carries the note"
    assert report.last_line == "judge report: done"


def test_ac_008_the_output_is_that_of_the_contract(run_command, judge_check_data):
    """contracts/cli.md, "`judge make`", output of AC-008: the question lines, the budget, what
    was spent, the record, its check, the reason and the verdict; and "An incomplete judging
    (AC-008)" of "`judge report`"."""
    result = run_command(AC_008)
    assert result.exit_code == 0, failure_text(result)
    make = block_ending_with(result, "judge make:")
    judging = judgings_of(judge_check_data / "runs-judge")[0]
    at = make.index("questions judged: 2")
    assert make[at : at + 7] == [
        "questions judged: 2",
        "not_answered: 4",
        "questions error: 0",
        "questions timeout: 0",
        "questions call_limit: 0",
        "not_judged: 2",
        "judging complete: no",
    ]
    assert make[-6:] == [
        "budget_usd: 0.01500000",
        "spent_usd: 0.00896000",
        f"record: data/runs-judge/{RUN}/judgings/{judging}",
        "record check: passed",
        f"reason: {REASON}",
        "judge make: stopped",
    ]
    assert "items not_judged: 0" in make and "items judged: 16" in make

    report = run_command(report_line(judging))
    assert report.lines[-5:] == [
        NOTE,
        "calibration threshold: none",
        "correct: withheld: the judging is incomplete",
        "grounded: withheld: the judging is incomplete",
        "judge report: done",
    ], report.lines
    assert "judging complete: no" in report.lines
