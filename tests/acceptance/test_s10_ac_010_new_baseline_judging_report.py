r"""Acceptance test of check AC-010 (specs/010-baseline-k10-judged/spec.md, "Acceptance Checks";
tasks.md, T011).

    N=…; python -m wixqa_rag judge report --run "$N" --judging "$(ls evals/runs/"$N"/judgings)"

→ exit code 0; the report prints `calibration set: calibration-001`,
`calibration threshold: TPR 0.9000, TNR 0.9000`, the lines `correct, all items: TPR` and
`grounded, all items: TPR` with denominators of 100, the calibration note, and for each
criterion either its three figure lines with denominators or one line `<criterion>: withheld:`
that names a rate below 0.9000; a criterion is printed exactly when both its rates are at least
0.9000; the figure of *correct* is followed by the count of `no_answer` of the run.

The count of `no_answer` is the line of contracts/commands.md, "The addition to `judge
report`": `correct, no_answer of the run: <n> of <d> questions`, right after
`correct, multi-article questions: …`, printed exactly when the three lines of *correct* are;
`<n>` the entries of the run's `results.jsonl` whose status is `no_answer`, `<d>` the questions
of its set (200).

Covers US3, FR-013, FR-014, FR-015, FR-016 and SC-003. It spends nothing.

Markers: `real_data`, because the report checks the judging against the pinned dataset copy,
and `replacement`, because it needs the new baseline run, the line that names it and its
judging. Red until T019, T029 and T032: `N` names the former baseline, and `judge report`
prints no line `correct, no_answer of the run:`.
"""

import re
from fractions import Fraction

import pytest
from _s10_checks import (
    AC_010,
    NOTE,
    RUNS,
    THRESHOLD,
    failure_text,
    judgings_of,
    new_baseline_run,
    read_lines,
)

pytestmark = [pytest.mark.real_data, pytest.mark.replacement]

CRITERIA = ("correct", "grounded")
BREAKDOWNS = ("all", "single-article", "multi-article")
RATE = r"(\d\.\d{4}|undefined) \((\d+) of 100\)"


def rates_of(lines: list[str], criterion: str) -> tuple[Fraction, Fraction, str, str]:
    found = [line for line in lines if line.startswith(f"{criterion}, all items: TPR")]
    assert len(found) == 1, f"AC-010: one line `{criterion}, all items: TPR`; got {found}"
    match = re.fullmatch(rf"{criterion}, all items: TPR {RATE}, TNR {RATE}", found[0])
    assert match, f"AC-010: TPR and TNR with denominators of 100; got {found[0]!r}"
    tpr_text, tpr, tnr_text, tnr = match.groups()
    return Fraction(int(tpr), 100), Fraction(int(tnr), 100), tpr_text, tnr_text


def figure_lines(lines: list[str], criterion: str) -> list[tuple[int, re.Match]]:
    found = []
    for number, line in enumerate(lines):
        match = re.fullmatch(
            rf"{criterion}, (all|single-article|multi-article) questions:"
            r" (\d+) of (\d+) \((\d\.\d{4}|undefined)\)",
            line,
        )
        if match:
            found.append((number, match))
    return found


def test_ac_010_the_report_of_the_new_judging_applies_the_threshold_of_0_90(run_command):
    result = run_command(AC_010)
    run = new_baseline_run()
    assert len(judgings_of(run)) == 1, f"one judging beside {run}; got {judgings_of(run)}"
    assert result.exit_code == 0, f"AC-010: exit code 0 expected; {failure_text(result)}"
    lines = result.lines
    assert result.last_line == "judge report: done", failure_text(result)
    assert f"run: {run}" in lines
    for line in (
        "calibration set: calibration-001",
        "calibration threshold: TPR 0.9000, TNR 0.9000",
        NOTE,
    ):
        assert line in lines, f"AC-010: the report prints `{line}`; got {lines}"

    entries = read_lines(RUNS / run / "results.jsonl")
    no_answer = sum(1 for entry in entries if entry["status"] == "no_answer")
    answered = sum(1 for entry in entries if entry["status"] == "answered")

    for criterion in CRITERIA:
        tpr, tnr, tpr_text, tnr_text = rates_of(lines, criterion)
        figures = figure_lines(lines, criterion)
        withheld = [line for line in lines if line.startswith(f"{criterion}: withheld:")]
        printed = tpr >= THRESHOLD and tnr >= THRESHOLD
        if printed:
            assert withheld == [], f"AC-010: {criterion} reaches 0.9000 and is printed"
            assert [match.group(1) for _, match in figures] == list(BREAKDOWNS), (
                f"AC-010: the three figure lines of {criterion}; got {figures}"
            )
            all_questions = figures[0][1]
            expected = 200 if criterion == "correct" else answered
            assert int(all_questions.group(3)) == expected, (
                f"spec 009, FR-023: the denominator of {criterion}, all questions, is {expected}"
            )
        else:
            assert figures == [], f"AC-010: no figure of {criterion} below the threshold"
            below = (
                f"TPR {tpr_text} is below 0.9000"
                if tpr < THRESHOLD
                else f"TNR {tnr_text} is below 0.9000"
            )
            assert withheld == [f"{criterion}: withheld: {below}"], (
                f"AC-010: one line that names the rate below 0.9000 (TPR first); got {withheld}"
            )

        if criterion == "correct":
            counted = [line for line in lines if line.startswith("correct, no_answer")]
            if printed:
                at = figures[-1][0]
                assert (
                    lines[at + 1] == f"correct, no_answer of the run: {no_answer} of 200 questions"
                ), (
                    "AC-010, FR-016: the figure of correct is followed by the count of "
                    f"no_answer of the run, {no_answer}; got {lines[at + 1]!r}"
                )
                assert len(counted) == 1, counted
            else:
                assert counted == [], "contracts/commands.md: no count when correct is withheld"
