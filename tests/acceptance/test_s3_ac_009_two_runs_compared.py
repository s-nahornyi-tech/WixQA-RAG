"""Acceptance test of check AC-009 (specs/003-end-to-end-skeleton/spec.md, "Acceptance
Checks").

    env -u OPENAI_API_KEY python -m wixqa_rag index build --data-dir tests/data/harness
      --index harness --stand-in tests/data/stand-in
    && env -u OPENAI_API_KEY python -m wixqa_rag run make --config
      tests/data/configs/harness.json --data-dir tests/data/harness --sets-dir tests/data/sets
      --set harness --stand-in tests/data/stand-in --runs-dir data/runs --name harness-a
    && env -u OPENAI_API_KEY python -m wixqa_rag run make --config
      tests/data/configs/harness.json --data-dir tests/data/harness --sets-dir tests/data/sets
      --set harness --stand-in tests/data/stand-in --runs-dir data/runs --name harness-b
    && python -m wixqa_rag run compare --runs-dir data/runs --sets-dir tests/data/sets
      --first "$(ls data/runs | grep -- '-harness-a$')"
      --second "$(ls data/runs | grep -- '-harness-b$')"

(one line: the command of AC-002 with `--name harness-a`, the same `run make` with
`--name harness-b`, and the comparison of the two runs)

→ exit code 0; the comparison contains `compared: 7`, `left out: 1`, followed by `  hxa-005`,
`gained: 0`, `lost: 0` and `run compare: done`.

Covers US1, FR-001, FR-003 and SC-004.

The pipeline draws nothing at random, the search is exact, and passages of equal similarity
have a fixed order (FR-001, FR-003): two runs of the same example with the same config and the
same stand-ins give the same result for every question. `hxa-005` has no generation list in
either run and is left out of the comparison, as spec 2 leaves out every such question.

The second test reads the two records (User Story 1, scenario 5): the same status, lists,
context, answer and token counts for every question; another identity.

The test needs the store, carries the marker `store` and runs in the tier `checks`;
`data/runs/` is removed before and after the test by the fixture `made_runs`.
"""

import pytest

pytestmark = pytest.mark.store

BUILD = (
    "env -u OPENAI_API_KEY python -m wixqa_rag index build --data-dir tests/data/harness"
    " --index harness --stand-in tests/data/stand-in"
)
MAKE = (
    "env -u OPENAI_API_KEY python -m wixqa_rag run make --config"
    " tests/data/configs/harness.json --data-dir tests/data/harness --sets-dir tests/data/sets"
    " --set harness --stand-in tests/data/stand-in --runs-dir data/runs --name "
)
COMPARE = (
    "python -m wixqa_rag run compare --runs-dir data/runs --sets-dir tests/data/sets"
    " --first \"$(ls data/runs | grep -- '-harness-a$')\""
    " --second \"$(ls data/runs | grep -- '-harness-b$')\""
)
COMMAND = f"{BUILD} && {MAKE}harness-a && {MAKE}harness-b && {COMPARE}"

# What two runs of the same example have in common for every question (User Story 1,
# scenario 5), in the fields of spec 2's contracts/records.md.
THE_SAME = (
    "question_id",
    "status",
    "retrieved_list",
    "generation_list",
    "context",
    "answer",
    "answer_sha256",
    "tokens",
)


def test_ac_009_two_runs_of_the_same_example_gain_and_lose_nothing(run_command, made_runs):
    """AC-009: the pairwise comparison of two runs of the same example, config and stand-ins
    compares seven questions, leaves `hxa-005` out, and reports nothing gained and nothing
    lost."""
    result = run_command(COMMAND)

    assert result.exit_code == 0, (
        f"AC-009: exit code 0 expected, got {result.exit_code}. Standard output:\n"
        f"{result.stdout}\nStandard error:\n{result.stderr}"
    )
    blocks = result.blocks()
    assert len(blocks) == 4, (
        f"AC-009: a build, two runs and a comparison, each with its verdict line; got {blocks}"
    )
    assert blocks[1][-1] == "run make: done" and blocks[2][-1] == "run make: done"
    comparison = blocks[3]
    for line in ("compared: 7", "left out: 1", "gained: 0", "lost: 0", "run compare: done"):
        assert line in comparison, (
            f"AC-009: the comparison contains the line `{line}`; got {comparison}"
        )
    assert comparison[-1] == "run compare: done"
    start = comparison.index("left out: 1") + 1
    assert comparison[start] == "  hxa-005", (
        f"AC-009: `left out: 1` is followed by `  hxa-005`; got {comparison[start]!r}"
    )
    assert not [line for line in (comparison[start + 1],) if line.startswith("  ")], (
        "AC-009: one question is left out and no other"
    )


def test_ac_009_the_second_record_repeats_the_first_for_every_question(run_command, made_runs):
    """User Story 1, scenario 5, and SC-004: the second record has the same status, the same
    lists, the same context, the same answer and the same token counts for every question; it
    differs in its identity."""
    result = run_command(COMMAND)
    assert result.exit_code == 0, result.stdout + result.stderr

    first, second = made_runs.run_named("harness-a"), made_runs.run_named("harness-b")
    assert made_runs.run_ids() == sorted([first, second]), (
        f"AC-009: `data/runs/` holds the two runs and nothing else; it holds {made_runs.run_ids()}"
    )
    assert first != second
    assert made_runs.run_document(first)["run_id"] == first
    assert made_runs.run_document(second)["run_id"] == second

    entries_of_first = made_runs.entries(first)
    entries_of_second = made_runs.entries(second)
    assert len(entries_of_first) == len(entries_of_second) == 8
    for one, other in zip(entries_of_first, entries_of_second, strict=True):
        for field in THE_SAME:
            assert one[field] == other[field], (
                f"SC-004: `{field}` of {one['question_id']} is the same in both runs"
            )
    assert made_runs.run_document(first)["config"] == made_runs.run_document(second)["config"]
