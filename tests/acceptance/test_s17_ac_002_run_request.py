"""Acceptance test of check AC-002 (specs/017-exp-query-decomposition/spec.md, "Acceptance
Checks").

    LABEL=run:exp-decompose-k20 BRANCH=017-exp-query-decomposition \
        bash .github/scripts/read-run-request.sh

→ exit code 0; the request is the config `evals/configs/exp-decompose-k20.json`, the name
`exp-decompose-k20` and the baseline of `evals/baseline.json`. Typed without `GITHUB_OUTPUT`, so
that the script prints its outputs.

Covers FR-012. Spends nothing. Red before `specs/017-exp-query-decomposition/runs.json` exists.
"""

import json
import shutil
from pathlib import Path

import pytest
from _s17_checks import AC_002, failure_text

pytestmark = pytest.mark.skipif(
    shutil.which("bash") is None or shutil.which("jq") is None,
    reason="the script needs bash and jq",
)

BASELINES = Path(__file__).resolve().parents[2] / "evals" / "baseline.json"


def test_ac_002_run_exp_select_k20_gives_its_config_and_the_baseline(run_command):
    result = run_command(AC_002, env={"GITHUB_OUTPUT": None, "OPENAI_API_KEY": None})
    assert result.exit_code == 0, f"AC-002: exit code 0 expected; {failure_text(result)}"
    outputs = dict(
        line.split("=", 1)
        for line in result.lines
        if line and not line.startswith("::") and "=" in line
    )
    (current,) = [
        entry["run"]
        for entry in json.loads(BASELINES.read_text(encoding="utf-8"))["baselines"]
        if entry["replaced"] is None
    ]
    assert outputs == {
        "config": "evals/configs/exp-decompose-k20.json",
        "name": "exp-decompose-k20",
        "baseline": current,
        "artifact": "run-exp-decompose-k20",
    }, f"the request of `run:exp-decompose-k20`; got {outputs}"
