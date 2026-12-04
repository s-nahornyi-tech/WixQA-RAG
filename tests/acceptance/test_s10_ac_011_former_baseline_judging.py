"""Acceptance test of check AC-011 (specs/010-baseline-k10-judged/spec.md, "Acceptance Checks";
tasks.md, T012; changed by amendment E, approved by the owner on 2026-12-03, task T029b).

    python -m wixqa_rag judge check --run 20261129T223523Z-baseline
      && test "$(ls evals/runs/20261129T223523Z-baseline/judgings | tr '\\n' ' ')"
         = "20261201T161935Z-judge-001 20261203T165018Z-judge-001 "

(one line) → exit code 0: the former baseline has exactly its two recorded judgings,
`20261201T161935Z-judge-001` and the second judging `20261203T165018Z-judge-001` of 2026-12-03
("Recorded events"), both pass their check, and no other judging is added.

Before amendment E the check read `test "$(ls evals/runs/20261129T223523Z-baseline/judgings)"
= 20261201T161935Z-judge-001`: the former baseline had its one judging and no other.

Covers US3 and FR-013. It spends nothing.

This check guards what must not change, and it passes from the start (spec, "Acceptance
Checks", amendment B of 2026-12-03). Its red run is shown on a state where what it checks does
not hold (tasks.md, T016, T029b): a judging less or a judging more under
`evals/runs/20261129T223523Z-baseline/judgings/`. The second test reads the list of judgings by
hand, so that a judging that appears or goes is named. `judge check --run` checks every
judging of the run, so the first test covers "both pass their check".

Marker `real_data`: `judge check` reads the pinned dataset copy.
"""

import pytest
from _s10_checks import (
    AC_011,
    FORMER_BASELINE,
    FORMER_JUDGING,
    SECOND_FORMER_JUDGING,
    failure_text,
    judgings_of,
)

pytestmark = pytest.mark.real_data


def test_ac_011_the_former_baseline_keeps_its_two_judgings_which_pass_their_check(run_command):
    result = run_command(AC_011)
    assert result.exit_code == 0, f"AC-011: exit code 0 expected; {failure_text(result)}"
    assert "judge check: passed" in result.lines, failure_text(result)


def test_ac_011_no_other_judging_stands_beside_the_former_baseline():
    assert judgings_of(FORMER_BASELINE) == [FORMER_JUDGING, SECOND_FORMER_JUDGING], (
        "FR-013, amendment E: the former baseline keeps exactly its two judgings; its judgings "
        f"are {judgings_of(FORMER_BASELINE)}"
    )
