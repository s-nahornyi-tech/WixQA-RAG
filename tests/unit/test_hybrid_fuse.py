"""Fusion of the recipe `hybrid-rrf-v1` (task T008 of specs/006-exp-hybrid-search/tasks.md):
`hybrid.fuse` and `hybrid.article_place` of `src/wixqa_rag/hybrid.py`.

Covers:

- spec.md, FR-002, step 3: each passage in either list scores the sum, over the lists it is
  in, of 1 / (60 + its place), the first place being 1; "the scores are computed exactly, as
  fractions";
- FR-002, step 4: highest score first; of equal scores, the better dense place first, and a
  passage of the dense list before one that is not; then the better keyword place; "no two
  different passages remain equal";
- the edge case "two passages have the same fused score", with the ties of the example
  (tasks.md, T008: `hxa-001`, `hx-002` before `hx-004`; `hxb-001`, `hx-004` before `hx-005`);
- the edge case "a question ... of words found in no passage": an empty keyword list gives the
  dense order;
- the table of the example, "Acceptance Checks": the fused lists of `hxb-002` and `hxa-004`;
- data-model.md, "The recipe `hybrid-rrf-v1`": the constants `METHOD`,
  `TEXT_SEARCH_CONFIGURATION`, `CONSTANT`; `fuse(dense, keyword)` on two lists of
  `(article_id, passage_no)` returns the fused list of `Fused(article_id, passage_no,
  dense_place, keyword_place, score)`, `score` a `Fraction`; plan.md, "Constraints":
  `hybrid.py` imports neither the store nor a provider;
- contracts/records.md, "Python names": `article_place(items, article_id)` is "the smallest
  place of a passage of the article in a list of items, or `None`"; spec.md, edge case "a
  gold article has several passages": "its place in a list is the place of its best passage".

**Readings these tests rest on.** The fields of `Fused` are read as attributes by the names of
data-model.md. The items of `article_place` are read as a list of `(article_id, passage_no)`
in their order, the form that `fuse` takes; places count from 1, as everywhere in FR-002.

The keyword lists of the example questions other than `hxb-002` and `hxa-004` are those that
task T007 found on PostgreSQL 16.2 for the six passages of the example; here they are only
input to a pure function, so these tests do not depend on a database. Every expected score is
worked out by hand as a fraction in the comments.

The tests fail while `src/wixqa_rag/hybrid.py` does not exist.
"""

import importlib
import subprocess
import sys
from fractions import Fraction

import pytest


def hybrid():
    """Import the module; it fails while `src/wixqa_rag/hybrid.py` does not exist."""
    return importlib.import_module("wixqa_rag.hybrid")


def p(article: str, number: int = 0) -> tuple[str, int]:
    return (article, number)


def as_rows(fused) -> list[tuple]:
    return [
        (item.article_id, item.passage_no, item.dense_place, item.keyword_place, item.score)
        for item in fused
    ]


def order(fused) -> list[str]:
    return [item.article_id for item in fused]


def f(numerator: int, denominator: int) -> Fraction:
    return Fraction(numerator, denominator)


# The dense lists of the example (spec.md, "Acceptance Checks": the three nearest passages of
# spec 3's table, then the other three by article id) and the keyword lists of task T007.
EXAMPLE = {
    "hxa-001": (
        ["hx-001", "hx-002", "hx-003", "hx-004", "hx-005", "hx-006"],
        ["hx-001", "hx-004", "hx-005", "hx-002", "hx-006", "hx-003"],
    ),
    "hxb-001": (
        ["hx-004", "hx-005", "hx-001", "hx-002", "hx-003", "hx-006"],
        ["hx-005", "hx-004", "hx-001", "hx-002", "hx-003", "hx-006"],
    ),
    "hxb-002": (
        ["hx-003", "hx-002", "hx-001", "hx-004", "hx-005", "hx-006"],
        ["hx-006", "hx-002"],
    ),
    "hxa-004": (
        ["hx-002", "hx-003", "hx-005", "hx-001", "hx-004", "hx-006"],
        ["hx-004", "hx-003", "hx-002"],
    ),
}


def fuse_example(question: str):
    dense, keyword = EXAMPLE[question]
    return hybrid().fuse([p(a) for a in dense], [p(a) for a in keyword])


# --- The constants -----------------------------------------------------------------------------


def test_the_constants_of_the_recipe():
    """data-model.md, "The recipe `hybrid-rrf-v1`": `METHOD` `"hybrid-rrf-v1"`,
    `TEXT_SEARCH_CONFIGURATION` `"english"`, `CONSTANT` 60 (FR-002, steps 2 and 3)."""
    module = hybrid()
    assert module.METHOD == "hybrid-rrf-v1"
    assert module.TEXT_SEARCH_CONFIGURATION == "english"
    assert module.CONSTANT == 60 and type(module.CONSTANT) is int


def test_the_module_imports_neither_the_store_nor_a_provider():
    """plan.md, "Constraints": "`hybrid.py` ... import neither the store nor a provider";
    data-model.md: "no file, store or provider access". Checked in a fresh interpreter."""
    code = (
        "import sys, wixqa_rag.hybrid; "
        "print(','.join(sorted(name for name in ('wixqa_rag.store', 'wixqa_rag.providers',"
        " 'wixqa_rag.embedding', 'psycopg', 'openai') if name in sys.modules)))"
    )
    completed = subprocess.run(
        [sys.executable, "-c", code], capture_output=True, text=True, check=False
    )
    assert completed.returncode == 0, completed.stderr
    assert completed.stdout.strip() == "", (
        f"importing wixqa_rag.hybrid loaded {completed.stdout.strip()}"
    )


# --- Step 3: the scores -------------------------------------------------------------------------


def test_a_score_is_the_sum_of_1_over_60_plus_the_place_as_an_exact_fraction():
    """FR-002, step 3. hxb-002: `hx-002` is second in both lists: 1/62 + 1/62 = 1/31;
    `hx-006` is sixth in the dense list and first in the keyword list: 1/66 + 1/61 =
    127/4026; `hx-003` is first in the dense list only: 1/61."""
    scores = {item.article_id: item.score for item in fuse_example("hxb-002")}
    assert scores["hx-002"] == f(1, 31)
    assert scores["hx-006"] == f(127, 4026)
    assert scores["hx-003"] == f(1, 61)
    assert scores["hx-001"] == f(1, 63)
    assert scores["hx-004"] == f(1, 64)
    assert scores["hx-005"] == f(1, 65)


def test_every_score_is_a_fraction_and_not_a_floating_point_number():
    """FR-002, step 3: "computed exactly, as fractions"; data-model.md: `score` a
    `Fraction`."""
    for question in EXAMPLE:
        for item in fuse_example(question):
            assert type(item.score) is Fraction, (question, item)


def test_the_places_of_a_fused_passage_are_its_places_in_the_two_lists():
    """data-model.md: each fused passage carries `dense_place` and `keyword_place`, whole
    numbers from 1, or `None` when it is not in that list."""
    rows = as_rows(fuse_example("hxb-002"))
    assert rows == [
        ("hx-002", 0, 2, 2, f(1, 31)),
        ("hx-006", 0, 6, 1, f(127, 4026)),
        ("hx-003", 0, 1, None, f(1, 61)),
        ("hx-001", 0, 3, None, f(1, 63)),
        ("hx-004", 0, 4, None, f(1, 64)),
        ("hx-005", 0, 5, None, f(1, 65)),
    ]


def test_each_passage_of_either_list_stands_once_in_the_fused_list():
    """FR-002, step 3: "each passage in either list gets the score"; a passage in both lists
    is one passage, with one score."""
    dense = [p("a"), p("b"), p("c")]
    keyword = [p("c"), p("d")]
    fused = hybrid().fuse(dense, keyword)
    assert sorted((item.article_id, item.passage_no) for item in fused) == [
        p("a"),
        p("b"),
        p("c"),
        p("d"),
    ]


def test_two_passages_of_one_article_are_two_passages():
    """A passage is a pair of article id and passage number (spec.md, FR-005): two passages
    of one article are fused apart. dense: (a, 0), (a, 1); keyword: (a, 1). (a, 1) scores
    1/62 + 1/61 = 123/3782, above (a, 0) at 1/61."""
    fused = hybrid().fuse([p("a", 0), p("a", 1)], [p("a", 1)])
    assert as_rows(fused) == [
        ("a", 1, 2, 1, f(1, 62) + f(1, 61)),
        ("a", 0, 1, None, f(1, 61)),
    ]


def test_two_empty_lists_give_an_empty_fused_list():
    assert list(hybrid().fuse([], [])) == []


# --- Step 4: the order --------------------------------------------------------------------------


def test_the_fused_list_is_ordered_by_score_highest_first():
    """FR-002, step 4. hxa-004: `hx-002` 1/61 + 1/63 = 124/3843, `hx-003` 1/62 + 1/62 =
    1/31, `hx-004` 1/65 + 1/61 = 126/3965, `hx-005` 1/63, `hx-001` 1/64, `hx-006` 1/66."""
    rows = as_rows(fuse_example("hxa-004"))
    assert rows == [
        ("hx-002", 0, 1, 3, f(124, 3843)),
        ("hx-003", 0, 2, 2, f(1, 31)),
        ("hx-004", 0, 5, 1, f(126, 3965)),
        ("hx-005", 0, 3, None, f(1, 63)),
        ("hx-001", 0, 4, None, f(1, 64)),
        ("hx-006", 0, 6, None, f(1, 66)),
    ]
    scores = [row[-1] for row in rows]
    assert scores == sorted(scores, reverse=True)


def test_equal_scores_by_the_better_dense_place_hxa_001():
    """Edge case "two passages have the same fused score"; tasks.md, T008: in `hxa-001`,
    `hx-002` (dense 2, keyword 4: 1/62 + 1/64) and `hx-004` (dense 4, keyword 2: 1/64 +
    1/62) score 63/1984 each; `hx-002` comes first, by its better dense place."""
    rows = as_rows(fuse_example("hxa-001"))
    assert rows[:3] == [
        ("hx-001", 0, 1, 1, f(2, 61)),
        ("hx-002", 0, 2, 4, f(63, 1984)),
        ("hx-004", 0, 4, 2, f(63, 1984)),
    ]
    assert f(1, 62) + f(1, 64) == f(1, 64) + f(1, 62) == f(63, 1984)


def test_equal_scores_by_the_better_dense_place_hxb_001():
    """tasks.md, T008: in `hxb-001`, `hx-004` (dense 1, keyword 2) and `hx-005` (dense 2,
    keyword 1) score 1/61 + 1/62 = 123/3782 each; `hx-004` comes first."""
    rows = as_rows(fuse_example("hxb-001"))
    assert rows[:2] == [
        ("hx-004", 0, 1, 2, f(123, 3782)),
        ("hx-005", 0, 2, 1, f(123, 3782)),
    ]


def test_the_whole_fused_list_of_hxa_001():
    """FR-002, steps 3 and 4, on all six passages of `hxa-001`: after the tie above,
    `hx-005` (dense 5, keyword 3) 1/65 + 1/63 = 128/4095, `hx-003` (dense 3, keyword 6)
    1/63 + 1/66 = 43/1386, `hx-006` (dense 6, keyword 5) 1/66 + 1/65 = 131/4290."""
    assert order(fuse_example("hxa-001")) == [
        "hx-001",
        "hx-002",
        "hx-004",
        "hx-005",
        "hx-003",
        "hx-006",
    ]
    scores = [item.score for item in fuse_example("hxa-001")]
    assert scores[3:] == [f(128, 4095), f(43, 1386), f(131, 4290)]


def test_a_passage_of_the_dense_list_comes_before_one_of_equal_score_that_is_not_in_it():
    """FR-002, step 4: "a passage that is in the dense list comes before one that is not".
    dense: a, b, c; keyword: x, y, z. a and x score 1/61, b and y 1/62, c and z 1/63; each
    dense passage comes before the keyword passage of its score."""
    dense = [p("a"), p("b"), p("c")]
    keyword = [p("x"), p("y"), p("z")]
    fused = hybrid().fuse(dense, keyword)
    assert order(fused) == ["a", "x", "b", "y", "c", "z"]
    assert [item.score for item in fused] == [f(1, 61), f(1, 61), f(1, 62), f(1, 62)] + [
        f(1, 63),
        f(1, 63),
    ]
    assert [(item.dense_place, item.keyword_place) for item in fused] == [
        (1, None),
        (None, 1),
        (2, None),
        (None, 2),
        (3, None),
        (None, 3),
    ]


def test_the_dense_list_decides_a_tie_before_the_keyword_list():
    """FR-002, step 4: the dense place decides first. dense: a, b; keyword: b, a. Both score
    1/61 + 1/62; a is first, by its dense place 1. With the lists the other way round, b is
    first: the two arguments are not interchangeable."""
    module = hybrid()
    assert order(module.fuse([p("a"), p("b")], [p("b"), p("a")])) == ["a", "b"]
    assert order(module.fuse([p("b"), p("a")], [p("a"), p("b")])) == ["b", "a"]


def test_two_passages_outside_the_dense_list_are_ordered_by_their_keyword_place():
    """FR-002, step 4: "of passages still equal, the one with the better place in the keyword
    list comes first". dense: a; keyword: b, c, a. a scores 1/61 + 1/63; b 1/61 and c 1/62;
    b comes before c."""
    fused = hybrid().fuse([p("a")], [p("b"), p("c"), p("a")])
    assert as_rows(fused) == [
        ("a", 0, 1, 3, f(1, 61) + f(1, 63)),
        ("b", 0, None, 1, f(1, 61)),
        ("c", 0, None, 2, f(1, 62)),
    ]


def test_an_empty_keyword_list_gives_the_dense_order():
    """spec.md, User Story 1, scenario 3, and the edge case of a question of stop words:
    "its keyword list is empty, and its fused list is its dense list in the same order"."""
    dense = [p(a) for a in EXAMPLE["hxb-002"][0]]
    fused = hybrid().fuse(dense, [])
    assert [(item.article_id, item.passage_no) for item in fused] == dense
    assert [item.score for item in fused] == [f(1, 60 + place) for place in range(1, 7)]
    assert all(item.keyword_place is None for item in fused)
    assert [item.dense_place for item in fused] == list(range(1, 7))


def test_no_two_different_passages_remain_equal():
    """FR-002, step 4: "No two different passages remain equal after these two rules": the
    key (score, dense place, keyword place) differs for every pair of the fused list."""
    for question in EXAMPLE:
        keys = [
            (item.score, item.dense_place, item.keyword_place) for item in fuse_example(question)
        ]
        assert len(set(keys)) == len(keys), question


# --- The table of the example -------------------------------------------------------------------


def test_the_generation_list_of_hxb_002_at_k_3():
    """spec.md, "Acceptance Checks", the table: `hx-002`, `hx-006`, `hx-003`."""
    assert order(fuse_example("hxb-002"))[:3] == ["hx-002", "hx-006", "hx-003"]


def test_the_generation_list_of_hxa_004_at_k_3():
    """spec.md, the table: `hx-002`, `hx-003` and `hx-004`, each above `hx-005` (1/63)."""
    fused = fuse_example("hxa-004")
    assert sorted(order(fused)[:3]) == ["hx-002", "hx-003", "hx-004"]
    assert all(item.score >= f(1, 65) + f(1, 63) for item in fused[:3])


@pytest.mark.parametrize(
    "keyword",
    [
        ["hx-002", "hx-003", "hx-004"],
        ["hx-002", "hx-004", "hx-003"],
        ["hx-003", "hx-002", "hx-004"],
        ["hx-003", "hx-004", "hx-002"],
        ["hx-004", "hx-002", "hx-003"],
        ["hx-004", "hx-003", "hx-002"],
    ],
)
def test_the_three_gold_articles_of_hxa_004_lead_in_any_keyword_order(keyword):
    """spec.md, the table: "in an order that depends on the keyword list"."""
    dense = [p(a) for a in EXAMPLE["hxa-004"][0]]
    fused = hybrid().fuse(dense, [p(a) for a in keyword])
    assert sorted(order(fused)[:3]) == ["hx-002", "hx-003", "hx-004"]
    assert order(fused)[3:5] == ["hx-005", "hx-001"]


# --- article_place ------------------------------------------------------------------------------


def test_the_place_of_an_article_is_the_smallest_place_of_its_passages():
    """contracts/records.md, "Python names"; spec.md, edge case "a gold article has several
    passages": its place is that of its best passage."""
    items = [p("b", 0), p("a", 2), p("c", 0), p("a", 0), p("a", 1)]
    module = hybrid()
    assert module.article_place(items, "a") == 2
    assert module.article_place(items, "b") == 1
    assert module.article_place(items, "c") == 3


def test_an_article_without_a_passage_in_the_list_has_no_place():
    module = hybrid()
    assert module.article_place([p("a"), p("b")], "z") is None
    assert module.article_place([], "a") is None
