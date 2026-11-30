"""The places and the summary of a depth check (task T028 of
specs/006-exp-hybrid-search/tasks.md): `depth.entry_of` and `depth.summary_of` of
`src/wixqa_rag/depth.py`, on lists and entries written by hand.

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

- contracts/records.md, "Python names": `depth.entry_of(question_id, gold, dense, keyword,
  has_stem)` makes the line of `places.jsonl` of one listed question from its gold article
  ids, its two lists to 200 places as `(article_id, passage_no)` and a mapping of `has_stem`;
  the place of an article is that of its best passage (spec.md, edge case "a gold article has
  several passages"); a gold article without a passage in a list has the place `null`
  ("beyond 200"); the fused place for each *N* is its place in the fused list of the first
  *N* places of each list, or `null`;
- data-model.md, "`summary.json`", as amended on 2026-11-30: next to each count `<name>`
  stands `<name>_share`, the count divided by the `questions` of the breakdown, or, for
  `gold_in_fused_first_5`, by `gold_articles`; computed exactly as a fraction and written once
  as a floating-point number; `null` when the denominator is 0;
- the same paragraph as amended again on 2026-11-30 after the code review of `f9cd878` (tasks.md,
  T057): `gold_without_stem_share` is `gold_without_stem` divided by the number of gold
  articles of the listed questions of the breakdown, the `gold_articles` of each *N*, so that
  no share is above 1, and `null` when that number is 0; `questions`, `left_out` and
  `gold_articles` have no share.

**Readings these tests rest on.** `summary_of(entries)` takes the entries as the dictionaries
of `places.jsonl` and returns the summary as `summary.json` holds it, with the breakdowns as
its keys `all`, `single` and `multi`. "Within the first *N* places" is a place of at most *N*;
"reaches the first five places" is a fused place of at most 5. A question is single-article
when its entry lists one gold article. The shares are checked for the question counts
(`dense_first_5_all_found`, `all_in_dense`, `all_in_keyword`, `all_in_either`,
`all_in_both`, `all_in_fused_first_5`), for `gold_in_fused_first_5` and for
`gold_without_stem`, the last two against the gold articles of the breakdown; "a share above 1"
is shown on entries written by hand where the gold articles without a stem outnumber the listed
questions, the case that the earlier divisor `questions` got wrong. "Has no share" is read as:
no key `<name>_share` for those three counts, neither in a breakdown nor in an entry of
`by_candidates`. `entry_of` takes no token count, so the
field `tokens` of its line is not checked here; the expected places of `entry_of` are worked
out by hand in the comments, as exact fractions.

The tests fail while `src/wixqa_rag/depth.py` does not exist.
"""

import copy
import importlib
from fractions import Fraction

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


# --- The shares (data-model.md, "`summary.json`", as amended) -------------------------------------

QUESTION_COUNTS = (
    "all_in_dense",
    "all_in_keyword",
    "all_in_either",
    "all_in_both",
    "all_in_fused_first_5",
)


def share(numerator: int, denominator: int):
    return None if denominator == 0 else float(Fraction(numerator, denominator))


@pytest.mark.parametrize("breakdown", ["all", "single", "multi"])
@pytest.mark.parametrize("n", CANDIDATES)
def test_the_share_of_each_count_by_number_of_candidates(breakdown, n):
    """`<name>_share`: the count divided by the `questions` of the breakdown; for
    `gold_in_fused_first_5`, by `gold_articles`; the float of the exact fraction."""
    found = summary()[breakdown]["by_candidates"][n]
    counts = dict(zip(COUNTS, EXPECTED[breakdown][n], strict=True))
    questions = QUESTIONS[breakdown][0]
    for field in QUESTION_COUNTS:
        assert found[f"{field}_share"] == share(counts[field], questions), (breakdown, n, field)
        assert type(found[f"{field}_share"]) is float
    assert found["gold_in_fused_first_5_share"] == share(
        counts["gold_in_fused_first_5"], counts["gold_articles"]
    ), (breakdown, n)


@pytest.mark.parametrize("breakdown", ["all", "single", "multi"])
def test_the_share_of_the_questions_with_every_gold_article_in_the_dense_first_5(breakdown):
    found = summary()[breakdown]
    assert found["dense_first_5_all_found_share"] == share(
        DENSE_FIRST_5[breakdown], QUESTIONS[breakdown][0]
    )


def test_a_share_is_the_float_of_the_exact_fraction():
    """ "computed exactly as a fraction and written once as a floating-point number": 5 of 6
    gold articles in the fused first five at N = 20 is float(5/6), 0.8333333333333334, not a
    rounded number."""
    found = summary()["all"]["by_candidates"]["20"]
    assert found["gold_in_fused_first_5_share"] == 0.8333333333333334


def test_a_share_with_a_denominator_of_0_is_null():
    """data-model.md: "`null` when the denominator is 0": no listed question, so no
    question and no gold article to divide by."""
    found = depth().summary_of([left_out("q-005", "g")])["all"]
    assert found["dense_first_5_all_found_share"] is None
    for n in CANDIDATES:
        for field in QUESTION_COUNTS:
            assert found["by_candidates"][n][f"{field}_share"] is None, (n, field)
        assert found["by_candidates"][n]["gold_in_fused_first_5_share"] is None


def test_a_breakdown_without_questions_has_null_shares():
    """Only single-article questions: the breakdown `multi` has 0 questions, and its shares
    are `null`; those of `all` are numbers."""
    entries = [listed("q-001", gold("a", 3, None, False, (3, 3, 3)))]
    found = depth().summary_of(entries)
    assert found["multi"]["questions"] == 0
    assert found["multi"]["by_candidates"]["20"]["all_in_dense_share"] is None
    assert found["multi"]["by_candidates"]["20"]["gold_in_fused_first_5_share"] is None
    assert found["all"]["by_candidates"]["20"]["all_in_dense_share"] == 1.0


# --- The share of the gold articles without a stem (data-model.md, as amended after the code
# review of `f9cd878`; tasks.md, T057) ----------------------------------------------------------

# The gold articles of the listed questions of each breakdown of ENTRIES: a b c d e f in all,
# a b in single, c d e f in multi; the `gold_articles` of each N in EXPECTED.
GOLD_ARTICLES = {"all": 6, "single": 2, "multi": 4}


@pytest.mark.parametrize("breakdown", ["all", "single", "multi"])
def test_the_share_of_the_gold_articles_without_a_stem_is_of_the_gold_articles(breakdown):
    """`gold_without_stem_share` is `gold_without_stem` divided by the gold articles of the
    listed questions: all 1 of 6, single 1 of 2, multi 0 of 4; the float of the exact
    fraction. Divided by `questions` instead, all would be 1 of 4."""
    found = summary()[breakdown]
    assert found["gold_without_stem_share"] == share(
        WITHOUT_STEM[breakdown], GOLD_ARTICLES[breakdown]
    ), f"{breakdown}: {WITHOUT_STEM[breakdown]} of {GOLD_ARTICLES[breakdown]} gold articles"
    assert type(found["gold_without_stem_share"]) is float


@pytest.mark.parametrize("breakdown", ["all", "single", "multi"])
def test_the_divisor_of_the_share_without_a_stem_is_the_gold_articles_of_each_n(breakdown):
    """data-model.md: the divisor "is the `gold_articles` of each *N* (the same for 20, 50
    and 100)"."""
    found = summary()[breakdown]
    for n in CANDIDATES:
        assert found["by_candidates"][n]["gold_articles"] == GOLD_ARTICLES[breakdown], n
        assert found["gold_without_stem_share"] == share(
            found["gold_without_stem"], found["by_candidates"][n]["gold_articles"]
        ), n


# A multi-article question none of whose three gold articles holds a stem, a single-article
# question whose gold article holds one, and a left-out multi-article question whose two gold
# articles are not counted. gold_without_stem: all 3, single 0, multi 3; gold articles of the
# listed questions: all 4, single 1, multi 3; listed questions: all 2, single 1, multi 1.
# Divided by the questions, as before the amendment, all would be 3/2 and multi 3/1.
NO_STEM_ENTRIES = [
    listed(
        "q-101",
        gold("h", 40, None, False, (None, 12, 12)),
        gold("i", None, None, False, (None, None, None)),
        gold("j", 120, None, False, (None, None, 30)),
    ),
    listed("q-102", gold("k", 1, 1, True, (1, 1, 1))),
    left_out("q-103", "l", "m"),
]
NO_STEM_SHARES = {"all": (3, 4), "single": (0, 1), "multi": (3, 3)}


@pytest.mark.parametrize("breakdown", ["all", "single", "multi"])
def test_the_share_without_a_stem_is_not_above_1_when_such_articles_outnumber_the_questions(
    breakdown,
):
    """The finding of the code review: gold articles without a stem outnumber the listed
    questions. The share is all 3 of 4 (0.75), single 0 of 1 (0.0), multi 3 of 3 (1.0), and
    never above 1; the earlier divisor gave 1.5 and 3.0."""
    found = depth().summary_of(copy.deepcopy(NO_STEM_ENTRIES))[breakdown]
    without, articles = NO_STEM_SHARES[breakdown]
    assert found["gold_without_stem"] == without
    assert found["by_candidates"]["20"]["gold_articles"] == articles
    assert found["gold_without_stem_share"] == share(without, articles), (
        f"{breakdown}: {without} of {articles} gold articles, "
        f"got {found['gold_without_stem_share']}"
    )
    assert found["gold_without_stem_share"] <= 1


def test_the_share_without_a_stem_is_null_without_a_gold_article():
    """ "`null` when the denominator is 0": only a left-out question, so no gold article of a
    listed question; and the breakdown `multi` of one single-article question."""
    found = depth().summary_of([left_out("q-005", "g")])["all"]
    assert found["gold_without_stem"] == 0
    assert found["gold_without_stem_share"] is None
    only_single = depth().summary_of([listed("q-001", gold("a", 3, None, False, (3, 3, 3)))])
    assert only_single["multi"]["gold_without_stem_share"] is None
    assert only_single["all"]["gold_without_stem_share"] == 1.0


def test_the_questions_the_left_out_and_the_gold_articles_have_no_share():
    """data-model.md: "`questions`, `left_out` and `gold_articles` have no share"."""
    for entries in (ENTRIES, NO_STEM_ENTRIES, [left_out("q-005", "g")]):
        found = depth().summary_of(copy.deepcopy(entries))
        for breakdown in ("all", "single", "multi"):
            for field in ("questions_share", "left_out_share", "gold_articles_share"):
                assert field not in found[breakdown], (breakdown, field)
            for n in CANDIDATES:
                for field in ("questions_share", "left_out_share", "gold_articles_share"):
                    assert field not in found[breakdown]["by_candidates"][n], (breakdown, n, field)


# --- depth.entry_of (contracts/records.md, "Python names") --------------------------------------


def test_an_entry_has_the_fields_of_a_line_of_places_jsonl():
    """data-model.md, "`places.jsonl`": `question_id`, `status` `listed`, `reason` `null`,
    `gold` in the order of the gold articles, each with its five fields."""
    line = depth().entry_of(
        "q-001", ["b", "a"], [("a", 0), ("b", 0)], [("b", 0)], {"a": True, "b": False}
    )
    assert line["question_id"] == "q-001"
    assert line["status"] == "listed"
    assert line["reason"] is None
    assert [item["article_id"] for item in line["gold"]] == ["b", "a"]
    for item in line["gold"]:
        assert set(item) == {
            "article_id",
            "dense_place",
            "keyword_place",
            "has_stem",
            "fused_place",
        }
        assert sorted(item["fused_place"]) == sorted(CANDIDATES)


def test_the_place_of_an_article_with_several_passages_is_that_of_its_best_passage():
    """Edge case "a gold article has several passages". dense: (b, 0), (a, 2), (a, 0),
    (c, 0); keyword: (a, 1), (c, 0). a: dense 2, keyword 1; c: dense 4, keyword 2. Fused
    (all four passages are within every N): (c, 0) 1/64 + 1/62 = 63/1984; (b, 0) 1/61 and
    (a, 1) 1/61, (b, 0) first by its dense place; (a, 2) 1/62; (a, 0) 1/63. So c is first
    and a third, by its passage (a, 1)."""
    line = depth().entry_of(
        "q-001",
        ["a", "c"],
        [("b", 0), ("a", 2), ("a", 0), ("c", 0)],
        [("a", 1), ("c", 0)],
        {"a": True, "c": True},
    )
    a, c = line["gold"]
    assert (a["dense_place"], a["keyword_place"]) == (2, 1)
    assert (c["dense_place"], c["keyword_place"]) == (4, 2)
    assert a["fused_place"] == {"20": 3, "50": 3, "100": 3}
    assert c["fused_place"] == {"20": 1, "50": 1, "100": 1}


def test_an_article_without_a_passage_in_a_list_is_beyond_200():
    """FR-022: "or 'beyond 200' when no passage of it is within 200 places": `null`; and an
    article in neither list has no fused place."""
    line = depth().entry_of("q-001", ["z"], [("a", 0)], [("b", 0)], {"z": False})
    (z,) = line["gold"]
    assert (z["dense_place"], z["keyword_place"]) == (None, None)
    assert z["fused_place"] == {"20": None, "50": None, "100": None}
    assert z["has_stem"] is False


def test_the_fused_place_of_each_n_uses_the_first_n_places_of_each_list():
    """FR-022: "for each *N* of 20, 50 and 100, its place in the fused list made ... from the
    first *N* places of each list". Gold g is at dense place 30 of 100 and keyword place 1.
    N = 20: g is in the keyword list only, 1/61, equal to x001 (dense 1), which comes first:
    g is second. N = 50 and 100: g scores 1/90 + 1/61, above 1/61: g is first."""
    dense = [(f"x{number:03d}", 0) for number in range(1, 101)]
    dense[29] = ("g", 0)
    line = depth().entry_of("q-001", ["g"], dense, [("g", 0)], {"g": True})
    (g,) = line["gold"]
    assert (g["dense_place"], g["keyword_place"]) == (30, 1)
    assert g["fused_place"] == {"20": 2, "50": 1, "100": 1}
    assert Fraction(1, 90) + Fraction(1, 61) > Fraction(1, 61)


def test_has_stem_is_taken_from_the_mapping():
    line = depth().entry_of("q-001", ["a", "b"], [("a", 0), ("b", 0)], [], {"a": True, "b": False})
    assert [item["has_stem"] for item in line["gold"]] == [True, False]
    assert [item["keyword_place"] for item in line["gold"]] == [None, None]


def test_an_entry_of_entry_of_is_summarised_as_one_written_by_hand():
    """`summary_of` reads what `entry_of` writes: the line of the test above with several
    passages gives one multi-article question with both gold articles in the fused first
    five."""
    line = depth().entry_of(
        "q-001",
        ["a", "c"],
        [("b", 0), ("a", 2), ("a", 0), ("c", 0)],
        [("a", 1), ("c", 0)],
        {"a": True, "c": True},
    )
    found = depth().summary_of([line])
    assert found["multi"]["questions"] == 1
    assert found["multi"]["by_candidates"]["20"]["all_in_fused_first_5"] == 1
    assert found["multi"]["by_candidates"]["20"]["gold_in_fused_first_5"] == 2
