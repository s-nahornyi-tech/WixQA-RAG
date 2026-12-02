"""The check of a judging (task T030 of specs/009-judge-and-calibration/tasks.md): `judge check`
on judgings written by hand.

Covers data-model.md, "The check of a judging (FR-016, US1 scenario 4)": one record for each
difference J1 to J15, each reported in a `difference:` line that names the judging and, where
the table says so, the item or the question; a sound judging passes; spec 2's `run check`
passes for a runs directory whose run holds judgings (FR-026).

Each test writes the complete example judging of AC-004 (`_judge_helpers.sound_judging`, the
files that data-model.md and contracts/records.md give for it) into the run of a temporary
repository root (`JudgeWorld`), changes one thing, and types `judge check` there. Where a
change makes `judging.json` or `summary.json` no longer follow from the entries, both are
written again from the changed entries (`_judge_helpers.judging_files`), so that the defect
under test is the one that is there; a test then asks for at least one `difference:` line that
names the judging and what the table says, and for the verdict `failed`. The exact number of
lines for four of these defects is asked by AC-007.

What fails before the feature is implemented: the command group `judge` is unknown.
"""

import json

import pytest
from _judge_helpers import (
    JudgeWorld,
    canonical,
    json_lines,
    judging_files,
    read_json,
    sound_entries,
    sound_judging,
    write_judging,
)

JUDGING = "20261201T093000Z-harness"


def output(result) -> str:
    return f"{result.stdout}\n{result.stderr}"


@pytest.fixture
def world(tmp_path) -> JudgeWorld:
    return JudgeWorld(tmp_path)


def write(world: JudgeWorld, files: dict[str, bytes], judging: str = JUDGING):
    return write_judging(world.run_dir, judging, files)


def with_entries(world: JudgeWorld, change) -> None:
    """The sound judging with its entries changed, and `judging.json` and `summary.json`
    written again from them."""
    items, questions = sound_entries()
    items, questions = change(items, questions) or (items, questions)
    write(world, judging_files(JUDGING, items, questions))


def with_file(world: JudgeWorld, name: str, change) -> None:
    """The sound judging with one of its JSON documents changed by hand."""
    files = sound_judging(JUDGING)
    document = json.loads(files[name])
    change(document)
    files[name] = canonical(document)
    write(world, files)


def failed(run_command, world: JudgeWorld, *named: str, judging: str = JUDGING) -> list[str]:
    result = run_command(world.judge_check(), cwd=world.root)
    assert result.exit_code == 1, output(result)
    assert result.last_line == "judge check: failed", output(result)
    lines = [line for line in result.differences if judging in line]
    for name in named:
        lines = [line for line in lines if name in line]
    assert lines, (
        f"a `difference:` line names the judging {judging} and {named}; got {result.differences}"
    )
    return result.differences


# --- A sound judging -----------------------------------------------------------------------------


def test_a_sound_judging_passes(run_command, world):
    """contracts/cli.md, "`judge check`": `judgings: 1`, `judging <id>: complete`, `passed`."""
    write(world, sound_judging(JUDGING))
    result = run_command(world.judge_check(), cwd=world.root)
    assert result.exit_code == 0, output(result)
    assert result.lines == [
        "run: 20261101T100000Z-example-a",
        "judgings: 1",
        f"judging {JUDGING}: complete",
        "judge check: passed",
    ]


def test_a_run_with_no_judging_passes(run_command, world):
    """contracts/cli.md: "A run with no judging: `judgings: 0`, `judge check: passed`"."""
    result = run_command(world.judge_check(), cwd=world.root)
    assert result.exit_code == 0, output(result)
    assert "judgings: 0" in result.lines and result.last_line == "judge check: passed"


def test_one_judging_is_checked_with_the_option_judging(run_command, world):
    write(world, sound_judging(JUDGING))
    with_wrong = sound_judging("20261201T100000Z-other")
    with_wrong["summary.json"] = b"{"
    write(world, with_wrong, "20261201T100000Z-other")
    result = run_command(world.judge_check(f"--judging {JUDGING}"), cwd=world.root)
    assert result.exit_code == 0, output(result)
    result = run_command(world.judge_check(), cwd=world.root)
    assert result.exit_code == 1 and "judgings: 2" in result.lines, output(result)


def test_run_check_of_spec_2_passes_for_a_run_that_holds_judgings(run_command, world):
    """FR-026: "the run check of spec 2 MUST keep passing for a run whose directory holds
    judgings"."""
    write(world, sound_judging(JUDGING))
    result = run_command(
        f"python -m wixqa_rag run check --runs-dir {world.RUNS_DIR} --sets-dir {world.SETS_DIR}",
        cwd=world.root,
    )
    assert result.exit_code == 0, output(result)
    assert "runs: 4" in result.lines and "failed runs: 0" in result.lines
    # This much holds before the feature exists; the judging itself is checked next.
    result = run_command(world.judge_check(), cwd=world.root)
    assert result.exit_code == 0, output(result)


# --- J1 to J15 -----------------------------------------------------------------------------------


@pytest.mark.parametrize("name", ["judging.json", "items.jsonl", "questions.jsonl", "summary.json"])
def test_j1_a_missing_file(run_command, world, name):
    files = sound_judging(JUDGING)
    del files[name]
    write(world, files)
    failed(run_command, world)


def test_j1_a_file_that_is_not_json(run_command, world):
    files = sound_judging(JUDGING)
    files["items.jsonl"] = files["items.jsonl"].replace(b"}\n", b"\n", 1)
    write(world, files)
    failed(run_command, world)


def test_j1_a_missing_field(run_command, world):
    def change(items, questions):
        del items[3]["reason"]

    with_entries(world, change)
    failed(run_command, world)


def test_j1_a_field_of_the_wrong_type(run_command, world):
    with_file(world, "judging.json", lambda d: d.update(calls_at_bound="0"))
    failed(run_command, world)


def test_j1_a_directory_not_named_as_its_judging_id(run_command, world):
    """J1: "the directory's name is not the `judging_id`"; the line names the directory or
    the identifier it holds."""
    write(world, sound_judging(JUDGING), "20261201T093001Z-harness")
    result = run_command(world.judge_check(), cwd=world.root)
    assert result.exit_code == 1, output(result)
    assert result.last_line == "judge check: failed", output(result)
    assert [d for d in result.differences if "20261201T093001Z-harness" in d or JUDGING in d]


def test_j2_another_run_id(run_command, world):
    with_file(world, "judging.json", lambda d: d.update(run_id="20261102T100000Z-example-b"))
    failed(run_command, world)


def test_j3_a_judge_config_that_breaks_a_rule(run_command, world):
    with_file(world, "judging.json", lambda d: d["judge_config"].update(layout="judge-v2"))
    failed(run_command, world)


def test_j4_a_calibration_set_with_another_fingerprint(run_command, world):
    with_file(world, "judging.json", lambda d: d["calibration_set"].update(fingerprint="0" * 64))
    failed(run_command, world)


def test_j4_a_calibration_set_that_cannot_be_read(run_command, world):
    with_file(world, "judging.json", lambda d: d["calibration_set"].update(name="absent"))
    failed(run_command, world)


def test_j5_a_missing_item_is_named(run_command, world):
    def change(items, questions):
        del items[5]

    with_entries(world, change)
    failed(run_command, world, "hxa-003/correct/known-bad")


def test_j5_a_misplaced_item_is_named(run_command, world):
    def change(items, questions):
        items[0], items[1] = items[1], items[0]

    with_entries(world, change)
    failed(run_command, world, "hxa-002/correct/known-")


def test_j6_an_item_context_hash_that_differs_from_the_calibration_set(run_command, world):
    def change(items, questions):
        items[10]["context_sha256"] = "1" * 64

    with_entries(world, change)
    failed(run_command, world, "hxb-002/grounded/known-good")


def test_j7_a_missing_question_is_named(run_command, world):
    def change(items, questions):
        return items, [q for q in questions if q["question_id"] != "hxa-001"]

    with_entries(world, change)
    failed(run_command, world, "hxa-001")


def test_j7_a_question_out_of_order_is_named(run_command, world):
    def change(items, questions):
        questions[0], questions[1] = questions[1], questions[0]

    with_entries(world, change)
    failed(run_command, world, "hxa-00")


def test_j8_not_answered_for_an_answered_run_entry(run_command, world):
    def change(items, questions):
        entry = questions[2]  # hxa-003
        entry.update(
            status="not_answered",
            question=None,
            gold_answer=None,
            verdicts=None,
            tokens=[],
            cost_usd=0.0,
            latency_seconds=None,
        )

    with_entries(world, change)
    failed(run_command, world, "hxa-003")


def test_j8_a_question_judged_whose_run_entry_is_not_answered(run_command, world):
    def change(items, questions):
        sound = questions[0]
        entry = questions[3]  # hxa-004, no_answer in the run
        entry.update(
            status="judged",
            question=sound["question"],
            gold_answer=sound["gold_answer"],
            verdicts=sound["verdicts"],
            tokens=sound["tokens"],
            cost_usd=sound["cost_usd"],
            latency_seconds=sound["latency_seconds"],
        )

    with_entries(world, change)
    failed(run_command, world, "hxa-004")


def test_j9_a_context_hash_that_is_not_the_run_entrys(run_command, world):
    def change(items, questions):
        questions[2]["context_sha256"] = "2" * 64

    with_entries(world, change)
    failed(run_command, world, "hxa-003")


@pytest.mark.parametrize("field", ["question", "gold_answer"])
def test_j10_a_text_shown_that_is_not_the_datasets(run_command, world, field):
    def change(items, questions):
        questions[1][field] = questions[1][field] + " "

    with_entries(world, change)
    failed(run_command, world, "hxa-002")


def test_j11_a_verdict_that_is_not_what_its_reply_reads_to(run_command, world):
    def change(items, questions):
        items[4]["verdict"] = "reject"  # hxa-003/correct/known-good, whose reply accepts

    with_entries(world, change)
    failed(run_command, world, "hxa-003/correct/known-good")


def test_j11_a_judged_question_without_a_verdict(run_command, world):
    def change(items, questions):
        questions[7]["verdicts"]["grounded"] = None  # hxb-003

    with_entries(world, change)
    failed(run_command, world, "hxb-003")


def test_j11_a_not_answered_question_with_a_verdict(run_command, world):
    def change(items, questions):
        questions[4]["verdicts"] = questions[0]["verdicts"]  # hxa-005

    with_entries(world, change)
    failed(run_command, world, "hxa-005")


def test_j12_an_item_cost_that_does_not_follow_from_its_tokens(run_command, world):
    def change(items, questions):
        items[15]["cost_usd"] = 0.00039

    with_entries(world, change)
    failed(run_command, world, "hxb-001/grounded/known-bad")


def test_j13_a_not_judged_item_before_a_judged_one(run_command, world):
    def change(items, questions):
        items[0].update(
            status="not_judged",
            verdict=None,
            reason=None,
            reply=None,
            model_reported=None,
            calls=0,
            tokens=[],
            cost_usd=0.0,
            latency_seconds=None,
            usage=None,
        )

    with_entries(world, change)
    failed(run_command, world)


def test_j14_spent_below_the_sum_of_the_costs(run_command, world):
    with_file(world, "judging.json", lambda d: d.update(spent_usd=0.01))
    failed(run_command, world)


def test_j14_spent_above_the_budget(run_command, world):
    with_file(world, "judging.json", lambda d: d.update(budget_usd=0.01))
    failed(run_command, world)


@pytest.mark.parametrize(
    "change",
    [
        lambda d: d["questions"].update(judged=5),
        lambda d: d.update(complete=False),
        lambda d: d["cost"].update(answers_per_question_usd=0.00144),
        lambda d: d["cost"].update(calibration_per_item_usd=0.0004),
    ],
    ids=["count", "complete", "per-question", "per-item"],
)
def test_j15_a_summary_that_does_not_follow_from_the_entries(run_command, world, change):
    with_file(world, "summary.json", change)
    failed(run_command, world)


def test_j15_a_summary_with_a_count_of_verdicts(run_command, world):
    """FR-016: the summary "holds no count of verdicts, which only the report gives"."""
    with_file(world, "summary.json", lambda d: d.update(accepted=7))
    failed(run_command, world)


def test_the_check_writes_nothing(run_command, world):
    files = sound_judging(JUDGING)
    files["questions.jsonl"] = json_lines(
        [dict(json.loads(line), cost_usd=0.5) for line in files["questions.jsonl"].splitlines()]
    )
    write(world, files)
    before = world.files()
    result = run_command(world.judge_check(), cwd=world.root)
    assert result.exit_code == 1 and result.last_line == "judge check: failed", output(result)
    assert world.files() == before
    assert read_json(world.run_dir / "judgings" / JUDGING / "judging.json")["run_id"]
