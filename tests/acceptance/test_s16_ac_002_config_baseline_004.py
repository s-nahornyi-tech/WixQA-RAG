"""Acceptance test of check AC-002 (specs/016-baseline-fused/spec.md, "Acceptance Checks").

`baseline-004` is `exp-fused-k20` with its name, and nothing else; it differs from
`baseline-003` only in its name, `retrieval.selection` and `reranking.enabled`, the two
parameters whose change the owner adopted; the pipeline reads it as a config with the
selection, k = 20 and a reranker.

Covers US2, FR-003 and SC-001. Spends nothing. Red before `evals/configs/baseline-004.json`
exists.
"""

from _s16_checks import AC_002, failure_text


def test_ac_002_baseline_004_is_exp_fused_k20_with_its_name(run_command):
    result = run_command(AC_002)
    assert result.exit_code == 0, f"AC-002: exit code 0 expected; {failure_text(result)}"
