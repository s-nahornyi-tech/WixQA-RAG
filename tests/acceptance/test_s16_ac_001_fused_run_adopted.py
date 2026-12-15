"""Acceptance test of check AC-001 (specs/016-baseline-fused/spec.md, "Acceptance Checks").

The adoption that this spec cites is on record: the combination run
`20261215T174007Z-exp-fused-k20` passes its check, and the results manifest shows it as a
combination adopted by the owner, citing `specs/015-exp-fused-rerank/experiment.md`.

Covers US1 and FR-001. Spends nothing. A guard: it passes from the start (pull request #55 put
the record on `main`), and fails on a state where the entry or the run is changed.
"""

from _s16_checks import AC_001, failure_text


def test_ac_001_the_fused_run_passes_its_check_and_is_an_adopted_combination(run_command):
    result = run_command(AC_001)
    assert result.exit_code == 0, f"AC-001: exit code 0 expected; {failure_text(result)}"
    assert "run check: passed" in result.lines, failure_text(result)
