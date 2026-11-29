"""Acceptance test of check AC-032 (specs/003-end-to-end-skeleton/spec.md, "Acceptance
Checks").

    python -m wixqa_rag index build --data-dir tests/data/example --index example
    && python -m wixqa_rag run make --config tests/data/configs/example-provider.json
      --data-dir tests/data/example --sets-dir tests/data/sets --set example --runs-dir
      data/runs-provider --budget-usd 0.01 --name example-provider
    && python -m wixqa_rag run check --runs-dir data/runs-provider --sets-dir tests/data/sets

(one line)

→ exit code 0; the output of the run contains `question set: example (golden)`,
`questions: 3`, a line that starts with `status, all questions: 3 questions,` and contains
`error 0`, `record check: passed` and `run make: done`; the check prints `runs: 1` and
`failed runs: 0`. `example-provider.json` is `baseline-001` with the index `example` of spec 1
in place of `wixqa-001`. This check shows, on three questions, that both providers accept the
requests of the pipeline before a full run is paid for.

Covers US1, FR-005, FR-008 and FR-016. It calls both providers with a budget of 0.01 US
dollar.

**This test spends money.** It embeds the five passages of the example index of spec 1 when
no earlier test of the run has built it, and asks three questions of the real generation
model. It carries the markers `store`, `provider` and `paid`. Every selection of tests in
this repository leaves `paid` out, in a workspace, in `checks` and in the scopes `example` and
`full` of `acceptance`; the test runs for the label `acceptance:paid` alone, which a person
sets after the owner's go-ahead for this step (FR-028; tasks.md, T102 and T103). An agent
never runs it with a key. Typed without the key, the first command of the line ends as not
carried out and names the missing setting, and the test fails at its first assertion; nothing
is sent to a provider.

What the test reads besides the lines of the check comes from the record and holds no result
that the documents fix: three entries in the order of the set, none with the status `error`,
none that was not asked; the run made without stand-ins on the example index; what was spent
is not below the cost of the record (FR-021). That what was spent is not above the budget
holds "provided the bounds hold" (FR-019), and whether they hold is what this check is there
to show: the counts `calls above their bound` and `replies off price`, the reported model,
the service tier and the token counts are not judged here. An agent reads them from the
artifact and reports them as they are (tasks.md, T104; plan.md, "How the work is delivered",
step 9).

**What the test leaves in place.** The output of the three commands is printed by the helper
`run_command` and so stands in the report of the test, and `data/runs-provider/` is not
removed after the test: the workflow saves both as an artifact (plan.md, "What the DevOps
agent builds", point 3). The fixture `provider_runs` removes the directory before the test
only. `data/` is ignored by Git, and nothing is recorded in the repository.
"""

import json
import re

import pytest

pytestmark = [pytest.mark.store, pytest.mark.provider, pytest.mark.paid]

COMMAND = (
    "python -m wixqa_rag index build --data-dir tests/data/example --index example"
    " && python -m wixqa_rag run make --config tests/data/configs/example-provider.json"
    " --data-dir tests/data/example --sets-dir tests/data/sets --set example --runs-dir"
    " data/runs-provider --budget-usd 0.01 --name example-provider"
    " && python -m wixqa_rag run check --runs-dir data/runs-provider --sets-dir tests/data/sets"
)

LINES_OF_THE_RUN = (
    "question set: example (golden)",
    "questions: 3",
    "record check: passed",
    "run make: done",
)
STATUS_START = "status, all questions: 3 questions,"
LINES_OF_THE_CHECK = ("runs: 1", "failed runs: 0")

RUN_LINE = re.compile(r"run: (\d{8}T\d{6}Z-example-provider)")


def test_ac_032_three_questions_are_answered_with_the_real_providers(
    run_command, provider_runs, repository_root
):
    """AC-032: with the real providers and a budget of 0.01 US dollar, the run on the three
    questions of the example set is done, no question ends as `error`, and the record passes
    the run check."""
    evals_before = sorted(
        path.relative_to(repository_root).as_posix()
        for path in (repository_root / "evals").rglob("*")
    )

    result = run_command(COMMAND)

    assert result.exit_code == 0, (
        f"AC-032: exit code 0 expected, got {result.exit_code}. Standard output:\n"
        f"{result.stdout}\nStandard error:\n{result.stderr}"
    )
    assert result.settings_printed == (), "FR-030: no value of a setting is printed"
    blocks = result.blocks()
    assert len(blocks) == 3, (
        f"AC-032: a build, a run and a check, each with its verdict line; got {blocks}"
    )
    run, check = blocks[1], blocks[2]

    for line in LINES_OF_THE_RUN:
        assert line in run, f"AC-032: the output of the run contains `{line}`; got {run}"
    assert run[-1] == "run make: done"
    status = [line for line in run if line.startswith(STATUS_START)]
    assert len(status) == 1 and "error 0" in status[0], (
        f"AC-032: a line that starts with `{STATUS_START}` and contains `error 0`; got {status}"
    )
    for line in LINES_OF_THE_CHECK:
        assert line in check, f"AC-032: the check prints `{line}`; it printed {check}"

    # The record, read by hand. It stays in `data/runs-provider/` for the artifact.
    run_id = provider_runs.only_run()
    assert RUN_LINE.fullmatch(run[0]) and run[0] == f"run: {run_id}", (
        f"the record is named by the identifier that the run printed; got {run[0]!r}"
    )
    assert provider_runs.file_names(run_id) == ["results.jsonl", "run.json", "summary.json"]
    document = provider_runs.run_document(run_id)
    assert document["stand_ins"] is False, "AC-032: the run is made with the real providers"
    assert document["pipeline_config"] == "example-provider"
    assert document["config"]["index"] == "example"
    assert not [line for line in run if line.startswith("stand-ins:")], (
        'contracts/cli.md, "`run make`": without `--stand-in` the output has no such line'
    )
    assert document["budget_usd"] == pytest.approx(0.01, abs=1e-12)
    assert "budget_usd: 0.01000000" in run

    entries = provider_runs.entries(run_id)
    record_of_the_set = json.loads(
        (repository_root / "tests/data/sets/example.json").read_text(encoding="utf-8")
    )
    questions = [question["id"] for question in record_of_the_set["questions"]]
    assert [entry["question_id"] for entry in entries] == questions, (
        "FR-011: the three questions of the set, once each, in the order of the set"
    )
    statuses = [entry["status"] for entry in entries]
    assert "error" not in statuses, f"AC-032: no question ends as `error`; got {statuses}"
    assert "not_asked" not in statuses, (
        f"`run make: done`: every question was asked within the budget; got {statuses}"
    )
    total = provider_runs.summary(run_id)["breakdowns"]["all"]["cost_usd"]["total"]
    assert total <= document["spent_usd"], (
        "FR-021: what the run spent is never below the cost of its record; got cost "
        f"{total}, spent {document['spent_usd']}"
    )

    evals_after = sorted(
        path.relative_to(repository_root).as_posix()
        for path in (repository_root / "evals").rglob("*")
    )
    assert evals_after == evals_before, "nothing is recorded in the repository"
