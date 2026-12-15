"""Acceptance test of check AC-003 (specs/013-baseline-k20/spec.md, "Acceptance Checks").

`baseline-003` is `baseline-002` with its name and `retrieval.top_k` 20, and nothing else.

Covers US2, FR-003 and SC-001. Spends nothing. Red before `evals/configs/baseline-003.json`
exists.
"""

from _s13_checks import AC_003, failure_text


def test_ac_003_baseline_003_is_baseline_002_with_top_k_20(run_command):
    result = run_command(AC_003)
    assert result.exit_code == 0, f"AC-003: exit code 0 expected; {failure_text(result)}"
