"""Acceptance test of check AC-003, with the record of AC-002 (specs/010-baseline-k10-judged/
spec.md, "Acceptance Checks"; tasks.md, T006).

    N=…; test "$N" != 20261129T223523Z-baseline && python -m wixqa_rag run check
      && python -m wixqa_rag run check --run "$N" && python -m wixqa_rag run report --run "$N"

(one line) → exit code 0; the check of the registry prints `failed runs: 0`,
`runs on held-out sets: 0` and `run check: passed`; the check of the run prints
`question set: golden-001 (golden)` and `questions: 200` and no line that starts with
`baseline:` or `incomplete run:`; `run.json` of the run names the pipeline config
`baseline-002`, k = 10, the index `wixqa-001`, `config.experiment` is `null`, `config` has no
key `combination`, and it states that the code did not differ from its commit; no entry of
`results.jsonl` has the status `not_asked`; `spent_usd` is not above the budget 1.00.

AC-002 (`run make --config evals/configs/baseline-002.json --set golden-001 --name
baseline-k10`) is the command of a workflow job, made once with the owner's go-ahead (tasks.md,
T023); it is not typed here. What it requires of the record is read from the record of the run
that `N` names (tasks.md, T006; data-model.md, "The new baseline run"): `pipeline_config`
`baseline-002`, `budget_usd` 1.0, `spent_usd` at most 1.0, the name `baseline-k10` in the
identifier, `config.experiment` null, 200 entries, none `not_asked`.

Covers US1, FR-002, FR-004, SC-001. It spends nothing and writes nothing.

Marker `replacement`: it needs the new baseline run, named as the current baseline by
`evals/baseline.json` (until 2026-12-04 by the line `- Baseline run:` of `PROJECT.md`; issue
#37). Red until T029: `N` names the former baseline, so the command ends at its first
`test "$N" != 20261129T223523Z-baseline` with exit code 1 and prints nothing.
"""

from fractions import Fraction

import pytest
from _held_out_runs import HELD_OUT_LINE
from _s10_checks import (
    AC_003,
    FORMER_BASELINE,
    REPOSITORY,
    RUNS,
    baseline_run_of_project,
    failure_text,
    new_baseline_run,
    read_json,
    read_lines,
)

pytestmark = pytest.mark.replacement

REGISTRY_CHECK = ("failed runs: 0", HELD_OUT_LINE, "run check: passed")


def blocks(result) -> tuple[list[str], list[str], list[str]]:
    found = result.blocks()
    assert len(found) == 3, (
        "AC-003: the check of the registry, the check of the run and the report, each with its "
        f"verdict line; got {found}. {failure_text(result)}"
    )
    return found[0], found[1], found[2]


def test_ac_003_the_registry_and_the_new_baseline_pass_their_checks(run_command):
    result = run_command(AC_003)
    if baseline_run_of_project() == FORMER_BASELINE:
        assert (result.exit_code, result.stdout) == (1, ""), (
            'AC-003: while N names the former baseline, `test "$N" != '
            f"{FORMER_BASELINE}` ends the command with exit code 1; {failure_text(result)}"
        )
    run = new_baseline_run()
    assert result.exit_code == 0, f"AC-003: exit code 0 expected; {failure_text(result)}"
    registry, check, report = blocks(result)

    for line in REGISTRY_CHECK:
        assert line in registry, f"AC-003: the check of the registry prints `{line}`; {registry}"
    for line in (f"run: {run}", "question set: golden-001 (golden)", "questions: 200"):
        assert line in check, f"AC-003: the check of the run prints `{line}`; got {check}"
    assert check[-1] == "run check: passed", check
    starts = [line for line in check if line.startswith(("baseline:", "incomplete run:"))]
    assert starts == [], (
        f"AC-003: no line that starts with `baseline:` or `incomplete run:`; got {starts}"
    )
    assert report[-1] == "run report: done", report
    assert f"run: {run}" in report and "question set: golden-001 (golden)" in report, report
    assert not [line for line in report if line.startswith("incomplete run:")], report
    assert result.settings_printed == (), "no value of a setting is printed"


def test_ac_003_run_json_is_that_of_baseline_002_with_no_experiment_and_within_its_budget():
    run = new_baseline_run()
    folder = RUNS / run
    document = read_json(folder / "run.json")
    config = document["config"]

    assert document["run_id"] == run
    assert run.endswith("Z-baseline-k10"), f"AC-002: the run is named `baseline-k10`; got {run}"
    assert document["pipeline_config"] == "baseline-002", "AC-003: the pipeline config"
    assert config["retrieval"]["top_k"] == 10, "AC-003: k = 10"
    assert config["index"] == "wixqa-001", "AC-003: the index `wixqa-001`"
    assert config["question_set"]["version"] == "golden-001"
    assert config["question_set"]["role"] == "golden"
    assert config["experiment"] is None, "AC-003: `config.experiment` is null"
    assert "combination" not in config, "AC-003: `config` has no key `combination`"
    assert document["uncommitted_changes"] is False, (
        "AC-003: the record states that the code did not differ from its commit"
    )
    assert document["stand_ins"] is False, "a run of the study has no stand-ins"

    budget = Fraction(str(document["budget_usd"]))
    spent = Fraction(str(document["spent_usd"]))
    assert budget == 1, f"AC-002, FR-004: the budget 1.00; got {document['budget_usd']}"
    assert spent <= budget, f"AC-003: spent_usd {document['spent_usd']} is not above 1.00"

    # FR-002, FR-003: the config of the run is that of `baseline-002.json` as written.
    written = read_json(REPOSITORY / "evals" / "configs" / "baseline-002.json")
    for name, value in written.items():
        if name != "name":
            assert config[name] == value, f"FR-003: `{name}` of the run is that of baseline-002"


def test_ac_003_results_hold_200_questions_asked_and_none_not_asked():
    run = new_baseline_run()
    entries = read_lines(RUNS / run / "results.jsonl")
    assert len(entries) == 200, f"SC-001: 200 entries; got {len(entries)}"
    assert len({entry["question_id"] for entry in entries}) == 200, "one entry per question"
    not_asked = [entry["question_id"] for entry in entries if entry["status"] == "not_asked"]
    assert not_asked == [], f"AC-003: no entry has the status `not_asked`; got {not_asked}"
