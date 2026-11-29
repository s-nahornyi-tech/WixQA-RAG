"""Acceptance test of check AC-028 (specs/003-end-to-end-skeleton/spec.md, "Acceptance
Checks").

    python -m wixqa_rag run check --runs-dir tests/data/runs-invalid-003 --sets-dir
      tests/data/sets --run 20261105T100100Z-asked-after-not-asked

(one line)

→ exit code 1, the line `run check: failed`, and a `difference:` line that names `hxb-003` as a
question with another status after a question that was not asked.

Covers US3, FR-033 and SC-006.

The record is `example-e` under an identifier of its own; the entry of `hxb-003` is that of
`example-a`, with the status `answered`, after four entries with the status `not_asked`, and the
summary is the one that its entries give (data-model.md, "`tests/data/runs-invalid-003/`").
Spec 2's contracts/cli.md, "`run check`", as edited by spec 3, fixes the wording of the line;
it is difference 19 of spec 2's data-model.md, "Check of a run record" (rule 6 of the results).
The command reads the run record and the question-set record and writes nothing. The test
needs neither the store, the provider nor the dataset host and carries no marker.
"""

COMMAND = (
    "python -m wixqa_rag run check --runs-dir tests/data/runs-invalid-003 --sets-dir"
    " tests/data/sets --run 20261105T100100Z-asked-after-not-asked"
)

EXPECTED = "hxb-003 has the status answered after hxa-004, which was not asked"


def test_ac_028_an_asked_entry_after_one_that_was_not_asked_is_named(run_command):
    """AC-028: after an entry with the status `not_asked`, every entry has that status: a run
    asks its questions in the order of the set and stops once (FR-033)."""
    result = run_command(COMMAND)

    assert result.exit_code == 1, (
        f"AC-028: exit code 1 expected, got {result.exit_code}. Standard output:\n"
        f"{result.stdout}\nStandard error:\n{result.stderr}"
    )
    assert "run check: failed" in result.lines, (
        "AC-028: the output contains the line `run check: failed`"
    )
    assert result.last_line == "run check: failed"
    assert EXPECTED in result.differences, (
        "AC-028: a `difference:` line names `hxb-003` after a question that was not asked; "
        f"got {result.differences}"
    )
    assert result.differences == [EXPECTED], (
        "SC-006: the check names exactly that defect: the record has one difference "
        f'(data-model.md, "`tests/data/runs-invalid-003/`"); got {result.differences}'
    )
