"""Acceptance test of check AC-003 (specs/021-baseline-held-out/spec.md, "Acceptance Checks").

A recorded run entry without the field `question_set` gives the outputs it gave before spec 021,
with no `question_set`. Spends nothing.
"""

import shutil

import pytest
from _s21_checks import AC_003, failure_text, outputs

pytestmark = pytest.mark.skipif(
    shutil.which("bash") is None or shutil.which("jq") is None,
    reason="the script needs bash and jq",
)


def test_ac_003_entry_without_question_set_gives_the_outputs_of_spec_020(run_command):
    result = run_command(AC_003, env={"GITHUB_OUTPUT": None, "OPENAI_API_KEY": None})
    assert result.exit_code == 0, f"AC-003: exit code 0 expected; {failure_text(result)}"
    assert outputs(result) == {
        "config": "evals/configs/baseline-005.json",
        "name": "baseline-large",
        "baseline": "",
        "artifact": "run-baseline-large",
    }, f"the request of `run:baseline-large` on 020-baseline-large; got {outputs(result)}"
