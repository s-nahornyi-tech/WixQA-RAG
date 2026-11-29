"""Acceptance test of check AC-006 (specs/003-end-to-end-skeleton/spec.md, "Acceptance
Checks").

    env -u OPENAI_API_KEY python -m wixqa_rag index build --data-dir tests/data/harness
      --index harness --stand-in tests/data/stand-in
    && env -u OPENAI_API_KEY python -m wixqa_rag run make --config
      tests/data/configs/harness.json --data-dir tests/data/harness --sets-dir tests/data/sets
      --set harness --stand-in tests/data/stand-in --runs-dir data/runs --name harness
    && python -m wixqa_rag run report --runs-dir data/runs --sets-dir tests/data/sets
      --run "$(ls data/runs)" --per-question

(one line: the command of AC-004 with `--per-question` added to the report)

→ the report contains
`  hxa-004: no_answer; generation list 2 of 3, all_found 0; retrieved list 2 of 3, all_found 0`,
`  hxa-005: error; generation list absent; retrieved list absent`,
`  hxb-001: timeout; generation list 2 of 2, all_found 1; retrieved list 2 of 2, all_found 1`
and
`  hxb-002: call_limit; generation list 0 of 1, all_found 0; retrieved list 0 of 1, all_found 0`.

Covers US2, FR-007, FR-008, FR-009, FR-010 and SC-002.

Each of the four ways in which a question ends without an answer is on the question that the
stand-ins prescribe it for (spec.md, "The example data"): generation returns `I don't know.`
for `hxa-004`; the embedding of `hxa-005` fails for good, so the question has no list;
generation does not answer `hxb-001` within its time limit of 2 seconds, after the search had
returned and the request had been sent, so both lists exist; generation fails temporarily on
every attempt for `hxb-002`, until the limit of four model calls is reached.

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
    ' --run "$(ls data/runs)" --per-question'
)

EXPECTED_LINES = (
    "  hxa-004: no_answer; generation list 2 of 3, all_found 0; retrieved list 2 of 3, all_found 0",
    "  hxa-005: error; generation list absent; retrieved list absent",
    "  hxb-001: timeout; generation list 2 of 2, all_found 1; retrieved list 2 of 2, all_found 1",
    "  hxb-002: call_limit; generation list 0 of 1, all_found 0;"
    " retrieved list 0 of 1, all_found 0",
)

# The same lines for the four answered questions, from the table of the example: a reader of
# the report sees every question of the set, in the order of the set.
ANSWERED_LINES = (
    "  hxa-001: answered; generation list 1 of 1, all_found 1; retrieved list 1 of 1, all_found 1",
    "  hxa-002: answered; generation list 0 of 1, all_found 0; retrieved list 0 of 1, all_found 0",
    "  hxa-003: answered; generation list 2 of 2, all_found 1; retrieved list 2 of 2, all_found 1",
    "  hxb-003: answered; generation list 2 of 2, all_found 1; retrieved list 2 of 2, all_found 1",
)


def test_ac_006_the_report_shows_how_each_question_ended(run_command, made_runs):
    """AC-006: the report per question shows the status of each question that did not end
    with an answer, with what was found on each list, or that the lists are absent."""
    result = run_command(COMMAND)

    assert result.exit_code == 0, (
        f"AC-006: exit code 0 expected, got {result.exit_code}. Standard output:\n"
        f"{result.stdout}\nStandard error:\n{result.stderr}"
    )
    blocks = result.blocks()
    assert len(blocks) == 3, (
        f"AC-006: a build, a run and a report, each with its verdict line; got {blocks}"
    )
    report = blocks[2]
    assert report[-1] == "run report: done"
    for line in EXPECTED_LINES:
        assert line in report, f"AC-006: the report contains the line `{line}`; got {report}"
    for line in ANSWERED_LINES:
        assert line in report, (
            f"SC-001: the report contains the line `{line}`, by the table of the example; "
            f"got {report}"
        )
