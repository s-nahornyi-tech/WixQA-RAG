"""The setting `retrieval.queries` = `decompose-luna-v1` (specs/017-exp-query-decomposition:
spec.md, FR-001 to FR-005; plan.md, "The recipe `decompose-luna-v1`").

Before the search, one call to the generation model of the config, with the fixed
instructions below and the question as published as its message, rewrites the question into
1 to 3 search queries, returned as strict JSON. Each query is embedded (all in one embedding
call) and searched for the candidates; the per-query lists are merged by Reciprocal Rank
Fusion (c = 60) over their dense ranks, one item per passage, and the first N of the merged
list are the candidates that the rest of the pipeline sees. A reply that cannot be read, and a
call that fails, fall back to the question itself, searched as without the setting.

The module reads no file and imports nothing of the project: the run, the check and the tests
use the same functions.
"""

import json
import re
from collections.abc import Sequence
from dataclasses import dataclass
from fractions import Fraction

# The one written value of `retrieval.queries`.
QUERIES = "decompose-luna-v1"
# The instructions of the decomposition call; its message is the question as published.
INSTRUCTIONS = (
    "You turn a question from a user of Wix, a website builder, into search queries for the "
    "Wix help center. Reply with a JSON object and nothing else, of the form "
    '{"queries": ["..."]}, with 1 to 3 queries. If the question asks about one thing, reply '
    "with one query: the question itself, unchanged. If answering it needs several help-center "
    "articles, for example about several features, or a task and a setting that another "
    "article describes, reply with one short query for each, at most 3."
)
MAX_QUERIES = 3
# The largest number of bytes (UTF-8) of all queries of one reply together; it bounds the
# input of the embedding call (plan.md, "The bounds and the budget").
MAX_BYTES = 1000
# The time limit of the decomposition call, in seconds, within the time left of the question.
TIME_LIMIT_SECONDS = 15
# The constant of Reciprocal Rank Fusion, as in `hybrid-rrf-v1` (spec 006) and the fused
# order of spec 015; chosen as a starting point, no run.
RRF_C = 60
MERGE = "rrf-c60-v1"
ON_FAILURE = "the-question"

_FENCE = re.compile(r"```(?:json)?\s*\n(.*?)\n?\s*```", re.DOTALL)


class NotQueries(Exception):
    """The reply of the decomposition cannot be read as queries; `reason` says why."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


def parse(text: str) -> list[str]:
    """The queries of a reply: a JSON object with the one key `queries`, a list of 1 to 3
    texts that are not empty, at most `MAX_BYTES` together. One code fence around the object
    is allowed; each query is stripped of white space at its ends; a query given twice is kept
    once. Raises `NotQueries`."""
    stripped = text.strip()
    fenced = _FENCE.fullmatch(stripped)
    if fenced is not None:
        stripped = fenced.group(1).strip()
    try:
        document = json.loads(stripped)
    except ValueError:
        raise NotQueries("the reply is not a JSON object") from None
    if not isinstance(document, dict):
        raise NotQueries("the reply is not a JSON object")
    if list(document) != ["queries"]:
        raise NotQueries("the reply is not an object with the one key queries")
    found = document["queries"]
    if not isinstance(found, list) or not 1 <= len(found) <= MAX_QUERIES:
        raise NotQueries(f"the reply has not 1 to {MAX_QUERIES} queries")
    if not all(isinstance(query, str) and query.strip() for query in found):
        raise NotQueries("a query of the reply is not a text that is not empty")
    queries = list(dict.fromkeys(query.strip() for query in found))
    if sum(len(query.encode("utf-8")) for query in queries) > MAX_BYTES:
        raise NotQueries(f"the queries of the reply have more than {MAX_BYTES} bytes")
    return queries


@dataclass(frozen=True)
class Merged:
    """One item of the merged list: the passage (as the list of its best rank gave it), its
    place in each query's list (from 1, or None when it is not in that list), and its exact
    fused score."""

    passage: object
    places: tuple
    score: Fraction


def _key(places: Sequence) -> tuple:
    """The sort key of an item: the fused score descending, then the best place, then the
    earlier query of that place."""
    present = [(place, query) for query, place in enumerate(places) if place is not None]
    score = sum((Fraction(1, RRF_C + place) for place, _ in present), Fraction(0))
    best = min(present)
    return (-score, best[0], best[1])


def merge(lists: Sequence[Sequence], wanted: int) -> list[Merged]:
    """The merged list of the per-query lists, cut at `wanted`. A passage is known by its
    `article_id` and `passage_no`; its places are its ranks in each list, from 1. One list is
    kept in its order."""
    places: dict[tuple, list] = {}
    passages: dict[tuple, object] = {}
    for query, found in enumerate(lists):
        for rank, passage in enumerate(found, 1):
            key = (passage.article_id, passage.passage_no)
            if key not in places:
                places[key] = [None] * len(lists)
            if places[key][query] is None:
                places[key][query] = rank
    for key, of_key in places.items():
        place, query = min(
            (place, query) for query, place in enumerate(of_key) if place is not None
        )
        passages[key] = lists[query][place - 1]
    ordered = sorted(places, key=lambda key: _key(places[key]))
    return [
        Merged(
            passage=passages[key],
            places=tuple(places[key]),
            score=-_key(places[key])[0],
        )
        for key in ordered[:wanted]
    ]


def order_of_places(places: Sequence[Sequence]) -> list[int]:
    """The positions of items in the merged order, from their recorded places: what the run
    check restores."""
    return sorted(range(len(places)), key=lambda position: _key(places[position]))


def document(candidates: int, model: str, reasoning_effort: str) -> dict:
    """What `run.json` of a run with the setting records as `queries`, before the totals of
    the run: `candidates` is the number each query is searched for, and the length of the
    merged list."""
    return {
        "name": QUERIES,
        "model": model,
        "reasoning_effort": reasoning_effort,
        "instructions": INSTRUCTIONS,
        "message": "the question as published",
        "max_queries": MAX_QUERIES,
        "max_bytes": MAX_BYTES,
        "time_limit_seconds": TIME_LIMIT_SECONDS,
        "attempts": 1,
        "candidates_per_query": candidates,
        "merge": MERGE,
        "candidates": candidates,
        "on_failure": ON_FAILURE,
    }
