r"""Test of the record of check AC-009 (specs/010-baseline-k10-judged/spec.md, "Acceptance
Checks"; tasks.md, T010).

AC-009 is the command of a workflow job, made once, with the owner's go-ahead (tasks.md, T032;
contracts/workflow.md, the label `run:judge-001`):

    N=…; C=$(sed -n 's/^- Calibration set: `\([^`]*\)`.*$/\1/p' PROJECT.md)
      && python -m wixqa_rag judge make --run "$N" --calibration-set "$C"
         --judge-config evals/judges/judge-001.json --name judge-001
      && python -m wixqa_rag judge check --run "$N"

→ exit code 0; the output contains `items judged: 400`, `judging complete: yes`, a line
`spent_usd:` not above 2.00, `judge make: done` and `judge check: passed`;
`ls evals/runs/"$N"/judgings` names one judging.

In the manner of tests/acceptance/test_s9_ac_016_baseline_judging_record.py, this test reads
what the job left (tasks.md, T010; data-model.md, "The judging of the new baseline"): the run
that `N` names has exactly one judging; `judge check --run "$N"` passes; the judging is
complete, names `calibration-001` and `judge-001`, has 400 items judged, `budget_usd` 2.0 and
`spent_usd` at most 2.0. The paid `judge make` is not typed again.

Covers US3, FR-011, FR-012, SC-003. It spends nothing.

Markers: `real_data`, because `judge check` reads the pinned dataset copy, and `replacement`,
because it needs the new baseline run, the line that names it and its judging. Red until T029
and T032: `N` names the former baseline, whose one judging is the judging of spec 009.
"""

import json
from fractions import Fraction

import pytest
from _s10_checks import (
    AC_009_CHECK,
    JUDGING_ID,
    REPOSITORY,
    RUNS,
    failure_text,
    judgings_of,
    new_baseline_run,
    read_json,
)

pytestmark = [pytest.mark.real_data, pytest.mark.replacement]


def the_judging() -> tuple[str, str]:
    run = new_baseline_run()
    judgings = judgings_of(run)
    assert len(judgings) == 1, (
        f"AC-009: `ls evals/runs/{run}/judgings` names one judging (T032); got {judgings}"
    )
    return run, judgings[0]


def test_ac_009_the_new_baseline_has_one_judging_that_passes_its_check(run_command):
    result = run_command(AC_009_CHECK)
    run, _ = the_judging()
    assert result.exit_code == 0, f"AC-009: exit code 0 expected; {failure_text(result)}"
    assert result.last_line == "judge check: passed", failure_text(result)
    assert f"run: {run}" in result.lines, result.lines


def test_ac_009_the_judging_is_complete_with_calibration_001_judge_001_and_400_items():
    run, judging = the_judging()
    assert JUDGING_ID.fullmatch(judging) and judging.endswith("Z-judge-001"), judging
    folder = RUNS / run / "judgings" / judging
    document = read_json(folder / "judging.json")
    summary = read_json(folder / "summary.json")

    assert document["run_id"] == run
    assert document["stand_ins"] is False and document["uncommitted_changes"] is False
    assert document["calibration_set"]["name"] == "calibration-001", "FR-011"
    assert document["judge_config_file"] == "evals/judges/judge-001.json", "FR-011"
    assert document["judge_config"]["name"] == "judge-001"
    assert document["judge_config"] == json.loads(
        (REPOSITORY / "evals" / "judges" / "judge-001.json").read_text(encoding="utf-8")
    ), "FR-014: the judge config as read; nothing is tuned"

    assert summary["complete"] is True, "AC-009: `judging complete: yes`"
    assert summary["items"]["total"] == summary["items"]["judged"] == 400, summary["items"]

    budget = Fraction(str(document["budget_usd"]))
    spent = Fraction(str(document["spent_usd"]))
    assert budget == 2, f"FR-011: the budget 2.00; got {document['budget_usd']}"
    assert spent <= budget, f"AC-009: spent_usd {document['spent_usd']} is not above 2.00"
