r"""Acceptance test of check AC-017 (specs/009-judge-and-calibration/spec.md, "Acceptance
Checks"; task T050).

    r=$(jq -r '.baselines[] | select(.accepted == "2026-11-30") | .run'
      evals/baseline.json)
    && python -m wixqa_rag judge report --run "$r" --judging 20261201T161935Z-judge-001
       --threshold none

→ exit code 0; the report prints `calibration set: calibration-001`, the lines that start with
`correct, all items: TPR` and `grounded, all items: TPR`, each with numerators and denominators
of 100, the calibration note, `correct: withheld: no calibration threshold is set`,
`grounded: withheld: no calibration threshold is set` and `judge report: done`.
`--judging` names `20261201T161935Z-judge-001`, the first of the two judgings of the former
baseline.

Covers US4, FR-020, FR-021, FR-012 and SC-008. It spends nothing. Markers: `real_data`, because
the report checks the judging against the pinned dataset copy (plan.md, point 3), and
`judging`, because it needs the recorded judging of the baseline run; it is left out of
`checks` and of the scopes `example` and `full` until that record is on the branch (task T071).
It stays red until the paid judging of T067.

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

import re

import pytest
from _judge_checks import (
    AC_017,
    BASELINE_JUDGING,
    NOTE,
    baseline_run_of_project,
    failure_text,
    recorded_judgings,
)

pytestmark = [pytest.mark.real_data, pytest.mark.judging]

LINES_OF_THE_SPEC = (
    "calibration set: calibration-001",
    NOTE,
    "correct: withheld: no calibration threshold is set",
    "grounded: withheld: no calibration threshold is set",
    "judge report: done",
)
# contracts/cli.md, "`judge report`": a rate is printed with four places, or `undefined`, with
# its numerator and denominator; here every denominator is 100 (100 known-good and 100
# known-bad items of each criterion).
RATE = r"(?:\d\.\d{4}|undefined) \((\d+) of 100\)"


def test_ac_017_the_report_gives_the_rates_and_withholds_every_figure(run_command):
    run = baseline_run_of_project()
    judgings = recorded_judgings(run)
    assert BASELINE_JUDGING in judgings, (
        f"amendment E of spec 010: {BASELINE_JUDGING} is among the judgings of {run}; got "
        f"{judgings}"
    )

    result = run_command(AC_017)

    assert result.exit_code == 0, f"AC-017: exit code 0 expected. {failure_text(result)}"
    lines = result.lines
    for line in LINES_OF_THE_SPEC:
        assert line in lines, f"AC-017: the report prints `{line}`; got {lines}"
    assert result.last_line == "judge report: done"
    assert f"judging: {BASELINE_JUDGING}" in lines
    for criterion in ("correct", "grounded"):
        found = [line for line in lines if line.startswith(f"{criterion}, all items: TPR")]
        assert len(found) == 1, f"one line `{criterion}, all items: TPR`; got {found}"
        match = re.fullmatch(rf"{criterion}, all items: TPR {RATE}, TNR {RATE}", found[0])
        assert match, f"AC-017: numerators and denominators of 100; got {found[0]!r}"
        assert all(0 <= int(n) <= 100 for n in match.groups()), found[0]
    assert "calibration threshold: none" in lines
    for start in ("correct, all questions:", "grounded, all questions:"):
        assert not [line for line in lines if line.startswith(start)], (
            f"FR-021: no figure is printed without a threshold; got a line `{start}`"
        )
