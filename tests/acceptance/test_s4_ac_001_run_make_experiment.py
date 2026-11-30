"""Acceptance test of check AC-001 (specs/004-exp-more-passages/spec.md, "Acceptance Checks").

    env -u OPENAI_API_KEY python -m wixqa_rag index build --data-dir tests/data/harness
      --index harness --stand-in tests/data/stand-in
    && env -u OPENAI_API_KEY python -m wixqa_rag run make --config
      tests/data/configs/harness.json --data-dir tests/data/harness --sets-dir tests/data/sets
      --set harness --stand-in tests/data/stand-in --runs-dir data/runs --name base
    && env -u OPENAI_API_KEY python -m wixqa_rag run make --config
      tests/data/configs/harness-k4.json --data-dir tests/data/harness --sets-dir
      tests/data/sets --set harness --stand-in tests/data/stand-in --runs-dir data/runs
      --name k4 --baseline "$(ls data/runs | grep -- '-base$')"

(one line)

→ exit code 0; the output of the second run contains `baseline: ` followed by the identifier
of the first run, `changed parameter: retrieval.top_k, 3 -> 4`, `status, all questions: 8
questions, answered 4, no_answer 1, error 1, timeout 1, call_limit 1`, `record check: passed`
and `run make: done`; `data/runs/` holds exactly two directories; in `run.json` of the second
run, `pipeline_config` is `harness-k4` and `config.experiment` has `baseline` the identifier
of the first run, `parameter` `retrieval.top_k`, `baseline_value` 3 and `value` 4; in its
`results.jsonl` the generation list of `hxa-002` is `hx-003`, `hx-001`, `hx-004`, `hx-002`.
The output of the first run contains no line that starts with `baseline:` or `changed
parameter:`, and in its `run.json` `config.experiment` is `null`.

Covers US1, FR-002, FR-003, FR-005 and SC-001.

The second test reads the output and the record against contracts/cli.md, "`run make
--baseline ID`": the two lines after `audit outcome:` and before the bounds, and the rest as
for a run without a baseline; and data-model.md, "The experiment block of a run record": four
fields in their order, the values as JSON numbers. The lists of the other questions at k = 4
are those of the spec's table, which tests/unit/test_exp_k4_example_data.py computes from the
stand-in vectors.

The two runs take a little more than two seconds each: the time limit of `hxb-001`. The test
needs the store, carries the marker `store` and runs in the tier `checks`; the records go to
`data/runs/` of the checkout, which Git ignores and which the fixture `made_runs` removes
before and after the test.
"""

import re

import pytest

pytestmark = pytest.mark.store

BUILD = (
    "env -u OPENAI_API_KEY python -m wixqa_rag index build --data-dir tests/data/harness"
    " --index harness --stand-in tests/data/stand-in"
)
MAKE_BASE = (
    "env -u OPENAI_API_KEY python -m wixqa_rag run make --config"
    " tests/data/configs/harness.json --data-dir tests/data/harness --sets-dir tests/data/sets"
    " --set harness --stand-in tests/data/stand-in --runs-dir data/runs --name base"
)
MAKE_K4 = (
    "env -u OPENAI_API_KEY python -m wixqa_rag run make --config"
    " tests/data/configs/harness-k4.json --data-dir tests/data/harness --sets-dir"
    " tests/data/sets --set harness --stand-in tests/data/stand-in --runs-dir data/runs"
    " --name k4 --baseline \"$(ls data/runs | grep -- '-base$')\""
)
COMMAND = f"{BUILD} && {MAKE_BASE} && {MAKE_K4}"

RUN_LINE = re.compile(r"run: (\d{8}T\d{6}Z-(?:base|k4))")
STATUS_LINE = (
    "status, all questions: 8 questions, answered 4, no_answer 1, error 1, timeout 1, call_limit 1"
)

# Spec 3's contracts/cli.md, "`run make`": the result lines of a complete run made with
# stand-ins, by the text before the value; contracts/cli.md of spec 4: an experiment run has
# `baseline` and `changed parameter` after `audit outcome`.
LINES_OF_A_RUN = [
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
LINES_OF_AN_EXPERIMENT_RUN = [
    *LINES_OF_A_RUN[:7],
    "baseline",
    "changed parameter",
    *LINES_OF_A_RUN[7:],
]

# spec.md, "Acceptance Checks", the table of the eight questions: the list at k = 4.
LISTS_AT_K_4 = {
    "hxa-001": ["hx-001", "hx-002", "hx-003", "hx-004"],
    "hxa-002": ["hx-003", "hx-001", "hx-004", "hx-002"],
    "hxa-003": ["hx-001", "hx-004", "hx-003", "hx-002"],
    "hxa-004": ["hx-002", "hx-003", "hx-005", "hx-001"],
    "hxa-005": None,
    "hxb-001": ["hx-004", "hx-005", "hx-001", "hx-002"],
    "hxb-002": ["hx-003", "hx-002", "hx-001", "hx-004"],
    "hxb-003": ["hx-006", "hx-001", "hx-002", "hx-003"],
}


def the_runs(result) -> tuple[list[str], list[str]]:
    """The lines of the first and of the second run: the second and third block."""
    blocks = result.blocks()
    assert len(blocks) == 3, (
        f"AC-001: a build and two runs, each with its verdict line; got {blocks}. "
        f"Standard error:\n{result.stderr}"
    )
    return blocks[1], blocks[2]


def run_of(lines: list[str]) -> str:
    found = [RUN_LINE.fullmatch(line) for line in lines if line.startswith("run:")]
    assert len(found) == 1 and found[0], f"one line `run:` with a run identifier; got {lines}"
    return found[0].group(1)


def test_ac_001_a_run_on_a_baseline_is_recorded_as_an_experiment_run(run_command, made_runs):
    """AC-001: the second run names the first as its baseline and `retrieval.top_k`, 3 -> 4,
    and is made and recorded; the first names no experiment."""
    result = run_command(COMMAND)

    assert result.exit_code == 0, (
        f"AC-001: exit code 0 expected, got {result.exit_code}. Standard output:\n"
        f"{result.stdout}\nStandard error:\n{result.stderr}"
    )
    first_lines, second_lines = the_runs(result)
    first, second = run_of(first_lines), run_of(second_lines)
    assert first.endswith("-base") and second.endswith("-k4")

    for line in (
        f"baseline: {first}",
        "changed parameter: retrieval.top_k, 3 -> 4",
        STATUS_LINE,
        "record check: passed",
        "run make: done",
    ):
        assert line in second_lines, (
            f"AC-001: the output of the second run contains `{line}`; got {second_lines}"
        )
    assert second_lines[-1] == "run make: done"
    assert not [
        line for line in first_lines if line.startswith(("baseline:", "changed parameter:"))
    ], "AC-001: the output of the first run has no line `baseline:` or `changed parameter:`"
    assert result.settings_printed == (), "no value of a setting is printed"

    assert made_runs.run_ids() == sorted([first, second]), (
        f"AC-001: `data/runs/` holds exactly two directories; it holds {made_runs.run_ids()}"
    )
    document = made_runs.run_document(second)
    assert document["pipeline_config"] == "harness-k4"
    assert document["config"]["experiment"] == {
        "baseline": first,
        "parameter": "retrieval.top_k",
        "baseline_value": 3,
        "value": 4,
    }, f"AC-001: `config.experiment` of the second run; got {document['config']['experiment']}"
    assert made_runs.entry(second, "hxa-002")["generation_list"] == [
        "hx-003",
        "hx-001",
        "hx-004",
        "hx-002",
    ], "AC-001: the generation list of hxa-002 at k = 4"
    assert made_runs.run_document(first)["config"]["experiment"] is None, (
        "AC-001: in `run.json` of the first run `config.experiment` is `null`"
    )


def test_ac_001_the_output_and_the_record_are_those_of_the_contract(run_command, made_runs):
    """contracts/cli.md, "`run make --baseline ID`": the lines of the experiment run in their
    order, the two new lines after `audit outcome:` and before the bounds; the lines of the
    first run as in spec 3. data-model.md, "The experiment block of a run record": four fields
    in their order, 3 and 4 as JSON numbers. The record of the second run copies its config
    with k = 4, and the lists of every question are those of the spec's table."""
    result = run_command(COMMAND)
    assert result.exit_code == 0, result.stdout + result.stderr
    first_lines, second_lines = the_runs(result)
    first, second = run_of(first_lines), run_of(second_lines)

    assert [line.split(": ", 1)[0] for line in first_lines] == LINES_OF_A_RUN, (
        f"FR-006: the result lines of a run that names no baseline stay as they are; got "
        f"{first_lines}"
    )
    assert [line.split(": ", 1)[0] for line in second_lines] == LINES_OF_AN_EXPERIMENT_RUN, (
        "contracts/cli.md: `baseline:` and `changed parameter:` follow `audit outcome:` and "
        f"precede the bounds; got {second_lines}"
    )

    experiment = made_runs.run_document(second)["config"]["experiment"]
    assert list(experiment) == ["baseline", "parameter", "baseline_value", "value"]
    assert type(experiment["baseline_value"]) is int and type(experiment["value"]) is int, (
        "data-model.md: the values as JSON values: 3 and 4, not their text"
    )
    recorded = made_runs.run_document(second)["config"]
    assert recorded["retrieval"]["top_k"] == 4
    of_first = made_runs.run_document(first)["config"]
    assert {
        key: value for key, value in recorded.items() if key not in ("retrieval", "experiment")
    } == {
        key: value for key, value in of_first.items() if key not in ("retrieval", "experiment")
    }, "FR-003: the two configs differ in `retrieval.top_k` alone"

    for question, expected in LISTS_AT_K_4.items():
        entry = made_runs.entry(second, question)
        assert entry["generation_list"] == expected, (
            f"spec.md, the table at k = 4: the generation list of {question}"
        )
