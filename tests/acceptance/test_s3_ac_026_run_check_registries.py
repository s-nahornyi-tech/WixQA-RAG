"""Acceptance test of check AC-026 (specs/003-end-to-end-skeleton/spec.md, "Acceptance
Checks").

    python -m wixqa_rag run check --runs-dir tests/data/runs-invalid-003 --sets-dir
      tests/data/sets; test $? -eq 1 && python -m wixqa_rag run check --runs-dir
      tests/data/runs --sets-dir tests/data/sets

(one line)

→ exit code 0; the first check prints `runs: 7`, `failed runs: 5`, `incomplete runs: 4` and
`run check: failed`; the second prints `runs: 4`, `failed runs: 0` and `run check: passed`, and
no line that starts with `incomplete runs:`.

Covers US1, US3, FR-023, FR-024, FR-033, FR-034 and SC-006.

`tests/data/runs-invalid-003` holds two records that pass the check, `example-a` and the
incomplete run `example-e`, and five records with one defect each (data-model.md,
"`tests/data/runs-invalid-003/`"). Four of the seven hold an entry with the status `not_asked`:
`example-e` and the three records built from it. A run is counted as incomplete when its
results can be read and hold such an entry, whether or not the record passes its check (spec
2's contracts/cli.md, "`run check`", as edited by spec 3). `tests/data/runs` is the registry of
spec 2: four complete runs, for which nothing changes (FR-034, SC-006).

The commands read the run records and the question-set records and write nothing. The test
needs neither the store, the provider nor the dataset host and carries no marker.
"""

COMMAND = (
    "python -m wixqa_rag run check --runs-dir tests/data/runs-invalid-003 --sets-dir"
    " tests/data/sets; test $? -eq 1 && python -m wixqa_rag run check --runs-dir"
    " tests/data/runs --sets-dir tests/data/sets"
)

FIRST_CHECK = ("runs: 7", "failed runs: 5", "incomplete runs: 4", "run check: failed")
SECOND_CHECK = ("runs: 4", "failed runs: 0", "run check: passed")


def test_ac_026_the_registry_with_the_new_defects_fails_and_the_registry_of_spec_2_passes(
    run_command,
):
    """AC-026: five of the seven records fail, each with a defect that the check learns in
    this feature; the number of incomplete runs is reported; the registry of spec 2 passes as
    before and gets no line on incomplete runs."""
    result = run_command(COMMAND)

    assert result.exit_code == 0, (
        f"AC-026: exit code 0 expected, got {result.exit_code}: the first check ends with exit "
        f"code 1 and the second with 0. Standard output:\n{result.stdout}\n"
        f"Standard error:\n{result.stderr}"
    )
    blocks = result.blocks()
    assert len(blocks) == 2, f"AC-026: two checks, each with its verdict line; got {blocks}"
    first, second = blocks

    for line in FIRST_CHECK:
        assert line in first, f"AC-026: the first check prints `{line}`; it printed {first}"
    assert first[-1] == "run check: failed"
    for line in SECOND_CHECK:
        assert line in second, f"AC-026: the second check prints `{line}`; it printed {second}"
    assert second[-1] == "run check: passed"
    assert not [line for line in second if line.startswith("incomplete runs:")], (
        "AC-026: the check of a registry without an incomplete run prints no line that starts "
        "with `incomplete runs:`"
    )


def test_ac_026_the_line_on_incomplete_runs_follows_the_runs_on_held_out_sets(run_command):
    """Spec 2's contracts/cli.md, "`run check`", as edited by spec 3: "the line `incomplete
    runs: <n>` follows `runs on held-out sets:`". All seven records are on the golden set
    `harness`."""
    first = run_command(COMMAND).blocks()[0]

    assert first[:5] == [
        "runs: 7",
        "failed runs: 5",
        "runs on golden sets: 7",
        "runs on held-out sets: 0",
        "incomplete runs: 4",
    ]
