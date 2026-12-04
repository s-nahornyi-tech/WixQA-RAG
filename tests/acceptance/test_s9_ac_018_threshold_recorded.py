r"""Acceptance test of check AC-018 (specs/009-judge-and-calibration/spec.md, "Acceptance
Checks"; task T051).

    r=$(jq -r '.baselines[] | select(.accepted == "2026-11-30") | .run'
      evals/baseline.json)
    && ! grep -q 'TODO(CALIBRATION_THRESHOLD)' .specify/memory/constitution.md
    && python -m wixqa_rag judge report --run "$r" --judging 20261201T161935Z-judge-001

→ exit code 0; the report prints `calibration threshold:` with the owner's two values and, for
each criterion, either its figures or a withholding line that names the rate below the
threshold, and the calibration note. Before the owner's decision this check is red.

Task T051: `calibration threshold:` with the two values of `evals/calibration/threshold.json`
(data-model.md, "The calibration threshold": `tpr` and `tnr`, printed with four places from the
exact decimal of their shortest text, rounded half to even); for each criterion either its
three figure lines (all, single-article and multi-article questions, contracts/cli.md, "`judge
report`") or one withholding line that names a rate below the threshold; the note. The test also
reads, from the report's own lines `<criterion>, all items: TPR ..., TNR ...`, which of the two
the threshold calls for (FR-021, data-model.md, "Withholding": TPR first, compared exactly).

Covers US4, FR-024 and SC-008. It spends nothing. Markers: `real_data`, because the report
checks the judging against the pinned dataset copy (plan.md, point 3), and `judging`, because it
needs the recorded judging of the baseline run and the owner's threshold; it is left out of
`checks` and of the scopes `example` and `full` until those are on the branch (task T071). It
stays red until the owner's threshold is recorded (T070).

Since spec 010 (FR-009; its tasks.md, T027) the check reads the run of the judging from the line
`- Former baseline run:`, with the expression of spec 010's AC-005; the line `- Baseline run:`
names the new baseline after the replacement.

Since amendment E of spec 010 (approved by the owner on 2026-12-03; its tasks.md, T029b) the
former baseline has two judgings, `20261201T161935Z-judge-001` and the second judging
`20261203T165018Z-judge-001` of 2026-12-03, and this check names the first: the command types
`--judging 20261201T161935Z-judge-001` (it typed `--judging "$(ls evals/runs/"$r"/judgings)"`).

Since 2026-12-04 (issue #37) the check reads the former baseline, the baseline accepted on
2026-11-30, from `evals/baseline.json` and no longer from the line `- Former baseline run:` of
`PROJECT.md`; `python -m wixqa_rag baseline check` confirms that the file and the line agree.
"""

import json
import re
from decimal import ROUND_HALF_EVEN, Decimal
from fractions import Fraction

import pytest
from _judge_checks import AC_018, NOTE, REPOSITORY, failure_text

pytestmark = [pytest.mark.real_data, pytest.mark.judging]

THRESHOLD = REPOSITORY / "evals" / "calibration" / "threshold.json"
RATE = r"(?:\d\.\d{4} \((\d+) of (\d+)\)|undefined \((0) of (0)\))"
BREAKDOWNS = ("all", "single-article", "multi-article")


def four_places(value: object) -> str:
    """A threshold as the report prints it: the exact decimal of its shortest text, four places,
    rounded half to even."""
    return str(Decimal(repr(value)).quantize(Decimal("0.0001"), rounding=ROUND_HALF_EVEN))


def rate(numerator: str | None, denominator: str | None) -> Fraction | None:
    """A rate of a line of the report, or None when it is printed as undefined."""
    if numerator is None or int(denominator) == 0:
        return None
    return Fraction(int(numerator), int(denominator))


def test_ac_018_the_report_applies_the_owners_threshold(run_command):
    assert THRESHOLD.is_file(), f"{THRESHOLD} records the owner's threshold (task T070)"
    threshold = json.loads(THRESHOLD.read_text(encoding="utf-8"))
    tpr, tnr = threshold["tpr"], threshold["tnr"]

    result = run_command(AC_018)

    assert result.exit_code == 0, f"AC-018: exit code 0 expected. {failure_text(result)}"
    lines = result.lines
    assert result.last_line == "judge report: done"
    assert NOTE in lines, "FR-012: the calibration note"
    assert f"calibration threshold: TPR {four_places(tpr)}, TNR {four_places(tnr)}" in lines, (
        f"the two values of {THRESHOLD.name}; got "
        f"{[line for line in lines if line.startswith('calibration threshold:')]}"
    )
    for criterion in ("correct", "grounded"):
        (all_items,) = [line for line in lines if line.startswith(f"{criterion}, all items: TPR")]
        match = re.fullmatch(rf"{criterion}, all items: TPR {RATE}, TNR {RATE}", all_items)
        assert match, all_items
        groups = match.groups()
        found_tpr, found_tnr = rate(*groups[0:2]), rate(*groups[4:6])
        printed_tpr, printed_tnr = all_items.split()[4], all_items.split()[9]

        figures = [
            line
            for breakdown in BREAKDOWNS
            for line in lines
            if line.startswith(f"{criterion}, {breakdown} questions: ")
        ]
        withheld = [line for line in lines if line.startswith(f"{criterion}: withheld: ")]
        assert (len(figures), len(withheld)) in ((3, 0), (0, 1)), (
            f"{criterion}: its three figure lines or one withholding line; got {figures}, "
            f"{withheld}"
        )
        for line in figures:
            assert re.fullmatch(
                rf"{criterion}, (?:{'|'.join(BREAKDOWNS)}) questions: \d+ of \d+"
                r" \((?:\d\.\d{4}|undefined)\)",
                line,
            ), line

        expected = None
        if found_tpr is None:
            expected = f"{criterion}: withheld: TPR is undefined"
        elif found_tpr < Fraction(Decimal(repr(tpr))):
            expected = f"{criterion}: withheld: TPR {printed_tpr} is below {four_places(tpr)}"
        elif found_tnr is None:
            expected = f"{criterion}: withheld: TNR is undefined"
        elif found_tnr < Fraction(Decimal(repr(tnr))):
            expected = f"{criterion}: withheld: TNR {printed_tnr} is below {four_places(tnr)}"
        if expected is None:
            assert len(figures) == 3, f"{criterion}: both rates reach the threshold; {withheld}"
        else:
            assert withheld == [expected], f"{criterion}: FR-021 names the rate below; {withheld}"
            assert "is below" in expected, (
                f"AC-018: the withholding line names a rate below the threshold; {expected}"
            )
