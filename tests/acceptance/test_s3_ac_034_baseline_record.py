"""Acceptance test of check AC-034 (specs/003-end-to-end-skeleton/spec.md, "Acceptance
Checks"), as corrected on 2026-11-29 ("Clarifications", the fourth point after the approval).

    r=$(jq -r '.baselines[] | select(.accepted == "2026-11-30") | .run'
      evals/baseline.json)
    && test -n "$r"
    && python -m wixqa_rag run check && python -m wixqa_rag run check --run "$r"
    && python -m wixqa_rag run report --run "$r"

(one line; since spec 010, FR-009, the check reads the line `- Former baseline run:`, the line
that names the baseline of spec 3 after the owner replaced it)

→ exit code 0. `evals/baseline.json` names one baseline accepted on 2026-11-30, and `r` is
its run identifier (until 2026-12-04: `PROJECT.md` holds exactly one line that starts with
`- Former baseline run: `, in the list under "Decided" and of the form of spec 010, FR-007, and
`r` is the run identifier between its backticks). The check of the registry prints `failed runs: 0`,
`runs on held-out sets: 0` and `run check: passed`; a line that starts with `incomplete runs:`
may be among its lines. The check of the run prints `run: ` with the identifier `r`,
`question set: golden-001 (golden)`, `questions: 200` and `run check: passed`, and no line
that starts with `incomplete run:`. The report prints `run: ` with the identifier `r`; it
contains no line that starts with `incomplete run:`, and it contains
`question set: golden-001 (golden)`, a line that starts with
`status, all questions: 200 questions,`, the lines that start with
`generation list, all questions:`, `retrieved list, all questions:`,
`generation list, single-article:`, `generation list, multi-article:` and
`latency_seconds, all questions: 200 questions,`, and a line that starts with
`cost_usd answering, all questions: 200 questions, total`. `run.json` of that run states a
budget of 1.00 and what the run spent, which is not above the budget and not below the total
of that cost line; it names the pipeline config `baseline-001`, the index `wixqa-001`, the
models `gpt-6-luna` and `text-embedding-3-small`, the reasoning effort `none`, k = 5, the
question set `golden-001` with the role `golden`, and no experiment, and states that the code
did not differ from its commit. The directory of the run holds `run.json`, `results.jsonl`
and `summary.json`; a further file in it does not fail this check. Each of the three files
holds the fields that contracts/records.md, "Run record", gives it and no other. When
`evals/baseline.json` names no baseline accepted on 2026-11-30, `r` is empty, the command ends
with exit code 1 at `test -n "$r"`, prints nothing and calls no command of the package, and
this check is red.

Covers US4, FR-013, FR-014, FR-015, FR-018, FR-021, FR-026, FR-027, FR-031, FR-032, SC-008
and SC-010. It reads the record of the run that the study names as the baseline and spends
nothing.

The baseline is the run that the study names, "whatever name the run was given" (FR-026):
the test finds it in `evals/baseline.json`, read with `wixqa_rag.baselines`, and by nothing
else. That `PROJECT.md` names the same run in its line `- Former baseline run:`, in its place
and form, is the agreement that `python -m wixqa_rag baseline check` confirms; tests/unit/
test_baselines.py tries the file, the `jq` of the command and the agreement on temporary files.

The test carries the marker `baseline`, which every selection of tests leaves out until the
line is on the branch (tasks.md, T111). Run by name before that, every test here fails and
names the cause: `PROJECT.md` names no baseline. In that state the fixture first confirms
what the check says of it: exit code 1 and no output on either stream, so no command of the
package ran.

What is read by hand, without code of the package: `run.json`, `results.jsonl` and
`summary.json` of the run, with 200 entries of which none is `not_asked` (SC-008), and
`run.json` of every record of the registry, of which none is a run on a held-out set (FR-027,
SC-010). An incomplete run elsewhere in the registry and a further file in the directory of
the run do not fail the test. The summary's fields are those of spec 2's contracts/
records.md, to which this feature "adds no field".

The test writes nothing: `evals/` and `PROJECT.md` are read before and after the command.

Since 2026-12-04 (issue #37) the check reads the former baseline, the baseline accepted on
2026-11-30, from `evals/baseline.json` and no longer from the line `- Former baseline run:` of
`PROJECT.md`; `python -m wixqa_rag baseline check` confirms that the file and the line agree.
"""

import hashlib
import json
import re

import pytest
from _held_out_runs import HELD_OUT_LINE, HELD_OUT_RUNS

from wixqa_rag import baselines

pytestmark = pytest.mark.baseline

COMMAND = (
    "r=$(jq -r '.baselines[] | select(.accepted == \"2026-11-30\") | .run' evals/baseline.json)"
    ' && test -n "$r"'
    ' && python -m wixqa_rag run check && python -m wixqa_rag run check --run "$r"'
    ' && python -m wixqa_rag run report --run "$r"'
)

LINES_OF_THE_REGISTRY_CHECK = ("failed runs: 0", HELD_OUT_LINE, "run check: passed")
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

# contracts/records.md, "Run record": the fields of each of the three files, in their order.
RUN_FIELDS = [
    "run_id",
    "started_at",
    "commit",
    "uncommitted_changes",
    "pipeline_config",
    "stand_ins",
    "budget_usd",
    "spent_usd",
    "bound_of_a_question_usd",
    "calls_at_bound",
    "calls_above_bound",
    "replies_off_price",
    "config",
]
ENTRY_FIELDS = [
    "question_id",
    "status",
    "retrieved_list",
    "generation_list",
    "context",
    "answer",
    "answer_sha256",
    "tokens",
    "cost_usd",
    "latency_seconds",
    "retrieved",
    "sources",
    "model_reported",
    "answer_cut_off",
    "model_calls",
    "reason",
    "generation_usage",
]
# spec 2's contracts/records.md, "`summary.json`"; this feature adds no field to it.
SUMMARY_FIELDS = [
    "run_id",
    "question_set",
    "questions",
    "audit",
    "breakdowns",
    "retrieval_misses",
    "questions_without_gold_articles",
]
BREAKDOWNS = ["all", "single_article", "multi_article"]
BREAKDOWN_FIELDS = [
    "questions",
    "status",
    "generation_list",
    "retrieved_list",
    "cost_usd",
    "latency_seconds",
]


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


class Baseline:
    """The run that `PROJECT.md` names, its directory, and the output of the command."""

    def __init__(self, run, directory, result) -> None:
        self.run, self.directory, self.result = run, directory, result

    def blocks(self) -> tuple[list[str], list[str], list[str]]:
        """The lines of the check of the registry, of the check of the run and of the
        report."""
        blocks = self.result.blocks()
        assert len(blocks) == 3, (
            "AC-034: the check of the registry, the check of the run and the report, each "
            f"with its verdict line; got {blocks}. Standard error:\n{self.result.stderr}"
        )
        return blocks[0], blocks[1], blocks[2]


@pytest.fixture
def find_baseline(run_command, repository_root):
    """A function that types the command of the check once and reads `evals/baseline.json`
    with `wixqa_rag.baselines`. A test calls it first, so that it fails in its own body.

    While the file names no baseline accepted on 2026-11-30, the function fails the test and
    says so, after it has seen what the check states of that case: exit code 1 and no output."""

    def find() -> Baseline:
        project_file = repository_root / "PROJECT.md"
        before = files_below(repository_root / "evals"), project_file.read_bytes()
        result = run_command(COMMAND)
        assert (files_below(repository_root / "evals"), project_file.read_bytes()) == before, (
            "AC-034 reads the record and writes nothing"
        )

        recorded = baselines.load(repository_root / baselines.BASELINE_FILE)
        entry = recorded.accepted_on("2026-11-30")
        if entry is None:
            assert (result.exit_code, result.stdout, result.stderr) == (1, "", ""), (
                "AC-034: without the baseline the command ends with exit code 1 at "
                '`test -n "$r"`, prints nothing and calls no command of the package; got exit '
                f"code {result.exit_code}, standard output {result.stdout!r}, standard error "
                f"{result.stderr!r}"
            )
            pytest.fail(
                "AC-034: evals/baseline.json names no baseline accepted on 2026-11-30. The "
                "command ended with exit code 1 and printed nothing.",
                pytrace=False,
            )
        disagreements = baselines.differences_with_project(
            recorded, project_file.read_text(encoding="utf-8")
        )
        assert disagreements == [], (
            "AC-034: PROJECT.md names the same run in exactly one line that starts with "
            "`- Former baseline run: `, in the list under `### Decided` and of the form of spec "
            f"010, FR-007, as `baseline check` confirms; got {disagreements}"
        )
        return Baseline(entry.run, repository_root / "evals" / "runs" / entry.run, result)

    return find


def test_ac_034_the_registry_and_the_baseline_pass_their_checks_and_the_run_is_reported(
    find_baseline,
):
    """AC-034: the command ends with exit code 0; the registry passes its check with no
    failed run and no run on a held-out set; the run that `PROJECT.md` names passes the
    check of its record as a complete run on `golden-001` with 200 questions; its report
    gives the status, both retrieval metrics, the latency and the cost."""
    baseline = find_baseline()
    result = baseline.result
    assert result.exit_code == 0, (
        f"AC-034: exit code 0 expected, got {result.exit_code}. Standard output:\n"
        f"{result.stdout}\nStandard error:\n{result.stderr}"
    )
    registry, check, report = baseline.blocks()

    for line in LINES_OF_THE_REGISTRY_CHECK:
        assert line in registry, f"AC-034: the check of the registry prints `{line}`; {registry}"

    for line in (
        f"run: {baseline.run}",
        "question set: golden-001 (golden)",
        "questions: 200",
        "run check: passed",
    ):
        assert line in check, f"AC-034: the check of the run prints `{line}`; got {check}"
    assert not [line for line in check if line.startswith("incomplete run:")], (
        f"AC-034: the check of the run prints no line `incomplete run:`; got {check}"
    )

    assert f"run: {baseline.run}" in report, f"AC-034: the report prints the run; got {report}"
    assert not [line for line in report if line.startswith("incomplete run:")], (
        f"AC-034: the report contains no line that starts with `incomplete run:`; got {report}"
    )
    assert "question set: golden-001 (golden)" in report
    for start in STARTS_OF_THE_REPORT:
        assert [line for line in report if line.startswith(start)], (
            f"AC-034: the report contains a line that starts with `{start}`; got {report}"
        )
    assert result.settings_printed == (), "FR-030: no value of a setting is printed"


def test_ac_034_run_json_states_the_budget_what_was_spent_and_the_config_of_the_baseline(
    find_baseline, repository_root
):
    """AC-034: `run.json` states a budget of 1.00 and what the run spent, not above the
    budget and not below the total of the cost line; it names the pipeline config, the index,
    the two models, the reasoning effort, k, the question set with its role and no
    experiment, and states that the code did not differ from its commit."""
    baseline = find_baseline()
    assert baseline.result.exit_code == 0, baseline.result.stdout + baseline.result.stderr
    report = baseline.blocks()[2]
    document = read_json(baseline.directory / "run.json")
    assert document["run_id"] == baseline.run

    budget, spent = document["budget_usd"], document["spent_usd"]
    assert budget == 1.0, f"AC-034: `run.json` states a budget of 1.00; got {budget!r}"
    assert isinstance(spent, (int, float)) and not isinstance(spent, bool), (
        f"AC-034: `run.json` states what the run spent, as a number; got {spent!r}"
    )
    assert spent <= budget, f"AC-034: what the run spent, {spent}, is not above the budget"
    cost_lines = [line for line in report if COST_LINE.fullmatch(line)]
    assert len(cost_lines) == 1, (
        "AC-034: one line `cost_usd answering, all questions: 200 questions, total <cost>, "
        f"per question <cost>`; got {report}"
    )
    total_printed = float(COST_LINE.fullmatch(cost_lines[0]).group(1))
    # The line gives the total with eight digits after the decimal point, so it may be
    # rounded up by less than half a unit of the last digit.
    assert spent >= total_printed - 0.5e-8, (
        f"AC-034: what the run spent, {spent}, is not below the total of the cost line, "
        f"{total_printed}"
    )
    total = read_json(baseline.directory / "summary.json")["breakdowns"]["all"]["cost_usd"]["total"]
    assert spent >= total, f"FR-021: spent, {spent}, is not below the cost of the record, {total}"

    config = document["config"]
    assert document["pipeline_config"] == "baseline-001", "AC-034: the config `baseline-001`"
    assert config["index"] == "wixqa-001", "AC-034: the index `wixqa-001`"
    assert config["models"] == {
        "embedding": "text-embedding-3-small",
        "generation": "gpt-6-luna",
    }, "AC-034: the models `gpt-6-luna` and `text-embedding-3-small`"
    assert config["generation"]["reasoning_effort"] == "none", "AC-034: the effort `none`"
    assert config["retrieval"]["top_k"] == 5, "AC-034: k = 5"
    assert config["question_set"]["version"] == "golden-001"
    assert config["question_set"]["role"] == "golden", "AC-034: `golden-001` with the role `golden`"
    assert config["experiment"] is None, "AC-034: the record names no experiment"
    assert document["uncommitted_changes"] is False, (
        "AC-034: the record states that the code did not differ from its commit"
    )

    # FR-014, FR-015, FR-025: what else the record names, read against the repository.
    assert re.fullmatch(r"[0-9a-f]{40}", document["commit"]), "FR-014: the commit of the code"
    assert document["stand_ins"] is False, "FR-025: a run of the study has no stand-ins"
    pinned = read_json(repository_root / "dataset.json")
    assert config["dataset"] == {"name": pinned["name"], "revision": pinned["revision"]}, (
        "FR-015: the record names the dataset and its revision, those of `dataset.json`"
    )
    golden = (repository_root / "evals" / "golden" / "golden-001.json").read_bytes()
    assert config["question_set"]["fingerprint"] == hashlib.sha256(golden).hexdigest(), (
        "FR-015: the record names the question set with its fingerprint"
    )


def test_ac_034_the_three_files_hold_the_fields_of_the_contract_and_200_asked_questions(
    find_baseline, repository_root
):
    """AC-034: the directory of the run holds `run.json`, `results.jsonl` and
    `summary.json`, and a further file does not fail the check; each of the three holds the
    fields of contracts/records.md, "Run record", and no other (FR-031: no judge's number and
    no label). SC-008: 200 entries, each with exactly one status and none with
    `not_asked`."""
    baseline = find_baseline()
    held = {path.name for path in baseline.directory.iterdir()}
    assert {"run.json", "results.jsonl", "summary.json"} <= held, (
        f"AC-034: the directory of {baseline.run} holds the three files; it holds {sorted(held)}"
    )

    document = read_json(baseline.directory / "run.json")
    assert list(document) == RUN_FIELDS, (
        'contracts/records.md, "`run.json`": the five fields of spec 2 and eight more, and no '
        f"other; got {list(document)}"
    )
    written = read_json(repository_root / "evals" / "configs" / "baseline-001.json")
    pipeline = [name for name in written if name != "name"]
    assert list(document["config"]) == ["dataset", "question_set", *pipeline, "experiment"], (
        'contracts/records.md, "`run.json`": `config` holds `dataset`, `question_set`, the '
        "fields of the pipeline config without `name`, and `experiment`, and no other"
    )

    entries = read_entries(baseline.directory / "results.jsonl")
    assert len(entries) == 200, f"SC-008: 200 entries; got {len(entries)}"
    assert len({entry["question_id"] for entry in entries}) == 200, "one entry per question"
    for entry in entries:
        assert list(entry) == ENTRY_FIELDS, (
            'contracts/records.md, "`results.jsonl`": the ten fields of spec 2, then the '
            f"seven of this feature, and no other; {entry.get('question_id')} has {list(entry)}"
        )
    other = sorted({entry["status"] for entry in entries} - STATUSES_OF_A_QUESTION_ASKED, key=str)
    assert other == [], (
        "SC-008, FR-026: every entry has one of the five statuses of a question that was "
        f"asked, and none has `not_asked`; got also {other}"
    )

    summary = read_json(baseline.directory / "summary.json")
    assert list(summary) == SUMMARY_FIELDS, (
        'contracts/records.md, "`summary.json`": exactly the document of spec 2, with no '
        f"field added; got {list(summary)}"
    )
    assert summary["run_id"] == baseline.run
    assert list(summary["breakdowns"]) == BREAKDOWNS
    for name in BREAKDOWNS:
        assert list(summary["breakdowns"][name]) == BREAKDOWN_FIELDS, f"the breakdown {name}"
    counts = summary["breakdowns"]["all"]["status"]
    assert sum(counts.values()) == 200 and "not_asked" not in counts, (
        f"SC-008: the status counts add up to 200, with no `not_asked`; got {counts}"
    )


def test_ac_034_the_registry_holds_no_run_on_a_held_out_set(find_baseline, repository_root):
    """FR-027, SC-010: "At the acceptance of this feature the registry of the study holds no
    run on a held-out set", read by hand from every record of `evals/runs/`. An incomplete
    run in the registry does not fail this test (FR-020)."""
    baseline = find_baseline()
    registry = repository_root / "evals" / "runs"
    assert baseline.directory.is_dir(), f"`evals/runs/` holds no directory {baseline.run}"

    for directory in sorted(path for path in registry.iterdir() if path.is_dir()):
        question_set = read_json(directory / "run.json")["config"]["question_set"]
        # Spec 021: the held-out runs that the owner asked for on 2026-12-16, and no other.
        if directory.name in HELD_OUT_RUNS:
            assert question_set["role"] == "held-out", f"{directory.name} is not held-out"
            continue
        assert question_set["role"] == "golden", (
            f"FR-027, SC-010: {directory.name} is a run on the question set "
            f"{question_set['version']}, whose role is {question_set['role']}"
        )
