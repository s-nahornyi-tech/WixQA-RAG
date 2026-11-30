"""Acceptance test of check AC-013 (specs/009-judge-and-calibration/spec.md, "Acceptance
Checks").

    the command of AC-010 with --per-item

→ the report lists exactly two items, the known-bad item for *correct* of the first drawn
question of `hxa` and the known-good item for *grounded* of the first drawn question of `hxb`,
each with its kind, its question, its known label, the verdict and the stand-in's reason.

Covers US3 and FR-025. Task T041: exactly the two items, each with its kind, question, known
label, verdict and the reason written in `tests/data/stand-in/judge.json`. The first drawn
questions are `hxa-002` and `hxb-002` (data-model.md). The lines have the form of
contracts/cli.md, "`judge report`", `--per-item`, and stand after the kinds of the second
criterion and before the note.

Workspace tier.
"""

import json

from _judge_checks import AC_013, NOTE, REPOSITORY, block_ending_with, failure_text

STAND_IN = REPOSITORY / "tests" / "data" / "stand-in" / "judge.json"

# data-model.md, the hashes of the two items and of their references.
HXA_002_CORRECT_BAD = (
    "correct",
    "8d84ae97b495c08caca6c1bcfeb8cc2b63fb096fb487aec5db7ef17a3e134d49",
    "fd568b765df01b820615dba1a32d027c13a1422d37fc97b27071bde65629634b",
)
HXB_002_GROUNDED_GOOD = (
    "grounded",
    "6e13a7e81eb56759c563a7eae659b4ad6af5719232117e7285a598848fa84c44",
    "70c97e9ddcc7f97a70f68199ae7c4176e649b19601c6825c99280c6e86333eab",
)


def reason_of(key: tuple[str, str, str]) -> str:
    replies = json.loads(STAND_IN.read_text(encoding="utf-8"))["replies"]
    found = [
        r for r in replies if (r["criterion"], r["answer_sha256"], r["reference_sha256"]) == key
    ]
    assert len(found) == 1
    return json.loads(found[0]["reply"])["reason"]


def test_ac_013_the_per_item_report_lists_the_two_items_the_judge_got_wrong(
    run_command, judge_check_data
):
    result = run_command(AC_013)

    assert result.exit_code == 0, (
        f"AC-013: exit code 0 expected, got {result.exit_code}. {failure_text(result)}"
    )
    report = block_ending_with(result, "judge report:")
    listed = [line for line in report if line.startswith("item differs: ")]
    assert listed == [
        "item differs: hxa-002/correct/known-bad, kind fact_changed, question hxa-002, known"
        f" label bad, verdict accept, reason: {reason_of(HXA_002_CORRECT_BAD)}",
        "item differs: hxb-002/grounded/known-good, kind gold_with_articles, question hxb-002,"
        f" known label good, verdict reject, reason: {reason_of(HXB_002_GROUNDED_GOOD)}",
    ], f"AC-013: exactly the two items; got {listed}"
    first = report.index(listed[0])
    assert report[first - 1] == "grounded, kind other_context: 2 of 2 decided as known"
    assert report[first + 2] == NOTE, "the lines stand before the note"
