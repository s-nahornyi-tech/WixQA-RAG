"""Acceptance test of check AC-003 (specs/020-baseline-large/spec.md, "Acceptance Checks").

The label `run:baseline-large` asks for one run named `baseline-large` of `baseline-005`,
with no baseline. Spends nothing.
"""

import shutil

import pytest
from _s20_checks import AC_003, failure_text

pytestmark = pytest.mark.skipif(
    shutil.which("bash") is None or shutil.which("jq") is None,
    reason="the script needs bash and jq",
)


def test_ac_003_run_baseline_large_gives_baseline_005_with_no_baseline(run_command):
    result = run_command(AC_003, env={"GITHUB_OUTPUT": None, "OPENAI_API_KEY": None})
    assert result.exit_code == 0, f"AC-003: exit code 0 expected; {failure_text(result)}"
    outputs = dict(
        line.split("=", 1)
        for line in result.lines
        if line and not line.startswith("::") and "=" in line
    )
    assert outputs == {
        "config": "evals/configs/baseline-005.json",
        "name": "baseline-large",
        "baseline": "",
        "artifact": "run-baseline-large",
    }, f"the request of `run:baseline-large`; got {outputs}"
