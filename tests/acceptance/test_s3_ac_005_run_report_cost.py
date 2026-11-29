"""Acceptance test of check AC-005 (specs/003-end-to-end-skeleton/spec.md, "Acceptance
Checks").

    env -u OPENAI_API_KEY python -m wixqa_rag index build --data-dir tests/data/harness
      --index harness --stand-in tests/data/stand-in
    && env -u OPENAI_API_KEY python -m wixqa_rag run make --config
      tests/data/configs/harness.json --data-dir tests/data/harness --sets-dir tests/data/sets
      --set harness --stand-in tests/data/stand-in --runs-dir data/runs --name harness
    && python -m wixqa_rag run report --runs-dir data/runs --sets-dir tests/data/sets
      --run "$(ls data/runs)"

(one line: the command of AC-004)

→ the report contains
`cost_usd answering, all questions: 8 questions, total 0.00868000, per question 0.00108500`,
`cost_usd answering, single-article: 4 questions, total 0.00243000, per question 0.00060750`,
`cost_usd answering, multi-article: 4 questions, total 0.00625000, per question 0.00156250`
and a line that starts with `latency_seconds, all questions: 8 questions, median`.

Covers US1, FR-010, FR-016 and SC-001.

The cost of an entry is its reported token counts at the prices of `harness.json`: 1.00 US
dollar per million input tokens for both stand-in models and 2.00 per million output tokens
of `stand-in-generation`. By hand: 0.00121 for `hxa-001` and `hxa-002`, 0.00241 for `hxa-003`,
0.00202 for `hxa-004`, 0 for `hxa-005`, 0.00001 for `hxb-001` and `hxb-002`, 0.00181 for
`hxb-003`; together 0.00868. The single-article questions are `hxa-001`, `hxa-002`, `hxa-005`
and `hxb-002` (0.00243), the multi-article ones the other four (0.00625). The embedding model
is one of the models: its tokens are counted and priced (FR-010). The calls that ended without
token counts add nothing to the cost of the record (FR-016, FR-021).

The test needs the store for the build and the run, carries the marker `store` and runs in the
tier `checks`; `data/runs/` is removed before and after the test by the fixture `made_runs`.
"""

import pytest

pytestmark = pytest.mark.store

COMMAND = (
    "env -u OPENAI_API_KEY python -m wixqa_rag index build --data-dir tests/data/harness"
    " --index harness --stand-in tests/data/stand-in"
    " && env -u OPENAI_API_KEY python -m wixqa_rag run make --config"
    " tests/data/configs/harness.json --data-dir tests/data/harness --sets-dir tests/data/sets"
    " --set harness --stand-in tests/data/stand-in --runs-dir data/runs --name harness"
    " && python -m wixqa_rag run report --runs-dir data/runs --sets-dir tests/data/sets"
    ' --run "$(ls data/runs)"'
)

COST_LINES = (
    "cost_usd answering, all questions: 8 questions, total 0.00868000, per question 0.00108500",
    "cost_usd answering, single-article: 4 questions, total 0.00243000, per question 0.00060750",
    "cost_usd answering, multi-article: 4 questions, total 0.00625000, per question 0.00156250",
)
LATENCY_START = "latency_seconds, all questions: 8 questions, median"

# The cost of each entry, as the table of data-model.md, "What the run on the example gives".
COSTS = {
    "hxa-001": 0.00121,
    "hxa-002": 0.00121,
    "hxa-003": 0.00241,
    "hxa-004": 0.00202,
    "hxa-005": 0.0,
    "hxb-001": 0.00001,
    "hxb-002": 0.00001,
    "hxb-003": 0.00181,
}


def test_ac_005_the_report_gives_the_cost_of_answering_and_the_latency(run_command, made_runs):
    """AC-005: the report of the made run gives the cost of answering in the three
    breakdowns, as determined by hand, and the latency of the eight questions."""
    result = run_command(COMMAND)

    assert result.exit_code == 0, (
        f"AC-005: exit code 0 expected, got {result.exit_code}. Standard output:\n"
        f"{result.stdout}\nStandard error:\n{result.stderr}"
    )
    blocks = result.blocks()
    assert len(blocks) == 3, (
        f"AC-005: a build, a run and a report, each with its verdict line; got {blocks}"
    )
    report = blocks[2]
    assert report[-1] == "run report: done"
    for line in COST_LINES:
        assert line in report, f"AC-005: the report contains the line `{line}`; got {report}"
    assert [line for line in report if line.startswith(LATENCY_START)], (
        f"AC-005: the report contains a line that starts with `{LATENCY_START}`; got {report}"
    )

    run = made_runs.only_run()
    costs = {entry["question_id"]: entry["cost_usd"] for entry in made_runs.entries(run)}
    assert costs == pytest.approx(COSTS, abs=1e-12), (
        "FR-016: the cost of an entry is its reported token counts multiplied by the prices "
        "of the config"
    )
