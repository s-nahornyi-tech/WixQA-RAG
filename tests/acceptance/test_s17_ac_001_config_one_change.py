"""Acceptance test of check AC-001 (specs/017-exp-query-decomposition/spec.md, "Acceptance
Checks").

`exp-decompose-k20` is `baseline-004` with its name and the one setting `retrieval.queries`
`decompose-luna-v1`, and nothing else; the pipeline reads it as a config with the queries, the
selection, the fused reranker, k = 20 and four model calls.

Covers FR-001 and FR-011. Spends nothing. Red before `pipelineconfig.read` knows the setting
and before the config exists.
"""

from _s17_checks import AC_001, failure_text


def test_ac_001_exp_decompose_k20_is_baseline_004_with_the_queries(run_command):
    result = run_command(AC_001)
    assert result.exit_code == 0, f"AC-001: exit code 0 expected; {failure_text(result)}"
