"""The report of a judging (task T042 of specs/009-judge-and-calibration/tasks.md): the module
`wixqa_rag.judgereport` and the command `judge report` beyond the acceptance checks AC-010 to
AC-013.

Covers data-model.md, "Calibration and the report", and contracts/cli.md, "`judge report`":

- the rates as exact fractions printed with four places, in the three breakdowns and per kind;
- the figures with *N* the questions of the set for `correct` and the answered questions for
  `grounded`, in the three breakdowns;
- the withholding conditions in their order and their words, per criterion: an incomplete
  judging, no threshold, TPR below (named before TNR), TNR below; a rate exactly at the
  threshold reaches it; one criterion printed while the other is withheld (FR-022);
- `evals/calibration/threshold.json` read by default, `--threshold none` standing for no
  threshold whatever the repository holds, and a threshold file that breaks its form refused;
- a judging that fails its check refused (FR-019);
- the note on every report, an incomplete judging's included; `NOTE`;
- added on 2026-11-30 for what the example data cannot reach (research.md, section 13), with the
  signatures of contracts/records.md, "Signatures fixed by the tests": `judgereport.ratio`
  (four places rounded half to even from the exact fraction, `undefined` for a zero
  denominator) and `judgereport.withheld` (each condition of data-model.md, "Withholding", in
  its order, an undefined TPR and an undefined TNR, a rate exactly at the threshold, and `None`
  when both rates reach it).

The tests through the command write a judging by hand into the run of a temporary repository
root (`JudgeWorld`), the complete example judging of AC-004 with the verdicts changed where the
test says so, and `judging.json` and `summary.json` written again from its entries; the reply of
a changed verdict is changed with it, so that the judging passes its check.

Not tested through the command, because the example data cannot reach it: a report line with a
zero denominator (`TPR undefined (0 of 0)`, `0 of 0 (undefined)`). research.md, section 13: the
two functions are tested here, and the code review checks that the report uses them for every
rate, figure and withholding line.

What fails before the feature is implemented: `wixqa_rag.judgereport` does not exist, and the
command group `judge` is unknown.
"""

import importlib
from fractions import Fraction

import pytest
from _judge_helpers import (
    ITEM_IDS,
    QUESTION_ORDER,
    JudgeWorld,
    canonical,
    judging_files,
    reply_text,
    sound_entries,
    write_judging,
)

JUDGING = "20261201T093000Z-harness"
NOTE = (
    "calibration note: the errors in the calibration set are made on purpose and are easier to"
    " find than the errors of real answers, so TPR and TNR are likely higher than on real"
    " answers"
)


def output(result) -> str:
    return f"{result.stdout}\n{result.stderr}"


@pytest.fixture
def world(tmp_path) -> JudgeWorld:
    return JudgeWorld(tmp_path)


def judging(world: JudgeWorld, items_changed=None, questions_changed=None) -> None:
    """Write the example judging with these verdicts changed: item -> verdict, or (question,
    criterion) -> verdict."""
    items, questions = sound_entries()
    for entry in items:
        verdict = (items_changed or {}).get(entry["item_id"])
        if verdict:
            entry["verdict"] = verdict
            entry["reply"] = reply_text(verdict, entry["reason"])
    for entry in questions:
        for criterion in ("correct", "grounded"):
            verdict = (questions_changed or {}).get((entry["question_id"], criterion))
            if verdict:
                shown = entry["verdicts"][criterion]
                shown["verdict"] = verdict
                shown["reply"] = reply_text(verdict, shown["reason"])
    write_judging(world.run_dir, JUDGING, judging_files(JUDGING, items, questions))


def threshold(world: JudgeWorld, tpr, tnr, name="threshold.json") -> str:
    path = world.root / "data" / name
    path.write_bytes(canonical({"tpr": tpr, "tnr": tnr, "decided_on": None, "after_judging": None}))
    return f"data/{name}"


def report(run_command, world: JudgeWorld, extra="--threshold none") -> list[str]:
    result = run_command(world.judge_report(JUDGING, extra), cwd=world.root)
    assert result.exit_code == 0, output(result)
    assert result.last_line == "judge report: done", output(result)
    assert NOTE in result.lines, "FR-012: every report carries the note"
    at = result.lines.index(NOTE)
    assert result.lines[at + 1].startswith("calibration threshold: "), (
        "contracts/cli.md: the note stands before `calibration threshold:`"
    )
    return result.lines


def judgereport():
    return importlib.import_module("wixqa_rag.judgereport")


def test_note_is_the_line_of_fr_012_without_its_name():
    """contracts/records.md, "Python names": "`NOTE` is the line of FR-012 without
    `calibration note: `"."""
    assert judgereport().NOTE == NOTE.removeprefix("calibration note: ")


# --- `judgereport.ratio` -------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("numerator", "denominator", "printed"),
    [
        (3, 4, "0.7500"),
        (1, 32, "0.0312"),
        (5, 32, "0.1562"),
        (3, 32, "0.0938"),
        (7, 32, "0.2188"),
        (1, 1, "1.0000"),
        (4, 4, "1.0000"),
        (0, 4, "0.0000"),
        (1, 3, "0.3333"),
        (2, 3, "0.6667"),
        (1, 20000, "0.0000"),
        (3, 20000, "0.0002"),
    ],
)
def test_ratio_prints_four_places_rounded_half_to_even_from_the_exact_fraction(
    numerator, denominator, printed
):
    """contracts/records.md, "Signatures fixed by the tests": `ratio(numerator, denominator)`
    is "the value of the fraction with four places after the point, rounded half to even from
    the exact fraction (`ratio(3, 4)` is `0.7500`, `ratio(1, 32)` is `0.0312`, `ratio(5, 32)` is
    `0.1562`)"; tasks.md, T042: also `1.0000` and `0.0000`. Half up would print `0.0313` and
    `0.1563`; half down would print `0.0937` for 3 of 32 and `0.2187` for 7 of 32, which half to
    even rounds up. 1 of 20000 (0.00005) and 3 of 20000 (0.00015) are halves in the fifth place:
    to the even `0.0000` and `0.0002`."""
    assert judgereport().ratio(numerator, denominator) == printed


def test_ratio_of_a_zero_denominator_is_undefined():
    """contracts/records.md: "or `undefined` when the denominator is 0"; tasks.md, T042:
    "`undefined` for 0 of 0". The words ` (0 of 0)` belong to the line of the report
    (contracts/cli.md: `TPR undefined (0 of 0)`), not to the value `ratio` returns."""
    assert judgereport().ratio(0, 0) == "undefined"


# --- `judgereport.withheld` ----------------------------------------------------------------------

HALF = (Fraction(1, 2), Fraction(1, 2))
EIGHT_TENTHS = (Fraction(4, 5), Fraction(4, 5))


@pytest.mark.parametrize(
    ("complete", "threshold", "tpr", "tnr", "words"),
    [
        # 1. The judging is complete; checked before everything else.
        (False, HALF, Fraction(1), Fraction(1), "the judging is incomplete"),
        (False, None, None, None, "the judging is incomplete"),
        # 2. A threshold is recorded; checked before the rates.
        (True, None, Fraction(1), Fraction(1), "no calibration threshold is set"),
        (True, None, None, None, "no calibration threshold is set"),
        # 3. TPR over all items is defined.
        (True, HALF, None, Fraction(1), "TPR is undefined"),
        (True, HALF, None, None, "TPR is undefined"),
        (True, HALF, None, Fraction(1, 4), "TPR is undefined"),
        # 4. TPR is at or above the threshold of TPR; checked before TNR is looked at.
        (True, HALF, Fraction(1, 4), None, "TPR 0.2500 is below 0.5000"),
        (True, EIGHT_TENTHS, Fraction(3, 4), Fraction(3, 4), "TPR 0.7500 is below 0.8000"),
        # 5. TNR over all items is defined.
        (True, HALF, Fraction(3, 4), None, "TNR is undefined"),
        # 6. TNR is at or above the threshold of TNR.
        (True, HALF, Fraction(3, 4), Fraction(1, 4), "TNR 0.2500 is below 0.5000"),
        (
            True,
            (Fraction(1, 2), Fraction(4, 5)),
            Fraction(3, 4),
            Fraction(3, 4),
            "TNR 0.7500 is below 0.8000",
        ),
    ],
    ids=[
        "1-incomplete",
        "1-incomplete-before-all",
        "2-no-threshold",
        "2-no-threshold-before-undefined",
        "3-tpr-undefined",
        "3-tpr-undefined-before-tnr-undefined",
        "3-tpr-undefined-before-tnr-below",
        "4-tpr-below-before-tnr-undefined",
        "4-tpr-below-before-tnr-below",
        "5-tnr-undefined",
        "6-tnr-below",
        "6-tnr-below-its-own-threshold",
    ],
)
def test_withheld_names_the_first_condition_that_fails(complete, threshold, tpr, tnr, words):
    """data-model.md, "Withholding": "for each criterion, the first condition that fails is
    named (`judgereport.withheld`)": 1 the judging is complete (`the judging is incomplete`);
    2 a threshold is recorded (`no calibration threshold is set`); 3 TPR over all items is
    defined (`TPR is undefined`); 4 TPR at or above the threshold of TPR (`TPR <value> is below
    <threshold>`); 5 TNR defined (`TNR is undefined`); 6 TNR at or above the threshold of TNR
    (`TNR <value> is below <threshold>`). contracts/records.md: `withheld(complete, threshold,
    tpr, tnr)` returns "the words that follow `withheld: ` in its line"; `threshold` is the pair
    (TPR, TNR) or `None`, `tpr` and `tnr` are `None` when undefined."""
    assert judgereport().withheld(complete, threshold, tpr, tnr) == words


@pytest.mark.parametrize(
    ("threshold", "tpr", "tnr"),
    [
        (HALF, Fraction(1), Fraction(1)),
        (HALF, Fraction(1, 2), Fraction(1, 2)),
        ((Fraction(3, 4), Fraction(3, 4)), Fraction(3, 4), Fraction(3, 4)),
        ((Fraction(0), Fraction(0)), Fraction(0), Fraction(0)),
        ((Fraction(1), Fraction(1)), Fraction(1), Fraction(1)),
    ],
    ids=["above", "exactly-at-0.5", "exactly-at-0.75", "exactly-at-0", "exactly-at-1"],
)
def test_withheld_is_none_when_both_rates_reach_the_threshold(threshold, tpr, tnr):
    """contracts/records.md: "`None` when the figure of the criterion is printed"; FR-021:
    "both at or above the threshold"; data-model.md: "the comparison is made on the exact
    fractions, so a rate exactly at the threshold reaches it"."""
    assert judgereport().withheld(True, threshold, tpr, tnr) is None


def test_withheld_compares_the_exact_fractions_and_not_the_printed_values():
    """data-model.md, "Withholding": "`<value>` and `<threshold>` are printed with four places,
    as above; the comparison is made on the exact fractions". 79999 of 100000 is printed
    `0.8000` and is still below the threshold 0.8; 80001 of 100000 reaches it."""
    module = judgereport()
    below = Fraction(79999, 100000)
    assert module.withheld(True, EIGHT_TENTHS, below, Fraction(1)) == "TPR 0.8000 is below 0.8000"
    assert module.withheld(True, EIGHT_TENTHS, Fraction(1), below) == "TNR 0.8000 is below 0.8000"
    assert module.withheld(True, EIGHT_TENTHS, Fraction(80001, 100000), Fraction(1)) is None


# --- Rates ---------------------------------------------------------------------------------------


def test_rates_follow_the_verdicts_in_the_three_breakdowns_and_per_kind(run_command, world):
    """FR-020: with `hxa-003/correct/known-good` rejected and `hxb-002/correct/known-bad`
    accepted as well, *correct* has TPR 3 of 4 (multi-article 1 of 2) and TNR 2 of 4
    (single-article 0 of 2); the kinds `gold` 3 of 4 and `other_answer` 1 of 2."""
    judging(
        world,
        items_changed={
            "hxa-003/correct/known-good": "reject",
            "hxb-002/correct/known-bad": "accept",
        },
    )
    lines = report(run_command, world)
    for line in (
        "correct, all items: TPR 0.7500 (3 of 4), TNR 0.5000 (2 of 4)",
        "correct, single-article items: TPR 1.0000 (2 of 2), TNR 0.0000 (0 of 2)",
        "correct, multi-article items: TPR 0.5000 (1 of 2), TNR 1.0000 (2 of 2)",
        "correct, kind gold: 3 of 4 decided as known",
        "correct, kind fact_changed: 1 of 2 decided as known",
        "correct, kind other_answer: 1 of 2 decided as known",
        "grounded, all items: TPR 0.7500 (3 of 4), TNR 1.0000 (4 of 4)",
    ):
        assert line in lines, f"{line!r} in {lines}"


# --- Figures -------------------------------------------------------------------------------------


def test_correct_counts_every_question_of_the_set_and_grounded_the_answered(run_command, world):
    """FR-023: `correct` is the share of the questions of the run's question set (a question
    not answered counts as 0); `grounded` the share of the answered questions. With `hxb-003`
    accepted under both: `correct` 4 of 8, `grounded` 4 of 4."""
    judging(
        world,
        questions_changed={("hxb-003", "correct"): "accept", ("hxb-003", "grounded"): "accept"},
    )
    lines = report(run_command, world, f"--threshold {threshold(world, 0.5, 0.5)}")
    for line in (
        "correct, all questions: 4 of 8 (0.5000)",
        "correct, single-article questions: 2 of 4 (0.5000)",
        "correct, multi-article questions: 2 of 4 (0.5000)",
        "grounded, all questions: 4 of 4 (1.0000)",
        "grounded, single-article questions: 2 of 2 (1.0000)",
        "grounded, multi-article questions: 2 of 2 (1.0000)",
    ):
        assert line in lines, f"{line!r} in {lines}"


# --- Withholding ---------------------------------------------------------------------------------


def test_tpr_is_named_before_tnr_when_both_are_below(run_command, world):
    """data-model.md, "Withholding", 3: "`TPR <value> is below <threshold>` or `TNR <value> is
    below <threshold>` (TPR first)". *correct* with TPR 0.75 and TNR 0.75."""
    judging(world, items_changed={"hxa-003/correct/known-good": "reject"})
    lines = report(run_command, world, f"--threshold {threshold(world, 0.8, 0.8)}")
    assert "correct: withheld: TPR 0.7500 is below 0.8000" in lines
    assert "grounded: withheld: TPR 0.7500 is below 0.8000" in lines


def test_one_criterion_is_printed_while_the_other_is_withheld(run_command, world):
    """FR-022 and FR-024: a threshold of 0.5 for TPR and 0.8 for TNR: *correct* (TNR 0.75) is
    withheld, *grounded* (TPR 0.75, TNR 1.0) is printed.

    Changed after the code (2026-12-01): the test did not write the judging before asking for
    its report, so the command rightly said that the judging does not exist. `judging(world)`
    now writes the unchanged example judging first, as every other test through the command
    does; the expected lines are unchanged."""
    judging(world)
    lines = report(run_command, world, f"--threshold {threshold(world, 0.5, 0.8)}")
    assert "calibration threshold: TPR 0.5000, TNR 0.8000" in lines
    assert "correct: withheld: TNR 0.7500 is below 0.8000" in lines
    assert "grounded, all questions: 3 of 4 (0.7500)" in lines
    assert not [line for line in lines if line.startswith("correct, all questions")]
    assert not [line for line in lines if line.startswith("grounded: withheld")]


def test_a_rate_exactly_at_the_threshold_reaches_it(run_command, world):
    """FR-021: "both at or above the threshold"; data-model.md: the threshold is "compared
    exactly as decimals of their shortest text", so 0.75 = 3 of 4.

    Changed after the code (2026-12-01): the test did not write the judging before asking for
    its report, so the command rightly said that the judging does not exist. `judging(world)`
    now writes the unchanged example judging first, as every other test through the command
    does; the expected lines are unchanged."""
    judging(world)
    lines = report(run_command, world, f"--threshold {threshold(world, 0.75, 0.75)}")
    assert "correct, all questions: 3 of 8 (0.3750)" in lines
    assert "grounded, all questions: 3 of 4 (0.7500)" in lines
    assert not [line for line in lines if "withheld" in line]


def test_an_incomplete_judging_is_withheld_before_the_threshold_is_looked_at(run_command, world):
    """data-model.md, "Withholding", 1: "the judging is complete; otherwise every figure is
    withheld with `the judging is incomplete`, and no rate is printed (the note and the
    threshold line are printed in every report)"."""
    items, questions = sound_entries()
    items[0].update(status="error", verdict=None, reason=None, reply="not a verdict")
    write_judging(world.run_dir, JUDGING, judging_files(JUDGING, items, questions))
    lines = report(run_command, world, f"--threshold {threshold(world, 0.5, 0.5)}")
    assert "judging complete: no" in lines
    assert "correct: withheld: the judging is incomplete" in lines
    assert "grounded: withheld: the judging is incomplete" in lines
    assert not [line for line in lines if line.startswith(("correct, ", "grounded, "))]


# --- The threshold -------------------------------------------------------------------------------


def default_threshold(world: JudgeWorld, text: str) -> None:
    folder = world.root / "evals" / "calibration"
    folder.mkdir(parents=True)
    (folder / "threshold.json").write_text(text, encoding="utf-8")


def test_the_threshold_of_the_repository_is_read_by_default(run_command, world):
    """FR-024 and contracts/cli.md: "Without `--threshold`, reads
    `evals/calibration/threshold.json`, and prints `calibration threshold: none` when it does
    not exist"."""
    judging(world)
    lines = report(run_command, world, extra="")
    assert "calibration threshold: none" in lines
    default_threshold(
        world,
        '{\n  "tpr": 0.5,\n  "tnr": 0.5,\n  "decided_on": "2026-12-02",\n'
        '  "after_judging": null\n}\n',
    )
    lines = report(run_command, world, extra="")
    assert "calibration threshold: TPR 0.5000, TNR 0.5000" in lines
    assert "correct, all questions: 3 of 8 (0.3750)" in lines


def test_threshold_none_stands_for_no_threshold_whatever_the_repository_holds(run_command, world):
    judging(world)
    default_threshold(
        world,
        '{\n  "tpr": 0.5,\n  "tnr": 0.5,\n  "decided_on": null,\n  "after_judging": null\n}\n',
    )
    lines = report(run_command, world, extra="--threshold none")
    assert "calibration threshold: none" in lines
    assert "correct: withheld: no calibration threshold is set" in lines


@pytest.mark.parametrize(
    "text",
    [
        '{"tpr": 1.5, "tnr": 0.5, "decided_on": null, "after_judging": null}\n',
        '{"tpr": -0.1, "tnr": 0.5, "decided_on": null, "after_judging": null}\n',
        '{"tpr": 0.5, "decided_on": null, "after_judging": null}\n',
        '{"tpr": "0.5", "tnr": 0.5, "decided_on": null, "after_judging": null}\n',
        "{not json\n",
    ],
    ids=["above-1", "below-0", "no-tnr", "text", "not-json"],
)
def test_a_threshold_that_breaks_its_form_is_refused(run_command, world, text):
    """data-model.md, "The calibration threshold": `tpr` and `tnr`, numbers from 0 to 1,
    `decided_on`, `after_judging`; tasks.md, T042: "refused when it breaks its form"."""
    judging(world)
    default_threshold(world, text)
    result = run_command(world.judge_report(JUDGING, ""), cwd=world.root)
    assert result.exit_code == 2, output(result)
    assert result.last_line == "judge report: refused", output(result)
    assert result.reasons, output(result)


# --- A judging that fails its check --------------------------------------------------------------


def test_a_judging_that_fails_its_check_gets_no_report(run_command, world):
    """FR-019 and contracts/cli.md: "a judging that fails its check is refused (`reason: the
    judging did not pass its check`, `judge report: refused`)"."""
    items, questions = sound_entries()
    items[5]["answer_sha256"] = "0" * 64
    write_judging(world.run_dir, JUDGING, judging_files(JUDGING, items, questions))
    result = run_command(world.judge_report(JUDGING), cwd=world.root)
    assert result.exit_code == 2, output(result)
    assert result.lines[-2:] == [
        "reason: the judging did not pass its check",
        "judge report: refused",
    ], output(result)
    assert not [line for line in result.lines if line.startswith(("correct, ", "grounded, "))]


def test_the_report_names_the_run_the_judging_and_the_counts(run_command, world):
    """FR-025: the run, the judging and the calibration set; the judge config; the counts of
    the judging statuses of the items and of the questions."""
    judging(world)
    lines = report(run_command, world)
    assert lines[:3] == [
        "run: 20261101T100000Z-example-a",
        f"judging: {JUDGING}",
        "calibration set: example",
    ]
    assert (
        f"items: {len(ITEM_IDS)}, judged 16, error 0, timeout 0, call_limit 0, not_judged 0"
        in lines
    )
    assert (
        f"questions: {len(QUESTION_ORDER)}, judged 4, not_answered 4, error 0, timeout 0,"
        " call_limit 0, not_judged 0"
    ) in lines
