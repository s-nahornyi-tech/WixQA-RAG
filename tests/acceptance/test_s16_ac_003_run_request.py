"""Acceptance test of check AC-003 (specs/016-baseline-fused/spec.md, "Acceptance Checks").

    LABEL=run:baseline-fused BRANCH=016-baseline-fused bash .github/scripts/read-run-request.sh

→ exit code 0; the request is the config `evals/configs/baseline-004.json`, the name
`baseline-fused` and no baseline, in the outputs of spec 010's data-model.md, "The request file
`runs.json`". Typed without `GITHUB_OUTPUT`, so that the script prints its outputs.

Covers US2, FR-004 and FR-005. Spends nothing. Red before `specs/016-baseline-fused/runs.json`
exists: the label is refused with exit code 1.
"""

import shutil

import pytest
from _s16_checks import AC_003, failure_text

pytestmark = pytest.mark.skipif(
    shutil.which("bash") is None or shutil.which("jq") is None,
    reason="the script needs bash and jq",
)


def test_ac_003_run_baseline_fused_gives_baseline_004_with_no_baseline(run_command):
    result = run_command(AC_003, env={"GITHUB_OUTPUT": None, "OPENAI_API_KEY": None})
    assert result.exit_code == 0, f"AC-003: exit code 0 expected; {failure_text(result)}"
    outputs = dict(
        line.split("=", 1)
        for line in result.lines
        if line and not line.startswith("::") and "=" in line
    )
    assert outputs == {
        "config": "evals/configs/baseline-004.json",
        "name": "baseline-fused",
        "baseline": "",
        "artifact": "run-baseline-fused",
    }, f"the request of `run:baseline-fused`; got {outputs}"
