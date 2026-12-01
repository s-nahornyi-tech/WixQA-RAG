"""Acceptance test of check AC-002 (specs/008-exp-combination/spec.md, "Acceptance Checks").

    the commands of AC-001,
    && python -m wixqa_rag run check --runs-dir data/runs --sets-dir tests/data/sets
    && python -m wixqa_rag run check --runs-dir data/runs --sets-dir tests/data/sets
       --run ID(comb)
    && python -m wixqa_rag run report --runs-dir data/runs --sets-dir tests/data/sets
       --run ID(comb)
    && python -m wixqa_rag run compare --runs-dir data/runs --sets-dir tests/data/sets
       --first ID(base) --second ID(comb)

(one line; the shorthands written out word for word in tests/acceptance/_combination.py)

→ exit code 0; the check of the registry prints `failed runs: 0` and `run check: passed`; the
check of the run prints `baseline: ` with the identifier of the run `base`, `combination: 4
parameters` and `run check: passed`; the report gives, over all questions, `all_found` 7 of 7
on the retrieved list; the comparison prints `compared: 7`, `left out: 1` followed by
`  hxa-005`, a line `gained:` under which `  hxa-002`, `  hxa-004` and `  hxb-002` all
appear, and `run compare: done`.

Covers US1, FR-007, FR-011, FR-023 and SC-001.

The numbers, by hand (spec.md, the table of the example): every retrieved list holds all six
articles, so each of the seven questions with a list has all its gold articles in it;
`hxa-005` has no list in either run and is left out; `hxa-002`, `hxa-004` and `hxb-002` go
from 0 in the example baseline (k = 3, dense) to 1 in the combination. The second test reads
contracts/cli.md, "`run check`", "One run": `baseline:` and `combination:` stand after
`question set:` and `questions:`, in this order.

**Red until User Story 2**, as AC-001: the commands of AC-001 end at the run `comb`, which the
guard of spec 006 refuses until T027.

The test needs the store, carries the marker `store` and runs in the tier `checks`; the
records go to `data/runs/` of the checkout, which the fixture `made_runs` removes before and
after the test.
"""

import re

import pytest
from _combination import AC_001, AC_001_BLOCKS, ID, heading, listed_after, run_of

pytestmark = pytest.mark.store

OPTIONS = "--runs-dir data/runs --sets-dir tests/data/sets"
CHECK_REGISTRY = f"python -m wixqa_rag run check {OPTIONS}"
CHECK_RUN = f"python -m wixqa_rag run check {OPTIONS} --run {ID('comb')}"
REPORT = f"python -m wixqa_rag run report {OPTIONS} --run {ID('comb')}"
COMPARE = f"python -m wixqa_rag run compare {OPTIONS} --first {ID('base')} --second {ID('comb')}"
COMMAND = f"{AC_001} && {CHECK_REGISTRY} && {CHECK_RUN} && {REPORT} && {COMPARE}"

RETRIEVED_ALL = re.compile(
    r"retrieved list, all questions: (\d+) questions, mean share_found \S+,"
    r" all_found (\d+) of (\d+) \(\S+\)"
)


def the_blocks(result):
    blocks = result.blocks()
    assert len(blocks) == AC_001_BLOCKS + 4, (
        "AC-002: the commands of AC-001, two checks, a report and a comparison, each with its "
        f"verdict line; got {len(blocks)} blocks: {blocks}. Standard error:\n{result.stderr}"
    )
    base = run_of(blocks[2])
    return base, blocks[AC_001_BLOCKS:]


def test_ac_002_the_combination_passes_its_checks_and_gains_three_questions(
    run_command, made_runs, combination_indexes_absent
):
    """AC-002: both checks pass, the check of the run names the baseline and the four
    parameters, the report gives 7 of 7 on the retrieved list, and the comparison with the
    example baseline gives 7 compared, `hxa-005` left out and `hxa-002`, `hxa-004` and
    `hxb-002` among the gained."""
    result = run_command(COMMAND)

    assert result.exit_code == 0, (
        f"AC-002: exit code 0 expected, got {result.exit_code}. Standard output:\n"
        f"{result.stdout}\nStandard error:\n{result.stderr}"
    )
    base, (registry, check, report, comparison) = the_blocks(result)
    assert base.endswith("Z-base")

    assert "failed runs: 0" in registry, f"AC-002: the registry has no failed run; {registry}"
    assert registry[-1] == "run check: passed"

    for line in (f"baseline: {base}", "combination: 4 parameters", "run check: passed"):
        assert line in check, f"AC-002: the check of the run prints `{line}`; got {check}"
    assert check[-1] == "run check: passed"

    match = RETRIEVED_ALL.fullmatch(heading(report, "retrieved list, all questions:"))
    assert match, f"AC-002: the report has the line of the retrieved list; got {report}"
    assert (match.group(2), match.group(3)) == ("7", "7"), (
        f"AC-002: all_found 7 of 7 on the retrieved list over all questions; got {report}"
    )
    assert report[-1] == "run report: done"

    for line in ("compared: 7", "left out: 1", "run compare: done"):
        assert line in comparison, f"AC-002: the comparison prints `{line}`; got {comparison}"
    assert comparison[-1] == "run compare: done"
    assert listed_after(comparison, "left out: 1") == ["hxa-005"], (
        "AC-002: `left out: 1` is followed by `  hxa-005`"
    )
    gained = heading(comparison, "gained:")
    for question in ("hxa-002", "hxa-004", "hxb-002"):
        assert question in listed_after(comparison, gained), (
            f"AC-002: `{question}` is listed under `{gained}`; got {comparison}"
        )


def test_ac_002_the_check_of_the_run_prints_its_lines_in_their_place(
    run_command, made_runs, combination_indexes_absent
):
    """contracts/cli.md, "`run check`", "One run": the check of a combination run prints,
    after `question set:` and `questions:`, `baseline: <id>` and then `combination: 4
    parameters`, and no `difference:` line."""
    result = run_command(COMMAND)
    assert result.exit_code == 0, result.stdout + result.stderr
    base, (_, check, _, _) = the_blocks(result)
    names = [line.split(": ", 1)[0] for line in check]
    assert names == ["run", "question set", "questions", "baseline", "combination", "run check"], (
        f"contracts/cli.md: the lines of the check of a combination run; got {check}"
    )
    assert check[1] == "question set: harness (golden)"
    assert check[2] == "questions: 8"
    assert check[3] == f"baseline: {base}"
    assert check[4] == "combination: 4 parameters"
