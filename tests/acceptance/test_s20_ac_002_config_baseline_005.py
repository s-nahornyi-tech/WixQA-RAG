"""Acceptance test of check AC-002 (specs/020-baseline-large/spec.md, "Acceptance Checks").

`baseline-005` is `exp-large-k20` with its name, and nothing else. Spends nothing.
"""

from _s20_checks import AC_002, failure_text


def test_ac_002_baseline_005_is_exp_large_k20_with_its_name(run_command):
    result = run_command(AC_002)
    assert result.exit_code == 0, f"AC-002: exit code 0 expected; {failure_text(result)}"
