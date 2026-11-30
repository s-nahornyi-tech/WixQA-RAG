"""The splitting rule `title-line-pack-v1` (task T011 of specs/005-exp-title-in-passage/tasks.md):
`split_with_title` and `RULES` of `src/wixqa_rag/splitting.py`.

Covers FR-001 and FR-003 of spec.md, and data-model.md, "The splitting rule
`title-line-pack-v1`", consequences 1 to 5:

- an article of one passage is unchanged;
- every later passage is the title, `"\\n"` and the passage of `split` at that place, and the
  number of passages equals that of `split`;
- the title is the first line of passage 0: the first non-empty line after line breaks are
  normalised and the line is stripped, or its first piece when that line is longer than
  `max_chars`;
- a later passage that already starts with the title line gets it again;
- `\\r\\n` and `\\r` are normalised as `line-pack-v1` normalises them;
- an article without a non-empty line gives no passage;
- a later passage has at most 2 × `max_chars` + 1 characters;
- `splitting.RULES` has exactly the keys `line-pack-v1` and `title-line-pack-v1`, mapped to
  `split` and `split_with_title`, and the default `max_chars` is 2000 (contracts/cli.md,
  "Python names");
- FR-003: the output of `split` stays what it was before this feature, pinned here on the
  inputs of these tests and on the awkward texts of spec 1's pinned tests
  (tests/unit/test_splitting.py, which stays unchanged and keeps pinning `line-pack-v1` step
  by step).

The expected passages are worked out by hand from the rule; a small `max_chars` keeps them
short enough to check by eye. The outputs of `split` written here were read from `split` of
`line-pack-v1` before any code of spec 5 existed.

What fails before spec 5 is implemented: `splitting.split_with_title` and `splitting.RULES` do
not exist. The tests that pin `split` alone pass today and are kept because FR-003 requires
that this stays so.
"""

import hashlib
import importlib
import json

import pytest
from test_splitting import AWKWARD_TEXTS


def module():
    return importlib.import_module("wixqa_rag.splitting")


def split(contents: str, *arguments, **options) -> list[str]:
    return module().split(contents, *arguments, **options)


def split_with_title(contents: str, *arguments, **options) -> list[str]:
    """Call the rule of spec 5; it fails while the function does not exist (plan.md)."""
    function = getattr(module(), "split_with_title", None)
    if function is None:
        pytest.fail("splitting.split_with_title does not exist yet (FR-001)")
    return function(contents, *arguments, **options)


# Fixed inputs: name -> (contents, max_chars, passages of `line-pack-v1`, passages of
# `title-line-pack-v1`).
PINNED = {
    "one passage": ("Title\nBody line", 2000, ["Title\nBody line"], ["Title\nBody line"]),
    "four passages of one line each": (
        "Title\nalpha beta\ngamma delta\nepsilon",
        12,
        ["Title", "alpha beta", "gamma delta", "epsilon"],
        ["Title", "Title\nalpha beta", "Title\ngamma delta", "Title\nepsilon"],
    ),
    "a passage 0 of two lines": (
        "Title\nshort\nthird line",
        12,
        ["Title\nshort", "third line"],
        ["Title\nshort", "Title\nthird line"],
    ),
    "a first line longer than max_chars": (
        "abcdefghij klm\nxyz",
        10,
        ["abcdefghij", "klm\nxyz"],
        ["abcdefghij", "abcdefghij\nklm\nxyz"],
    ),
    "a later passage that starts with the title line": (
        "Title\nTitle\nbody",
        8,
        ["Title", "Title", "body"],
        ["Title", "Title\nTitle", "Title\nbody"],
    ),
    "CR LF and CR": (
        "Title\r\nalpha\rbeta",
        6,
        ["Title", "alpha", "beta"],
        ["Title", "Title\nalpha", "Title\nbeta"],
    ),
    "a stripped title after empty lines": (
        "\n  \r\n  Title  \n\nalpha beta gamma\n",
        12,
        ["Title", "alpha beta", "gamma"],
        ["Title", "Title\nalpha beta", "Title\ngamma"],
    ),
    "no non-empty line": ("  \n\t\r\n", 2000, [], []),
    "empty": ("", 2000, [], []),
}


@pytest.mark.parametrize("name", PINNED)
def test_the_output_of_line_pack_v1_on_the_fixed_inputs_is_unchanged(name):
    """FR-003: "the output of `line-pack-v1` MUST NOT change"; data-model.md, consequence 5."""
    contents, max_chars, plain, _ = PINNED[name]
    assert split(contents, max_chars) == plain


@pytest.mark.parametrize("name", PINNED)
def test_the_output_of_title_line_pack_v1_is_pinned_on_the_fixed_inputs(name):
    """FR-001 and FR-003: the passages of `title-line-pack-v1`, worked out by hand."""
    contents, max_chars, _, titled = PINNED[name]
    assert split_with_title(contents, max_chars) == titled


def test_an_article_of_one_passage_is_unchanged():
    """data-model.md: "`passage_no` 0: *p₀*, unchanged"; spec.md, "Edge Cases": "It has only its
    first passage, which already starts with its title; its passage is the same in both
    indexes"."""
    contents = "Delete a site\nOpen the list of your sites and select Move to Trash."
    assert split_with_title(contents) == split(contents) == [contents]


def test_the_title_is_put_before_every_later_passage_with_one_line_feed():
    """FR-001: "every later passage is the article's title, one line feed, and the text that
    `line-pack-v1` gives at that place"; the first passage stays as it is."""
    contents = "Set up a store\n" + "\n".join(f"Step {n}. " + "word " * 30 for n in range(1, 9))
    plain = split(contents, 200)
    assert len(plain) > 2
    titled = split_with_title(contents, 200)
    assert titled[0] == plain[0]
    assert titled[1:] == [f"Set up a store\n{text}" for text in plain[1:]]


def test_a_first_line_longer_than_max_chars_gives_its_first_piece_as_the_title():
    """FR-001: the title is "its first piece when that line is longer than `max_chars`"; the
    first piece is passage 0 by itself (spec 1, research.md, section 12, step 3)."""
    contents = "alpha beta gamma delta\nlast line"
    plain = split(contents, 11)
    assert plain == ["alpha beta", "gamma delta", "last line"]
    assert split_with_title(contents, 11) == [
        "alpha beta",
        "alpha beta\ngamma delta",
        "alpha beta\nlast line",
    ]


def test_a_later_passage_that_starts_with_the_title_line_gets_it_again():
    """data-model.md, consequence 4; spec.md, "Edge Cases": "The title is still put before
    it; the rule does not look at the text"."""
    titled = split_with_title("Title\nTitle\nbody", 8)
    assert titled[1] == "Title\nTitle"
    assert titled[1].count("Title") == 2


@pytest.mark.parametrize("break_", ["\n", "\r\n", "\r"], ids=["LF", "CR LF", "CR"])
def test_every_kind_of_line_break_gives_the_same_passages(break_):
    """FR-001: "the first non-empty line of `contents` after line breaks are normalised":
    the passages do not depend on the kind of line break."""
    contents = break_.join(["Title", "alpha", "beta"])
    assert split_with_title(contents, 6) == ["Title", "Title\nalpha", "Title\nbeta"]


@pytest.mark.parametrize("contents", ["", "\n", "  \n\t\r\n \r"], ids=["empty", "LF", "spaces"])
def test_an_article_without_a_non_empty_line_gives_no_passage(contents):
    """FR-001: "An article without a passage under `line-pack-v1` has none under this rule"."""
    assert split(contents) == []
    assert split_with_title(contents) == []


@pytest.mark.parametrize("contents", AWKWARD_TEXTS, ids=range(len(AWKWARD_TEXTS)))
@pytest.mark.parametrize("max_chars", [2000, 64, 7])
def test_the_passages_are_those_of_line_pack_v1_led_by_the_title(contents, max_chars):
    """data-model.md, consequences 1 to 3, on the awkward texts of spec 1: the same number of
    passages; passage 0 unchanged; every later one the title, a line feed and the passage of
    `split`; the title the first line of passage 0, at most `max_chars` characters; every
    passage starts with the title and has at most 2 × `max_chars` + 1 characters."""
    plain = split(contents, max_chars)
    titled = split_with_title(contents, max_chars)
    assert len(titled) == len(plain)
    title = plain[0].split("\n", 1)[0]
    assert 0 < len(title) <= max_chars
    assert titled[0] == plain[0]
    assert titled[1:] == [f"{title}\n{text}" for text in plain[1:]]
    for text in titled:
        assert text.startswith(title)
        assert len(text) <= 2 * max_chars + 1


def test_the_default_max_chars_is_2000():
    """contracts/cli.md, "Python names": `split_with_title(contents, max_chars=MAX_CHARS)`;
    the parameter is 2000 for both rules."""
    contents = "Title\n" + "x" * 1994 + "\n" + "y" * 10
    assert module().MAX_CHARS == 2000
    assert split(contents) == ["Title\n" + "x" * 1994, "y" * 10]
    assert split_with_title(contents) == split_with_title(contents, 2000)
    assert split_with_title(contents) == ["Title\n" + "x" * 1994, "Title\n" + "y" * 10]


def test_the_rules_are_exactly_the_two_and_name_their_functions():
    """contracts/cli.md, "Python names": `splitting.RULES`, rule name -> function of
    `(contents, max_chars)`; exactly `line-pack-v1` and `title-line-pack-v1`. `RULE` stays the
    default rule (research.md, section 1)."""
    splitting = module()
    rules = getattr(splitting, "RULES", None)
    if rules is None:
        pytest.fail("splitting.RULES does not exist yet (contracts/cli.md)")
    assert set(rules) == {"line-pack-v1", "title-line-pack-v1"}
    assert rules["line-pack-v1"] is splitting.split
    assert rules["title-line-pack-v1"] is splitting.split_with_title
    assert splitting.RULE == "line-pack-v1"
    assert rules["title-line-pack-v1"]("Title\nTitle\nbody", 8) == split_with_title(
        "Title\nTitle\nbody", 8
    )


# The SHA-256 of the JSON text of `[[split(text, m) for m in (2000, 64, 7)] for text in
# AWKWARD_TEXTS]`, taken from `line-pack-v1` before any code of spec 5 existed.
AWKWARD_FINGERPRINT = "1b46bd409dc820995bdbeba9c5ce37c2421cb69b843c3dac162a57d85cfd005c"


def test_the_output_of_line_pack_v1_on_the_awkward_texts_of_spec_1_is_unchanged():
    """FR-003: the output of `line-pack-v1` on the inputs of spec 1's pinned tests is the
    output it gave before spec 5, passage for passage."""
    found = [[split(text, max_chars) for max_chars in (2000, 64, 7)] for text in AWKWARD_TEXTS]
    assert hashlib.sha256(json.dumps(found).encode()).hexdigest() == AWKWARD_FINGERPRINT
