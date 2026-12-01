"""The rule `known-labels-v1` (task T013 of specs/009-judge-and-calibration/tasks.md): the
module `wixqa_rag.calibration` and the command `calibration build` on small datasets written in
each test.

Covers data-model.md, "The rule `known-labels-v1`" (research.md, section 9; FR-009 to FR-011):

- `choice_key` against the SHA-256 of `known-labels-v1:<seed>:<question id>:<purpose>:<candidate>`
  computed with `hashlib`; `RULE`;
- step lines, extents, lists and optional steps; the removal of a middle, a last and a first
  step, with blank lines between steps and with continuation lines, and the renumbering of the
  same list only; a line that starts with white space is no step line;
- numbers, with step markers, Markdown links, web addresses and numbers that touch a letter
  excluded; the doubling of 12, 0, 2.5, 1,024 and 007; the occurrence chosen by the seed;
- sentences and list markers; words compared in lower case; places within a line and at line
  ends, and where the sentence is put;
- which kinds apply; the drawing with skips and their reasons; a part with too few questions;
- the even counts of the three kinds of *correct* on hand-made cases where a greedy choice would
  be less even, and Hall's condition on a set of two kinds;
- the turns of the two kinds of *grounded*, also when `statement_added` does not apply;
- the contexts in the layout of spec 3, in the order of `article_ids`.

**Readings that these tests rest on.** contracts/records.md, "Python names", fixes the names of
the module and says "signatures are the coding agent's". These tests therefore call only two
functions directly, in the one form that their definitions allow: `choice_key(seed, question_id,
purpose, candidate)` returning the 64 hexadecimal characters, and `sentences(text)` returning the
sentences of a text as a list of strings in their order. Everything else of the rule is read
through the record that `calibration build` writes (`change`, `kind`, the hashes), whose form
contracts/records.md fixes. The expected texts are written here by hand, and every choice that
has more than one candidate is computed with `hashlib` by the rule's own definition
(`_calibration_world.chosen`).

What fails before the feature is implemented: `wixqa_rag.calibration` does not exist and the
command group `calibration` is unknown (exit code 2, `invalid choice: 'calibration'`).
"""

import importlib

import pytest
from _calibration_world import ARTICLES, Row, RuleWorld, chosen, sha256

SEED = 3


def calibration():
    """Import the module; it fails while `src/wixqa_rag/calibration.py` does not exist."""
    return importlib.import_module("wixqa_rag.calibration")


def build(run_command, world: RuleWorld, size: int = 2):
    result = run_command(world.build_command(size), cwd=world.root)
    assert result.exit_code == 0, (
        f"calibration build: exit code 0 expected, got {result.exit_code}.\n"
        f"{result.stdout}\n{result.stderr}"
    )
    assert result.last_line == "calibration build: done"
    return result


# Two simple questions of the part `pb`: the first in the walk is taken; its answer has no
# step and no number, so only `other_answer` of *correct* applies to it.
def pb_rows() -> list[Row]:
    return [
        Row("Select a zebra font for the title.", ["kb-004"]),
        Row("Type the new name of the page.", ["kb-005"]),
    ]


def world_with(tmp_path, subject: Row, other: Row | None = None, seed: int = SEED) -> RuleWorld:
    """A world whose first question of the walk of `pa` is `subject`; with Q = 2 it is taken
    with the first question of `pb`, and it comes first in item order."""
    other = other or Row("Open the theme and choose a purple colour.", ["kb-002"])
    return RuleWorld(tmp_path, seed, ARTICLES, {"pa": [subject, other], "pb": pb_rows()})


# --- Choice keys and sentences ----------------------------------------------------------------


def test_the_rule_is_named_known_labels_v1():
    assert calibration().RULE == "known-labels-v1"


@pytest.mark.parametrize(
    ("seed", "question_id", "purpose", "candidate"),
    [
        (7, "hxa-002", "added-from", "hxa-001"),
        (7, "hxb-002", "added-place", 2),
        (20261130, "wixqa_expertwritten-017", "step", 3),
        (0, "pa-001", "other-context", "pa-002"),
    ],
)
def test_choice_key_is_the_sha256_of_its_text(seed, question_id, purpose, candidate):
    """data-model.md, "Choice key": "the SHA-256, as 64 lower-case hexadecimal characters, of
    the UTF-8 bytes of `known-labels-v1:<seed>:<question id>:<purpose>:<candidate>`"."""
    expected = sha256(f"known-labels-v1:{seed}:{question_id}:{purpose}:{candidate}")
    assert calibration().choice_key(seed, question_id, purpose, candidate) == expected


def test_choice_key_gives_the_keys_of_data_model():
    """data-model.md, the table of choices with more than one candidate: the first 12
    characters of the keys."""
    key = calibration().choice_key
    assert key(7, "hxa-002", "added-from", "hxa-001")[:12] == "0c6b2d6050b3"
    assert key(7, "hxa-003", "other-context", "hxa-005")[:12] == "79ac8cd85b92"
    assert key(7, "hxb-001", "other-answer", "hxb-003")[:12] == "2f11298049d8"
    assert key(7, "hxb-002", "added-sentence", 2)[:12] == "d7ddee26c983"
    assert key(7, "hxb-002", "added-place", 2)[:12] == "269e8d405e29"


def test_sentences_strip_list_markers_and_split_after_end_marks():
    """data-model.md, "Sentences": per line, without a leading list marker and without white
    space at the two ends; an empty line gives none; split after `.`, `?` or `!` followed by
    white space."""
    text = (
        "1. Open **Settings > Domains** and select **Connect a domain**.\n"
        "2) Enter the name. Copy the two servers!\n"
        "\n"
        "  - Is it shown?   Yes, at the top.\n"
        "* Version 2.5 is out.\n"
        "+ Done"
    )
    assert calibration().sentences(text) == [
        "Open **Settings > Domains** and select **Connect a domain**.",
        "Enter the name.",
        "Copy the two servers!",
        "Is it shown?",
        "Yes, at the top.",
        "Version 2.5 is out.",
        "Done",
    ]


# --- Steps -------------------------------------------------------------------------------------


def removed_step(run_command, tmp_path, answer: str) -> dict:
    """The known-bad item for *correct* of the subject question, which must be of the kind
    `step_removed`."""
    world = world_with(tmp_path, Row(answer, ["kb-001"]))
    build(run_command, world)
    item = world.item(f"{world.first('pa')}/correct/known-bad")
    assert item["kind"] == "step_removed", (
        "with Q = 2 the counts are (1, 0, 1) and the first question takes `step_removed`; got "
        f"{item}"
    )
    return item


def test_a_middle_step_is_removed_with_the_lines_up_to_the_next_step(run_command, tmp_path):
    """data-model.md, "The items", `step_removed`: "when another step of its list follows, the
    lines from the step line up to that step line are removed"; "Every later step of the same
    list gets its number minus 1, its marker and spacing kept". The only step that is not
    optional is step 2; a blank line separates it from step 3, and step 3 has a continuation
    line; the second list, after a line of text, keeps its numbers."""
    answer = (
        "Before you start, save your work.\n"
        "1. Optional: open the help.\n"
        "2. Open the editor.\n"
        "\n"
        "3.  Optional: preview the site.\n"
        "   The preview opens in a new tab.\n"
        "4) OPTIONAL share the link.\n"
        "Then:\n"
        "1. Optional: check the address.\n"
        "2. Optional: tell your team."
    )
    expected = (
        "Before you start, save your work.\n"
        "1. Optional: open the help.\n"
        "2.  Optional: preview the site.\n"
        "   The preview opens in a new tab.\n"
        "3) OPTIONAL share the link.\n"
        "Then:\n"
        "1. Optional: check the address.\n"
        "2. Optional: tell your team."
    )
    item = removed_step(run_command, tmp_path, answer)
    assert item["change"] == {"step": 2, "number": "2", "removed": "2. Open the editor."}
    assert item["answer_sha256"] == sha256(expected)


def test_the_last_step_of_a_list_is_removed_from_the_end_of_the_step_before(run_command, tmp_path):
    """`step_removed`: "when it is the last of its list and not the first, the lines from the
    end of the previous step's extent to the end of its extent"."""
    answer = (
        "To publish:\n"
        "1. Optional: preview the site.\n"
        "\n"
        "2. Select Publish.\n"
        "   Wait a moment.\n"
        "That is all."
    )
    expected = "To publish:\n1. Optional: preview the site.\nThat is all."
    item = removed_step(run_command, tmp_path, answer)
    assert item["change"] == {
        "step": 2,
        "number": "2",
        "removed": "2. Select Publish.\n   Wait a moment.",
    }
    assert item["answer_sha256"] == sha256(expected)


def test_the_first_step_is_removed_and_the_others_renumbered_with_their_markers(
    run_command, tmp_path
):
    """A first step that another step follows: its line up to the next step line goes; `2.`
    becomes `1.` and `3)` becomes `2)`. "Optionally" is not the whole word "optional", so the
    first step is a candidate; "OPTIONAL" is, in any case."""
    answer = "1. Optionally, open the help first.\n2. OPTIONAL: preview.\n3) Optional, publish."
    expected = "1. OPTIONAL: preview.\n2) Optional, publish."
    item = removed_step(run_command, tmp_path, answer)
    assert item["change"] == {
        "step": 1,
        "number": "1",
        "removed": "1. Optionally, open the help first.",
    }
    assert item["answer_sha256"] == sha256(expected)


def test_a_line_that_starts_with_white_space_is_part_of_the_step_before(run_command, tmp_path):
    """ "Step line: a line of the gold answer that matches `^(\\d+)([.)])(\\s+)` (no white space
    before the number)"; the extent holds the lines after it that start with white space."""
    answer = "1. Open the editor.\n 2. This line is not a step.\n3. Optional: publish."
    expected = "2. Optional: publish."
    item = removed_step(run_command, tmp_path, answer)
    assert item["change"] == {
        "step": 1,
        "number": "1",
        "removed": "1. Open the editor.\n 2. This line is not a step.",
    }
    assert item["answer_sha256"] == sha256(expected)


def test_the_step_is_chosen_with_the_seed_among_the_steps_that_are_not_optional(
    run_command, tmp_path
):
    """`step`: "the positions of the steps that are not optional", the smallest choice key."""
    answer = "1. Open the editor.\n2. Optional: preview.\n3. Select Publish.\n4. Close the tab."
    world = world_with(tmp_path, Row(answer, ["kb-001"]))
    build(run_command, world)
    subject = world.first("pa")
    position = chosen(SEED, subject, "step", [1, 3, 4])
    item = world.item(f"{subject}/correct/known-bad")
    lines = answer.split("\n")
    kept = [line for number, line in enumerate(lines, 1) if number != position]
    renumbered = [
        (f"{int(line[0]) - 1}{line[1:]}" if int(line[0]) > position else line) for line in kept
    ]
    assert item["change"] == {
        "step": position,
        "number": str(position),
        "removed": lines[position - 1],
    }
    assert item["answer_sha256"] == sha256("\n".join(renumbered))


@pytest.mark.parametrize(
    "answer",
    [
        "1. Open the editor and select Publish.",
        "1. Optional: open the help.\n2. Optional: preview.",
        "Open the editor.\n- Select Publish.\n- Confirm.",
    ],
    ids=["one-step", "all-optional", "bullets"],
)
def test_step_removed_does_not_apply_without_two_steps_and_one_that_is_not_optional(
    run_command, tmp_path, answer
):
    """ "Which kinds apply": `step_removed` when "the gold answer has at least two step lines,
    and at least one step is not optional". Without a number, `other_answer` remains."""
    world = world_with(tmp_path, Row(answer, ["kb-001"]))
    build(run_command, world)
    item = world.item(f"{world.first('pa')}/correct/known-bad")
    assert item["kind"] == "other_answer", item


# --- Numbers -----------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("number", "replacement"),
    [("12", "24"), ("0", "1"), ("2.5", "4.5"), ("1,024", "2,024"), ("007", "14")],
)
def test_a_number_is_doubled_in_its_first_digit_run(run_command, tmp_path, number, replacement):
    """`fact_changed`: "its first digit run d becomes 2 × d written in decimal, or `1` when d
    is 0; the rest of the number is kept". The step marker `1.`, the number inside the
    Markdown link, the number of the web address and `mp4` are not numbers, so the number of
    the sentence is occurrence 1."""
    answer = (
        f"1. Upload mp4 files of up to {number} GB, see [part 3](https://help.example.com/4)"
        " and https://www.example.com/5 for more."
    )
    world = world_with(tmp_path, Row(answer, ["kb-001"]))
    build(run_command, world)
    item = world.item(f"{world.first('pa')}/correct/known-bad")
    assert item["kind"] == "fact_changed", item
    assert item["change"] == {"occurrence": 1, "number": number, "replacement": replacement}
    assert item["answer_sha256"] == sha256(answer.replace(f" {number} GB", f" {replacement} GB"))


def test_the_number_is_chosen_with_the_seed_among_the_occurrences(run_command, tmp_path):
    """`number`: "the occurrences 1, 2, …", counted in text order; numbers that touch a
    letter (`v2`, `3D`) are not numbers."""
    answer = "Version v2 shows 3D views of 5 pages and 40 posts in 9 steps."
    world = world_with(tmp_path, Row(answer, ["kb-001"]))
    build(run_command, world)
    subject = world.first("pa")
    occurrence = chosen(SEED, subject, "number", [1, 2, 3])
    number = ["5", "40", "9"][occurrence - 1]
    replacement = str(2 * int(number))
    item = world.item(f"{subject}/correct/known-bad")
    assert item["change"] == {
        "occurrence": occurrence,
        "number": number,
        "replacement": replacement,
    }
    words = answer.split(" ")
    words[words.index(number)] = replacement
    assert item["answer_sha256"] == sha256(" ".join(words))


# --- other_answer ------------------------------------------------------------------------------


def test_other_answer_takes_the_gold_answer_of_an_unrelated_question(run_command, tmp_path):
    """`other_answer`: "the gold answer of another question of the same part of the golden set
    that has no gold article in common with the question, chosen with the seed"; the question
    that shares an article is no candidate."""
    rows = [
        Row("Open the editor and select Publish.", ["kb-001", "kb-002"]),
        Row("Choose a purple colour.", ["kb-003"]),
        Row("Rename the page in its settings.", ["kb-004"]),
        Row("Open the menu of pages.", ["kb-002"]),
    ]
    world = RuleWorld(tmp_path, SEED, ARTICLES, {"pa": rows, "pb": pb_rows()})
    build(run_command, world)
    subject = world.first("pa")
    unrelated = [q for q in sorted(world.rows) if q.startswith("pa-") and q != subject]
    unrelated = [q for q in unrelated if not set(world.rows[q].article_ids) & {"kb-001", "kb-002"}]
    assert len(unrelated) == 2
    other = chosen(SEED, subject, "other-answer", unrelated)
    item = world.item(f"{subject}/correct/known-bad")
    assert item["kind"] == "other_answer"
    assert item["change"] == {"question_id": other}
    assert item["answer_sha256"] == sha256(world.rows[other].answer)


# --- Sentences, words and places: statement_added ----------------------------------------------


def test_statement_added_takes_an_eligible_sentence_words_compared_in_lower_case(
    run_command, tmp_path
):
    """`statement_added`: a sentence of an unrelated question "that holds a number or a word
    that occurs nowhere in the context"; words are compared in lower case, so `OPEN THE
    EDITOR.` is not eligible against a context that says "Open the editor"; the subject has
    one place, between its two sentences, where the sentence goes as one space, the sentence,
    one space."""
    subject = Row("Open the editor. Select Publish.", ["kb-001"])
    other = Row("OPEN THE EDITOR.\n- Select a zebra font. Then rest.", ["kb-002"])
    world = world_with(tmp_path, subject, other)
    build(run_command, world)
    first = world.first("pa")
    sentence = chosen(SEED, first, "added-sentence", [2, 3])
    text = ["Select a zebra font.", "Then rest."][sentence - 2]
    item = world.item(f"{first}/grounded/known-bad")
    assert item["kind"] == "statement_added", item
    assert item["change"] == {
        "question_id": world.first("pa", 1),
        "sentence": sentence,
        "text": text,
        "place": 1,
    }
    assert item["answer_sha256"] == sha256(f"Open the editor. {text} Select Publish.")
    assert item["context_sha256"] == sha256(world.context(["kb-001"]))


def test_places_lie_between_sentences_of_a_line_and_at_line_ends(run_command, tmp_path):
    """ "Places": each white-space run between two sentences of one line (the sentence put as one
    space, the sentence, one space), and the end of each line that is not empty and is followed
    by a line that is not empty somewhere after it (put as LF and the sentence); counted in text
    order. Here: place 1 between the two sentences of the first line, place 2 at its end; the
    empty line and the last line give none."""
    subject = Row("Open the editor.  Select Publish.\n\nWait for the page", ["kb-001"])
    other = Row("Choose a zebra font.", ["kb-002"])
    world = world_with(tmp_path, subject, other)
    build(run_command, world)
    first = world.first("pa")
    place = chosen(SEED, first, "added-place", [1, 2])
    expected = {
        1: "Open the editor. Choose a zebra font. Select Publish.\n\nWait for the page",
        2: "Open the editor.  Select Publish.\nChoose a zebra font.\n\nWait for the page",
    }[place]
    item = world.item(f"{first}/grounded/known-bad")
    assert item["change"] == {
        "question_id": world.first("pa", 1),
        "sentence": 1,
        "text": "Choose a zebra font.",
        "place": place,
    }
    assert item["answer_sha256"] == sha256(expected)


def test_the_contexts_are_the_layout_of_spec_3_in_the_order_of_article_ids(run_command, tmp_path):
    """FR-011 and data-model.md, "Context of a list of article ids": `Passages:`, then for each
    article an empty line, `[i] <url>` and its whole contents, in the order of `article_ids`;
    `other_context` uses the articles of an unrelated question, chosen with the seed."""
    subject = Row("Open the menu of pages and the theme.", ["kb-003", "kb-001"])
    other = Row("A single sentence without a place", ["kb-002"])
    world = world_with(tmp_path, subject, other)
    build(run_command, world)
    first = world.first("pa")
    good = world.item(f"{first}/grounded/known-good")
    assert good["kind"] == "gold_with_articles"
    assert good["change"] == {"article_ids": ["kb-003", "kb-001"]}
    assert good["context_sha256"] == sha256(world.context(["kb-003", "kb-001"]))
    assert good["answer_sha256"] == sha256(subject.answer)
    # The subject has one sentence on one line: no place, so `statement_added` does not apply.
    bad = world.item(f"{first}/grounded/known-bad")
    assert bad["kind"] == "other_context"
    assert bad["change"] == {"question_id": world.first("pa", 1), "article_ids": ["kb-002"]}
    assert bad["context_sha256"] == sha256(world.context(["kb-002"]))
    assert bad["answer_sha256"] == sha256(subject.answer)


# --- The drawing -------------------------------------------------------------------------------


def skip_world(tmp_path) -> RuleWorld:
    """`pa` in walk order: a question with a number that shares an article with every other
    question (no unrelated question: *correct* has `fact_changed`, *grounded* nothing), a
    question with neither steps nor numbers that shares an article with every other (nothing
    for either), then two questions with no article in common."""
    rows = [
        Row("Wait 5 minutes and open the editor.", ["kb-001", "kb-002"]),
        Row("Open the editor and the theme.", ["kb-001", "kb-002"]),
        Row("Open the editor and select Publish.", ["kb-001"]),
        Row("Open the menu of pages.", ["kb-002"]),
    ]
    return RuleWorld(tmp_path, SEED, ARTICLES, {"pa": rows, "pb": pb_rows()})


def test_questions_without_a_known_bad_kind_are_skipped_with_their_reason(run_command, tmp_path):
    """data-model.md, "Drawing": a question is skipped when no known-bad kind of a criterion
    applies, with the reason of the first criterion that has none; the walk goes on to the
    next question of its part. contracts/cli.md: `skipped: <n>` and one indented line per
    skipped question."""
    world = skip_world(tmp_path)
    result = build(run_command, world)
    record = world.record()
    first, second, third = world.first("pa"), world.first("pa", 1), world.first("pa", 2)
    assert record["skipped"] == [
        {"question_id": first, "part": "pa", "reason": "no known-bad kind of grounded applies"},
        {"question_id": second, "part": "pa", "reason": "no known-bad kind of correct applies"},
    ]
    assert [item["question_id"] for item in record["items"]][::4] == [third, world.first("pb")]
    assert record["draw"]["parts"] == [
        {"part": "pa", "questions": 1},
        {"part": "pb", "questions": 1},
    ]
    lines = result.lines
    at = lines.index("skipped: 2")
    assert lines[at + 1 : at + 3] == [
        f"  {first}: no known-bad kind of grounded applies",
        f"  {second}: no known-bad kind of correct applies",
    ]


def test_a_part_with_too_few_questions_that_can_be_taken_is_refused(run_command, tmp_path):
    """ "When a part has fewer than Q/2 questions that can be taken, the build is refused and
    nothing is written": `pa` has two such questions, and Q = 6 asks for three."""
    world = skip_world(tmp_path)
    before = world.files()
    result = run_command(world.build_command(6), cwd=world.root)
    assert result.exit_code == 2, result.stdout
    assert result.last_line == "calibration build: refused", f"{result.stdout}\n{result.stderr}"
    assert len(result.reasons) == 1, "data-model.md, row 5: one `reason:` line"
    assert result.lines[-2] == f"reason: {result.reasons[0]}", "it stands before `refused`"
    assert world.files() == before, "nothing is written"


# --- The kinds of correct: as even as the gold answers allow -----------------------------------


def kinds_world(tmp_path, answers: list[str]) -> RuleWorld:
    """Four taken questions with these answers, in item order: the first two of the walk of
    `pa`, then the first two of `pb`; a third question in each part with no article in common
    with any other."""
    pa = [
        Row(answers[0], ["kb-001"]),
        Row(answers[1], ["kb-002"]),
        Row("Pick a colour.", ["kb-003"]),
    ]
    pb = [Row(answers[2], ["kb-004"]), Row(answers[3], ["kb-005"]), Row("Pick a font.", ["kb-001"])]
    return RuleWorld(tmp_path, SEED, ARTICLES, {"pa": pa, "pb": pb})


def correct_kinds(run_command, world: RuleWorld) -> list[str]:
    build(run_command, world, size=4)
    items = world.record()["items"]
    return [item["kind"] for item in items if item["id"].endswith("/correct/known-bad")]


STEPS = "1. Open the editor.\n2. Optional: preview the page."
STEPS_AND_NUMBER = "1. Open the editor.\n2. Optional: wait 5 minutes."
PLAIN = "Open the editor and select Publish."


def test_the_kinds_of_correct_are_as_even_as_the_answers_allow_where_greedy_is_not(
    run_command, tmp_path
):
    """data-model.md, "The kind of each known-bad item for *correct*": A = {s, f, o} for the
    first question and {s, o} for the other three. The reachable counts with the smallest
    largest count, then the largest smallest, then the most `step_removed`, are (2, 1, 1). The
    first question takes `fact_changed`, because with `step_removed` the one `fact_changed`
    could no longer be given (Hall's condition on {f}); a greedy choice in the order s, f, o
    would give it `step_removed` and end less even."""
    world = kinds_world(tmp_path, [STEPS_AND_NUMBER, STEPS, STEPS, STEPS])
    assert correct_kinds(run_command, world) == [
        "fact_changed",
        "step_removed",
        "step_removed",
        "other_answer",
    ]
    assert world.record()["counts"]["correct"]["kinds"] == {
        "gold": 4,
        "step_removed": 2,
        "fact_changed": 1,
        "other_answer": 1,
    }


def test_halls_condition_on_two_kinds_bounds_their_sum(run_command, tmp_path):
    """A = {s, f, o} for the first question and {o} for the others: `step_removed` and
    `fact_changed` together can be given once only (the set {s, f}), so (1, 1, 2) is not
    reachable; the target is (1, 0, 3), the most `step_removed` among the counts with the
    smallest largest count."""
    world = kinds_world(tmp_path, [STEPS_AND_NUMBER, PLAIN, PLAIN, PLAIN])
    assert correct_kinds(run_command, world) == [
        "step_removed",
        "other_answer",
        "other_answer",
        "other_answer",
    ]
    assert world.record()["counts"]["correct"]["kinds"] == {
        "gold": 4,
        "step_removed": 1,
        "fact_changed": 0,
        "other_answer": 3,
    }


# --- The kinds of grounded: turns --------------------------------------------------------------


def grounded_kinds(run_command, world: RuleWorld) -> list[str]:
    build(run_command, world, size=4)
    items = world.record()["items"]
    return [item["kind"] for item in items if item["id"].endswith("/grounded/known-bad")]


def test_the_kinds_of_grounded_take_turns_and_repeat_when_one_does_not_apply(run_command, tmp_path):
    """data-model.md, "The kind of each known-bad item for *grounded*": the first takes
    `statement_added` when it applies; each next takes the other kind when it applies,
    otherwise the same. The third answer is one sentence on one line: it has no place, so
    `statement_added` does not apply to it and it repeats `other_context`; the fourth then
    takes `statement_added`."""
    answers = [
        "Choose a zebra font. Then rest.",
        "Open a purple page. Then wait.",
        "One sentence only",
        "Close the orange tab. Then leave.",
    ]
    world = kinds_world(tmp_path, answers)
    assert grounded_kinds(run_command, world) == [
        "statement_added",
        "other_context",
        "other_context",
        "statement_added",
    ]
    counts = world.record()["counts"]["grounded"]
    assert counts["kinds"] == {"gold_with_articles": 4, "statement_added": 2, "other_context": 2}


def test_the_first_takes_other_context_when_statement_added_does_not_apply(run_command, tmp_path):
    """The same rule when the first question has no place: it takes `other_context`, and the
    second, to which both apply, takes `statement_added`."""
    answers = [
        "One sentence only",
        "Open a purple page. Then wait.",
        "Choose a zebra font. Then rest.",
        "Close the orange tab. Then leave.",
    ]
    world = kinds_world(tmp_path, answers)
    assert grounded_kinds(run_command, world) == [
        "other_context",
        "statement_added",
        "other_context",
        "statement_added",
    ]
