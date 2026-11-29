"""Acceptance test of check AC-029 (specs/003-end-to-end-skeleton/spec.md, "Acceptance
Checks").

    python -m wixqa_rag run check --runs-dir tests/data/runs-invalid-003 --sets-dir
      tests/data/sets --run 20261105T100200Z-not-asked-with-latency

(one line)

→ exit code 1, the line `run check: failed`, and a `difference:` line that names `hxa-004` and
the latency.

Covers US3, FR-033 and SC-006.

The record is `example-e` under an identifier of its own, and the entry of `hxa-004`, whose
status is `not_asked`, has a `latency_seconds` of 4.0 (data-model.md,
"`tests/data/runs-invalid-003/`"). Spec 2's contracts/cli.md, "`run check`", as edited by spec 3,
fixes the wording of the line; it is difference 19 of spec 2's data-model.md, "Check of a run
record" (rule 5 of the results).
The command reads the run record and the question-set record and writes nothing. The test
needs neither the store, the provider nor the dataset host and carries no marker.
"""

COMMAND = (
    "python -m wixqa_rag run check --runs-dir tests/data/runs-invalid-003 --sets-dir"
    " tests/data/sets --run 20261105T100200Z-not-asked-with-latency"
)

EXPECTED = "hxa-004 has the status not_asked and a latency_seconds"


def test_ac_029_a_question_that_was_not_asked_has_no_latency(run_command):
    """AC-029: an entry with the status `not_asked` holds no latency; the check fails and names
    the question and the field (FR-033)."""
    result = run_command(COMMAND)

    assert result.exit_code == 1, (
        f"AC-029: exit code 1 expected, got {result.exit_code}. Standard output:\n"
        f"{result.stdout}\nStandard error:\n{result.stderr}"
    )
    assert "run check: failed" in result.lines, (
        "AC-029: the output contains the line `run check: failed`"
    )
    assert result.last_line == "run check: failed"
    assert EXPECTED in result.differences, (
        f"AC-029: a `difference:` line names `hxa-004` and the latency; got {result.differences}"
    )
    assert result.differences == [EXPECTED], (
        "SC-006: the check names exactly that defect: the record has one difference "
        f'(data-model.md, "`tests/data/runs-invalid-003/`"); got {result.differences}'
    )
