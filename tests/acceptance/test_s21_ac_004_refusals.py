"""Acceptance test of check AC-004 (specs/021-baseline-held-out/spec.md, "Acceptance Checks").

A run entry with a `question_set` other than `golden-001` and `"baseline": true`, or with a set
that has no record in `evals/golden/`, is refused with exit code 1 and no output. The script runs
from a temporary checkout that holds only the files it reads. Spends nothing.
"""

import json
import shutil
from pathlib import Path

import pytest
from _s21_checks import SCRIPT, failure_text, outputs

pytestmark = pytest.mark.skipif(
    shutil.which("bash") is None or shutil.which("jq") is None,
    reason="the script needs bash and jq",
)

ROOT = Path(__file__).resolve().parents[2]
BRANCH = "999-question-set-refusals"


def _checkout(folder: Path, entry: dict) -> Path:
    for path in (
        SCRIPT,
        "evals/baseline.json",
        "evals/configs/baseline-005.json",
        "evals/golden/golden-001.json",
        "evals/golden/held-out-001.json",
    ):
        target = folder / path
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / path, target)
    requests = folder / "specs" / BRANCH / "runs.json"
    requests.parent.mkdir(parents=True)
    requests.write_text(json.dumps({"runs": [entry]}) + "\n")
    return folder


@pytest.mark.parametrize(
    "entry",
    [
        {
            "name": "held-out-with-baseline",
            "config": "baseline-005",
            "question_set": "held-out-001",
            "baseline": True,
        },
        {
            "name": "set-without-record",
            "config": "baseline-005",
            "question_set": "held-out-999",
            "baseline": False,
        },
        {
            "name": "set-not-a-name",
            "config": "baseline-005",
            "question_set": "../golden-001",
            "baseline": False,
        },
    ],
    ids=lambda entry: entry["name"],
)
def test_ac_004_entry_is_refused(run_command, tmp_path, entry):
    folder = _checkout(tmp_path, entry)
    result = run_command(
        f"LABEL=run:{entry['name']} BRANCH={BRANCH} bash {SCRIPT}",
        env={"GITHUB_OUTPUT": None, "OPENAI_API_KEY": None},
        cwd=folder,
    )
    assert result.exit_code == 1, f"AC-004: exit code 1 expected; {failure_text(result)}"
    assert outputs(result) == {}, f"AC-004: no output expected; got {outputs(result)}"
    assert f"run:{entry['name']}" in result.stdout + result.stderr, "the error names the label"


def test_ac_004_golden_001_with_baseline_is_accepted(run_command, tmp_path):
    entry = {
        "name": "golden-with-baseline",
        "config": "baseline-005",
        "question_set": "golden-001",
        "baseline": True,
    }
    folder = _checkout(tmp_path, entry)
    result = run_command(
        f"LABEL=run:{entry['name']} BRANCH={BRANCH} bash {SCRIPT}",
        env={"GITHUB_OUTPUT": None, "OPENAI_API_KEY": None},
        cwd=folder,
    )
    assert result.exit_code == 0, f"exit code 0 expected; {failure_text(result)}"
    assert outputs(result)["question_set"] == "golden-001"
