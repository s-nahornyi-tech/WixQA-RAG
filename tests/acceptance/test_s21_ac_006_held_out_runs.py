"""Acceptance test of check AC-006 (specs/021-baseline-held-out/spec.md, "Acceptance Checks").

After the two runs: each record has as many entries as its set (200 and 300), passes its check,
names no experiment and no combination, records its question set, and spent at most 1.00 US
dollar. Spends nothing.
"""

import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
RUNS = {
    "20261216T175230Z-baseline-large-held-out": ("held-out-001", 200),
    "20261216T180657Z-baseline-large-synthetic": ("synthetic-001", 300),
}


@pytest.mark.parametrize("run_id", sorted(RUNS))
def test_ac_006_the_run_on_a_held_out_set_is_recorded(run_command, run_id):
    version, questions = RUNS[run_id]
    folder = ROOT / "evals" / "runs" / run_id
    record = json.loads((folder / "run.json").read_text(encoding="utf-8"))
    entries = (folder / "results.jsonl").read_text(encoding="utf-8").splitlines()
    assert len([line for line in entries if line.strip()]) == questions
    assert record["pipeline_config"] == "baseline-005"
    assert record["config"]["question_set"]["version"] == version
    assert record["config"]["question_set"]["role"] == "held-out"
    assert record["config"]["experiment"] is None
    assert "combination" not in record["config"]
    assert record["spent_usd"] <= record["budget_usd"] == 1.0
    result = run_command(f"python -m wixqa_rag run check --run {run_id}")
    assert result.exit_code == 0, f"run check of {run_id}: {result.stdout}\n{result.stderr}"
