"""Acceptance test of check AC-007 (specs/009-judge-and-calibration/spec.md, "Acceptance
Checks").

    <the build of AC-001>
    && python -m wixqa_rag judge check --run 20261101T100000Z-example-a
       --calibration-dir data/calibration --runs-dir tests/data/judgings-invalid
       --sets-dir tests/data/sets --data-dir tests/data/harness

(one line)

→ exit code 1, `judge check: failed`, and one `difference:` line for each of the four judgings
with one defect each: an entry whose answer hash differs from the run's, naming `hxa-002`; an
answered question without an entry, naming `hxb-003`; a cost that does not follow from the
tokens and prices, naming `hxa-001`; an item entry whose answer hash differs from the
calibration set's, naming the item.

Covers US1, FR-016 and FR-019. Task T023: exactly four `difference:` lines, each naming its
judging and `hxa-002`, `hxb-003`, `hxa-001` and `hxa-003/correct/known-bad`. The judgings are
those of `tests/data/judgings-invalid/` (data-model.md), written by hand by T007; nothing is
written there. The second test reads the output against contracts/cli.md, "`judge check`".

Workspace tier.
"""

from _judge_checks import AC_007, REPOSITORY, block_ending_with, failure_text, files_under

JUDGINGS_INVALID = REPOSITORY / "tests" / "data" / "judgings-invalid"

NAMED = {
    "20261201T100000Z-answer-hash": "hxa-002",
    "20261201T100100Z-missing-entry": "hxb-003",
    "20261201T100200Z-cost": "hxa-001",
    "20261201T100300Z-item-hash": "hxa-003/correct/known-bad",
}

# contracts/cli.md, "`judge check`", AC-007.
OUTPUT_OF_THE_CONTRACT = [
    "run: 20261101T100000Z-example-a",
    "judgings: 4",
    "difference: 20261201T100000Z-answer-hash: hxa-002: answer_sha256 differs from the run's entry",
    "difference: 20261201T100100Z-missing-entry: hxb-003: the question is answered in the run"
    " and has no entry",
    "difference: 20261201T100200Z-cost: hxa-001: cost_usd is 0.00144001, and its tokens and"
    " prices give 0.00144000",
    "difference: 20261201T100300Z-item-hash: hxa-003/correct/known-bad: answer_sha256 differs"
    " from the calibration set's",
    "judge check: failed",
]


def test_ac_007_each_defective_judging_gives_one_difference(run_command, judge_check_data):
    """AC-007: one `difference:` line per judging, each naming the question or the item."""
    before = files_under(JUDGINGS_INVALID)
    result = run_command(AC_007)

    assert result.exit_code == 1, (
        f"AC-007: exit code 1 expected, got {result.exit_code}. {failure_text(result)}"
    )
    check = block_ending_with(result, "judge check:")
    assert check[-1] == "judge check: failed", check
    differences = [line for line in check if line.startswith("difference: ")]
    assert len(differences) == 4, f"AC-007: four `difference:` lines; got {differences}"
    for judging, named in NAMED.items():
        lines = [line for line in differences if judging in line]
        assert len(lines) == 1, f"AC-007: one line names the judging {judging}; got {differences}"
        assert f" {named}" in lines[0], f"AC-007: the line of {judging} names {named}: {lines[0]}"
    assert files_under(JUDGINGS_INVALID) == before, "a check writes nothing"


def test_ac_007_the_output_is_that_of_the_contract(run_command, judge_check_data):
    result = run_command(AC_007)
    assert result.exit_code == 1, failure_text(result)
    assert block_ending_with(result, "judge check:") == OUTPUT_OF_THE_CONTRACT
