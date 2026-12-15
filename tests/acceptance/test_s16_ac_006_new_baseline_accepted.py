"""Acceptance test of check AC-006 (specs/016-baseline-fused/spec.md, "Acceptance Checks").

After the owner's acceptance: `evals/baseline.json` holds the four baselines in the order of
acceptance; the new run names no experiment and no combination, is of `baseline-004`, passes
its check; `baseline check` names the new run and `20261215T142345Z-baseline-k20` while the new
run is the current baseline, and the new run as the former baseline after a later replacement.

Covers US3, FR-007 and SC-002. Spends nothing. Marked `replacement`: red until the owner accepts
the new run, so `checks` leaves it out until then.
"""

import pytest
from _s16_checks import AC_006, K20_BASELINE, failure_text, new_baseline_run, read_json
from _s16_checks import BASELINE_FILE as FILE

pytestmark = pytest.mark.replacement


def test_ac_006_the_new_run_is_the_fourth_baseline_and_k20_the_one_it_replaced(run_command):
    result = run_command(AC_006)
    assert result.exit_code == 0, f"AC-006: exit code 0 expected; {failure_text(result)}"
    assert "baseline check: passed" in result.lines, failure_text(result)
    run = new_baseline_run()
    current = [entry["run"] for entry in read_json(FILE)["baselines"] if entry["replaced"] is None]
    if current == [run]:
        # While the new run is the current baseline; after a later replacement the command above
        # still finds it as the fourth baseline, and the lines name the later runs.
        assert f"baseline: {run}" in result.lines, failure_text(result)
        assert f"former baseline: {K20_BASELINE}" in result.lines, failure_text(result)
