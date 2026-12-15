"""The selection `articles-v1` (specs/014-exp-article-selection: spec.md, FR-002 and FR-003;
plan.md, "The recipe `articles-v1`"): `select` and the constants of
`src/wixqa_rag/selection.py`.

Covers:

- FR-002: the selection asks the search for 50 candidates, a number fixed in the recipe;
- FR-003: from an ordered list of passages it drops every passage whose article has the
  article type `feature_request`, keeps the first passage of each article and drops the
  later ones, keeps the order it is given, and passes the first k that remain, or all of
  them when fewer remain;
- FR-003: an article whose type is not known is an error, never a silent pass;
- the arguments are not changed.

What fails before the feature is implemented: the module `wixqa_rag.selection` does not
exist.
"""

import importlib
from dataclasses import dataclass

import pytest


def selection():
    return importlib.import_module("wixqa_rag.selection")


@dataclass(frozen=True)
class P:
    """A passage as `select` reads it: its article and its number."""

    article_id: str
    passage_no: int


TYPES = {
    "a": "article",
    "b": "feature_request",
    "c": "known_issue",
    "d": "article",
    "e": "feature_request",
}


def ids(passages) -> list[tuple[str, int]]:
    return [(passage.article_id, passage.passage_no) for passage in passages]


def test_the_recipe_is_named_articles_v1_with_50_candidates_and_drops_feature_requests():
    """FR-001 and FR-002: one written value, 50 candidates, the type `feature_request`."""
    assert selection().SELECTION == "articles-v1"
    assert selection().CANDIDATES == 50
    assert selection().DROPPED_ARTICLE_TYPES == ("feature_request",)


def test_feature_requests_are_dropped_and_the_order_is_kept():
    """FR-003: a passage of a `feature_request` article never goes to generation."""
    passages = [P("b", 0), P("a", 0), P("e", 3), P("c", 1), P("d", 0)]
    assert ids(selection().select(passages, TYPES, 10)) == [("a", 0), ("c", 1), ("d", 0)]


def test_only_the_first_passage_of_each_article_is_kept():
    """FR-003: the best-ranked passage of an article stays; its later passages are dropped,
    whatever their number."""
    passages = [P("a", 2), P("c", 0), P("a", 0), P("d", 1), P("c", 4), P("a", 1)]
    assert ids(selection().select(passages, TYPES, 10)) == [("a", 2), ("c", 0), ("d", 1)]


def test_the_first_k_that_remain_are_passed():
    """FR-003: the cut to k comes after the selection, not before."""
    passages = [P("a", 0), P("a", 1), P("b", 0), P("c", 0), P("d", 0)]
    assert ids(selection().select(passages, TYPES, 2)) == [("a", 0), ("c", 0)]


def test_fewer_than_k_remaining_are_all_passed():
    passages = [P("b", 0), P("e", 0), P("a", 0)]
    assert ids(selection().select(passages, TYPES, 20)) == [("a", 0)]


def test_nothing_remaining_gives_an_empty_list():
    assert selection().select([P("b", 0), P("e", 1)], TYPES, 5) == []


def test_an_article_of_unknown_type_is_an_error():
    """FR-003: the type of every candidate's article is read from the corpus file; an
    article that the corpus does not type stops the question rather than pass unchecked."""
    with pytest.raises(KeyError):
        selection().select([P("a", 0), P("zz", 0)], TYPES, 5)


def test_the_arguments_are_not_changed():
    passages = [P("a", 0), P("a", 1), P("b", 0)]
    before = list(passages)
    types = dict(TYPES)
    selection().select(passages, types, 1)
    assert passages == before
    assert types == TYPES


def test_the_passages_returned_are_the_objects_given():
    """The pipeline finds a selected passage's place among the candidates by identity."""
    passages = [P("a", 0), P("c", 0)]
    chosen = selection().select(passages, TYPES, 5)
    assert all(any(item is given for given in passages) for item in chosen)
