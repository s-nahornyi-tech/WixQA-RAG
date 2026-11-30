"""The summary of a depth check (task T028 of specs/006-exp-hybrid-search/tasks.md):
`depth.summary_of` of `src/wixqa_rag/depth.py`, on entries written by hand.

Covers:

- spec.md, FR-023: for each *N* of 20, 50 and 100, and for all, single-article and
  multi-article questions, each with the number of questions it is computed on: the questions
  whose gold articles are all within the first *N* places of the dense list, of the keyword
  list, of either list (each gold article within the first *N* places of at least one), of
  both lists; the number of gold articles that reach the first five places of the fused list,
  of the number of gold articles; the number of questions whose gold articles all reach them;
  and the questions whose gold articles are all within the first five places of the dense
  list;
- FR-022: a place beyond 200 is `null` ("beyond the maximum"); `has_stem`; the fused place for
  each *N*, or `null` ("not in it");
- the edge case "the embedding of a question fails" in the depth check: the question is
  counted apart, as left out, and the summary is computed on the others;
- data-model.md, "`summary.json`": the breakdowns `all`, `single`, `multi` (constitution,
  Principle VIII); the fields `questions`, `left_out`, `dense_first_5_all_found`,
  `by_candidates` with `"20"`, `"50"`, `"100"` and in each `all_in_dense`, `all_in_keyword`,
  `all_in_either`, `all_in_both`, `gold_in_fused_first_5`, `gold_articles`,
  `all_in_fused_first_5`; `gold_without_stem`; "each count is a whole number"; the
  denominator is the `questions` of the breakdown;
- data-model.md, "`places.jsonl`": the form of an entry, which these tests write by hand.

**Readings these tests rest on.** `summary_of(entries)` takes the entries as the dictionaries
of `places.jsonl` and returns the summary as `summary.json` holds it, with the breakdowns as
its keys `all`, `single` and `multi`. "Within the first *N* places" is a place of at most *N*;
"reaches the first five places" is a fused place of at most 5. A question is single-article
when its entry lists one gold article.

**Not tested here, a gap of the documents.** data-model.md says "a share is written next to
[each count] as a number of 4 decimals", but names no field for a share; only the counts and
the denominators are checked. The places of one entry ("places of articles with several
passages", tasks.md, T028) are made by a function that no contract names; the rule "the place
of an article is the smallest place of its passages" is tested on `hybrid.article_place`
(tests/unit/test_hybrid_fuse.py) and on the example by AC-010.

The tests fail while `src/wixqa_rag/depth.py` does not exist.
"""

import copy
import importlib

import pytest

CANDIDATES = ("20", "50", "100")
COUNTS = (
    "all_in_dense",
    "all_in_keyword",
    "all_in_either",
    "all_in_both",
    "gold_in_fused_first_5",
    "gold_articles",
    "all_in_fused_first_5",
)


def depth():
    return importlib.import_module("wixqa_rag.depth")


def gold(article, dense, keyword, has_stem, fused):
    return {
        "article_id": article,
        "dense_place": dense,
        "keyword_place": keyword,
        "has_stem": has_stem,
        "fused_place": dict(zip(CANDIDATES, fused, strict=True)),
    }


def listed(question, *golds):
    return {
        "question_id": question,
        "status": "listed",
        "reason": None,
        "gold": list(golds),
        "tokens": 10,
    }


def left_out(question, *articles):
    return {
        "question_id": question,
        "status": "left_out",
        "reason": "the embedding of the question failed for good",
        "gold": [
            {
                "article_id": article,
                "dense_place": None,
                "keyword_place": None,
                "has_stem": None,
                "fused_place": dict.fromkeys(CANDIDATES),
            }
            for article in articles
        ],
        "tokens": 0,
    }


# Five questions written by hand; every number below is worked out in the comments of the
# tests.
ENTRIES = [
    # Single-article: dense 3, absent from the keyword list (no stem).
    listed("q-001", gold("a", 3, None, False, (3, 3, 3))),
    # Single-article: dense 30, keyword 7.
    listed("q-002", gold("b", 30, 7, True, (4, 6, 6))),
    # Multi-article: c first in both; d beyond 200 in the dense list, keyword 60.
    listed(
        "q-003",
        gold("c", 1, 1, True, (1, 1, 1)),
        gold("d", None, 60, True, (None, None, 9)),
    ),
    # Multi-article: e dense 2, keyword 15; f dense 5, keyword 90.
    listed(
        "q-004",
        gold("e", 2, 15, True, (2, 2, 2)),
        gold("f", 5, 90, True, (5, 5, 6)),
    ),
    # Single-article, left out: its embedding failed.
    left_out("q-005", "g"),
]

# (all_in_dense, all_in_keyword, all_in_either, all_in_both, gold_in_fused_first_5,
# gold_articles, all_in_fused_first_5), by breakdown and N.
EXPECTED = {
    "all": {
        # 20: dense q1 q4; keyword q2; either q1 q2 q4; both none; fused a b c e f of 6; q1 q2 q4
        "20": (2, 1, 3, 0, 5, 6, 3),
        # 50: dense q1 q2 q4; keyword q2; either q1 q2 q4; both q2; fused a c e f; q1 q4
        "50": (3, 1, 3, 1, 4, 6, 2),
        # 100: dense q1 q2 q4; keyword q2 q3 q4; either all; both q2 q4; fused a c e; q1
        "100": (3, 3, 4, 2, 3, 6, 1),
    },
    "single": {
        "20": (1, 1, 2, 0, 2, 2, 2),
        "50": (2, 1, 2, 1, 1, 2, 1),
        "100": (2, 1, 2, 1, 1, 2, 1),
    },
    "multi": {
        "20": (1, 0, 1, 0, 3, 4, 1),
        "50": (1, 0, 1, 0, 3, 4, 1),
        "100": (1, 2, 2, 1, 2, 4, 0),
    },
}
QUESTIONS = {"all": (4, 1), "single": (2, 1), "multi": (2, 0)}
DENSE_FIRST_5 = {"all": 2, "single": 1, "multi": 1}
WITHOUT_STEM = {"all": 1, "single": 1, "multi": 0}


def summary():
    return depth().summary_of(copy.deepcopy(ENTRIES))


@pytest.mark.parametrize("breakdown", ["all", "single", "multi"])
def test_the_questions_and_the_left_out_of_each_breakdown(breakdown):
    """FR-023 and the edge case of a failed embedding: the summary is computed on the listed
    questions; the left-out questions are counted apart. q-005 has one gold article, so it is
    single-article."""
    found = summary()[breakdown]
    assert (found["questions"], found["left_out"]) == QUESTIONS[breakdown]


@pytest.mark.parametrize("breakdown", ["all", "single", "multi"])
def test_the_questions_with_every_gold_article_in_the_dense_first_5(breakdown):
    """FR-023: `dense_first_5_all_found`: q-001 (3) and q-004 (2 and 5); q-002 (30) and
    q-003 (beyond 200) not."""
    assert summary()[breakdown]["dense_first_5_all_found"] == DENSE_FIRST_5[breakdown]


@pytest.mark.parametrize("breakdown", ["all", "single", "multi"])
@pytest.mark.parametrize("n", CANDIDATES)
def test_the_counts_by_number_of_candidates(breakdown, n):
    """FR-023; data-model.md, `by_candidates`. A place of `null` is beyond 200, never within
    the first N; a fused place of `null` is not in the fused list."""
    found = summary()[breakdown]["by_candidates"][n]
    assert tuple(found[field] for field in COUNTS) == EXPECTED[breakdown][n], (
        f"{breakdown}, N = {n}: {dict(zip(COUNTS, EXPECTED[breakdown][n], strict=True))}"
    )


@pytest.mark.parametrize("breakdown", ["all", "single", "multi"])
def test_the_gold_articles_without_a_stem(breakdown):
    """FR-022, `has_stem`; data-model.md, `gold_without_stem`: a of q-001; the left-out
    question, whose `has_stem` is `null`, is not counted."""
    assert summary()[breakdown]["gold_without_stem"] == WITHOUT_STEM[breakdown]


def test_the_breakdowns_and_the_numbers_of_candidates_are_keys_of_the_summary():
    found = summary()
    for breakdown in ("all", "single", "multi"):
        assert sorted(found[breakdown]["by_candidates"]) == sorted(CANDIDATES)


def test_every_count_is_a_whole_number():
    """data-model.md: "Each count is a whole number"."""
    found = summary()
    for breakdown in ("all", "single", "multi"):
        for field in ("questions", "left_out", "dense_first_5_all_found", "gold_without_stem"):
            assert type(found[breakdown][field]) is int, (breakdown, field)
        for n in CANDIDATES:
            for field in COUNTS:
                assert type(found[breakdown]["by_candidates"][n][field]) is int, (n, field)


def test_the_breakdowns_add_up_to_all_questions():
    """Constitution, Principle VIII: every question is single-article or multi-article."""
    found = summary()
    for field in ("questions", "left_out", "dense_first_5_all_found", "gold_without_stem"):
        assert found["all"][field] == found["single"][field] + found["multi"][field], field
    for n in CANDIDATES:
        for field in COUNTS:
            assert found["all"]["by_candidates"][n][field] == (
                found["single"]["by_candidates"][n][field]
                + found["multi"]["by_candidates"][n][field]
            ), (n, field)


def test_a_place_of_exactly_n_is_within_the_first_n_places():
    """FR-023, "within the first *N* places": place 20 is within the first 20, place 50
    within the first 50; a fused place of 5 reaches the first five."""
    entries = [listed("q-001", gold("a", 20, 50, True, (5, 5, 5)))]
    found = depth().summary_of(entries)["all"]
    assert found["by_candidates"]["20"]["all_in_dense"] == 1
    assert found["by_candidates"]["20"]["all_in_keyword"] == 0
    assert found["by_candidates"]["50"]["all_in_keyword"] == 1
    assert found["by_candidates"]["50"]["all_in_both"] == 1
    assert found["by_candidates"]["20"]["gold_in_fused_first_5"] == 1
    assert found["dense_first_5_all_found"] == 0


def test_the_summary_is_the_same_when_computed_again():
    """FR-024: "The summary MUST be recomputable from the entries and give the same
    numbers"."""
    assert summary() == summary()


def test_a_summary_with_only_left_out_questions_counts_them():
    """The edge case of a failed embedding, for every question: no listed question; the
    counts are 0 and the left-out question is counted."""
    found = depth().summary_of([left_out("q-005", "g")])["all"]
    assert (found["questions"], found["left_out"]) == (0, 1)
    assert found["by_candidates"]["20"]["gold_articles"] == 0
