"""Acceptance test of check AC-004 (specs/013-baseline-k20/spec.md, "Acceptance Checks").

    LABEL=run:baseline-k20 BRANCH=013-baseline-k20 bash .github/scripts/read-run-request.sh

→ exit code 0; the request is the config `evals/configs/baseline-003.json`, the name
`baseline-k20` and no baseline, in the outputs of spec 010's data-model.md, "The request file
`runs.json`". Typed without `GITHUB_OUTPUT`, so that the script prints its outputs.

Covers US2, FR-004 and FR-005. Spends nothing. Red before `specs/013-baseline-k20/runs.json`
exists: the label is refused with exit code 1.
"""

import shutil

import pytest
from _s13_checks import AC_004, failure_text

pytestmark = pytest.mark.skipif(
    shutil.which("bash") is None or shutil.which("jq") is None,
    reason="the script needs bash and jq",
)


def test_ac_004_run_baseline_k20_gives_baseline_003_named_baseline_k20_with_no_baseline(
    run_command,
):
    result = run_command(AC_004, env={"GITHUB_OUTPUT": None, "OPENAI_API_KEY": None})
    assert result.exit_code == 0, f"AC-004: exit code 0 expected; {failure_text(result)}"
    outputs = dict(
        line.split("=", 1)
        for line in result.lines
        if line and not line.startswith("::") and "=" in line
    )
    assert outputs == {
        "config": "evals/configs/baseline-003.json",
        "name": "baseline-k20",
        "baseline": "",
        "artifact": "run-baseline-k20",
    }, f"the request of `run:baseline-k20`; got {outputs}"
