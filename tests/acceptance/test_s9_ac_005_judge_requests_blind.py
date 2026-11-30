"""Acceptance test of check AC-005 (specs/009-judge-and-calibration/spec.md, "Acceptance
Checks").

    the command of AC-004

→ as the stand-in judge records the requests it received, the request of each *correct*
verdict holds the gold answer of its question and not a context, and the request of each
*grounded* verdict holds the context (of the run's entry, or of the item) and not the gold
answer; and no request holds an item identifier, the name of a kind, a known label or the word
`calibration`.

Covers US1, FR-007 and SC-006. Task T021: the requests are read from
`data/stand-in-requests/<judging id>.jsonl` (plan.md, "Points the spec leaves open", 8;
contracts/records.md, "The stand-in judge": one line `{"criterion", "instructions",
"message"}` per request).

**A reading.** The answer to check of a known-good item for *grounded*, and of an item of the
kind `other_context`, is the gold answer itself (FR-011). "Not the gold answer" is therefore
read as: the gold answer is not shown as a reference. The request of a *grounded* verdict holds
no `Reference answer:` part, and the gold answer occurs in it at most once, as the answer to
check, which the layout `judge-v1` puts last (data-model.md). The second test compares every
request with the layout `judge-v1` exactly.

Workspace tier. The fixture `judge_check_data` removes what the command writes.
"""

import json

from _judge_checks import AC_004, DATA, RUN, example, failure_text, judgings_of

KINDS = (
    "gold",
    "step_removed",
    "fact_changed",
    "other_answer",
    "gold_with_articles",
    "statement_added",
    "other_context",
)
FORBIDDEN = ("known-good", "known-bad", "known label", "known_label", "calibration")


def requests_of(judge_check_data) -> list[dict]:
    judgings = judgings_of(judge_check_data / "runs-judge")
    assert len(judgings) == 1, judgings
    log = judge_check_data / "stand-in-requests" / f"{judgings[0]}.jsonl"
    assert log.is_file(), f"the stand-in judge records its requests in {log}"
    lines = log.read_text(encoding="utf-8").splitlines()
    requests = [json.loads(line) for line in lines]
    assert len(requests) == 24, "16 items and two requests for each of the 4 answered questions"
    for request in requests:
        assert list(request) == ["criterion", "instructions", "message"], request
    return requests


def test_ac_005_no_request_shows_whether_it_is_an_item_or_a_run_answer(
    run_command, judge_check_data
):
    """AC-005 as the spec writes it."""
    result = run_command(AC_004)
    assert result.exit_code == 0, failure_text(result)
    helpers = example()
    questions = {helpers.question(q): q for q in helpers.QUESTION_ORDER}
    entries = helpers.run_entries(DATA.parent / "tests" / "data" / "runs" / RUN)
    contexts_of: dict[str, set[str]] = {q: set() for q in helpers.QUESTION_ORDER}
    for item_id, (_, context) in helpers.item_texts().items():
        if context is not None:
            contexts_of[helpers.question_of(item_id)].add(context)
    for question_id, entry in entries.items():
        if entry["context"] is not None:
            contexts_of[question_id].add(entry["context"])
    every_context = set().union(*contexts_of.values())

    for request in requests_of(judge_check_data):
        message = request["message"]
        owner = [q for text, q in questions.items() if text in message]
        assert len(owner) == 1, f"one question in each request; got {owner}"
        gold = helpers.gold_answer(owner[0])
        if request["criterion"] == "correct":
            assert gold in message, "a request of *correct* holds the gold answer"
            assert "Passages:" not in message, "a request of *correct* holds no context"
            assert not [c for c in every_context if c in message], "no context at all"
        else:
            assert request["criterion"] == "grounded", request["criterion"]
            assert [c for c in contexts_of[owner[0]] if c in message], (
                "a request of *grounded* holds the context of the run's entry or of the item"
            )
            assert "Reference answer:" not in message
            assert message.count(gold) <= 1 and (gold not in message or message.endswith(gold)), (
                "the gold answer is not shown to *grounded* as a reference"
            )
        whole = (request["instructions"] + "\n" + message).lower()
        for word in FORBIDDEN:
            assert word not in whole, f"no request holds {word!r}"
        for kind in KINDS:
            assert kind not in whole, f"no request holds the name of the kind {kind!r}"
        for item_id in helpers.ITEM_IDS:
            assert item_id not in whole, f"no request holds the item identifier {item_id}"


def test_ac_005_every_request_has_the_layout_judge_v1(run_command, judge_check_data):
    """data-model.md, "The layout `judge-v1`": the instruction text is the rubric of the
    criterion; the message is `Question:`, the question, `Reference answer:` or `Context:`, the
    gold answer or the context, `Answer to check:`, the answer. The 16 items in the order of
    the set, then the two requests of each answered question, *correct* first. FR-007: an item
    and a run answer have the same layout."""
    result = run_command(AC_004)
    assert result.exit_code == 0, failure_text(result)
    helpers = example()
    expected = []
    for item_id in helpers.ITEM_IDS:
        instructions, message = helpers.item_request(item_id)
        expected.append(
            {
                "criterion": helpers.criterion_of(item_id),
                "instructions": instructions,
                "message": message,
            }
        )
    for question_id in helpers.ANSWERED:
        for criterion in ("correct", "grounded"):
            instructions, message = helpers.question_request(question_id, criterion)
            expected.append(
                {"criterion": criterion, "instructions": instructions, "message": message}
            )
    assert requests_of(judge_check_data) == expected
