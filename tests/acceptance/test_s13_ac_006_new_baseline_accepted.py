"""Acceptance test of check AC-006 (specs/013-baseline-k20/spec.md, "Acceptance Checks").

After the owner's acceptance: `evals/baseline.json` holds the three baselines in the order of
acceptance; the new run names no experiment and no combination, is of `baseline-003`, passes
its check; `baseline check` names the new run and `20261203T154719Z-baseline-k10`.

Covers US3, FR-007 and SC-002. Spends nothing. Marked `replacement`: red until the owner accepts
the new run, so `checks` leaves it out until then (the marker of spec 010).
"""

import pytest
from _s13_checks import AC_006, BASELINE_FILE, K10_BASELINE, failure_text, read_json

pytestmark = pytest.mark.replacement


def test_ac_006_the_new_run_is_the_baseline_and_k10_the_former_baseline(run_command):
    """Changed by spec 016 (specs/016-baseline-fused/spec.md, FR-009, approved by the owner on
    2026-12-15): the lines of `baseline check` name the new run of this spec and
    `20261203T154719Z-baseline-k10` while the new run is the current baseline; once spec 016 has
    replaced it, the new run is the former baseline that `baseline check` names. It was: the
    line `former baseline: 20261203T154719Z-baseline-k10` in every state."""
    result = run_command(AC_006)
    assert result.exit_code == 0, f"AC-006: exit code 0 expected; {failure_text(result)}"
    assert "baseline check: passed" in result.lines, failure_text(result)
    current = [line for line in result.lines if line.startswith("baseline: ")]
    assert len(current) == 1 and current[0] != f"baseline: {K10_BASELINE}", failure_text(result)
    run = read_json(BASELINE_FILE)["baselines"][2]["run"]
    if current[0] == f"baseline: {run}":
        assert f"former baseline: {K10_BASELINE}" in result.lines, failure_text(result)
    elif len(read_json(BASELINE_FILE)["baselines"]) == 4:
        assert f"former baseline: {run}" in result.lines, failure_text(result)
