"""Acceptance test of check AC-011 (specs/010-baseline-k10-judged/spec.md, "Acceptance Checks";
tasks.md, T012).

    python -m wixqa_rag judge check --run 20261129T223523Z-baseline
      && test "$(ls evals/runs/20261129T223523Z-baseline/judgings)" = 20261201T161935Z-judge-001

(one line) → exit code 0: the former baseline has its one recorded judging and no other.

Covers US3 and FR-013: the former baseline is not judged again. It spends nothing.

This check guards what must not change, and it passes from the start (spec, "Acceptance
Checks", amendment B of 2026-12-03). Its red run is shown on a state where what it checks does
not hold (tasks.md, T016): a second folder under
`evals/runs/20261129T223523Z-baseline/judgings/`. The second test reads the list of judgings by
hand, so that a second judging is named when it appears.

Marker `real_data`: `judge check` reads the pinned dataset copy.
"""

import pytest
from _s10_checks import AC_011, FORMER_BASELINE, FORMER_JUDGING, failure_text, judgings_of

pytestmark = pytest.mark.real_data


def test_ac_011_the_former_baseline_keeps_its_one_judging_which_passes_its_check(run_command):
    result = run_command(AC_011)
    assert result.exit_code == 0, f"AC-011: exit code 0 expected; {failure_text(result)}"
    assert "judge check: passed" in result.lines, failure_text(result)


def test_ac_011_no_other_judging_stands_beside_the_former_baseline():
    assert judgings_of(FORMER_BASELINE) == [FORMER_JUDGING], (
        f"FR-013: the former baseline is not judged again; its judgings are "
        f"{judgings_of(FORMER_BASELINE)}"
    )
