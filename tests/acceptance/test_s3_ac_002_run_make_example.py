"""Acceptance test of check AC-002 (specs/003-end-to-end-skeleton/spec.md, "Acceptance
Checks").

    env -u OPENAI_API_KEY python -m wixqa_rag index build --data-dir tests/data/harness
      --index harness --stand-in tests/data/stand-in
    && env -u OPENAI_API_KEY python -m wixqa_rag run make --config
      tests/data/configs/harness.json --data-dir tests/data/harness --sets-dir tests/data/sets
      --set harness --stand-in tests/data/stand-in --runs-dir data/runs --name harness

(one line)

→ exit code 0; the output contains a line `run:` with a run identifier that ends with
`-harness`, `question set: harness (golden)`, `questions: 8`, `index: harness`,
`audit outcome: passed`, `status, all questions: 8 questions, answered 4, no_answer 1,
error 1, timeout 1, call_limit 1`, `answers cut off: 0`, `calls counted at their bound: 5`,
`budget_usd: 1.00000000`, `record check: passed` and `run make: done`; afterwards `data/runs/`
holds exactly one directory, named by that run identifier, with the files `run.json`,
`results.jsonl` and `summary.json`, and `run.json` states the budget, what the run spent and
the number of calls counted at their bound.

Covers US1, US2, FR-001, FR-007, FR-011, FR-012, FR-013, FR-017, FR-029, SC-001, SC-002 and
SC-007.

The run is made with the stand-ins of `tests/data/stand-in` in place of both providers, on the
eight questions of the example set `harness`: no key, nothing spent. Each of the five statuses
of a question that was asked occurs once or more (spec.md, "The example data"). Five model
calls end without token counts and are counted at their bound: the embedding call of
`hxa-005`, the generation call of `hxb-001` and the three generation calls of `hxb-002`.

The second test reads the output against contracts/cli.md, "`run make`", and computes the
three bounds and what the run spent by hand from the example files, by data-model.md, "The
bounds" and "The budget of a run".

The run takes a little more than two seconds: the time limit of `hxb-001`. The test needs the
store, carries the marker `store` and runs in the tier `checks`; the record goes to
`data/runs/` of the checkout, which Git ignores and which the fixture `made_runs` removes
before and after the test.
"""

import hashlib
import re
from fractions import Fraction

import pytest

pytestmark = pytest.mark.store

BUILD = (
    "env -u OPENAI_API_KEY python -m wixqa_rag index build --data-dir tests/data/harness"
    " --index harness --stand-in tests/data/stand-in"
)
MAKE = (
    "env -u OPENAI_API_KEY python -m wixqa_rag run make --config"
    " tests/data/configs/harness.json --data-dir tests/data/harness --sets-dir tests/data/sets"
    " --set harness --stand-in tests/data/stand-in --runs-dir data/runs --name harness"
)
COMMAND = f"{BUILD} && {MAKE}"

RUN_LINE = re.compile(r"run: (\d{8}T\d{6}Z-harness)")

EXPECTED_LINES = (
    "question set: harness (golden)",
    "questions: 8",
    "index: harness",
    "audit outcome: passed",
    "status, all questions: 8 questions, answered 4, no_answer 1, error 1, timeout 1, call_limit 1",
    "answers cut off: 0",
    "calls counted at their bound: 5",
    "budget_usd: 1.00000000",
    "record check: passed",
    "run make: done",
)

# contracts/cli.md, "`run make`": the result lines of a complete run made with stand-ins, in
# their order, by the text before the value.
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
    "run make",
]

# The statuses of the eight questions, in the order of the set (spec.md, "The example data").
STATUSES = {
    "hxa-001": "answered",
    "hxa-002": "answered",
    "hxa-003": "answered",
    "hxa-004": "no_answer",
    "hxa-005": "error",
    "hxb-001": "timeout",
    "hxb-002": "call_limit",
    "hxb-003": "answered",
}

# spec.md, "The example data": "together 0.00868".
COST_OF_THE_RECORD = Fraction(868, 100_000)


def made(result) -> list[str]:
    """The lines that `run make` printed: the second block of the output."""
    blocks = result.blocks()
    assert len(blocks) == 2, (
        f"AC-002: a build and a run, each with its verdict line; got {blocks}. "
        f"Standard error:\n{result.stderr}"
    )
    return blocks[1]


def value_of(lines: list[str], name: str) -> str:
    values = [line[len(name) + 2 :] for line in lines if line.startswith(f"{name}: ")]
    assert len(values) == 1, f"AC-002: one line `{name}: ...` expected; got {values}"
    return values[0]


def usd(number: Fraction) -> str:
    """contracts/cli.md, "Numbers in the output": eight digits after the decimal point."""
    return f"{float(number):.8f}"


def test_ac_002_a_run_on_the_example_is_made_and_recorded(run_command, made_runs):
    """AC-002: the run on the example set ends as done, prints its lines, and leaves one
    record of three files in the runs directory."""
    result = run_command(COMMAND)

    assert result.exit_code == 0, (
        f"AC-002: exit code 0 expected, got {result.exit_code}. Standard output:\n"
        f"{result.stdout}\nStandard error:\n{result.stderr}"
    )
    lines = made(result)

    run_lines = [line for line in lines if line.startswith("run:")]
    assert len(run_lines) == 1 and RUN_LINE.fullmatch(run_lines[0]), (
        "AC-002: the output contains a line `run:` with a run identifier that ends with "
        f"`-harness`; got {run_lines}"
    )
    run = RUN_LINE.fullmatch(run_lines[0]).group(1)
    for line in EXPECTED_LINES:
        assert line in lines, f"AC-002: the output contains the line `{line}`; got {lines}"
    assert lines[-1] == "run make: done"
    assert result.settings_printed == (), "SC-007, FR-030: no value of a setting is printed"

    assert made_runs.run_ids() == [run], (
        f"AC-002: `data/runs/` holds exactly one directory, named {run}; it holds "
        f"{made_runs.run_ids()}"
    )
    assert made_runs.file_names(run) == ["results.jsonl", "run.json", "summary.json"], (
        "AC-002: the directory of the run holds `run.json`, `results.jsonl` and "
        "`summary.json`, and no other file"
    )

    document = made_runs.run_document(run)
    assert document["run_id"] == run
    assert document["budget_usd"] == 1.0, "AC-002: `run.json` states the budget"
    assert document["calls_at_bound"] == 5, (
        "AC-002: `run.json` states the number of calls counted at their bound"
    )
    spent = document["spent_usd"]
    assert isinstance(spent, (int, float)) and not isinstance(spent, bool), (
        f"AC-002: `run.json` states what the run spent, as a number; got {spent!r}"
    )
    assert f"spent_usd: {spent:.8f}" in lines, (
        "FR-021: the command reports what the record states as spent"
    )
    assert float(COST_OF_THE_RECORD) <= spent <= 1.0, (
        "FR-021: what was spent is not below the cost of the record, 0.00868, and not above "
        f"the budget; got {spent}"
    )


def test_ac_002_every_question_has_the_status_that_was_prescribed_for_it(run_command, made_runs):
    """SC-002, FR-007, FR-011: each of the five statuses of a question that was asked occurs
    on the question it was prescribed for; the entries are those of the set, once each and in
    its order; the summary names the same run and counts the same statuses."""
    result = run_command(COMMAND)
    assert result.exit_code == 0, result.stdout + result.stderr
    run = made_runs.only_run()

    entries = made_runs.entries(run)
    assert {entry["question_id"]: entry["status"] for entry in entries} == STATUSES
    assert [entry["question_id"] for entry in entries] == list(STATUSES)
    summary = made_runs.summary(run)
    assert summary["run_id"] == run
    progress = [
        f"{number} of 8: {question} {status}"
        for number, (question, status) in enumerate(STATUSES.items(), 1)
    ]
    shown = [line for line in result.stderr.splitlines() if re.match(r"\d+ of 8: ", line)]
    assert shown == progress, (
        'contracts/cli.md, "`run make`": progress goes to standard error, one line per '
        f"question, `<n> of <N>: <question> <status>`; got {shown}"
    )


def test_ac_002_the_output_and_the_record_are_those_of_the_contract(
    run_command, made_runs, harness_example, repository_root
):
    """contracts/cli.md, "`run make`", and contracts/records.md, "`run.json`": the result
    lines in their order; the eight fields that this feature adds to `run.json`; the config of
    the file in the record. The bounds and what was spent are computed here by hand
    (data-model.md, "The bounds"; "The budget of a run", rule 3)."""
    result = run_command(COMMAND)
    assert result.exit_code == 0, result.stdout + result.stderr
    lines = made(result)
    run = made_runs.only_run()

    assert [line.split(": ", 1)[0] for line in lines] == LINE_NAMES, (
        'contracts/cli.md, "`run make`": the result lines of a complete run, in their order, '
        f"with `stand-ins:` after `config:`; got {lines}"
    )
    assert value_of(lines, "config") == "harness"
    assert value_of(lines, "stand-ins") == "tests/data/stand-in"
    assert value_of(lines, "questions asked") == "8"
    assert value_of(lines, "questions not asked") == "0"
    assert value_of(lines, "calls above their bound") == "0"
    assert value_of(lines, "replies off price") == "0"
    assert value_of(lines, "record") == f"data/runs/{run}"

    config = harness_example.config("harness")
    questions = harness_example.questions("harness")
    articles = harness_example.articles()
    longest_question = max(len(question.encode("utf-8")) for question in questions.values())
    longest_passage = max(
        len(harness_example.passage(article).encode("utf-8")) for article in articles
    )
    longest_url = max(len(row["url"].encode("utf-8")) for row in articles.values())
    instructions = len(config["prompts"]["instructions"].encode("utf-8"))
    million = 1_000_000
    # harness.json: both models cost 1.00 per million input tokens; the generation model
    # costs 2.00 per million output tokens; `top_k` is 3, `max_output_tokens` 300 and
    # `max_calls` 4.
    embedding_bound = Fraction(longest_question + 16, million)
    generation_input = (
        instructions + 32 + 3 * (longest_passage + longest_url + 16) + longest_question + 256
    )
    generation_bound = Fraction(generation_input, million) + Fraction(300 * 2, million)
    question_bound = max(embedding_bound + 3 * generation_bound, 4 * embedding_bound)
    # One embedding call and four generation calls ended without token counts.
    spent = COST_OF_THE_RECORD + embedding_bound + 4 * generation_bound

    assert value_of(lines, "bound of an embedding call") == usd(embedding_bound)
    assert value_of(lines, "bound of a generation call") == usd(generation_bound)
    assert value_of(lines, "bound of a question") == usd(question_bound)
    assert value_of(lines, "spent_usd") == usd(spent)

    document = made_runs.run_document(run)
    assert list(document) == [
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
    ], 'contracts/records.md, "`run.json`": the five fields of spec 2 and eight more'
    assert document["pipeline_config"] == "harness"
    assert document["stand_ins"] is True
    assert document["spent_usd"] == pytest.approx(float(spent), abs=1e-12)
    assert document["bound_of_a_question_usd"] == pytest.approx(float(question_bound), abs=1e-12)
    assert document["calls_above_bound"] == 0
    assert document["replies_off_price"] == 0

    recorded = document["config"]
    pipeline = {name: value for name, value in config.items() if name != "name"}
    assert list(recorded) == ["dataset", "question_set", *pipeline, "experiment"], (
        'contracts/records.md, "`run.json`": `config` holds `dataset`, `question_set`, the '
        "fields of the pipeline config without `name` in their order, and `experiment`"
    )
    assert {name: recorded[name] for name in pipeline} == pipeline, (
        "FR-002: a run copies the config into its record"
    )
    assert recorded["dataset"] == {"name": "harness", "revision": None}
    assert recorded["question_set"] == {
        "version": "harness",
        "role": "golden",
        "fingerprint": hashlib.sha256(
            (repository_root / "tests/data/sets/harness.json").read_bytes()
        ).hexdigest(),
    }
    assert recorded["experiment"] is None, "FR-015: the config names no experiment"
