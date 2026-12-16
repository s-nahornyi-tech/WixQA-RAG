"""Acceptance test of check AC-001 (specs/020-baseline-large/spec.md, "Acceptance Checks").

The adoption that this spec cites is on record: the run `20261216T093041Z-exp-large-k20`
passes its check, and the results manifest shows it as a change adopted by the owner, citing
`specs/018-exp-embedding-large/experiment.md`. Spends nothing.
"""

from _s20_checks import AC_001, failure_text


def test_ac_001_the_large_run_passes_its_check_and_is_an_adopted_change(run_command):
    result = run_command(AC_001)
    assert result.exit_code == 0, f"AC-001: exit code 0 expected; {failure_text(result)}"
    assert "run check: passed" in result.lines, failure_text(result)
