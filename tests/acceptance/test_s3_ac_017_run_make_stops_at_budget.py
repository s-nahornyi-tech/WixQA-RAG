"""Acceptance test of check AC-017 (specs/003-end-to-end-skeleton/spec.md, "Acceptance
Checks").

    env -u OPENAI_API_KEY python -m wixqa_rag index build --data-dir tests/data/harness
      --index harness --stand-in tests/data/stand-in
    && { env -u OPENAI_API_KEY python -m wixqa_rag run make --config
      tests/data/configs/harness-budget.json --data-dir tests/data/harness --sets-dir
      tests/data/sets --set harness --stand-in tests/data/stand-in --runs-dir data/runs-budget
      --budget-usd 0.012 --name budget; test $? -eq 3; }
    && python -m wixqa_rag run check --runs-dir data/runs-budget --sets-dir tests/data/sets

(one line)

→ exit code 0; the output of the run contains `questions asked: 3`, `questions not asked: 5`,
`status, all questions: 8 questions, answered 3, no_answer 0, error 0, timeout 0,
call_limit 0, not_asked 5`, `spent_usd: 0.00400000`, `budget_usd: 0.01200000`,
`record check: passed`, a `reason:` line that names the budget, and `run make: stopped`, and
the run ends with exit code 3; the check prints `runs: 1`, `failed runs: 0`,
`incomplete runs: 1` and `run check: passed`; in `results.jsonl` of the run the entries of
`hxa-004`, `hxa-005`, `hxb-001`, `hxb-002` and `hxb-003` have the status `not_asked`, both
lists, the context, the answer, its hash and the latency absent, no token counts, 0 model
calls and a cost of 0.

Covers US3, FR-007, FR-018, FR-019, FR-020, FR-021, FR-029, FR-034, SC-003 and SC-009.

The numbers, by hand (spec.md, "The example data"). With `harness-budget.json` an input token
costs nothing and an output token of `stand-in-generation` 10.00 US dollars per million: the
bound of a generation call is 300 × 10.00 ÷ 1,000,000 = 0.003, the bound of an embedding call
is 0, and the bound of a question, with a limit of 4 model calls, is 3 × 0.003 = 0.009. The
first three questions cost 0.001, 0.001 and 0.002 (100, 100 and 200 output tokens). Before
each question the run compares what it has spent plus 0.009 with the budget of 0.012: 0.009,
0.010 and 0.011 are not above it; before `hxa-004` it is 0.004 + 0.009 = 0.013, which is. So
three questions are asked, 0.004 is spent, and `hxa-004` and the four questions after it have
the status `not_asked`. The pipeline never received them: the stand-ins prescribe an error
for `hxa-005`, a timeout for `hxb-001` and a call limit for `hxb-002`, and none of the three
occurs.

That the run ends with exit code 3 is part of the command: `test $? -eq 3` lets the check of
the registry run only then, and the test finds the lines of that check.

The second test reads the output and the record against contracts/cli.md, "`run make`"
("Output of a run that stopped at its budget, the command of AC-017") and contracts/
records.md ("The entry of a question that was not asked").

The test needs the store, carries the marker `store` and runs in the tier `checks`. The record
goes to `data/runs-budget/` of the checkout, which Git ignores and which the fixture
`budget_runs` removes before and after the test.
"""

import re

import pytest

pytestmark = pytest.mark.store

BUILD = (
    "env -u OPENAI_API_KEY python -m wixqa_rag index build --data-dir tests/data/harness"
    " --index harness --stand-in tests/data/stand-in"
)
MAKE = (
    "env -u OPENAI_API_KEY python -m wixqa_rag run make --config"
    " tests/data/configs/harness-budget.json --data-dir tests/data/harness --sets-dir"
    " tests/data/sets --set harness --stand-in tests/data/stand-in --runs-dir data/runs-budget"
    " --budget-usd 0.012 --name budget"
)
CHECK = "python -m wixqa_rag run check --runs-dir data/runs-budget --sets-dir tests/data/sets"
COMMAND = f"{BUILD} && {{ {MAKE}; test $? -eq 3; }} && {CHECK}"

RUN_LINE = re.compile(r"run: (\d{8}T\d{6}Z-budget)")

STATUS_LINE = (
    "status, all questions: 8 questions, answered 3, no_answer 0, error 0, timeout 0,"
    " call_limit 0, not_asked 5"
)
LINES_OF_THE_RUN = (
    "questions asked: 3",
    "questions not asked: 5",
    STATUS_LINE,
    "spent_usd: 0.00400000",
    "budget_usd: 0.01200000",
    "record check: passed",
    "run make: stopped",
)
LINES_OF_THE_CHECK = ("runs: 1", "failed runs: 0", "incomplete runs: 1", "run check: passed")

ASKED = ["hxa-001", "hxa-002", "hxa-003"]
NOT_ASKED = ["hxa-004", "hxa-005", "hxb-001", "hxb-002", "hxb-003"]

# contracts/cli.md, "`run make`": the output of a run that stopped at its budget, in its
# order, by the text before the value.
LINE_NAMES = [
    "run",
    "config",
    "stand-ins",
    "question set",
    "questions",
    "index",
    "audit outcome",
    "bound of an embedding call",
    "bound of a generation call",
    "bound of a question",
    "status, all questions",
    "questions asked",
    "questions not asked",
    "answers cut off",
    "calls counted at their bound",
    "calls above their bound",
    "replies off price",
    "budget_usd",
    "spent_usd",
    "record",
    "record check",
    "reason",
    "run make",
]

# contracts/cli.md, the same output: the reason line of the stop.
REASON = (
    "the run stopped at its budget of 0.01200000 before hxa-004: 0.00400000 spent, and one"
    " question can cost 0.00900000"
)

# contracts/records.md, "`results.jsonl`": "The entry of a question that was not asked",
# without its `question_id`.
ENTRY_NOT_ASKED = {
    "status": "not_asked",
    "retrieved_list": None,
    "generation_list": None,
    "context": None,
    "answer": None,
    "answer_sha256": None,
    "tokens": [],
    "cost_usd": 0.0,
    "latency_seconds": None,
    "retrieved": None,
    "sources": None,
    "model_reported": None,
    "answer_cut_off": None,
    "model_calls": 0,
    "reason": None,
    "generation_usage": None,
}


def parts(result) -> tuple[list[str], list[str]]:
    """The lines of the run and of the check: the second and the third block of the output."""
    blocks = result.blocks()
    assert len(blocks) == 3, (
        "AC-017: a build, a run and a check, each with its verdict line: the check of the "
        f"registry runs only when the run ended with exit code 3; got {blocks}. "
        f"Standard error:\n{result.stderr}"
    )
    return blocks[1], blocks[2]


def value_of(lines: list[str], name: str) -> str:
    values = [line[len(name) + 2 :] for line in lines if line.startswith(f"{name}: ")]
    assert len(values) == 1, f"AC-017: one line `{name}: ...` expected; got {values}"
    return values[0]


def test_ac_017_a_run_stops_at_its_budget_and_leaves_the_record_of_an_incomplete_run(
    run_command, budget_runs
):
    """AC-017: with a budget that is enough for three questions the run stops before the
    fourth with exit code 3, having spent 0.004; the registry passes its check with one
    incomplete run; the five questions that were not asked have the status `not_asked` and
    nothing else."""
    result = run_command(COMMAND)

    assert result.exit_code == 0, (
        f"AC-017: exit code 0 expected, got {result.exit_code}: the build ends with exit code "
        f"0, the run with 3 and the check with 0. Standard output:\n{result.stdout}\n"
        f"Standard error:\n{result.stderr}"
    )
    run, check = parts(result)

    for line in LINES_OF_THE_RUN:
        assert line in run, f"AC-017: the output of the run contains `{line}`; got {run}"
    assert run[-1] == "run make: stopped", "the verdict line is the last line of the run"
    assert "run make: done" not in run, "FR-029: a run that stopped is never reported as done"
    reasons = [line[len("reason: ") :] for line in run if line.startswith("reason: ")]
    assert [reason for reason in reasons if "budget" in reason and "0.012" in reason], (
        f"AC-017: a `reason:` line names the budget, 0.012; got {reasons}"
    )

    for line in LINES_OF_THE_CHECK:
        assert line in check, f"AC-017: the check prints `{line}`; it printed {check}"
    assert check[-1] == "run check: passed"

    run_id = budget_runs.only_run()
    assert f"run: {run_id}" in run, "the record is named by the identifier that the run printed"
    entries = budget_runs.entries(run_id)
    assert [entry["question_id"] for entry in entries] == ASKED + NOT_ASKED, (
        "FR-013: one entry per question, in the order of the set"
    )
    for entry in entries[:3]:
        assert entry["status"] == "answered", (
            f"SC-003: the record holds three answered questions; got {entry['question_id']} "
            f"with the status {entry['status']}"
        )
    for entry in entries[3:]:
        question = entry["question_id"]
        assert entry["status"] == "not_asked", (
            f"AC-017: the entry of {question} has the status `not_asked`; got {entry['status']}"
        )
        for field in (
            "retrieved_list",
            "generation_list",
            "context",
            "answer",
            "answer_sha256",
            "latency_seconds",
        ):
            assert field in entry and entry[field] is None, (
                f"AC-017: the entry of {question} has `{field}` absent; got {entry.get(field)!r}"
            )
        assert entry["tokens"] == [], f"AC-017: the entry of {question} has no token counts"
        assert entry["model_calls"] == 0, f"AC-017: the entry of {question} has 0 model calls"
        assert entry["cost_usd"] == 0, f"AC-017: the entry of {question} has a cost of 0"
    assert result.settings_printed == (), "FR-030: no value of a setting is printed"


def test_ac_017_the_record_states_what_was_spent_and_stays_below_the_budget(
    run_command, budget_runs
):
    """SC-003: the run stops "having spent exactly what the three cost"; FR-021: the record
    states the budget, what was spent and the calls counted at their bound; what was spent
    is not above the budget and not below the cost that the record gives."""
    result = run_command(COMMAND)
    assert result.exit_code == 0, result.stdout + result.stderr
    run_id = budget_runs.only_run()

    assert budget_runs.file_names(run_id) == ["results.jsonl", "run.json", "summary.json"], (
        "FR-020: a run that stopped at its budget still writes its run record, three files"
    )
    document = budget_runs.run_document(run_id)
    assert document["budget_usd"] == pytest.approx(0.012, abs=1e-12)
    assert document["spent_usd"] == pytest.approx(0.004, abs=1e-12), (
        "SC-003: exactly what the three questions cost: 0.001 + 0.001 + 0.002"
    )
    assert document["bound_of_a_question_usd"] == pytest.approx(0.009, abs=1e-12)
    assert document["calls_at_bound"] == 0, "every call of the three questions reported tokens"

    costs = [entry["cost_usd"] for entry in budget_runs.entries(run_id)]
    assert costs == pytest.approx([0.001, 0.001, 0.002, 0, 0, 0, 0, 0], abs=1e-12)
    summary = budget_runs.summary(run_id)
    everything = summary["breakdowns"]["all"]
    assert everything["status"] == {
        "answered": 3,
        "no_answer": 0,
        "error": 0,
        "timeout": 0,
        "call_limit": 0,
        "not_asked": 5,
    }, "FR-034: `not_asked` is counted as a status of its own, and the counts add up to 8"
    assert list(everything["status"])[-1] == "not_asked"
    total = everything["cost_usd"]["total"]
    assert total == pytest.approx(0.004, abs=1e-12), "spec.md: the cost of the record is 0.004"
    assert everything["cost_usd"]["per_question"] == pytest.approx(0.004 / 3, abs=1e-12), (
        "FR-034: the cost per question is the total divided by the number of questions asked"
    )
    assert total <= document["spent_usd"] <= document["budget_usd"], (
        "FR-019, FR-021: what was spent is not above the budget and not below the cost"
    )


def test_ac_017_the_output_and_the_entries_are_those_of_the_contract(run_command, budget_runs):
    """contracts/cli.md, "`run make`": the output of a run that stopped at its budget, line
    by line, with the `reason:` line between `record check:` and the verdict; progress on
    standard error, one line per question. contracts/records.md: the entry of a question
    that was not asked, field by field and in the order of the fields."""
    result = run_command(COMMAND)
    assert result.exit_code == 0, result.stdout + result.stderr
    run, _ = parts(result)
    run_id = budget_runs.only_run()

    assert [line.split(": ", 1)[0] for line in run] == LINE_NAMES, (
        'contracts/cli.md, "`run make`": the lines of a run that stopped at its budget, in '
        f"their order; got {run}"
    )
    assert RUN_LINE.fullmatch(run[0]) and run[0] == f"run: {run_id}"
    assert value_of(run, "config") == "harness-budget"
    assert value_of(run, "stand-ins") == "tests/data/stand-in"
    assert value_of(run, "question set") == "harness (golden)"
    assert value_of(run, "questions") == "8"
    assert value_of(run, "index") == "harness"
    assert value_of(run, "audit outcome") == "passed"
    assert value_of(run, "bound of an embedding call") == "0.00000000"
    assert value_of(run, "bound of a generation call") == "0.00300000"
    assert value_of(run, "bound of a question") == "0.00900000"
    assert value_of(run, "answers cut off") == "0"
    assert value_of(run, "calls counted at their bound") == "0"
    assert value_of(run, "calls above their bound") == "0"
    assert value_of(run, "replies off price") == "0"
    assert value_of(run, "record") == f"data/runs-budget/{run_id}"
    assert value_of(run, "reason") == REASON, (
        'contracts/cli.md, "`run make`": the reason of the stop names the budget, the '
        "question before which the run stopped, what was spent and the bound of a question"
    )

    progress = [f"{number} of 8: {question} answered" for number, question in enumerate(ASKED, 1)]
    progress += [
        f"{number} of 8: {question} not_asked" for number, question in enumerate(NOT_ASKED, 4)
    ]
    shown = [line for line in result.stderr.splitlines() if re.match(r"\d+ of 8: ", line)]
    assert shown == progress, (
        'contracts/cli.md, "`run make`": progress goes to standard error, one line per '
        f"question, `<n> of <N>: <question> <status>`; got {shown}"
    )

    entries = budget_runs.entries(run_id)
    fields = ["question_id", *ENTRY_NOT_ASKED]
    for question, entry in zip(NOT_ASKED, entries[3:], strict=True):
        assert entry == {"question_id": question} | ENTRY_NOT_ASKED, (
            f'contracts/records.md, "The entry of a question that was not asked": {question}'
        )
        assert list(entry) == fields, "the ten fields of spec 2 in their order, then the seven"
    statuses = [entry["status"] for entry in entries]
    assert statuses == ["answered"] * 3 + ["not_asked"] * 5, (
        "FR-020: `not_asked` is given for this cause and for no other: the questions for "
        "which the stand-ins prescribe an error, a timeout and a call limit were never asked"
    )
