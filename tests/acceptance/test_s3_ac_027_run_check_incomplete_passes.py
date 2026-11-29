"""Acceptance test of check AC-027 (specs/003-end-to-end-skeleton/spec.md, "Acceptance
Checks").

    env -u DATABASE_URL -u OPENAI_API_KEY python -m wixqa_rag run check --runs-dir
      tests/data/runs-invalid-003 --sets-dir tests/data/sets
      --run 20261105T100000Z-example-e

(one line)

→ exit code 0; the output contains `question set: harness (golden)`, `questions: 8`,
`incomplete run: 3 of 8 questions asked` and `run check: passed`.

Covers US3, FR-033, FR-034 and SC-009.

`example-e` is an incomplete run on the question set `harness`: its entries of `hxa-001`,
`hxa-002` and `hxa-003` are those of `example-a`, its other five entries have the status
`not_asked`, and its summary is the one that follows from them (data-model.md,
"`tests/data/runs-invalid-003/`"). Being incomplete is not a defect of a record: the check
passes and says that the run is incomplete. The command removes both settings itself, reads
the run record and the question-set record and writes nothing. The test needs neither the
store, the provider nor the dataset host and carries no marker.
"""

COMMAND = (
    "env -u DATABASE_URL -u OPENAI_API_KEY python -m wixqa_rag run check --runs-dir"
    " tests/data/runs-invalid-003 --sets-dir tests/data/sets"
    " --run 20261105T100000Z-example-e"
)

EXPECTED_LINES = (
    "question set: harness (golden)",
    "questions: 8",
    "incomplete run: 3 of 8 questions asked",
    "run check: passed",
)


def test_ac_027_the_record_of_an_incomplete_run_passes_and_is_named_incomplete(run_command):
    """AC-027: `not_asked` is the sixth status; the record of an incomplete run that keeps the
    rules passes the check, which states that the run is incomplete and how many of its
    questions were asked."""
    result = run_command(COMMAND)

    assert result.exit_code == 0, (
        f"AC-027: exit code 0 expected, got {result.exit_code}. Standard output:\n"
        f"{result.stdout}\nStandard error:\n{result.stderr}"
    )
    for line in EXPECTED_LINES:
        assert line in result.lines, f"AC-027: the output contains the line `{line}`"
    assert result.last_line == "run check: passed"
    assert result.differences == []


def test_ac_027_the_line_of_an_incomplete_run_follows_the_questions(run_command):
    """Spec 2's contracts/cli.md, "`run check`", as edited by spec 3: "for an incomplete run
    the line `incomplete run: <m> of <n> questions asked` follows `questions:`, also when the
    check passes"."""
    result = run_command(COMMAND)

    assert result.lines == [
        "run: 20261105T100000Z-example-e",
        "question set: harness (golden)",
        "questions: 8",
        "incomplete run: 3 of 8 questions asked",
        "run check: passed",
    ]
