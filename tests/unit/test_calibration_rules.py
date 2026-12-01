"""The rule `known-labels-v2` (tasks T013 and T077 of specs/009-judge-and-calibration/tasks.md):
the module `wixqa_rag.calibration` and the command `calibration build` on small datasets written
in each test.

Covers data-model.md, "The rule `known-labels-v2`" (research.md, section 9; FR-009 to FR-011;
amendments C and D of spec.md):

- `choice_key` against the SHA-256 of `known-labels-v2:<seed>:<question id>:<purpose>:<candidate>`
  computed with `hashlib`, and the keys of data-model.md's table of choices; `RULE`;
- step lines, extents, lists and optional steps; the removal of a middle, a last and a first
  step, with blank lines between steps and with continuation lines, and the renumbering of the
  same list only; a line that starts with white space is no step line;
- (T077, G2) the numbering of a list: a list written `1.`, `1.`, `1.` keeps its numbers (no
  `0.`); a list `1.`, `2.`, `3.` is numbered 1, 2 after its first, middle or last step is
  removed; an answer with a list numbered `3.`, `4.` after `1.`, `2.`, or `1.`, `2.`, `4.`, or
  `01.`, `02.`, and one whose lists have one step each, has no removable step; two lists each
  numbered from 1 both give removable steps;
- numbers, with step markers, Markdown links, web addresses and numbers that touch a letter
  excluded; the doubling of 12, 0, 2.5, 1,024 and 007; the occurrence chosen by the seed;
- (T077, G2) web addresses without a scheme (`www.wix.com/upgrade/42`,
  `support.wix.com/en/article/123`, `wix.com/42?x=7`) and with one (`https://x.com/9`), and a
  Markdown link: none of their numbers is chosen; `2.5` and `12` in `version 2.5` and `e.g. 12`
  are;
- sentences and list markers; words compared in lower case; places within a line and at line
  ends, and where the sentence is put;
- (T077, G1) the eligible sentence of `statement_added`, each against a context written in the
  test: a courtesy sentence (a question back, a greeting or thanks, an offer of further help)
  and a sentence with no number and no name that the context lacks are not eligible; a number
  or a name (a word in bold, or with a capital that is not the first of its sentence) that the
  context lacks makes a sentence eligible; a question whose unrelated questions have only
  sentences that are not eligible gets `other_context`;
- which kinds apply; the drawing with skips and their reasons; a part with too few questions;
- the even counts of the three kinds of *correct* on hand-made cases where a greedy choice would
  be less even, and Hall's condition on a set of two kinds;
- the turns of the two kinds of *grounded*, also when `statement_added` does not apply;
- the contexts in the layout of spec 3, in the order of `article_ids`;
- (T088, second code review of `48f17ee`) the marker inside a line of data-model.md, *Number*:
  `Open **Settings**. 2. Click **Save**.`, `Open **Settings**. 2) Click **Save**.` and
  `Is it on? 3) Restart it.` have no number, and in `Open **Settings**. 2. Wait 5 minutes.` the
  one number is `5`; the `2` of `Version 2. Then open it.`, the `2.5` of `It is 2.5 GB.` and the
  `1` and `2` of `Steps: 1) Open it 2) Click it` stay numbers; `Open the menu. 2. Click it.`
  has no eligible sentence and `Open the menu. 2. Wait 72 hours.` has one, `Wait 72 hours.`
  (*Numbers of a sentence*); a gold answer that has a marker inside a line has no removable
  step (*Step line*, *Removable step*), and the same answers without it have.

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

What fails before T091 (the tests of T088): in the code of `48f17ee` a marker inside a line is
still a number, so `fact_changed` can double it and `statement_added` can count it as a missing
number, and a gold answer that has one can still lose a step. The cases that read what stays a
number, and the answers without a marker inside a line, pass already: the amendment does not
change them.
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


def test_the_rule_is_named_known_labels_v2():
    """data-model.md, "Why version 2": the record of every calibration set names
    `known-labels-v2` (task T077; the test of the name `known-labels-v1` is replaced)."""
    assert calibration().RULE == "known-labels-v2"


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
    the UTF-8 bytes of `known-labels-v2:<seed>:<question id>:<purpose>:<candidate>`"."""
    expected = sha256(f"known-labels-v2:{seed}:{question_id}:{purpose}:{candidate}")
    assert calibration().choice_key(seed, question_id, purpose, candidate) == expected


@pytest.mark.parametrize(
    ("question_id", "purpose", "candidate", "start"),
    [
        ("hxa-002", "added-from", "hxa-001", "54bc4987d1ab"),
        ("hxa-002", "added-from", "hxa-003", "4c5c960bffac"),
        ("hxa-002", "added-sentence", 1, "8333557d55ea"),
        ("hxa-002", "added-sentence", 2, "11e1f5e78c52"),
        ("hxa-002", "added-sentence", 3, "56537f8f2202"),
        ("hxa-003", "other-context", "hxa-002", "2ef126205dd8"),
        ("hxa-003", "other-context", "hxa-005", "cb831f5c03ef"),
        ("hxb-001", "other-answer", "hxb-002", "16d1b04f2bfe"),
        ("hxb-001", "other-answer", "hxb-003", "e23e77372ed9"),
        ("hxb-001", "other-context", "hxb-002", "fb30d0d5b676"),
        ("hxb-001", "other-context", "hxb-003", "c0f142ed834f"),
        ("hxb-002", "added-place", 1, "a7fa1d692d10"),
        ("hxb-002", "added-place", 2, "52c42278cc47"),
    ],
)
def test_choice_key_gives_the_keys_of_data_model(question_id, purpose, candidate, start):
    """data-model.md, "The example calibration set `example`", the table of the choices that had
    more than one candidate: the first 12 characters of the keys of `known-labels-v2` with the
    seed 7 (task T077; the keys of v1 are replaced)."""
    assert calibration().choice_key(7, question_id, purpose, candidate)[:12] == start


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
    before the number)"; the extent holds the lines after it that start with white space. The
    two step lines are numbered 1 and 2, in order (under `known-labels-v2` a list numbered 1, 3
    would have no removable step), and the second becomes 1."""
    answer = "1. Open the editor.\n 2. This line is not a step.\n2. Optional: publish."
    expected = "1. Optional: publish."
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


# --- Steps under known-labels-v2: the numbering of a list (task T077, G2) -------------------------


def test_a_list_numbered_alike_loses_a_step_and_keeps_every_other_number(run_command, tmp_path):
    """data-model.md, "Numbering of a list": a list is *alike* when every step is written `1`;
    "when it is numbered alike, no step is numbered again", so the removal leaves no `0.`. The
    step is chosen with the seed among the three, which are all removable."""
    lines = ["1. Open the editor.", "1. Select Publish.", "1. Close the tab."]
    world = world_with(tmp_path, Row("\n".join(lines), ["kb-001"]))
    build(run_command, world)
    subject = world.first("pa")
    position = chosen(SEED, subject, "step", [1, 2, 3])
    item = world.item(f"{subject}/correct/known-bad")
    assert item["kind"] == "step_removed", item
    assert item["change"] == {"step": position, "number": "1", "removed": lines[position - 1]}
    kept = [line for number, line in enumerate(lines, 1) if number != position]
    assert all(line.startswith("1. ") for line in kept)
    assert item["answer_sha256"] == sha256("\n".join(kept)), (
        "every other step keeps its number `1.`; known-labels-v1 numbered them `0.`"
    )


@pytest.mark.parametrize(
    ("answer", "position", "expected"),
    [
        (
            "1. Open the editor.\n2. Optional: preview.\n3. Optional: share.",
            1,
            "1. Optional: preview.\n2. Optional: share.",
        ),
        (
            "1. Optional: open the help.\n2. Select Publish.\n3. Optional: share.",
            2,
            "1. Optional: open the help.\n2. Optional: share.",
        ),
        (
            "1. Optional: open the help.\n2. Optional: preview.\n3. Select Publish.",
            3,
            "1. Optional: open the help.\n2. Optional: preview.",
        ),
    ],
    ids=["first", "middle", "last"],
)
def test_a_list_numbered_in_order_is_numbered_1_2_after_a_removal(
    run_command, tmp_path, answer, position, expected
):
    """data-model.md, "Numbering of a list": a list is *in order* when its k-th step is written
    k; "when the list is numbered in order, every later step of the same list gets its number
    minus 1". The other two steps are optional, so the step that is removed is the first, the
    middle or the last; the list is numbered 1, 2 after."""
    item = removed_step(run_command, tmp_path, answer)
    removed = answer.split("\n")[position - 1]
    assert item["change"] == {"step": position, "number": str(position), "removed": removed}
    assert item["answer_sha256"] == sha256(expected)


@pytest.mark.parametrize(
    "answer",
    [
        "1. Open the editor.\n2. Select Publish.\nThen:\n3. Close the tab.\n4. Leave the page.",
        "1. Open the editor.\n2. Select Publish.\n4. Close the tab.",
        "01. Open the editor.\n02. Select Publish.",
        "1. Open the editor.\nThen:\n1. Select Publish.",
    ],
    ids=["3-4-after-1-2", "1-2-4", "01-02", "lists-of-one-step"],
)
def test_an_answer_with_a_list_numbered_otherwise_has_no_removable_step(
    run_command, tmp_path, answer
):
    """data-model.md, "Removable step": "a step that is not optional, whose list has at least
    two steps, in a gold answer none of whose lists is numbered *other*"; *other* is "`3`, `4`
    continuing an earlier list; `1`, `2`, `4`; `01`, `02`". So `step_removed` does not apply:
    to these answers, nor to one whose lists have one step each; the answers hold no number
    outside the step markers, so only `other_answer` of *correct* is left."""
    world = world_with(tmp_path, Row(answer, ["kb-001"]))
    build(run_command, world)
    item = world.item(f"{world.first('pa')}/correct/known-bad")
    assert item["kind"] == "other_answer", item


@pytest.mark.parametrize(
    ("optional_list", "answer", "expected"),
    [
        (
            "first",
            "1. Optional: open the help.\n2. Optional: preview.\nThen:\n"
            "1. Close the tab.\n2. Leave the page.",
            {
                3: "1. Optional: open the help.\n2. Optional: preview.\nThen:\n1. Leave the page.",
                4: "1. Optional: open the help.\n2. Optional: preview.\nThen:\n1. Close the tab.",
            },
        ),
        (
            "second",
            "1. Close the tab.\n2. Leave the page.\nThen:\n"
            "1. Optional: open the help.\n2. Optional: preview.",
            {
                1: "1. Leave the page.\nThen:\n1. Optional: open the help.\n2. Optional: preview.",
                2: "1. Close the tab.\nThen:\n1. Optional: open the help.\n2. Optional: preview.",
            },
        ),
    ],
)
def test_two_lists_each_numbered_from_1_both_give_removable_steps(
    run_command, tmp_path, optional_list, answer, expected
):
    """Two lists, each numbered 1, 2 in order: the steps of each list are removable. With the
    steps of one list optional, the step is chosen with the seed among those of the other
    (positions among all steps, from 1), and only the steps of its own list are numbered
    again."""
    world = world_with(tmp_path, Row(answer, ["kb-001"]))
    build(run_command, world)
    subject = world.first("pa")
    position = chosen(SEED, subject, "step", sorted(expected))
    item = world.item(f"{subject}/correct/known-bad")
    assert item["kind"] == "step_removed", item
    step_lines = [line for line in answer.split("\n") if line[:1].isdigit()]
    assert item["change"] == {
        "step": position,
        "number": step_lines[position - 1][0],
        "removed": step_lines[position - 1],
    }
    assert item["answer_sha256"] == sha256(expected[position]), optional_list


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


@pytest.mark.parametrize(
    "answer",
    [
        "Open www.wix.com/upgrade/42 to upgrade.",
        "Read support.wix.com/en/article/123 first.",
        "Go to wix.com/42?x=7 now.",
        "See https://x.com/9 for more.",
        "See [step 3](https://help.example.com/8) for more.",
    ],
    ids=["www", "host-and-path", "host-and-query", "scheme", "markdown-link"],
)
def test_no_number_of_a_web_address_or_a_link_is_a_number(run_command, tmp_path, answer):
    """data-model.md, "Web address" (task T077, G2): "a match of `(?:https?://|www\\.)\\S+`
    (with or without a scheme), or of `(?<![\\w@.-])(?:[A-Za-z0-9-]+\\.)+[A-Za-z]{2,}/\\S*`"; "A
    number inside it is not a number of the rule"; nor is a number inside a Markdown link. Each
    answer has no other number and no step, so `fact_changed` does not apply and
    `other_answer` is left."""
    world = world_with(tmp_path, Row(answer, ["kb-001"]))
    build(run_command, world)
    item = world.item(f"{world.first('pa')}/correct/known-bad")
    assert item["kind"] == "other_answer", item


def test_the_numbers_beside_web_addresses_are_numbers(run_command, tmp_path):
    """data-model.md, "Web address": "`2.5` and `e.g. 12` are numbers". The answer holds the
    five addresses and links of the test above and two numbers; the occurrences are 1 (`2.5`)
    and 2 (`12`), and one of them is chosen with the seed."""
    answer = (
        "See www.wix.com/upgrade/42, support.wix.com/en/article/123, wix.com/42?x=7,"
        " https://x.com/9 and [step 3](https://help.example.com/8) for version 2.5 and e.g. 12"
        " more."
    )
    world = world_with(tmp_path, Row(answer, ["kb-001"]))
    build(run_command, world)
    subject = world.first("pa")
    occurrence = chosen(SEED, subject, "number", [1, 2])
    number, replacement = {1: ("2.5", "4.5"), 2: ("12", "24")}[occurrence]
    item = world.item(f"{subject}/correct/known-bad")
    assert item["kind"] == "fact_changed", item
    assert item["change"] == {
        "occurrence": occurrence,
        "number": number,
        "replacement": replacement,
    }
    changed = {1: "version 4.5 and e.g. 12", 2: "version 2.5 and e.g. 24"}[occurrence]
    assert item["answer_sha256"] == sha256(answer.replace("version 2.5 and e.g. 12", changed))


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
    """`statement_added`: an *eligible sentence* of an unrelated question, one that holds a
    number or a name that the context does not hold (data-model.md, `known-labels-v2`); names
    and the words of the context are compared in lower case, so `OPEN THE EDITOR.`, whose
    names `the` and `editor` are words of a context that says "Open the editor", is not
    eligible; `Select the **Zebra** font.` (a name in bold) and `Then rest 5 minutes.` (a
    number) are. The subject has one place, between its two sentences, where the sentence goes
    as one space, the sentence, one space."""
    subject = Row("Open the editor. Select Publish.", ["kb-001"])
    other = Row("OPEN THE EDITOR.\n- Select the **Zebra** font. Then rest 5 minutes.", ["kb-002"])
    world = world_with(tmp_path, subject, other)
    build(run_command, world)
    first = world.first("pa")
    sentence = chosen(SEED, first, "added-sentence", [2, 3])
    text = ["Select the **Zebra** font.", "Then rest 5 minutes."][sentence - 2]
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


# The context of the subject's own gold article in the tests of the eligible sentence: it holds
# no number but those of its passage line (`[1]` and the `001` of its address), and none of the
# names of the sentences below.
PLAIN_CONTEXT = "Publish a site\n\nOpen the editor and select Publish."
# A context that holds the name `Billing` and the number 72.
BILLING_CONTEXT = "Billing\n\nOpen Billing and wait 72 hours for the change."


def grounded_bad_of(run_command, tmp_path, contents: str, sentences: list[str]) -> tuple:
    """The known-bad item for *grounded* of the subject `Open the editor. Select Publish.`,
    whose own gold article `kb-001` has these contents and which comes first in item order,
    and the identifiers of its unrelated questions, whose gold answers are these texts."""
    articles = dict(ARTICLES, **{"kb-001": contents})
    subject = Row("Open the editor. Select Publish.", ["kb-001"])
    others = [Row(text, [f"kb-00{n}"]) for n, text in enumerate(sentences, 2)]
    world = RuleWorld(tmp_path, SEED, articles, {"pa": [subject, *others], "pb": pb_rows()})
    build(run_command, world)
    first = world.first("pa")
    unrelated = [world.first("pa", n) for n in range(1, len(sentences) + 1)]
    return world.item(f"{first}/grounded/known-bad"), first, unrelated, world


@pytest.mark.parametrize(
    ("sentence", "contents"),
    [
        ("Let me know if you need help with step 2.", PLAIN_CONTEXT),
        ("Hi Anna, thanks for reaching out.", PLAIN_CONTEXT),
        ("Feel free to contact Wix Customer Care.", PLAIN_CONTEXT),
        ("Is it in **Billing**?", PLAIN_CONTEXT),
        ("Enter the domain name and copy the two name servers.", PLAIN_CONTEXT),
        ("Open **Billing** and wait 72 hours.", BILLING_CONTEXT),
        ("Billing is in the menu.", PLAIN_CONTEXT),
    ],
    ids=[
        "courtesy-with-a-missing-number",
        "greeting",
        "offer-of-help",
        "question-back",
        "missing-words-no-number-no-name",
        "number-and-name-in-the-context",
        "capital-only-on-the-first-word",
    ],
)
def test_a_sentence_that_is_not_eligible_is_never_added(run_command, tmp_path, sentence, contents):
    """data-model.md, "Courtesy sentence" and "Eligible sentence" (task T077, G1): a courtesy
    sentence is not eligible, even when it holds a number that the context lacks (`step 2`);
    nor is a sentence whose number or name the context holds, nor one whose only missing words
    are other words ("it may say nothing that the context does not support"), nor one with a
    capital only on its first word. The only unrelated question has this one sentence, so
    `statement_added` does not apply, and the subject, first in item order, gets
    `other_context`. (`known-labels-v1` took any sentence with a word that the context
    lacks.)"""
    item, _, unrelated, world = grounded_bad_of(run_command, tmp_path, contents, [sentence])
    assert item["kind"] == "other_context", (
        f"the sentence {sentence!r} is not eligible against the context {contents!r}; got {item}"
    )
    assert item["change"] == {
        "question_id": unrelated[0],
        "article_ids": world.rows[unrelated[0]].article_ids,
    }


@pytest.mark.parametrize(
    "sentence",
    [
        "It can take up to 72 hours.",
        "Open **Billing** to see it.",
        "Then go to Billing and Payments.",
    ],
    ids=["missing-number", "missing-name-in-bold", "missing-names-with-capitals"],
)
def test_a_sentence_with_a_missing_number_or_name_is_eligible(run_command, tmp_path, sentence):
    """data-model.md, "Eligible sentence": a sentence that is not a courtesy sentence and holds
    a number (`72`) or a name (`Billing` in bold; `Billing` and `Payments` with capitals, not
    the first word) that the context does not hold. It is added at the subject's one place."""
    item, _, unrelated, world = grounded_bad_of(run_command, tmp_path, PLAIN_CONTEXT, [sentence])
    assert item["kind"] == "statement_added", item
    assert item["change"] == {
        "question_id": unrelated[0],
        "sentence": 1,
        "text": sentence,
        "place": 1,
    }
    assert item["answer_sha256"] == sha256(f"Open the editor. {sentence} Select Publish.")
    assert item["context_sha256"] == sha256(world.context(["kb-001"]))


def test_statement_added_does_not_apply_when_no_unrelated_question_has_an_eligible_sentence(
    run_command, tmp_path
):
    """data-model.md, "Which kinds apply": `statement_added` applies when "at least one
    unrelated question has an eligible sentence for the question". Both unrelated questions
    have only sentences that are not eligible (a greeting, an offer of help with a number, a
    question back, missing words without a number or a name), so the turns rule gives the
    subject, first in item order, `other_context`, its article ids those of the unrelated
    question chosen with the seed."""
    item, first, unrelated, world = grounded_bad_of(
        run_command,
        tmp_path,
        PLAIN_CONTEXT,
        [
            "Hi Anna, thanks for reaching out. Let me know if you need help with step 2.",
            "Is it in **Billing**? Enter the domain name and copy the two name servers.",
        ],
    )
    assert item["kind"] == "other_context", item
    other = chosen(SEED, first, "other-context", sorted(unrelated))
    assert item["change"] == {
        "question_id": other,
        "article_ids": world.rows[other].article_ids,
    }


def test_places_lie_between_sentences_of_a_line_and_at_line_ends(run_command, tmp_path):
    """ "Places": each white-space run between two sentences of one line (the sentence put as one
    space, the sentence, one space), and the end of each line that is not empty and is followed
    by a line that is not empty somewhere after it (put as LF and the sentence); counted in text
    order. Here: place 1 between the two sentences of the first line, place 2 at its end; the
    empty line and the last line give none. The sentence added holds the name `Zebra`, which
    the context lacks."""
    subject = Row("Open the editor.  Select Publish.\n\nWait for the page", ["kb-001"])
    other = Row("Choose the Zebra font.", ["kb-002"])
    world = world_with(tmp_path, subject, other)
    build(run_command, world)
    first = world.first("pa")
    place = chosen(SEED, first, "added-place", [1, 2])
    expected = {
        1: "Open the editor. Choose the Zebra font. Select Publish.\n\nWait for the page",
        2: "Open the editor.  Select Publish.\nChoose the Zebra font.\n\nWait for the page",
    }[place]
    item = world.item(f"{first}/grounded/known-bad")
    assert item["change"] == {
        "question_id": world.first("pa", 1),
        "sentence": 1,
        "text": "Choose the Zebra font.",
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
    takes `statement_added`. Every answer's first sentence holds a name (`Zebra`, `Purple`,
    `Blue`, `Orange`) that the contexts lack, so each question has an unrelated question with
    an eligible sentence."""
    answers = [
        "Choose the Zebra font. Then rest.",
        "Open the Purple page. Then wait.",
        "Open the Blue menu",
        "Close the Orange tab. Then leave.",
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
        "Open the Blue menu",
        "Open the Purple page. Then wait.",
        "Choose the Zebra font. Then rest.",
        "Close the Orange tab. Then leave.",
    ]
    world = kinds_world(tmp_path, answers)
    assert grounded_kinds(run_command, world) == [
        "other_context",
        "statement_added",
        "other_context",
        "statement_added",
    ]


# --- The marker inside a line (task T088, second code review of `48f17ee`) -----------------------

# data-model.md, *Number*: "a *marker inside a line*: a list marker that begins a sentence inside
# a line, that is an integer followed by `.` or `)` and white space, at the start of a sentence
# as *Sentences* splits a line (after `.`, `?` or `!` and white space)".
MARKER_LINE = (
    'data-model.md, *Number*: "In `Open **Settings**. 2. Click **Save**.`, `Open **Settings**.'
    ' 2) Click **Save**.` and `Is it on? 3) Restart it.` the `2` and the `3` are no numbers."'
)


@pytest.mark.parametrize(
    "answer",
    [
        "Open **Settings**. 2. Click **Save**.",
        "Open **Settings**. 2) Click **Save**.",
        "Is it on? 3) Restart it.",
    ],
    ids=["dot-after-a-sentence", "bracket-after-a-sentence", "bracket-after-a-question"],
)
def test_a_marker_inside_a_line_is_no_number_for_fact_changed(run_command, tmp_path, answer):
    """data-model.md, *Number*: "In `Open **Settings**. 2. Click **Save**.`, `Open
    **Settings**. 2) Click **Save**.` and `Is it on? 3) Restart it.` the `2` and the `3` are no
    numbers." Their only digit run is a marker inside a line, so no number is chosen and
    `fact_changed` does not apply ("Which kinds apply": "The gold answer has at least one
    number"). No line starts with a step marker, so `step_removed` does not apply either, and
    `other_answer` is left. (In `48f17ee`'s code the marker is a number and the subject takes
    `fact_changed`.)"""
    world = world_with(tmp_path, Row(answer, ["kb-001"]))
    build(run_command, world)
    item = world.item(f"{world.first('pa')}/correct/known-bad")
    assert item["kind"] == "other_answer", f"{MARKER_LINE}; got {item}"


def test_beside_a_marker_inside_a_line_the_other_number_is_the_one_number(run_command, tmp_path):
    """data-model.md, *Number*: the marker inside a line is "the number of a step", which FR-010
    excludes from `fact_changed`; "Numbers are counted in text order from 1". In `Open
    **Settings**. 2. Wait 5 minutes.` the one number is `5`: occurrence 1, replacement `10`
    ("its first digit run d becomes 2 × d"); the marker `2.` is kept. (In `48f17ee`'s code
    the answer has two numbers, `2` and `5`, and the seed chooses between them.)"""
    answer = "Open **Settings**. 2. Wait 5 minutes."
    world = world_with(tmp_path, Row(answer, ["kb-001"]))
    build(run_command, world)
    item = world.item(f"{world.first('pa')}/correct/known-bad")
    assert item["kind"] == "fact_changed", item
    assert item["change"] == {"occurrence": 1, "number": "5", "replacement": "10"}, MARKER_LINE
    assert item["answer_sha256"] == sha256("Open **Settings**. 2. Wait 10 minutes.")


@pytest.mark.parametrize(
    ("answer", "found"),
    [
        ("Version 2. Then open it.", [("2", "4", "Version 4. Then open it.")]),
        ("It is 2.5 GB.", [("2.5", "4.5", "It is 4.5 GB.")]),
        (
            "Steps: 1) Open it 2) Click it",
            [
                ("1", "2", "Steps: 2) Open it 2) Click it"),
                ("2", "4", "Steps: 1) Open it 4) Click it"),
            ],
        ),
    ],
    ids=["no-sentence-ends-before", "a-digit-follows-the-dot", "markers-that-begin-no-sentence"],
)
def test_what_is_no_marker_inside_a_line_stays_a_number(run_command, tmp_path, answer, found):
    """data-model.md, *Number*: "These stay numbers: `Version 2. Then open it.` (no sentence
    ends before the `2`), `It is 2.5 GB.` (a digit follows the `.`), `Steps: 1) Open it 2) Click
    it` (neither marker begins a sentence)". So they can be chosen by `fact_changed`; when there
    are two, the occurrence is chosen with the seed among 1 and 2."""
    world = world_with(tmp_path, Row(answer, ["kb-001"]))
    build(run_command, world)
    subject = world.first("pa")
    occurrence = chosen(SEED, subject, "number", list(range(1, len(found) + 1)))
    number, replacement, changed = found[occurrence - 1]
    item = world.item(f"{subject}/correct/known-bad")
    assert item["kind"] == "fact_changed", item
    assert item["change"] == {
        "occurrence": occurrence,
        "number": number,
        "replacement": replacement,
    }
    assert item["answer_sha256"] == sha256(changed)


# The context of the subject's own gold article in the tests of *Numbers of a sentence*: it holds
# every word of the sentences below and none of their digits (`2`, `72`); its passage line gives
# it the numbers `1` and `001`.
MENU_CONTEXT = "Open the menu\n\nOpen the menu and click it. Wait some hours, then save it."
# A seed under which the choice between the sentences 2 (`2.`) and 3 (`Wait 72 hours.`), if both
# were eligible, would fall on 2, so that the test tells the two rules apart.
SENTENCE_SEED = 4


def grounded_bad_with_seed(tmp_path, run_command, seed: int, sentences: list[str]) -> tuple:
    """As `grounded_bad_of`, with this seed and `MENU_CONTEXT` as the subject's context."""
    articles = dict(ARTICLES, **{"kb-001": MENU_CONTEXT})
    subject = Row("Open the editor. Select Publish.", ["kb-001"])
    others = [Row(text, [f"kb-00{n}"]) for n, text in enumerate(sentences, 2)]
    world = RuleWorld(tmp_path, seed, articles, {"pa": [subject, *others], "pb": pb_rows()})
    build(run_command, world)
    first = world.first("pa")
    unrelated = [world.first("pa", n) for n in range(1, len(sentences) + 1)]
    return world.item(f"{first}/grounded/known-bad"), first, unrelated, world


def test_a_marker_inside_a_line_is_no_missing_number_of_a_sentence(run_command, tmp_path):
    """data-model.md, *Numbers of a sentence*: "the numbers of the whole gold answer (by
    *Number*, found in the whole answer ...) that begin within the sentence"; "a number whose
    meaning depends on the text around the sentence (a marker inside a line ...) is treated as
    in the whole answer". `Open the menu. 2. Click it.` is cut into `Open the menu.`, `2.` and
    `Click it.`; against a context that holds none of their digits and all of their words, none
    is eligible (*Eligible sentence*): `2.` has no number, and its neighbours have no number and
    no name. So `statement_added` does not apply to a question whose unrelated questions have
    only such answers ("Which kinds apply"), and the turns rule gives `other_context`, the
    question chosen with the seed. (In `48f17ee`'s code the `2` of `2.` is a missing number and
    the sentence `2.` is added.)"""
    item, first, unrelated, world = grounded_bad_with_seed(
        tmp_path,
        run_command,
        SENTENCE_SEED,
        ["Open the menu. 2. Click it.", "Open the menu. 2. Click it."],
    )
    assert item["kind"] == "other_context", (
        f"data-model.md, *Numbers of a sentence*: the marker `2.` is no number; got {item}"
    )
    other = chosen(SENTENCE_SEED, first, "other-context", sorted(unrelated))
    assert item["change"] == {
        "question_id": other,
        "article_ids": world.rows[other].article_ids,
    }


def test_beside_a_marker_inside_a_line_the_sentence_with_a_missing_number_is_eligible(
    run_command, tmp_path
):
    """data-model.md, *Numbers of a sentence* and *Eligible sentence*: `Open the menu. 2. Wait
    72 hours.` has one eligible sentence against the same context, the sentence `Wait 72 hours.`
    (position 3 among the sentences of its answer), whose `72` the context lacks; `2.` is not
    eligible, as its `2` is a marker inside a line. With one candidate it is the one added, at
    the subject's one place. Under the seed 4 a choice between the sentences 2 and 3 would fall
    on 2. (In `48f17ee`'s code both are eligible and the sentence `2.` is added.)"""
    item, _, unrelated, world = grounded_bad_with_seed(
        tmp_path, run_command, SENTENCE_SEED, ["Open the menu. 2. Wait 72 hours."]
    )
    assert chosen(SENTENCE_SEED, world.first("pa"), "added-sentence", [2, 3]) == 2
    assert item["kind"] == "statement_added", item
    assert item["change"] == {
        "question_id": unrelated[0],
        "sentence": 3,
        "text": "Wait 72 hours.",
        "place": 1,
    }, "data-model.md, *Numbers of a sentence*: the marker `2.` is no missing number"
    assert item["answer_sha256"] == sha256("Open the editor. Wait 72 hours. Select Publish.")
    assert item["context_sha256"] == sha256(world.context(["kb-001"]))


@pytest.mark.parametrize(
    "answer",
    [
        "1. Open the menu. 2. Click it. 3. Save it.",
        "1. Open the menu.\n2. Click it. 3. Save it.",
        "1. Open it. 2) Click it.\n2. Save it.\n3. Done.",
    ],
    ids=["one-line", "list-1-2-with-a-3-inside", "list-1-2-3-with-a-2-inside"],
)
def test_an_answer_with_a_marker_inside_a_line_has_no_removable_step(run_command, tmp_path, answer):
    """data-model.md, *Removable step*: "a step that is not optional, whose list has at least
    two steps, in a gold answer ... that has no *marker inside a line* (*Number*), anywhere in
    the answer"; *Step line*: "a gold answer that has one has no removable step". So
    `step_removed` does not apply: to `1. Open the menu. 2. Click it. 3. Save it.` on one line;
    to `1. Open the menu.` LF `2. Click it. 3. Save it.`, a line-start list `1.`, `2.` in order,
    whose removal of step 1 would leave `1. Click it. 3. Save it.` ("Marker inside a line": "a
    removal could leave a mark in its numbering"); and to `1. Open it. 2) Click it.` LF `2. Save
    it.` LF `3. Done.`. The markers inside a line are no numbers (*Number*), so `fact_changed`
    does not apply, and `other_answer` is left. (In `48f17ee`'s code the first answer has the
    numbers `2` and `3` and takes `fact_changed`; the second and third lose a step.)"""
    world = world_with(tmp_path, Row(answer, ["kb-001"]))
    build(run_command, world)
    item = world.item(f"{world.first('pa')}/correct/known-bad")
    assert item["kind"] == "other_answer", (
        f"data-model.md, *Removable step*: none with a marker inside a line; got {item}"
    )


@pytest.mark.parametrize(
    ("answer", "expected"),
    [
        (
            "1. Open the menu.\n2. Click it, then save it.",
            {1: "1. Click it, then save it.", 2: "1. Open the menu."},
        ),
        (
            "1. Open it, then click it.\n2. Save it.\n3. Done.",
            {
                1: "1. Save it.\n2. Done.",
                2: "1. Open it, then click it.\n2. Done.",
                3: "1. Open it, then click it.\n2. Save it.",
            },
        ),
    ],
    ids=["line-start-list-1-2", "line-start-list-1-2-3"],
)
def test_the_same_answers_without_a_marker_inside_a_line_have_removable_steps(
    run_command, tmp_path, answer, expected
):
    """data-model.md, *Removable step* and *Numbering of a list*, as T077: the two answers of
    the test above that have more than one step line, written without their markers inside a
    line (`… Click it, then save it.`), are lists numbered in order, and each of their steps is
    removable; the step is chosen with the seed and the later steps are numbered again. (The
    one-line answer has a single step line, so without its markers it has a list of one step,
    which has no removable step as before; it has no counterpart here.)"""
    world = world_with(tmp_path, Row(answer, ["kb-001"]))
    build(run_command, world)
    subject = world.first("pa")
    position = chosen(SEED, subject, "step", sorted(expected))
    item = world.item(f"{subject}/correct/known-bad")
    assert item["kind"] == "step_removed", item
    removed = answer.split("\n")[position - 1]
    assert item["change"] == {"step": position, "number": str(position), "removed": removed}
    assert item["answer_sha256"] == sha256(expected[position])
