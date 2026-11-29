"""Acceptance test of check AC-034 (specs/003-end-to-end-skeleton/spec.md, "Acceptance
Checks").

    python -m wixqa_rag run check && for r in evals/runs/*-baseline; do python -m wixqa_rag
      run report --run "$(basename "$r")"; done

(one line)

→ exit code 0; the check prints `failed runs: 0`, `runs on held-out sets: 0` and
`run check: passed`, and no line that starts with `incomplete runs:`; the report contains no
line that starts with `incomplete run:`, and it contains `question set: golden-001 (golden)`,
a line that starts with `status, all questions: 200 questions,`, the lines that start with
`generation list, all questions:`, `retrieved list, all questions:`,
`generation list, single-article:`, `generation list, multi-article:` and
`latency_seconds, all questions: 200 questions,`, and a line that starts with
`cost_usd answering, all questions: 200 questions, total`; `run.json` of that run states a
budget of 1.00 and what the run spent, which is not above the budget and not below the total
of that cost line; it names the index `wixqa-001`, the models `gpt-6-luna` and
`text-embedding-3-small`, the reasoning effort `none`, k = 5, the question set `golden-001`
with the role `golden`, and no experiment, and states that the code did not differ from its
commit; the directory of the run holds the three files and no other.

Covers US4, FR-013, FR-014, FR-015, FR-018, FR-021, FR-026, FR-027, FR-031, FR-032, SC-008
and SC-010. It reads the record that AC-033 left and spends nothing.

The test carries the marker `baseline`: it needs the recorded baseline run in `evals/runs/`.
Until that record is on the branch, every selection of tests leaves the marker out; the
DevOps agent removes the exclusion in the commit that follows the record (tasks.md, T111;
research.md, section 16). Run by name before that, the test fails: the registry holds no run
whose identifier ends with `-baseline`, the pattern of the loop matches nothing, and
`run report` is asked for a run that does not exist.

Besides the output, the test reads the registry by hand, without code of the package
(tasks.md, T088):

- `run.json` of every run that the loop reports: the budget, what was spent, the config, the
  commit (FR-014, FR-015, FR-018, FR-021); the directory holds `run.json`, `results.jsonl`
  and `summary.json` and no other file, so no judge's number and no label (FR-031);
- `results.jsonl` of it: 200 entries, each with exactly one of the five statuses of a
  question that was asked, none with `not_asked` (SC-008; FR-026: the baseline is a complete
  run);
- every record of the registry: no run on a held-out set (FR-027, SC-010) and no incomplete
  run (FR-032), as the lines of the check say.

"That run" is read as every run that the loop of the command reports: the command reports
each directory `evals/runs/*-baseline`, and the check states the same of each. At least one
exists.

The test writes nothing: `run check` and `run report` write nothing, and `evals/` is read
before and after the command.
"""

import hashlib
import json
import re

import pytest

pytestmark = pytest.mark.baseline

COMMAND = (
    "python -m wixqa_rag run check && for r in evals/runs/*-baseline; do python -m wixqa_rag"
    ' run report --run "$(basename "$r")"; done'
)

LINES_OF_THE_CHECK = ("failed runs: 0", "runs on held-out sets: 0", "run check: passed")
STARTS_OF_THE_REPORT = (
    "status, all questions: 200 questions,",
    "generation list, all questions:",
    "retrieved list, all questions:",
    "generation list, single-article:",
    "generation list, multi-article:",
    "latency_seconds, all questions: 200 questions,",
    "cost_usd answering, all questions: 200 questions, total",
)
COST_LINE = re.compile(
    r"cost_usd answering, all questions: 200 questions, total (\d+\.\d{8}), per question"
    r" (\d+\.\d{8})"
)
STATUSES_OF_A_QUESTION_ASKED = {"answered", "no_answer", "error", "timeout", "call_limit"}
THREE_FILES = ["results.jsonl", "run.json", "summary.json"]


def files_below(folder):
    return {
        file.relative_to(folder).as_posix(): file.read_bytes()
        for file in sorted(folder.rglob("*"))
        if file.is_file()
    }


def read_json(file):
    return json.loads(file.read_text(encoding="utf-8"))


def read_entries(file) -> list[dict]:
    return [json.loads(line) for line in file.read_text(encoding="utf-8").split("\n") if line]


@pytest.fixture
def registry(repository_root):
    return repository_root / "evals" / "runs"


@pytest.fixture
def baseline_runs(registry) -> list:
    """The directories that the loop of the command reports: `evals/runs/*-baseline`."""
    return sorted(path for path in registry.glob("*-baseline") if path.is_dir())


@pytest.fixture
def output(run_command, repository_root):
    """The command of the check, typed once for a test; `evals/` holds what it held."""
    before = files_below(repository_root / "evals")
    result = run_command(COMMAND)
    assert files_below(repository_root / "evals") == before, (
        "AC-034 reads the record and writes nothing under `evals/`"
    )
    return result


def test_ac_034_the_registry_passes_its_check_and_the_baseline_is_reported(
    output, baseline_runs, registry
):
    """AC-034: the registry of the study passes its check, with no failed run, no run on a
    held-out set and no incomplete run; the report of the baseline run names `golden-001`
    and gives the status of 200 questions, both retrieval metrics on both lists, the latency
    and the cost."""
    assert baseline_runs, (
        "AC-034: the registry `evals/runs/` holds no run whose identifier ends with "
        f"`-baseline`; it holds {sorted(path.name for path in registry.iterdir())}. "
        f"Standard output:\n{output.stdout}\nStandard error:\n{output.stderr}"
    )
    assert output.exit_code == 0, (
        f"AC-034: exit code 0 expected, got {output.exit_code}. Standard output:\n"
        f"{output.stdout}\nStandard error:\n{output.stderr}"
    )
    blocks = output.blocks()
    assert len(blocks) == 1 + len(baseline_runs), (
        "AC-034: the check of the registry, then one report for each run that ends with "
        f"`-baseline`; got {blocks}"
    )
    check, reports = blocks[0], blocks[1:]

    for line in LINES_OF_THE_CHECK:
        assert line in check, f"AC-034: the check prints `{line}`; it printed {check}"
    assert not [line for line in check if line.startswith("incomplete runs:")], (
        f"AC-034: the check prints no line that starts with `incomplete runs:`; got {check}"
    )

    for directory, report in zip(baseline_runs, reports, strict=True):
        assert report[0] == f"run: {directory.name}", f"the report of {directory.name}"
        assert report[-1] == "run report: done"
        assert not [line for line in report if line.startswith("incomplete run:")], (
            f"AC-034: the report contains no line that starts with `incomplete run:`; got {report}"
        )
        assert "question set: golden-001 (golden)" in report, (
            f"AC-034: the report contains `question set: golden-001 (golden)`; got {report}"
        )
        for start in STARTS_OF_THE_REPORT:
            assert [line for line in report if line.startswith(start)], (
                f"AC-034: the report contains a line that starts with `{start}`; got {report}"
            )
    assert output.settings_printed == (), "FR-030: no value of a setting is printed"


def test_ac_034_the_record_states_the_budget_what_was_spent_and_the_config_of_the_baseline(
    output, baseline_runs, registry, repository_root
):
    """AC-034: `run.json` of the baseline run states a budget of 1.00 and what the run spent,
    not above the budget and not below the total of the cost line; it names the index, the
    two models, the reasoning effort, k, the question set with its role and no experiment,
    and states that the code did not differ from its commit; the directory holds the three
    files and no other."""
    assert baseline_runs, "AC-034: the registry holds no run whose identifier ends with `-baseline`"
    assert output.exit_code == 0, output.stdout + output.stderr
    reports = output.blocks()[1:]
    assert len(reports) == len(baseline_runs)
    pinned = read_json(repository_root / "dataset.json")
    golden = (repository_root / "evals" / "golden" / "golden-001.json").read_bytes()

    for directory, report in zip(baseline_runs, reports, strict=True):
        run = directory.name
        assert sorted(path.name for path in directory.iterdir()) == THREE_FILES, (
            f"AC-034, FR-031: the directory of {run} holds the three files and no other"
        )
        document = read_json(directory / "run.json")
        assert document["run_id"] == run

        budget, spent = document["budget_usd"], document["spent_usd"]
        assert budget == 1.0, f"AC-034, FR-018: `run.json` states a budget of 1.00; got {budget!r}"
        assert isinstance(spent, (int, float)) and not isinstance(spent, bool), (
            f"AC-034: `run.json` states what the run spent, as a number; got {spent!r}"
        )
        assert spent <= budget, (
            f"AC-034, SC-008: what the run spent, {spent}, is not above the budget of 1.00"
        )
        cost_lines = [line for line in report if COST_LINE.fullmatch(line)]
        assert len(cost_lines) == 1, (
            "AC-034: one line `cost_usd answering, all questions: 200 questions, total "
            f"<cost>, per question <cost>`; got {report}"
        )
        total_printed = float(COST_LINE.fullmatch(cost_lines[0]).group(1))
        # The line gives the total with eight digits after the decimal point, so it may be
        # rounded up by less than half a unit of the last digit.
        assert spent >= total_printed - 0.5e-8, (
            f"AC-034, FR-021: what the run spent, {spent}, is not below the total of the cost "
            f"line, {total_printed}"
        )
        total = read_json(directory / "summary.json")["breakdowns"]["all"]["cost_usd"]["total"]
        assert spent >= total, (
            f"FR-021: what the run spent, {spent}, is not below the cost of the record, {total}"
        )
        calls_at_bound = document["calls_at_bound"]
        assert isinstance(calls_at_bound, int) and calls_at_bound >= 0, (
            "FR-021: the record states the number of calls counted at their bound next to "
            "the budget"
        )

        config = document["config"]
        assert config["index"] == "wixqa-001", "AC-034: the record names the index `wixqa-001`"
        assert config["models"] == {
            "embedding": "text-embedding-3-small",
            "generation": "gpt-6-luna",
        }, "AC-034: the record names the models `gpt-6-luna` and `text-embedding-3-small`"
        assert config["generation"]["reasoning_effort"] == "none", (
            "AC-034: the record names the reasoning effort `none`"
        )
        assert config["retrieval"]["top_k"] == 5, "AC-034: the record names k = 5"
        assert config["question_set"]["version"] == "golden-001"
        assert config["question_set"]["role"] == "golden", (
            "AC-034: the record names the question set `golden-001` with the role `golden`"
        )
        assert config["experiment"] is None, "AC-034, FR-015: the record names no experiment"
        assert document["uncommitted_changes"] is False, (
            "AC-034, FR-014: the record states that the code did not differ from its commit"
        )
        assert re.fullmatch(r"[0-9a-f]{40}", document["commit"]), (
            "FR-014: the record names the commit of the code"
        )

        # FR-015, FR-026: what else the record of the baseline names, read against the
        # files of the repository.
        assert document["pipeline_config"] == "baseline-001", (
            "FR-026: the baseline is a run of the config `baseline-001`"
        )
        assert document["stand_ins"] is False, "FR-025: a run of the study has no stand-ins"
        assert config["dataset"] == {"name": pinned["name"], "revision": pinned["revision"]}, (
            "FR-015: the record names the dataset and its revision, those of `dataset.json`"
        )
        assert config["question_set"]["fingerprint"] == hashlib.sha256(golden).hexdigest(), (
            "FR-015: the record names the question set with its fingerprint"
        )
        written = read_json(repository_root / "evals" / "configs" / "baseline-001.json")
        pipeline = {name: value for name, value in written.items() if name != "name"}
        assert {name: config.get(name) for name in pipeline} == pipeline, (
            "FR-002: the run copies the config `evals/configs/baseline-001.json` into its record"
        )


def test_ac_034_the_baseline_has_200_entries_each_with_one_status_and_none_not_asked(
    baseline_runs,
):
    """SC-008: "200 entries, each with exactly one status and none with `not_asked`";
    FR-026: the baseline is a complete run."""
    assert baseline_runs, "AC-034: the registry holds no run whose identifier ends with `-baseline`"

    for directory in baseline_runs:
        entries = read_entries(directory / "results.jsonl")
        assert len(entries) == 200, (
            f"SC-008: the record of {directory.name} has 200 entries; got {len(entries)}"
        )
        assert len({entry["question_id"] for entry in entries}) == 200, "one entry per question"
        other = sorted(
            {entry["status"] for entry in entries} - STATUSES_OF_A_QUESTION_ASKED, key=str
        )
        assert other == [], (
            f"SC-008, FR-026: every entry of {directory.name} has one of the five statuses of "
            f"a question that was asked, and none has `not_asked`; got also {other}"
        )
        counts = read_json(directory / "summary.json")["breakdowns"]["all"]["status"]
        assert sum(counts.values()) == 200 and "not_asked" not in counts, (
            f"SC-008: the status counts of {directory.name} add up to 200; got {counts}"
        )


def test_ac_034_the_registry_holds_no_run_on_a_held_out_set_and_no_incomplete_run(
    baseline_runs, registry
):
    """FR-027, SC-010: "At the acceptance of this feature the registry of the study holds no
    run on a held-out set"; FR-032 and AC-034: it holds no incomplete run. Read by hand from
    every record of `evals/runs/`."""
    assert baseline_runs, "AC-034: the registry holds no run whose identifier ends with `-baseline`"

    records = sorted(path for path in registry.iterdir() if path.is_dir())
    for directory in records:
        document = read_json(directory / "run.json")
        role = document["config"]["question_set"]["role"]
        assert role == "golden", (
            f"FR-027, SC-010: {directory.name} is a run on the question set "
            f"{document['config']['question_set']['version']}, whose role is {role}"
        )
        not_asked = [
            entry["question_id"]
            for entry in read_entries(directory / "results.jsonl")
            if entry["status"] == "not_asked"
        ]
        assert not_asked == [], (
            f"FR-032, AC-034: {directory.name} is an incomplete run: {len(not_asked)} of its "
            "questions were not asked"
        )
