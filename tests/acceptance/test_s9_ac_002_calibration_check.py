"""Acceptance test of check AC-002 (specs/009-judge-and-calibration/spec.md, "Acceptance
Checks").

    <the build of AC-001>
    && python -m wixqa_rag calibration check --name example --calibration-dir data/calibration
       --data-dir tests/data/harness --sets-dir tests/data/sets
    && python -m wixqa_rag calibration check --name example --calibration-dir
       tests/data/calibration-sets-invalid --data-dir tests/data/harness
       --sets-dir tests/data/sets; test $? -eq 1

(one line)

→ exit code 0; the first check prints `calibration check: passed`; the second prints
`calibration check: failed` and two `difference:` lines, one naming the item with the changed
hash and one naming the item of the kind `gold` and its known label.

Covers US2 and FR-013. The invalid copy is `harness-s7.json` with the answer hash of
`hxa-003/correct/known-bad` ending in `e` in place of `d`, and the known label of
`hxb-002/correct/known-good` set to bad (data-model.md). The second test reads the output
against contracts/cli.md, "`calibration check`".

Workspace tier: no store, no key, no dataset copy. The fixture `judge_check_data` removes
`data/calibration/` before and after.
"""

from _judge_checks import AC_002, failure_text

# contracts/cli.md, "`calibration check`".
FIRST = [
    "calibration set: example",
    "question set: harness (golden)",
    "items: 16",
    "calibration check: passed",
]
SECOND = [
    "calibration set: example",
    "question set: harness (golden)",
    "items: 16",
    "difference: hxa-003/correct/known-bad: answer_sha256 is"
    " 80de308e846d427d5b97db0c357964b0c3310260d17efd6bb0da751bd5e7324e in the record and"
    " 80de308e846d427d5b97db0c357964b0c3310260d17efd6bb0da751bd5e7324d when the item is made"
    " again",
    "difference: hxb-002/correct/known-good: known_label is bad in the record and good when the"
    " item is made again (kind gold)",
    "calibration check: failed",
]


def checks_of(result) -> tuple[list[str], list[str]]:
    blocks = result.blocks()
    assert len(blocks) == 3, (
        f"AC-002: a build and two checks, each ending with its verdict line; got {blocks}. "
        f"{failure_text(result)}"
    )
    return blocks[1], blocks[2]


def test_ac_002_the_check_passes_on_the_built_set_and_names_the_two_defects(
    run_command, judge_check_data
):
    """AC-002: the check makes every item again; it passes on the record the build wrote and
    fails on the copy with two defects, one `difference:` line for each item."""
    result = run_command(AC_002)

    assert result.exit_code == 0, (
        f"AC-002: exit code 0 expected (the second check ends with 1), got {result.exit_code}. "
        f"{failure_text(result)}"
    )
    first, second = checks_of(result)
    assert first[-1] == "calibration check: passed", f"AC-002: the first check; got {first}"
    assert second[-1] == "calibration check: failed", f"AC-002: the second check; got {second}"
    differences = [line for line in second if line.startswith("difference: ")]
    assert len(differences) == 2, f"AC-002: two `difference:` lines; got {differences}"
    hash_lines = [d for d in differences if "hxa-003/correct/known-bad" in d]
    label_lines = [d for d in differences if "hxb-002/correct/known-good" in d]
    assert len(hash_lines) == 1 and "answer_sha256" in hash_lines[0], (
        f"AC-002: one line names the item with the changed hash; got {differences}"
    )
    assert len(label_lines) == 1 and "known_label" in label_lines[0], (
        f"AC-002: one line names the item of the kind gold and its known label; got {differences}"
    )
    assert "gold" in label_lines[0] and "bad" in label_lines[0]


def test_ac_002_the_output_of_the_two_checks_is_that_of_the_contract(run_command, judge_check_data):
    """contracts/cli.md, "`calibration check`": both outputs line by line, each difference
    with both values."""
    result = run_command(AC_002)
    assert result.exit_code == 0, failure_text(result)
    first, second = checks_of(result)
    assert first == FIRST, f'contracts/cli.md, "`calibration check`"; got {first}'
    assert second == SECOND, f"contracts/cli.md, the second check of AC-002; got {second}"
