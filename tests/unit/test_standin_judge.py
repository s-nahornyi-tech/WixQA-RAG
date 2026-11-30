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

Every command is typed in a temporary repository root (`JudgeWorld` of
tests/unit/_judge_helpers.py); the stand-in's file is changed there by hand. The contract fixes
no Python signature of the stand-in judge, so the tests read it through the command only.

What fails before the feature is implemented: the command group `judge` is unknown.
"""

import json

from _judge_helpers import (
    ITEM_IDS,
    ITEM_TABLE,
    QUESTION_ORDER,
    JudgeWorld,
    gold_answer,
    question,
    read_lines,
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
