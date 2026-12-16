"""Acceptance test of check AC-002 (specs/021-baseline-held-out/spec.md, "Acceptance Checks").

The label `run:baseline-large-synthetic` asks for one run of `baseline-005` on the question set
`synthetic-001`, with no baseline. Spends nothing.
"""

import shutil

import pytest
from _s21_checks import AC_002, failure_text, outputs

pytestmark = pytest.mark.skipif(
    shutil.which("bash") is None or shutil.which("jq") is None,
    reason="the script needs bash and jq",
)


def test_ac_002_request_names_the_question_set_synthetic_001(run_command):
    result = run_command(AC_002, env={"GITHUB_OUTPUT": None, "OPENAI_API_KEY": None})
    assert result.exit_code == 0, f"AC-002: exit code 0 expected; {failure_text(result)}"
    assert outputs(result) == {
        "config": "evals/configs/baseline-005.json",
        "name": "baseline-large-synthetic",
        "baseline": "",
        "question_set": "synthetic-001",
        "artifact": "run-baseline-large-synthetic",
    }, f"the request of `run:baseline-large-synthetic`; got {outputs(result)}"
