"""Acceptance test of check AC-024 (specs/003-end-to-end-skeleton/spec.md, "Acceptance
Checks").

    python -m wixqa_rag run check --runs-dir tests/data/runs-invalid-003 --sets-dir
      tests/data/sets --run 20261101T100700Z-other-order

(one line)

→ exit code 1, the line `run check: failed`, and a `difference:` line that names `hxa-002` and
the order of the question set.

Covers US1, FR-023 and SC-006.

The record is `example-a` under an identifier of its own, with the lines of `hxa-002` and
`hxa-001` in this order (data-model.md, "`tests/data/runs-invalid-003/`"). Spec 2's
contracts/cli.md, "`run check`", as edited by spec 3, fixes the wording of the line; it is
difference 17 of spec 2's data-model.md, "Check of a run record".
The command reads the run record and the question-set record and writes nothing. The test
needs neither the store, the provider nor the dataset host and carries no marker.
"""

COMMAND = (
    "python -m wixqa_rag run check --runs-dir tests/data/runs-invalid-003 --sets-dir"
    " tests/data/sets --run 20261101T100700Z-other-order"
)

EXPECTED = "hxa-002 stands before hxa-001; the question set has them in the other order"


def test_ac_024_entries_out_of_the_order_of_the_set_are_named(run_command):
    """AC-024: the entries of a record stand in the order of the run's question set; the check
    fails and names the first entry that is out of order (FR-023)."""
    result = run_command(COMMAND)

    assert result.exit_code == 1, (
        f"AC-024: exit code 1 expected, got {result.exit_code}. Standard output:\n"
        f"{result.stdout}\nStandard error:\n{result.stderr}"
    )
    assert "run check: failed" in result.lines, (
        "AC-024: the output contains the line `run check: failed`"
    )
    assert result.last_line == "run check: failed"
    assert EXPECTED in result.differences, (
        "AC-024: a `difference:` line names `hxa-002` and the order of the question set; "
        f"got {result.differences}"
    )
    assert result.differences == [EXPECTED], (
        "SC-006: the check names exactly that defect: the record has one difference "
        f'(data-model.md, "`tests/data/runs-invalid-003/`"); got {result.differences}'
    )
