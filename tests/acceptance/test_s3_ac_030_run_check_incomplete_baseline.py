"""Acceptance test of check AC-030 (specs/003-end-to-end-skeleton/spec.md, "Acceptance
Checks").

    python -m wixqa_rag run check --runs-dir tests/data/runs-invalid-003 --sets-dir
      tests/data/sets --run 20261105T100300Z-incomplete-baseline

(one line)

→ exit code 1, the line `run check: failed`, and a `difference:` line that names the baseline
`20261105T100000Z-example-e` as an incomplete run.

Covers US3, FR-032, SC-006 and SC-009.

The record is `example-e` under an identifier of its own, as an experiment run: it names
`20261105T100000Z-example-e` as its baseline and differs from it in the one parameter it names,
`reranking.enabled` (data-model.md, "`tests/data/runs-invalid-003/`"). The baseline passes its
own check and is incomplete: three of its eight questions were asked. Spec 2's
contracts/cli.md, "`run check`", as edited by spec 3, fixes the wording of the line; it is
difference 20 of spec 2's data-model.md, "Check of a run record".
The command reads the run record and the question-set record and writes nothing. The test
needs neither the store, the provider nor the dataset host and carries no marker.
"""

COMMAND = (
    "python -m wixqa_rag run check --runs-dir tests/data/runs-invalid-003 --sets-dir"
    " tests/data/sets --run 20261105T100300Z-incomplete-baseline"
)

EXPECTED = "the baseline 20261105T100000Z-example-e is an incomplete run: 3 of 8 questions asked"


def test_ac_030_an_experiment_whose_baseline_is_incomplete_fails_its_check(run_command):
    """AC-030: the baseline run of an experiment is a complete run; the check of an experiment
    run whose baseline is incomplete fails and names that run as incomplete (FR-032)."""
    result = run_command(COMMAND)

    assert result.exit_code == 1, (
        f"AC-030: exit code 1 expected, got {result.exit_code}. Standard output:\n"
        f"{result.stdout}\nStandard error:\n{result.stderr}"
    )
    assert "run check: failed" in result.lines, (
        "AC-030: the output contains the line `run check: failed`"
    )
    assert result.last_line == "run check: failed"
    assert EXPECTED in result.differences, (
        "AC-030: a `difference:` line names the baseline as an incomplete run; "
        f"got {result.differences}"
    )
    assert result.differences == [EXPECTED], (
        "SC-006: the check names exactly that defect: the record has one difference "
        f'(data-model.md, "`tests/data/runs-invalid-003/`"); got {result.differences}'
    )
