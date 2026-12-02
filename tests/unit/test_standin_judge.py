"""The stand-in judge (task T028 of specs/009-judge-and-calibration/tasks.md): `judge.json` in a
stand-in directory, read by `judge make --stand-in`.

Covers research.md, section 11, and contracts/records.md, "The stand-in judge":

- the stand-in finds its reply by the criterion and two hashes, that of the answer text and
  that of the reference text (the gold answer for *correct*, the context for *grounded*);
- a request without a prescription fails for good: the item or question ends as `error`,
  after one call;
- `fails`: `"for good"` ends the request as `error` after one call; `"temporarily"` is tried
  again up to `limits.max_calls` and ends as `call_limit`;
- each request received is written to `data/stand-in-requests/<judging id>.jsonl` with its
  criterion, instructions and message, also a request that fails;
- the stand-in never reads `OPENAI_API_KEY`: with the key unset the judging is made, and with
  an invented key set it appears in no output and no file.

Added on 2026-11-30 (tasks.md, T028; contracts/records.md, "The stand-in judge" and "What a
stand-in reply reports"):

- a reply reports the model of `judge.json` (`model_reported`, and `model` of each `tokens`
  entry), the tier `default` and 0 cached, cache-write and reasoning tokens, unless its entry
  holds `usage`;
- an entry with `usage` reports those values, and the others stay as without it;
- `fails: "for the whole judging"` is read (the judging ends with the stand-in's reason), and
  any other value of `fails` makes the stand-in directory unreadable, as for spec 3's
  stand-ins.

Every command is typed in a temporary repository root (`JudgeWorld` of
tests/unit/_judge_helpers.py); the stand-in's file is changed there by hand. The contract fixes
no Python signature of the stand-in judge, so the tests read it through the command only.

What fails before the feature is implemented: the command group `judge` is unknown.
"""

import json

import pytest
from _judge_helpers import (
    ANSWERED,
    ITEM_IDS,
    ITEM_TABLE,
    QUESTION_ORDER,
    USAGE,
    JudgeWorld,
    gold_answer,
    question,
    read_lines,
    run_entries,
    sha256,
)

INVENTED_KEY = "sk-invented-key-for-the-stand-in-judge-5d1e"


def output(result) -> str:
    return f"{result.stdout}\n{result.stderr}"


def made(run_command, world: JudgeWorld, **environment) -> tuple[object, str]:
    result = run_command(world.judge_make(), cwd=world.root, env=environment or None)
    assert result.exit_code == 0, output(result)
    assert result.last_line == "judge make: done", output(result)
    return result, world.only_judging()


def item_entries(world: JudgeWorld, judging: str) -> dict[str, dict]:
    return {e["item_id"]: e for e in read_lines(world.judging_file(judging, "items.jsonl"))}


def prescription_of(document: dict, item_id: str) -> dict:
    _, answer_hash, context_hash = ITEM_TABLE[item_id]
    criterion = item_id.split("/")[1]
    reference = (
        sha256(gold_answer(item_id.split("/")[0])) if criterion == "correct" else context_hash
    )
    found = [
        r
        for r in document["replies"]
        if (r["criterion"], r["answer_sha256"], r["reference_sha256"])
        == (criterion, answer_hash, reference)
    ]
    assert len(found) == 1, item_id
    return found[0]


def fail(entry: dict, way: str) -> None:
    for key in ("reply", "input_tokens", "output_tokens"):
        entry.pop(key, None)
    entry["fails"] = way


def test_the_reply_is_found_by_the_criterion_and_both_hashes(run_command, tmp_path):
    """research.md, section 11: three items share the answer text of `hxa-003`'s gold answer
    (`correct/known-good`, `grounded/known-good`, `grounded/known-bad`); only the criterion and
    the reference tell them apart. With the reference of `hxa-003/grounded/known-bad` changed
    in its prescription, that item has no prescription, and the two others still get theirs."""
    world = JudgeWorld(tmp_path)

    def change(document):
        prescription_of(document, "hxa-003/grounded/known-bad")["reference_sha256"] = "0" * 64

    world.change_stand_in(change)
    _, judging = made(run_command, world)
    entries = item_entries(world, judging)
    assert entries["hxa-003/grounded/known-bad"]["status"] == "error"
    assert entries["hxa-003/grounded/known-bad"]["verdict"] is None
    assert entries["hxa-003/grounded/known-bad"]["calls"] == 1, "failed for good: not tried again"
    assert entries["hxa-003/correct/known-good"]["status"] == "judged"
    assert entries["hxa-003/grounded/known-good"]["verdict"] == "accept"
    assert [i for i, e in entries.items() if e["status"] != "judged"] == [
        "hxa-003/grounded/known-bad"
    ]


def test_a_prescription_of_another_criterion_is_not_used(run_command, tmp_path):
    world = JudgeWorld(tmp_path)
    world.change_stand_in(
        lambda d: prescription_of(d, "hxb-002/correct/known-good").update(criterion="grounded")
    )
    _, judging = made(run_command, world)
    assert item_entries(world, judging)["hxb-002/correct/known-good"]["status"] == "error"


def test_fails_for_good_ends_the_request_as_error_after_one_call(run_command, tmp_path):
    world = JudgeWorld(tmp_path)
    world.change_stand_in(
        lambda d: fail(prescription_of(d, "hxa-002/correct/known-good"), "for good")
    )
    result, judging = made(run_command, world)
    entry = item_entries(world, judging)["hxa-002/correct/known-good"]
    assert (entry["status"], entry["calls"], entry["verdict"]) == ("error", 1, None)
    assert "items error: 1" in result.lines and "judging complete: no" in result.lines


def test_fails_temporarily_is_tried_again_up_to_max_calls(run_command, tmp_path):
    """research.md, section 8: "a temporary failure ... is tried again after the wait while the
    calls of the request are fewer than `max_calls`"; `harness.json` has `max_calls` 2 and no
    wait."""
    world = JudgeWorld(tmp_path)
    world.change_stand_in(
        lambda d: fail(prescription_of(d, "hxb-001/grounded/known-bad"), "temporarily")
    )
    result, judging = made(run_command, world)
    entry = item_entries(world, judging)["hxb-001/grounded/known-bad"]
    assert (entry["status"], entry["calls"]) == ("call_limit", 2)
    assert "items call_limit: 1" in result.lines


def test_each_request_received_is_written_with_its_instructions_and_message(run_command, tmp_path):
    """research.md, section 11: "It records every request it receives, the instruction text
    and the message as they would be sent, in `data/stand-in-requests/<judging id>.jsonl`";
    a request that fails is received too. Nothing is written under `tests/data/` (plan.md,
    point 8): here, nothing under the stand-in directory."""
    world = JudgeWorld(tmp_path)
    world.change_stand_in(
        lambda d: fail(prescription_of(d, "hxa-002/correct/known-bad"), "for good")
    )
    stand_in_before = {p.name: p.read_bytes() for p in (tmp_path / world.STAND_IN_DIR).iterdir()}
    _, judging = made(run_command, world)
    log = tmp_path / "data" / "stand-in-requests" / f"{judging}.jsonl"
    requests = [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]
    assert len(requests) == 24
    assert [r["criterion"] for r in requests[:16]] == [i.split("/")[1] for i in ITEM_IDS]
    assert all(list(r) == ["criterion", "instructions", "message"] for r in requests)
    assert question("hxa-002") in requests[1]["message"]
    stand_in_after = {p.name: p.read_bytes() for p in (tmp_path / world.STAND_IN_DIR).iterdir()}
    assert stand_in_after == stand_in_before


def test_the_stand_in_never_needs_and_never_shows_the_key(run_command, tmp_path):
    """FR-027 and SC-007: with `OPENAI_API_KEY` unset the judging is made; with an invented key
    set, the key appears in no line of the output and in no file written."""
    world = JudgeWorld(tmp_path)
    result = run_command(world.judge_make(), cwd=tmp_path, env={"OPENAI_API_KEY": None})
    assert result.exit_code == 0, output(result)

    other = JudgeWorld(tmp_path.parent / f"{tmp_path.name}-with-key")
    result = run_command(other.judge_make(), cwd=other.root, env={"OPENAI_API_KEY": INVENTED_KEY})
    assert result.exit_code == 0, output(result)
    assert result.settings_printed == ()
    for name, data in other.files().items():
        assert INVENTED_KEY.encode() not in data, f"{name} holds the key"
    questions = read_lines(other.judging_file(other.only_judging(), "questions.jsonl"))
    assert [q["question_id"] for q in questions] == QUESTION_ORDER


# --- What a reply reports (added on 2026-11-30) ------------------------------------------------


def question_prescription(document: dict, question_id: str, criterion: str) -> dict:
    """The prescription of one request of a run answer of the example run."""
    entry = run_entries()[question_id]
    reference = gold_answer(question_id) if criterion == "correct" else entry["context"]
    key = (criterion, entry["answer_sha256"], sha256(reference))
    found = [
        r
        for r in document["replies"]
        if (r["criterion"], r["answer_sha256"], r["reference_sha256"]) == key
    ]
    assert len(found) == 1, (question_id, criterion)
    return found[0]


def question_entries(world: JudgeWorld, judging: str) -> dict[str, dict]:
    return {e["question_id"]: e for e in read_lines(world.judging_file(judging, "questions.jsonl"))}


def test_a_reply_reports_the_model_of_judge_json_the_tier_default_and_no_cached_tokens(
    run_command, tmp_path
):
    """contracts/records.md, "What a stand-in reply reports": "`model` of `judge.json` as the
    model of the reply (`model_reported`, and `model` of each `tokens` entry); the token counts
    of the prescription; and as usage the service tier of the judge config's
    `request.service_tier` (`default` ...) and `cached_tokens`, `cache_write_tokens` and
    `reasoning_tokens` 0". data-model.md, "The stand-in judge": every entry of the example
    judging has `model_reported` `stand-in-judge` and that `usage`; `replies_off_price` is 0."""
    world = JudgeWorld(tmp_path)
    result, judging = made(run_command, world)
    for item_id, entry in item_entries(world, judging).items():
        assert entry["model_reported"] == "stand-in-judge", item_id
        assert [t["model"] for t in entry["tokens"]] == ["stand-in-judge"], item_id
        assert entry["usage"] == USAGE and list(entry["usage"]) == list(USAGE), item_id
    questions = question_entries(world, judging)
    for question_id in ANSWERED:
        entry = questions[question_id]
        assert [t["model"] for t in entry["tokens"]] == ["stand-in-judge"] * 2, question_id
        for criterion in ("correct", "grounded"):
            shown = entry["verdicts"][criterion]
            assert shown["model_reported"] == "stand-in-judge", (question_id, criterion)
            assert shown["usage"] == USAGE, (question_id, criterion)
    assert "replies off price: 0" in result.lines
    document = json.loads(world.judging_file(judging, "judging.json").read_text("utf-8"))
    assert document["replies_off_price"] == 0


def test_an_entry_with_usage_reports_those_values_and_only_for_its_reply(run_command, tmp_path):
    """contracts/records.md: "An entry with a `reply` may also hold `usage`, an object with any
    of the keys `service_tier`, `cached_tokens`, `cache_write_tokens` and `reasoning_tokens`,
    which replace those values for that reply". The keys it does not hold keep the values of a
    reply without `usage`; the other replies are unchanged."""
    world = JudgeWorld(tmp_path)

    def change(document):
        prescription_of(document, ITEM_IDS[0])["usage"] = {
            "service_tier": "flex",
            "cached_tokens": 120,
        }
        prescription_of(document, ITEM_IDS[1])["usage"] = {
            "cache_write_tokens": 64,
            "reasoning_tokens": 17,
        }
        question_prescription(document, "hxa-001", "grounded")["usage"] = {"reasoning_tokens": 33}

    world.change_stand_in(change)
    _, judging = made(run_command, world)
    items = item_entries(world, judging)
    assert items[ITEM_IDS[0]]["usage"] == {
        "service_tier": "flex",
        "cached_tokens": 120,
        "cache_write_tokens": 0,
        "reasoning_tokens": 0,
    }
    assert items[ITEM_IDS[1]]["usage"] == {
        "service_tier": "default",
        "cached_tokens": 0,
        "cache_write_tokens": 64,
        "reasoning_tokens": 17,
    }
    assert all(items[i]["usage"] == USAGE for i in ITEM_IDS[2:])
    assert all(items[i]["status"] == "judged" for i in ITEM_IDS), "usage changes no verdict"
    verdicts = question_entries(world, judging)["hxa-001"]["verdicts"]
    assert verdicts["grounded"]["usage"] == dict(USAGE, reasoning_tokens=33)
    assert verdicts["correct"]["usage"] == USAGE


def test_fails_for_the_whole_judging_is_read_as_a_prescription(run_command, tmp_path):
    """contracts/records.md: an entry may hold `fails` `"for the whole judging"`, "which raises
    `providers.RunFailure` with the reason `the stand-in prescribes a failure of the whole
    judging`". The directory is read (no reason about the stand-in directory), and the judging
    ends with that reason."""
    world = JudgeWorld(tmp_path)
    world.change_stand_in(lambda d: fail(prescription_of(d, ITEM_IDS[2]), "for the whole judging"))
    result = run_command(world.judge_make(), cwd=world.root)
    assert result.exit_code == 2, output(result)
    assert result.last_line == "judge make: not carried out", output(result)
    assert result.reasons == ["the stand-in prescribes a failure of the whole judging"]


@pytest.mark.parametrize("value", ["sometimes", "for the whole run", "For good", 1])
def test_another_value_of_fails_makes_the_stand_in_directory_unreadable(
    run_command, tmp_path, value
):
    """tasks.md, T028: "any other value of `fails` makes the stand-in directory unreadable, as
    for spec 3's stand-ins". Spec 3 (contracts/cli.md of 003): "The stand-in directory cannot
    be read | `reason: the stand-in directory <DIR> cannot be read: …` | `not carried out` |
    2"; spec 3, data-model.md: the stand-in directory is read before anything is called, so
    nothing is written."""
    world = JudgeWorld(tmp_path)
    world.change_stand_in(lambda d: fail(prescription_of(d, ITEM_IDS[5]), value))
    before = world.files()
    result = run_command(world.judge_make(), cwd=world.root)
    assert result.exit_code == 2, output(result)
    assert result.last_line == "judge make: not carried out", output(result)
    assert len(result.reasons) == 1, output(result)
    assert result.reasons[0].startswith(
        f"the stand-in directory {world.STAND_IN_DIR} cannot be read"
    ), result.reasons[0]
    assert world.files() == before, "nothing is written"
    assert world.judgings() == []
