"""Acceptance test of check AC-008 (specs/010-baseline-k10-judged/spec.md, "Acceptance Checks";
tasks.md, T005).

    LABEL=run:baseline-k10 BRANCH=010-baseline-k10-judged bash .github/scripts/read-run-request.sh

and then the same with `LABEL=run:judge-001` → both exit with code 0; the first prints the
config `evals/configs/baseline-002.json`, the name `baseline-k10` and no baseline; the second
prints the kind `judging`, the judge config `evals/judges/judge-001.json`, and no config of a
run; with `LABEL=run:baseline` the request is the one it is today.

Covers US1, US3, FR-005 and FR-011. The outputs expected are those of data-model.md, "The
request file `runs.json`":

- `run:baseline-k10`: `config=evals/configs/baseline-002.json`, `name=baseline-k10`,
  `baseline=` (empty), `artifact=run-baseline-k10`;
- `run:judge-001`: `kind=judging`, `name=judge-001`,
  `judge_config=evals/judges/judge-001.json`, `artifact=judging-judge-001`; no `config`;
- `run:baseline`: `config=evals/configs/baseline-001.json`, `name=baseline`, `baseline=`,
  `artifact=baseline-run`.

In the manner of tests/unit/test_read_run_request.py, but on the repository's own files: the
script is typed at the repository root, on the branch's request file, `PROJECT.md` and configs.
It is typed without `GITHUB_OUTPUT` (tasks.md, T005), so that the script prints its outputs on
standard output instead of writing them into a file of a workflow step; its `::notice` line is
not an output.

Red before T017 and T018: `specs/010-baseline-k10-judged/runs.json` does not exist, so the two
labels of this spec are refused with exit code 1. `run:baseline` reads no file and passes today;
it guards FR-005 ("The way of starting the former baseline run (`run:baseline`) MUST keep doing
what it does today").

The script needs `bash` and `jq`, as the runner has them; no network, no key. No marker.
"""

import shutil

import pytest
from _s10_checks import REQUEST, baseline_run_of_project, failure_text

# The run that the entry `judge-001` of specs/010-baseline-k10-judged/runs.json judges.
NEW_BASELINE = "20261203T154719Z-baseline-k10"
current_baseline = baseline_run_of_project

pytestmark = pytest.mark.skipif(
    shutil.which("bash") is None or shutil.which("jq") is None,
    reason="the script needs bash and jq",
)


def request(run_command, label: str):
    result = run_command(
        REQUEST.format(label=label), env={"GITHUB_OUTPUT": None, "OPENAI_API_KEY": None}
    )
    outputs = dict(
        line.split("=", 1)
        for line in result.lines
        if line and not line.startswith("::") and "=" in line
    )
    return result, outputs


def test_ac_008_run_baseline_k10_gives_baseline_002_named_baseline_k10_with_no_baseline(
    run_command,
):
    result, outputs = request(run_command, "run:baseline-k10")
    assert result.exit_code == 0, f"AC-008: exit code 0 expected; {failure_text(result)}"
    assert outputs == {
        "config": "evals/configs/baseline-002.json",
        "name": "baseline-k10",
        "baseline": "",
        "artifact": "run-baseline-k10",
    }, f"data-model.md, the request of `run:baseline-k10`; got {outputs}"


def test_ac_008_run_judge_001_gives_a_judging_with_judge_001_and_no_config(run_command):
    """Changed by spec 013 (FR-009, approved by the owner on 2026-12-15): the entry judges
    `20261203T154719Z-baseline-k10`, so once spec 013 has replaced that baseline the request is
    refused before anything is installed, as this spec's FR-010 (change of 2026-12-06) requires
    for a run that is not the current baseline. While it is the current baseline, the request is
    the one it was."""
    result, outputs = request(run_command, "run:judge-001")
    if current_baseline() != NEW_BASELINE:
        assert result.exit_code == 1, (
            f"FR-010: a judging of {NEW_BASELINE}, no longer the current baseline, is refused; "
            f"{failure_text(result)}"
        )
        return
    assert result.exit_code == 0, f"AC-008: exit code 0 expected; {failure_text(result)}"
    assert outputs == {
        "kind": "judging",
        "name": "judge-001",
        "judge_config": "evals/judges/judge-001.json",
        "artifact": "judging-judge-001",
    }, f"data-model.md, the request of `run:judge-001`; got {outputs}"
    assert "config" not in outputs, "AC-008: no config of a run"


def test_ac_008_run_baseline_gives_the_request_it_gives_today(run_command):
    result, outputs = request(run_command, "run:baseline")
    assert result.exit_code == 0, f"AC-008: exit code 0 expected; {failure_text(result)}"
    assert outputs == {
        "config": "evals/configs/baseline-001.json",
        "name": "baseline",
        "baseline": "",
        "artifact": "baseline-run",
    }, f"FR-005: the fixed request of spec 3; got {outputs}"
