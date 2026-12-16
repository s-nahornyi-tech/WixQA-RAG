"""Acceptance test of check AC-002 (specs/018-exp-embedding-large/spec.md, "Acceptance
Checks").

`exp-large-k20` is `baseline-004` with its name, the index `wixqa-003`, the embedding model
`text-embedding-3-large` and that model's price in place of the price of
`text-embedding-3-small`, and nothing else; the pipeline reads it.

Covers FR-007. Spends nothing. Red before `evals/configs/exp-large-k20.json` exists.
"""

from _s18_checks import AC_002, failure_text


def test_ac_002_exp_large_k20_is_baseline_004_with_the_large_embedding_model(run_command):
    result = run_command(AC_002)
    assert result.exit_code == 0, f"AC-002: exit code 0 expected; {failure_text(result)}"
