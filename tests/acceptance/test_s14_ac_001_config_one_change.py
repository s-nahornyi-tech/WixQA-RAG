"""Acceptance test of check AC-001 (specs/014-exp-article-selection/spec.md, "Acceptance
Checks").

`exp-select-k20` is `baseline-003` with its name and the one setting `retrieval.selection`
`articles-v1`, and nothing else; the pipeline reads it as a config with the selection, k = 20
and no reranker.

Covers FR-001 and FR-007. Spends nothing. Red before `pipelineconfig.read` knows the setting:
the second command refuses the config.
"""

from _s14_checks import AC_001, failure_text


def test_ac_001_exp_select_k20_is_baseline_003_with_the_selection(run_command):
    result = run_command(AC_001)
    assert result.exit_code == 0, f"AC-001: exit code 0 expected; {failure_text(result)}"
