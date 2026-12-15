"""Acceptance test of check AC-001 (specs/013-baseline-k20/spec.md, "Acceptance Checks").

The records of the ARGO run reach the branch unchanged (FR-002): the run passes its check and
names the experiment `retrieval.top_k` 10 → 20 on `20261203T154719Z-baseline-k10`.

Covers US1 and FR-002. Spends nothing. Red before the commits of pull request #52 are on the
branch: the run folder does not exist.
"""

from _s13_checks import AC_001, failure_text


def test_ac_001_the_argo_run_passes_its_check_and_names_its_experiment(run_command):
    result = run_command(AC_001)
    assert result.exit_code == 0, f"AC-001: exit code 0 expected; {failure_text(result)}"
    assert "run check: passed" in result.lines, failure_text(result)
