"""The recipe `hybrid-rrf-v1` (specs/006-exp-hybrid-search: spec.md, FR-002; data-model.md,
"The recipe `hybrid-rrf-v1`"; research.md, sections 4 and 5).

Two ranked lists of passages, the dense list and the keyword list, are fused by Reciprocal
Rank Fusion (Cormack, Clarke and Büttcher, SIGIR 2009). The scores are exact fractions, so
that equal scores are equal and the order of step 4 decides them.

The module reads no file and imports neither the store nor a provider: the run, the depth
check and the tests use the same functions.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from fractions import Fraction

METHOD = "hybrid-rrf-v1"
TEXT_SEARCH_CONFIGURATION = "english"
# The constant of the paper, fixed in its pilot; not chosen on WixQA (FR-002, step 3).
CONSTANT = 60
# The number of candidates per list, N = 50, chosen by the owner on 2026-11-30 from the depth
# check 20261130T090238Z-depth and recorded in FR-002, step 1, of the spec (FR-027). While it
# was None, a config of the method `hybrid-rrf-v1` was not sound (research.md, section 5).
CANDIDATES_PER_LIST: int | None = 50


@dataclass(frozen=True)
class Fused:
    """One passage of the fused list: its place in each list (from 1, or None when it is not
    in that list) and its exact score."""

    article_id: str
    passage_no: int
    dense_place: int | None
    keyword_place: int | None
    score: Fraction


def _places(items: Sequence[tuple[str, int]]) -> dict[tuple[str, int], int]:
    """The place of each passage of a list, the first place being 1. A passage that stands
    twice in a list keeps its first place."""
    places: dict[tuple[str, int], int] = {}
    for place, (article_id, passage_no) in enumerate(items, start=1):
        places.setdefault((article_id, passage_no), place)
    return places


def fuse(dense: Sequence[tuple[str, int]], keyword: Sequence[tuple[str, int]]) -> list[Fused]:
    """Steps 3 and 4 of FR-002 on two lists of `(article_id, passage_no)` in their order.

    Each passage of either list scores the sum, over the lists it is in, of
    1 / (`CONSTANT` + its place). Highest score first; of equal scores, the better dense
    place first, a passage of the dense list before one that is not; then the better keyword
    place.
    """
    dense_places = _places(dense)
    keyword_places = _places(keyword)
    passages = list(dense_places)
    passages.extend(passage for passage in keyword_places if passage not in dense_places)
    fused = []
    for passage in passages:
        dense_place = dense_places.get(passage)
        keyword_place = keyword_places.get(passage)
        score = Fraction(0)
        for place in (dense_place, keyword_place):
            if place is not None:
                score += Fraction(1, CONSTANT + place)
        fused.append(Fused(passage[0], passage[1], dense_place, keyword_place, score))
    absent = float("inf")
    fused.sort(
        key=lambda item: (
            -item.score,
            absent if item.dense_place is None else item.dense_place,
            absent if item.keyword_place is None else item.keyword_place,
        )
    )
    return fused


def article_place(items: Sequence[tuple[str, int]], article_id: str) -> int | None:
    """The smallest place of a passage of the article in a list of `(article_id,
    passage_no)`, the first place being 1, or None when no passage of it is in the list."""
    for place, item in enumerate(items, start=1):
        if item[0] == article_id:
            return place
    return None
