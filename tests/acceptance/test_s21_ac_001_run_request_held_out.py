"""Acceptance test of check AC-001 (specs/021-baseline-held-out/spec.md, "Acceptance Checks").

The label `run:baseline-large-held-out` asks for one run of `baseline-005` on the question set
`held-out-001`, with no baseline. Spends nothing.
"""

import shutil

import pytest
from _s21_checks import AC_001, failure_text, outputs

pytestmark = pytest.mark.skipif(
    shutil.which("bash") is None or shutil.which("jq") is None,
    reason="the script needs bash and jq",
)


def test_ac_001_request_names_the_question_set_held_out_001(run_command):
    result = run_command(AC_001, env={"GITHUB_OUTPUT": None, "OPENAI_API_KEY": None})
    assert result.exit_code == 0, f"AC-001: exit code 0 expected; {failure_text(result)}"
    assert outputs(result) == {
        "config": "evals/configs/baseline-005.json",
        "name": "baseline-large-held-out",
        "baseline": "",
        "question_set": "held-out-001",
        "artifact": "run-baseline-large-held-out",
    }, f"the request of `run:baseline-large-held-out`; got {outputs(result)}"
