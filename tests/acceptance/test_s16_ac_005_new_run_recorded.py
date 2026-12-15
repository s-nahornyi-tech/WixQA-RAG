"""Acceptance test of check AC-005 (specs/016-baseline-fused/spec.md, "Acceptance Checks").

After the run: the run of `baseline-004` names no experiment and no combination, passes its
check, and stands in the results manifest compared with `20261215T142345Z-baseline-k20` with no
decision: as `candidate` before the owner's acceptance, as `baseline` after it (and as
`former-baseline` after a later replacement); the section `## Results` is up to date.

Covers US2, FR-004, FR-010 and SC-001. Spends nothing. Marked `replacement`: red until the
record of the new run is on the branch, so `checks` leaves it out (the marker of spec 010).
"""

import pytest
from _s16_checks import AC_005, failure_text

pytestmark = pytest.mark.replacement


def test_ac_005_the_new_run_is_recorded_and_shown_compared_with_k20(run_command):
    result = run_command(AC_005)
    assert result.exit_code == 0, f"AC-005: exit code 0 expected; {failure_text(result)}"
    assert "run check: passed" in result.lines, failure_text(result)
    assert "README.md Results section is up to date" in result.lines, failure_text(result)
