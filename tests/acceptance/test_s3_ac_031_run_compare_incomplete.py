"""Acceptance test of check AC-031 (specs/003-end-to-end-skeleton/spec.md, "Acceptance
Checks").

    python -m wixqa_rag run compare --runs-dir tests/data/runs-invalid-003
      --sets-dir tests/data/sets --first 20261101T100000Z-example-a
      --second 20261105T100000Z-example-e

(one line)

→ exit code 2 and the line `run compare: refused`, with a reason that names
`20261105T100000Z-example-e` as an incomplete run.

Covers US3, FR-032 and SC-009.

Both records pass their check and are on the question set `harness`. The second is an
incomplete run: three of its eight questions were asked, the first three of the set, so a
comparison would count gained and lost questions on a one-sided part of the set (spec.md,
"Clarifications"). Spec 2's contracts/cli.md, "`run compare`", as edited by spec 3, and
contracts/cli.md of this feature fix the wording of the reason. The command reads the two run
records and the question-set record and writes nothing. The test needs neither the store, the
provider nor the dataset host and carries no marker.
"""

COMMAND = (
    "python -m wixqa_rag run compare --runs-dir tests/data/runs-invalid-003"
    " --sets-dir tests/data/sets --first 20261101T100000Z-example-a"
    " --second 20261105T100000Z-example-e"
)

EXPECTED = "20261105T100000Z-example-e is an incomplete run: 3 of 8 questions asked"


def test_ac_031_a_comparison_with_an_incomplete_run_is_refused(run_command):
    """AC-031: an incomplete run is not compared with another run; the comparison is refused
    with a reason that names the run as incomplete."""
    result = run_command(COMMAND)

    assert result.exit_code == 2, (
        f"AC-031: exit code 2 expected, got {result.exit_code}. Standard output:\n"
        f"{result.stdout}\nStandard error:\n{result.stderr}"
    )
    assert "run compare: refused" in result.lines, (
        "AC-031: the output contains the line `run compare: refused`"
    )
    assert result.last_line == "run compare: refused"
    assert EXPECTED in result.reasons, (
        "AC-031: a `reason:` line names `20261105T100000Z-example-e` as an incomplete run; "
        f"got {result.reasons}"
    )
    assert not [line for line in result.lines if line.startswith(("compared:", "gained:"))], (
        "AC-031: no comparison is made"
    )
