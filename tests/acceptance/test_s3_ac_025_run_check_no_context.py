"""Acceptance test of check AC-025 (specs/003-end-to-end-skeleton/spec.md, "Acceptance
Checks").

    python -m wixqa_rag run check --runs-dir tests/data/runs-invalid-003 --sets-dir
      tests/data/sets --run 20261101T100800Z-no-context

(one line)

→ exit code 1, the line `run check: failed`, and a `difference:` line that names `hxa-001` and
the context.

Covers US1, FR-024 and SC-006.

The record is `example-a` under an identifier of its own, and the `context` of `hxa-001`, an
entry with the status `answered`, is `null` (data-model.md, "`tests/data/runs-invalid-003/`").
Spec 2's contracts/cli.md, "`run check`", as edited by spec 3, fixes the wording of the line;
it is difference 18 of spec 2's data-model.md, "Check of a run record", and a missing context
is reported as that difference only.
The command reads the run record and the question-set record and writes nothing. The test
needs neither the store, the provider nor the dataset host and carries no marker.
"""

COMMAND = (
    "python -m wixqa_rag run check --runs-dir tests/data/runs-invalid-003 --sets-dir"
    " tests/data/sets --run 20261101T100800Z-no-context"
)

EXPECTED = "hxa-001 has the status answered and no context"


def test_ac_025_an_answered_entry_without_its_context_is_named(run_command):
    """AC-025: an entry with the status `answered` or `no_answer` holds the context that was
    passed to the generator; the check fails and names the question (FR-024)."""
    result = run_command(COMMAND)

    assert result.exit_code == 1, (
        f"AC-025: exit code 1 expected, got {result.exit_code}. Standard output:\n"
        f"{result.stdout}\nStandard error:\n{result.stderr}"
    )
    assert "run check: failed" in result.lines, (
        "AC-025: the output contains the line `run check: failed`"
    )
    assert result.last_line == "run check: failed"
    assert EXPECTED in result.differences, (
        f"AC-025: a `difference:` line names `hxa-001` and the context; got {result.differences}"
    )
    assert result.differences == [EXPECTED], (
        "SC-006: the check names exactly that defect: the record has one difference "
        f'(data-model.md, "`tests/data/runs-invalid-003/`"); got {result.differences}'
    )
