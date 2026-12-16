"""The recipe `decompose-luna-v1` (specs/017-exp-query-decomposition: spec.md, FR-002 to
FR-005; plan.md, "The recipe `decompose-luna-v1`"): `wixqa_rag.queries`.

Covers:

- FR-002: the reply of the decomposition is read strictly: a JSON object with the one key
  `queries`, a list of 1 to 3 texts that are not empty; one code fence around it is allowed;
  the same query twice is kept once; queries of more than 1,000 bytes together are refused;
  every other reply is refused with a reason;
- FR-004: the merge of the per-query lists: Reciprocal Rank Fusion with c = 60 over the dense
  ranks of each query, one item per passage, ties by the best rank and then by the earlier
  query; the first N of the merged list; one list is kept as it is;
- FR-005: the order is restored from the recorded places, as the run check does.

What fails before the feature is implemented: the module `wixqa_rag.queries` does not exist.
"""

import importlib
from dataclasses import dataclass
from fractions import Fraction

import pytest


def queries():
    return importlib.import_module("wixqa_rag.queries")


@dataclass(frozen=True)
class P:
    article_id: str
    passage_no: int = 0


# --- The reply ----------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ('{"queries": ["How do I add a domain?"]}', ["How do I add a domain?"]),
        (
            '{"queries": ["connect a domain", "set up a mailbox", "  change the plan "]}',
            ["connect a domain", "set up a mailbox", "change the plan"],
        ),
        ('```json\n{"queries": ["a", "b"]}\n```', ["a", "b"]),
        ('```\n{"queries": ["a"]}\n```\n', ["a"]),
        ('{"queries": ["a", "a", "b"]}', ["a", "b"]),
        ('  {"queries": ["a"]}  \n', ["a"]),
    ],
)
def test_a_sound_reply_gives_its_queries(text, expected):
    assert queries().parse(text) == expected


@pytest.mark.parametrize(
    ("text", "reason"),
    [
        ("connect a domain", "the reply is not a JSON object"),
        ('["a"]', "the reply is not a JSON object"),
        ('{"queries": ["a"]} and more', "the reply is not a JSON object"),
        ('{"query": ["a"]}', "the reply is not an object with the one key queries"),
        ('{"queries": ["a"], "why": "x"}', "the reply is not an object with the one key queries"),
        ('{"queries": []}', "the reply has not 1 to 3 queries"),
        ('{"queries": ["a", "b", "c", "d"]}', "the reply has not 1 to 3 queries"),
        ('{"queries": "a"}', "the reply has not 1 to 3 queries"),
        ('{"queries": ["a", 1]}', "a query of the reply is not a text that is not empty"),
        ('{"queries": ["a", "  "]}', "a query of the reply is not a text that is not empty"),
    ],
)
def test_an_unsound_reply_is_refused_with_its_reason(text, reason):
    module = queries()
    with pytest.raises(module.NotQueries) as raised:
        module.parse(text)
    assert raised.value.reason == reason


def test_queries_of_more_than_1000_bytes_together_are_refused():
    module = queries()
    assert module.MAX_BYTES == 1000
    module.parse('{"queries": ["' + "a" * 500 + '", "' + "b" * 500 + '"]}')
    with pytest.raises(module.NotQueries) as raised:
        module.parse('{"queries": ["' + "a" * 500 + '", "' + "b" * 501 + '"]}')
    assert raised.value.reason == "the queries of the reply have more than 1000 bytes"


def test_the_recipe_constants():
    module = queries()
    assert module.QUERIES == "decompose-luna-v1"
    assert module.MAX_QUERIES == 3
    assert module.RRF_C == 60
    assert module.TIME_LIMIT_SECONDS == 15
    assert "JSON" in module.INSTRUCTIONS
    assert "unchanged" in module.INSTRUCTIONS


# --- The merge ----------------------------------------------------------------------------------


def test_one_list_is_kept_as_it_is():
    found = [P("a"), P("b"), P("c")]
    merged = queries().merge([found], 2)
    assert [item.passage for item in merged] == found[:2]
    assert [item.places for item in merged] == [(1,), (2,)]


def test_the_merge_fuses_the_ranks_and_keeps_one_item_per_passage():
    first = [P("a"), P("b"), P("c")]
    second = [P("d"), P("b"), P("e")]
    merged = queries().merge([first, second], 10)
    # b: 1/62 + 1/62 is above every single 1/61; then a (rank 1 of the first query) and d
    # (rank 1 of the second): a tie broken by the earlier query; then c and e.
    assert [item.passage.article_id for item in merged] == ["b", "a", "d", "c", "e"]
    assert [item.places for item in merged] == [
        (2, 2),
        (1, None),
        (None, 1),
        (3, None),
        (None, 3),
    ]
    assert merged[0].score == Fraction(1, 62) * 2


def test_a_passage_is_known_by_its_article_and_its_number():
    first = [P("a", 0), P("a", 1)]
    second = [P("a", 1)]
    merged = queries().merge([first, second], 10)
    assert [(item.passage.article_id, item.passage.passage_no) for item in merged] == [
        ("a", 1),
        ("a", 0),
    ]


def test_the_passage_of_an_item_is_that_of_its_best_rank():
    first = [P("x"), P("a")]
    second = [P("a")]
    second_a = second[0]
    merged = queries().merge([first, second], 10)
    assert merged[0].passage is second_a


def test_the_merged_list_is_cut_at_n():
    lists = [[P(f"q{query}-{rank}") for rank in range(5)] for query in range(3)]
    merged = queries().merge(lists, 4)
    assert [item.passage.article_id for item in merged] == ["q0-0", "q1-0", "q2-0", "q0-1"]


def test_the_order_is_restored_from_the_places():
    module = queries()
    places = [(2, 2), (1, None), (None, 1), (3, None), (None, 3)]
    assert module.order_of_places(places) == [0, 1, 2, 3, 4]
    assert module.order_of_places(list(reversed(places))) == [4, 3, 2, 1, 0]


def test_the_document_of_the_recipe():
    document = queries().document(50, "gpt-6-luna", "none")
    assert document == {
        "name": "decompose-luna-v1",
        "model": "gpt-6-luna",
        "reasoning_effort": "none",
        "instructions": queries().INSTRUCTIONS,
        "message": "the question as published",
        "max_queries": 3,
        "max_bytes": 1000,
        "time_limit_seconds": 15,
        "attempts": 1,
        "candidates_per_query": 50,
        "merge": "rrf-c60-v1",
        "candidates": 50,
        "on_failure": "the-question",
    }
