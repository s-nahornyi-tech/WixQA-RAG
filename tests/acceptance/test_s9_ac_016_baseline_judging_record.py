r"""Test of the record of check AC-016 (specs/009-judge-and-calibration/spec.md, "Acceptance
Checks"; task T049).

AC-016 is the command of a workflow job, made once, with the owner's go-ahead (plan.md, "Points
the spec leaves open", 12; contracts/workflow.md, the label `run:judge-001`):

    r=$(jq -r '.baselines[] | select(.accepted == "2026-11-30") | .run'
      evals/baseline.json)
    && c=$(sed -n 's/^- Calibration set: `\([^`]*\)`.*$/\1/p' PROJECT.md)
    && python -m wixqa_rag judge make --run "$r" --calibration-set "$c"
       --judge-config evals/judges/judge-001.json --name judge-001
    && python -m wixqa_rag judge check --run "$r"

→ exit code 0; the output contains `items judged: 400`, `judging complete: yes`, a line
`spent_usd:` not above 2.00, `judge make: done` and `judge check: passed`.

Its record enters the repository beside the baseline run. This test reads what it left
(tasks.md, T049): the run that `PROJECT.md` names has exactly one judging; `python -m wixqa_rag
judge check --run "$r"` passes; the judging is complete, names `calibration-001` and
`judge-001`, has 400 items judged, and `spent_usd` is at most 2.00 and at most its
`budget_usd`. The paid `judge make` is not typed again: a judging is made once.

Covers US4, FR-014, FR-016, FR-017, FR-018 and SC-008. Markers: `real_data`, because the check
reads the pinned dataset copy (plan.md, point 3), and `judging`, because it needs the recorded
judging of the baseline run; it is left out of `checks` and of the scopes `example` and `full`
until that record is on the branch (task T071). It stays red until the paid judging of T067.

Since spec 010 (FR-009; its tasks.md, T027) the check reads the run of the judging from the line
`- Former baseline run:`, with the expression of spec 010's AC-005; the line `- Baseline run:`
names the new baseline after the replacement.

Since amendment E of spec 010 (approved by the owner on 2026-12-03; its tasks.md, T029b) the
former baseline has two judgings, `20261201T161935Z-judge-001` and the second judging
`20261203T165018Z-judge-001` of 2026-12-03, and this check names the first: the test reads
`20261201T161935Z-judge-001`, which exists among the judgings of the former baseline and
passes its check (it read the one judging that `evals/runs/"$r"/judgings` held).

Since 2026-12-04 (issue #37) the check reads the former baseline, the baseline accepted on
2026-11-30, from `evals/baseline.json` and no longer from the line `- Former baseline run:` of
`PROJECT.md`; `python -m wixqa_rag baseline check` confirms that the file and the line agree.
"""

import json
from fractions import Fraction

import pytest
from _judge_checks import (
    AC_016_CHECK,
    BASELINE_JUDGING,
    JUDGING_ID,
    REPOSITORY,
    baseline_run_of_project,
    calibration_set_of_project,
    failure_text,
    recorded_judgings,
)

pytestmark = [pytest.mark.real_data, pytest.mark.judging]


def the_judging() -> tuple[str, str]:
    run = baseline_run_of_project()
    judgings = recorded_judgings(run)
    assert BASELINE_JUDGING in judgings, (
        f"amendment E of spec 010: {BASELINE_JUDGING} is among the judgings of {run}; got "
        f"{judgings}"
    )
    return run, BASELINE_JUDGING


def test_ac_016_the_baseline_run_has_one_judging_that_passes_its_check(run_command):
    run, judging = the_judging()
    result = run_command(AC_016_CHECK)
    assert result.exit_code == 0, failure_text(result)
    assert result.last_line == "judge check: passed", failure_text(result)
    assert f"run: {run}" in result.lines, result.lines


def test_ac_016_the_judging_is_complete_with_calibration_001_and_judge_001():
    run, judging = the_judging()
    assert JUDGING_ID.fullmatch(judging) and judging.endswith("Z-judge-001"), judging
    folder = REPOSITORY / "evals" / "runs" / run / "judgings" / judging
    document = json.loads((folder / "judging.json").read_text(encoding="utf-8"))
    summary = json.loads((folder / "summary.json").read_text(encoding="utf-8"))

    assert document["run_id"] == run
    assert document["stand_ins"] is False and document["uncommitted_changes"] is False
    assert document["calibration_set"]["name"] == "calibration-001"
    assert calibration_set_of_project() == "calibration-001", (
        'FR-014: the judging uses the calibration set of the line "- Calibration set:"'
    )
    assert document["judge_config_file"] == "evals/judges/judge-001.json"
    assert document["judge_config"]["name"] == "judge-001"
    assert document["judge_config"] == json.loads(
        (REPOSITORY / "evals" / "judges" / "judge-001.json").read_text(encoding="utf-8")
    ), "FR-001, FR-002: the config as read, which a judging never changes"

    assert summary["complete"] is True, "AC-016: `judging complete: yes`"
    assert summary["items"]["total"] == summary["items"]["judged"] == 400, summary["items"]

    spent = Fraction(str(document["spent_usd"]))
    budget = Fraction(str(document["budget_usd"]))
    assert spent <= Fraction(2), f"AC-016: spent_usd {document['spent_usd']} is at most 2.00"
    assert spent <= budget, f"FR-017: spent {document['spent_usd']} <= budget {budget}"
