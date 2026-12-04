"""The line of `judge report` for `no_answer` (specs/010-baseline-k10-judged/tasks.md, T013;
contracts/commands.md, "The addition to `judge report`"; FR-016).

After the three figure lines of *correct*, `judge report` prints

    correct, no_answer of the run: <n> of <d> questions

where `<n>` is the number of entries of the run's `results.jsonl` whose `status` is
`no_answer` and `<d>` the number of questions of the run's question set. The line is printed
exactly when the three lines of *correct* are printed; when *correct* is withheld it is not.
Every other line of the output, and its order, is as before.

With the example world of tests/unit/test_judge_report.py (`JudgeWorld`, the complete example
judging of spec 009): the run `20261101T100000Z-example-a` has eight entries, of which 4
`answered`, 1 `no_answer`, 1 `error`, 1 `timeout` and 1 `call_limit`, so its line is
`correct, no_answer of the run: 1 of 8 questions`; the entries with `error`, `timeout` or
`call_limit` are not counted (contracts/commands.md).

"As before" is the output of the code of commit `7fde34f` for the same input. The expected
lines below were printed by that code (`src/wixqa_rag/` unchanged at `210db1c`) in the
workspace of the testing agent on 2026-12-03, for the example judging with the thresholds
written here, and are copied as printed.

Red before T019: the line does not exist, so the first test fails; the two others pass today
and guard that nothing else changes.
"""

import pytest
from _judge_helpers import JudgeWorld, canonical, judging_files, sound_entries, write_judging

JUDGING = "20261201T093000Z-harness"

HEAD = [
    "run: 20261101T100000Z-example-a",
    f"judging: {JUDGING}",
    "calibration set: example",
    "judge config: harness",
    "judge model: stand-in-judge",
    "items: 16, judged 16, error 0, timeout 0, call_limit 0, not_judged 0",
    "questions: 8, judged 4, not_answered 4, error 0, timeout 0, call_limit 0, not_judged 0",
    "judging complete: yes",
    "cost of judging the answers: 0.00576000 total, 0.00072000 per question",
    "cost of judging the calibration set: 0.00608000 total, 0.00038000 per item",
    "correct, all items: TPR 1.0000 (4 of 4), TNR 0.7500 (3 of 4)",
    "correct, single-article items: TPR 1.0000 (2 of 2), TNR 0.5000 (1 of 2)",
    "correct, multi-article items: TPR 1.0000 (2 of 2), TNR 1.0000 (2 of 2)",
    "correct, kind gold: 4 of 4 decided as known",
    "correct, kind step_removed: 0 of 0 decided as known",
    "correct, kind fact_changed: 1 of 2 decided as known",
    "correct, kind other_answer: 2 of 2 decided as known",
    "grounded, all items: TPR 0.7500 (3 of 4), TNR 1.0000 (4 of 4)",
    "grounded, single-article items: TPR 0.5000 (1 of 2), TNR 1.0000 (2 of 2)",
    "grounded, multi-article items: TPR 1.0000 (2 of 2), TNR 1.0000 (2 of 2)",
    "grounded, kind gold_with_articles: 3 of 4 decided as known",
    "grounded, kind statement_added: 2 of 2 decided as known",
    "grounded, kind other_context: 2 of 2 decided as known",
    "calibration note: the errors in the calibration set are made on purpose and are easier to"
    " find than the errors of real answers, so TPR and TNR are likely higher than on real"
    " answers",
]
CORRECT = [
    "correct, all questions: 3 of 8 (0.3750)",
    "correct, single-article questions: 2 of 4 (0.5000)",
    "correct, multi-article questions: 1 of 4 (0.2500)",
]
GROUNDED = [
    "grounded, all questions: 3 of 4 (0.7500)",
    "grounded, single-article questions: 2 of 2 (1.0000)",
    "grounded, multi-article questions: 1 of 2 (0.5000)",
]
DONE = "judge report: done"

# The output of the code of 7fde34f for each threshold.
BEFORE = {
    "printed": [*HEAD, "calibration threshold: TPR 0.5000, TNR 0.5000", *CORRECT, *GROUNDED, DONE],
    "withheld": [
        *HEAD,
        "calibration threshold: TPR 0.7500, TNR 0.8000",
        "correct: withheld: TNR 0.7500 is below 0.8000",
        *GROUNDED,
        DONE,
    ],
    "none": [
        *HEAD,
        "calibration threshold: none",
        "correct: withheld: no calibration threshold is set",
        "grounded: withheld: no calibration threshold is set",
        DONE,
    ],
}

LINE = "correct, no_answer of the run: 1 of 8 questions"


@pytest.fixture
def world(tmp_path) -> JudgeWorld:
    world = JudgeWorld(tmp_path)
    items, questions = sound_entries()
    write_judging(world.run_dir, JUDGING, judging_files(JUDGING, items, questions))
    return world


def report(run_command, world: JudgeWorld, threshold: tuple[float, float] | None) -> list[str]:
    if threshold is None:
        option = "--threshold none"
    else:
        path = world.root / "data" / "threshold.json"
        tpr, tnr = threshold
        document = {"tpr": tpr, "tnr": tnr, "decided_on": None, "after_judging": None}
        path.write_bytes(canonical(document))
        option = "--threshold data/threshold.json"
    result = run_command(world.judge_report(JUDGING, option), cwd=world.root)
    assert result.exit_code == 0, f"{result.stdout}\n{result.stderr}"
    return result.lines


def test_the_count_of_no_answer_follows_the_three_lines_of_correct(run_command, world):
    """A threshold of 0.5 for both rates lets *correct* through (TPR 1.0, TNR 0.75): the line
    `correct, no_answer of the run: 1 of 8 questions` follows
    `correct, multi-article questions:` directly, and every other line is as before."""
    lines = report(run_command, world, (0.5, 0.5))
    at = lines.index(CORRECT[-1]) if CORRECT[-1] in lines else None
    assert at is not None, f"the three lines of correct are printed; got {lines}"
    assert lines[at + 1 : at + 2] == [LINE], (
        f"FR-016: `{LINE}` right after `{CORRECT[-1]}`; got {lines[at + 1 : at + 2]}"
    )
    expected = list(BEFORE["printed"])
    expected.insert(expected.index(CORRECT[-1]) + 1, LINE)
    assert lines == expected, "every other line of the report, in its order, is as before"


def test_no_count_is_printed_when_correct_is_withheld(run_command, world):
    """A threshold of 0.75 for TPR and 0.8 for TNR withholds *correct* (TNR 0.75) and prints
    *grounded*: no line starts with `correct, no_answer`, and the output is that of 7fde34f."""
    lines = report(run_command, world, (0.75, 0.8))
    assert not [line for line in lines if line.startswith("correct, no_answer")], lines
    assert lines == BEFORE["withheld"], "the output is as before"


def test_no_count_is_printed_without_a_threshold(run_command, world):
    """`--threshold none`: both criteria are withheld; the same as withheld."""
    lines = report(run_command, world, None)
    assert not [line for line in lines if line.startswith("correct, no_answer")], lines
    assert lines == BEFORE["none"], "the output is as before"
