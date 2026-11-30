"""The command `judge make` beyond the acceptance checks (task T029 of
specs/009-judge-and-calibration/tasks.md).

Covers data-model.md, "Judging", and research.md, sections 6 and 8:

- "The steps of `judge make`": the 13 steps in their order; where two steps fail, the first is
  named; each refusal or `not carried out` comes before any call, and nothing is written;
- the order of judging: the items in the order of the calibration set, then the questions in
  the order of the run's question set;
- the judging statuses of FR-015 for a failure for good, a reply that cannot be read, a
  temporary failure tried again up to `max_calls`, the time of a request, and a question whose
  first request fails (the second is not sent);
- the budget before each item and each answered question: a budget below the first item stops
  before it; `not_judged` after the stop and `not_answered` kept;
- `spent` with calls that ended without token counts counted at their bound; a call above its
  bound counted;
- the record written next to its place and moved by one rename: `judgings.writing` is gone
  after a judging;
- SC-007: with `OPENAI_API_KEY` set to a known text, no line of the output and no file written
  holds it.

Every command is typed in a temporary repository root (`JudgeWorld` of
tests/unit/_judge_helpers.py: copies of the example data, the calibration set `example`, the
judge config `harness` and the stand-in directory). The stand-in's prescriptions and the judge
config are changed there by hand.

Not tested here, because the stand-in judge and the example data cannot bring it about: a
reply that reports another service tier or cached tokens (`replies off price`), a failure
about the whole judging (rejected key, unknown model), and a record that fails its own check
(kept in `data/rejected-judgings/`). The first two are covered by tests/unit/test_providers_
judge.py for the provider seam; the counting of `replies off price` and the record kept in
`data/rejected-judgings/` have no test before a judging is made with the provider (AC-014).

What fails before the feature is implemented: the command group `judge` is unknown.
"""

import re
import shutil
from fractions import Fraction

import pytest
from _judge_helpers import (
    ANSWERED,
    ITEM_IDS,
    ITEM_TABLE,
    QUESTION_ORDER,
    RUN,
    RUNS_INVALID_003,
    JudgeWorld,
    gold_answer,
    input_limit,
    item_request,
    question,
    read_json,
    read_lines,
    request_bound,
    run_entries,
    sha256,
)

KNOWN_KEY = "sk-known-text-that-must-never-be-printed-or-written-77aa"
PROGRESS = re.compile(r"\d+ of \d+: (\S+) (\S+)")


def output(result) -> str:
    return f"{result.stdout}\n{result.stderr}"


@pytest.fixture
def world(tmp_path) -> JudgeWorld:
    return JudgeWorld(tmp_path)


def value_of(lines: list[str], name: str) -> str:
    values = [line[len(name) + 2 :] for line in lines if line.startswith(f"{name}: ")]
    assert len(values) == 1, f"one line `{name}:` expected in {lines}"
    return values[0]


def prescription(document: dict, item_or_question: str, criterion: str | None = None) -> dict:
    """The prescription of an item, or of one request of an answered question."""
    if "/" in item_or_question:
        _, answer_hash, context_hash = ITEM_TABLE[item_or_question]
        criterion = item_or_question.split("/")[1]
        owner = item_or_question.split("/")[0]
        reference = sha256(gold_answer(owner)) if criterion == "correct" else context_hash
    else:
        entry = run_entries()[item_or_question]
        answer_hash = entry["answer_sha256"]
        reference = sha256(
            gold_answer(item_or_question) if criterion == "correct" else entry["context"]
        )
    found = [
        r
        for r in document["replies"]
        if (r["criterion"], r["answer_sha256"], r["reference_sha256"])
        == (criterion, answer_hash, reference)
    ]
    assert len(found) == 1
    return found[0]


def fail(entry: dict, way: str) -> None:
    for key in ("reply", "input_tokens", "output_tokens"):
        entry.pop(key, None)
    entry["fails"] = way


def refused_or_not_carried_out(run_command, world, command, verdict, *words):
    """A command that ends before any call: the verdict, one reason naming the words, and
    nothing written."""
    before = world.files()
    result = run_command(command, cwd=world.root)
    assert result.exit_code == 2, output(result)
    assert result.last_line == f"judge make: {verdict}", output(result)
    assert len(result.reasons) == 1, output(result)
    for word in words:
        assert word in result.reasons[0], f"the reason names {word!r}: {result.reasons[0]!r}"
    assert world.files() == before, "nothing is written before all 13 steps hold"
    return result


# --- The steps and their order -------------------------------------------------------------------


@pytest.mark.parametrize("budget", ["0", "-0.5", "2.01", "2.5"])
def test_step_1_a_budget_not_above_0_or_above_2_is_refused(run_command, world, budget):
    """Step 1: "a budget above 0 and at most 2.00"; contracts/cli.md: `the budget of a judging
    is at most 2.00 US dollars (PROJECT.md)` for a budget above 2.00."""
    result = refused_or_not_carried_out(
        run_command, world, world.judge_make(extra=f"--budget-usd={budget}"), "refused"
    )
    if Fraction(budget) > 2:
        assert result.reasons == ["the budget of a judging is at most 2.00 US dollars (PROJECT.md)"]


def test_step_1_a_name_of_the_wrong_form_is_refused(run_command, world):
    refused_or_not_carried_out(run_command, world, world.judge_make(name="Not_A_Name"), "refused")


def test_step_1_comes_before_step_2(run_command, world):
    """A budget above 2.00 together with stand-ins and the registry: the budget is named."""
    command = world.judge_make(extra="--budget-usd 2.5").replace(
        f" --runs-dir {world.RUNS_DIR}", ""
    )
    result = refused_or_not_carried_out(run_command, world, command, "refused", "2.00")
    assert "stand-in" not in result.reasons[0]


def test_step_2_comes_before_step_3(run_command, world):
    """Stand-ins with the registry `evals/runs` (any spelling, as spec 3's rule) and a run that
    does not exist there: the stand-ins are named."""
    command = world.judge_make().replace(
        f"--runs-dir {world.RUNS_DIR}", "--runs-dir ./evals//runs/"
    )
    refused_or_not_carried_out(
        run_command,
        world,
        command,
        "refused",
        "stand-ins are not used with the registry evals/runs",
    )


def test_step_3_a_run_that_does_not_exist_is_refused(run_command, world):
    command = world.judge_make().replace(f"--run {RUN}", "--run 20261101T100000Z-absent")
    refused_or_not_carried_out(run_command, world, command, "refused", "20261101T100000Z-absent")


def test_step_4_comes_before_step_7(run_command, world):
    """An incomplete run judged by its own generation model: the incomplete run is named."""
    shutil.copytree(RUNS_INVALID_003, world.root / "data" / "runs-003")
    document = read_json(world.root / world.JUDGE_CONFIG)
    document.update(name="same", model="example-model")
    document["prices"][0]["model"] = "example-model"
    config = world.write_config(document, name="same")
    command = (
        world.judge_make()
        .replace(f"--run {RUN}", "--run 20261105T100000Z-example-e")
        .replace(f"--runs-dir {world.RUNS_DIR}", "--runs-dir data/runs-003")
        .replace(f"--judge-config {world.JUDGE_CONFIG}", f"--judge-config {config}")
    )
    result = refused_or_not_carried_out(run_command, world, command, "refused", "incomplete")
    assert "example-model" not in result.reasons[0]


def test_step_5_comes_before_step_6(run_command, world):
    """A run on the held-out set with a broken judge config: the held-out set is named."""
    world.change_config(lambda d: d.update(layout="judge-v2"))
    command = world.judge_make().replace(f"--run {RUN}", "--run 20261103T100000Z-example-c")
    result = refused_or_not_carried_out(run_command, world, command, "refused", "harness-hxc")
    assert "layout" not in result.reasons[0]


def test_step_6_comes_before_step_7(run_command, world):
    """A broken config whose model is the run's generation model: the field is named."""
    world.change_config(
        lambda d: (
            d.update(layout="judge-v2", model="example-model")
            or d["prices"][0].update(model="example-model")
        )
    )
    result = refused_or_not_carried_out(run_command, world, world.judge_make(), "refused", "layout")
    assert "generation model" not in result.reasons[0]


def test_step_7_comes_before_step_9(run_command, world):
    """The run's generation model as judge and a calibration set that fails its check: the
    model is named."""
    world.change_config(
        lambda d: d.update(model="example-model") or d["prices"][0].update(model="example-model")
    )
    record = world.root / world.CALIBRATION_DIR / "example.json"
    text = record.read_text(encoding="utf-8")
    record.write_text(text.replace('"known_label": "good"', '"known_label": "bad"', 1), "utf-8")
    refused_or_not_carried_out(run_command, world, world.judge_make(), "refused", "example-model")


def test_step_8_a_dataset_copy_that_cannot_be_read_is_not_carried_out(run_command, world):
    command = world.judge_make().replace(f"--data-dir {world.DATA_DIR}", "--data-dir data/absent")
    refused_or_not_carried_out(run_command, world, command, "not carried out")


def test_step_9_a_calibration_set_that_does_not_exist_is_refused(run_command, world):
    command = world.judge_make().replace("--calibration-set example", "--calibration-set absent")
    refused_or_not_carried_out(run_command, world, command, "refused", "absent")


def registry_world(world: JudgeWorld, project: str | None) -> str:
    """The example run in the registry `evals/runs` of the temporary root, and a `PROJECT.md`
    with this text (none when `project` is None). The command has no stand-ins and no key."""
    registry = world.root / "evals" / "runs"
    registry.mkdir(parents=True)
    shutil.copytree(world.run_dir, registry / RUN)
    if project is not None:
        (world.root / "PROJECT.md").write_text(project, encoding="utf-8")
    return world.judge_make(stand_in=False).replace(f" --runs-dir {world.RUNS_DIR}", "")


@pytest.mark.parametrize(
    ("project", "reason"),
    [
        ("# P\n\n### Decided\n\n- Other line.\n", 'PROJECT.md has no line "- Calibration set:"'),
        (
            "# P\n\n- Calibration set: `calibration-001`, built on 2026-12-01 from `golden-001`,"
            " 100 questions, seed 20261130.\n",
            'PROJECT.md names the calibration set calibration-001 in its line "- Calibration'
            ' set:", not example',
        ),
    ],
)
def test_step_11_the_registry_takes_the_calibration_set_of_project_md(
    run_command, world, project, reason
):
    """Step 11 and FR-014: "A judging of a run in the study's registry (`evals/runs/`) MUST use
    the calibration set that `PROJECT.md` names in its line `- Calibration set:`"."""
    command = registry_world(world, project)
    result = refused_or_not_carried_out(
        run_command, world, f"env -u OPENAI_API_KEY {command}", "refused"
    )
    assert result.reasons == [reason]


def test_step_11_holds_and_step_13_ends_without_the_key(run_command, world):
    """With the right line in `PROJECT.md`, step 11 holds, and without `--stand-in` step 13
    needs `OPENAI_API_KEY`: `not carried out`, naming the setting, nothing written."""
    command = registry_world(
        world,
        "# P\n\n- Calibration set: `example`, built on 2026-12-01 from `harness`, 4 questions,"
        " seed 7.\n",
    )
    refused_or_not_carried_out(
        run_command, world, f"env -u OPENAI_API_KEY {command}", "not carried out", "OPENAI_API_KEY"
    )


def test_step_13_without_stand_ins_and_without_the_key_is_not_carried_out(run_command, world):
    command = f"env -u OPENAI_API_KEY {world.judge_make(stand_in=False)}"
    refused_or_not_carried_out(run_command, world, command, "not carried out", "OPENAI_API_KEY")


# --- The order of judging and the statuses -------------------------------------------------------


def make(run_command, world, *, extra="", expected_exit=0, env=None):
    result = run_command(world.judge_make(extra=extra), cwd=world.root, env=env)
    assert result.exit_code == expected_exit, output(result)
    return result


def entries(world: JudgeWorld) -> tuple[dict[str, dict], dict[str, dict]]:
    judging = world.only_judging()
    items = {e["item_id"]: e for e in read_lines(world.judging_file(judging, "items.jsonl"))}
    questions = {
        e["question_id"]: e for e in read_lines(world.judging_file(judging, "questions.jsonl"))
    }
    return items, questions


def test_the_items_come_first_then_the_questions_in_the_order_of_the_set(run_command, world):
    """FR-015: "A judging judges the calibration items first, in the order of the calibration
    set, and then the questions of the run, in the order of the set"; the stand-in received
    them in that order."""
    result = make(run_command, world)
    progress = [m.group(1) for m in map(PROGRESS.fullmatch, result.stderr.splitlines()) if m]
    assert progress == ITEM_IDS + QUESTION_ORDER
    items, questions = entries(world)
    assert list(items) == ITEM_IDS and list(questions) == QUESTION_ORDER
    log = world.root / "data" / "stand-in-requests" / f"{world.only_judging()}.jsonl"
    messages = [line for line in log.read_text(encoding="utf-8").splitlines()]
    owners = []
    for line in messages[16:]:
        owners += [q for q in ANSWERED if question(q) in line]
    assert owners == [q for q in ANSWERED for _ in ("correct", "grounded")]
    assert not (world.run_dir / "judgings.writing").exists(), (
        "data-model.md: `judgings.writing` is removed when it is empty"
    )


@pytest.mark.parametrize(
    ("change", "status", "calls"),
    [
        (lambda p: fail(p, "for good"), "error", 1),
        (lambda p: p.update(reply="the verdict is accept"), "error", 1),
        (lambda p: p.update(reply='{"reason": "", "verdict": "accept"}'), "error", 1),
        (lambda p: fail(p, "temporarily"), "call_limit", 2),
    ],
    ids=["for-good", "not-json", "empty-reason", "temporarily"],
)
def test_the_status_of_an_item_that_does_not_get_a_verdict(
    run_command, world, change, status, calls
):
    """FR-015 and research.md, sections 4 and 8: a failure for good and a reply that cannot be
    read end as `error`; a temporary failure is tried again up to `max_calls` (2) and ends as
    `call_limit`. The judging is incomplete and the command ends as done."""
    world.change_stand_in(lambda d: change(prescription(d, "hxa-003/correct/known-bad")))
    result = make(run_command, world)
    items, _ = entries(world)
    entry = items["hxa-003/correct/known-bad"]
    assert (entry["status"], entry["calls"], entry["verdict"]) == (status, calls, None)
    assert "judging complete: no" in result.lines
    assert result.last_line == "judge make: done"
    summary = read_json(world.judging_file(world.only_judging(), "summary.json"))
    assert summary["complete"] is False and summary["items"][status] == 1


def test_a_request_whose_time_passes_ends_as_timeout(run_command, world):
    """research.md, section 8: a temporary failure is tried again "while the calls of the
    request are fewer than `max_calls` and its time is not over; otherwise the request ends as
    `call_limit` or `timeout`". With 0.5 seconds for the request, a wait of 1 second and 5
    calls allowed, the time passes first."""
    world.change_config(
        lambda d: d["limits"].update(timeout_seconds=0.5, max_calls=5, retry_wait_seconds=1)
    )
    world.change_stand_in(
        lambda d: fail(prescription(d, "hxa-002/correct/known-good"), "temporarily")
    )
    make(run_command, world)
    items, _ = entries(world)
    assert items["hxa-002/correct/known-good"]["status"] == "timeout"
    assert items["hxa-002/correct/known-good"]["calls"] < 5


def test_a_question_whose_first_request_fails_gets_no_second_request(run_command, world):
    """data-model.md, "Judging statuses": "when the first fails, the second is not sent, and
    the question has the status of the failure"."""
    world.change_stand_in(lambda d: fail(prescription(d, "hxa-001", "correct"), "for good"))
    make(run_command, world)
    _, questions = entries(world)
    assert questions["hxa-001"]["status"] == "error"
    log = world.root / "data" / "stand-in-requests" / f"{world.only_judging()}.jsonl"
    received = [line for line in log.read_text(encoding="utf-8").splitlines()]
    about = [line for line in received if question("hxa-001") in line]
    assert len(about) == 1 and '"criterion": "correct"' in about[0], (
        "only the request of *correct* of hxa-001 was sent"
    )


def test_a_question_whose_second_request_fails_keeps_the_first_verdict(run_command, world):
    """research.md, section 8: "a verdict already returned is recorded"."""
    world.change_stand_in(lambda d: fail(prescription(d, "hxa-002", "grounded"), "for good"))
    make(run_command, world)
    _, questions = entries(world)
    entry = questions["hxa-002"]
    assert entry["status"] == "error"
    assert entry["verdicts"]["correct"]["verdict"] == "accept"


# --- The budget and what was spent ---------------------------------------------------------------


def test_a_budget_below_the_first_item_stops_before_it(run_command, world):
    """FR-017 and research.md, section 6: the bound of the first item is 0.002874; with a budget
    of 0.002 the judging stops before it, spends nothing, and every item and every answered
    question is `not_judged`; the four questions the run did not answer stay `not_answered`
    (plan.md, point 4)."""
    result = make(run_command, world, extra="--budget-usd 0.002", expected_exit=3)
    assert result.last_line == "judge make: stopped"
    assert value_of(result.lines, "spent_usd") == "0.00000000"
    items, questions = entries(world)
    assert {e["status"] for e in items.values()} == {"not_judged"}
    assert {q: e["status"] for q, e in questions.items()} == {
        q: ("not_judged" if q in ANSWERED else "not_answered") for q in QUESTION_ORDER
    }
    first = items[ITEM_IDS[0]]
    assert first["verdict"] is None and first["calls"] == 0 and first["tokens"] == []
    assert first["cost_usd"] == 0 and first["latency_seconds"] is None
    assert result.reasons and ITEM_IDS[0] in result.reasons[0]


def test_a_call_without_token_counts_is_counted_at_its_bound(run_command, world):
    """research.md, section 6: "*Spent* is the cost of the reported token counts plus the bound
    of every call that ended without token counts". The first item fails for good: its one
    call is counted at the bound of its request, 0.001437; the 15 other items and the 4
    answers cost 0.0057 and 0.00576."""
    world.change_stand_in(lambda d: fail(prescription(d, ITEM_IDS[0]), "for good"))
    result = make(run_command, world)
    bound = request_bound(input_limit(*item_request(ITEM_IDS[0])))
    assert bound == Fraction("0.001437")
    spent = Fraction("0.00038") * 15 + Fraction("0.00576") + bound
    assert value_of(result.lines, "spent_usd") == "0.01289700"
    assert spent == Fraction("0.012897")
    assert value_of(result.lines, "calls counted at their bound") == "1"
    document = read_json(world.judging_file(world.only_judging(), "judging.json"))
    assert document["calls_at_bound"] == 1
    assert Fraction(str(document["spent_usd"])) == spent


def test_a_call_above_its_bound_is_counted_and_still_judged(run_command, world):
    """research.md, section 6: "Every call that reports tokens is compared with the bound of
    its request; the count of calls above it is printed and recorded". 1,000 output tokens at
    2.00 per million exceed the bound of the first item's request."""
    world.change_stand_in(lambda d: prescription(d, ITEM_IDS[0]).update(output_tokens=1000))
    result = make(run_command, world)
    assert value_of(result.lines, "calls above their bound") == "1"
    assert (
        read_json(world.judging_file(world.only_judging(), "judging.json"))["calls_above_bound"]
        == 1
    )
    items, _ = entries(world)
    assert items[ITEM_IDS[0]]["status"] == "judged"
    assert items[ITEM_IDS[0]]["cost_usd"] == 0.0023


# --- The key -------------------------------------------------------------------------------------


def test_no_output_and_no_file_holds_the_key(run_command, world):
    """SC-007 and FR-027: "The provider key is read from the environment and appears in no
    record and no output"."""
    result = make(run_command, world, env={"OPENAI_API_KEY": KNOWN_KEY})
    assert KNOWN_KEY not in result.stdout and KNOWN_KEY not in result.stderr
    assert result.settings_printed == ()
    for name, data in world.files().items():
        assert KNOWN_KEY.encode() not in data, f"{name} holds the key"
