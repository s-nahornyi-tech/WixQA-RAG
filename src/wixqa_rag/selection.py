"""The selection `articles-v1` (specs/014-exp-article-selection: spec.md, FR-001 to FR-004;
plan.md, "The recipe `articles-v1`").

The search is asked for more candidates than go to generation. From the candidates, in the
order they are given (the order of the search, or the full reranked order with a reranker),
every passage of an article whose `article_type` in the corpus file is `feature_request` is
dropped, only the first passage of each article is kept, and the first k that remain go to
generation.

The module reads no file and imports nothing of the project: the run, the check and the tests
use the same function.
"""

from collections.abc import Mapping, Sequence

# The one written value of `retrieval.selection`.
SELECTION = "articles-v1"
# The candidates the search is asked for when no reranker is configured; fixed in the recipe,
# like the candidates of a reranking recipe. Chosen as a starting point, no run.
CANDIDATES = 50
# The article types whose passages never go to generation.
DROPPED_ARTICLE_TYPES = ("feature_request",)


def select(passages: Sequence, article_types: Mapping[str, str], top_k: int) -> list:
    """The passages that go to generation: of `passages`, in their order, those whose article
    is not of a dropped type, only the first of each article, and of those the first
    `top_k`. Each passage needs `article_id`; an article that `article_types` does not hold
    raises `KeyError`. Neither argument is changed; the passages returned are those given."""
    chosen = []
    seen: set[str] = set()
    for passage in passages:
        if len(chosen) == top_k:
            break
        article = passage.article_id
        if article_types[article] in DROPPED_ARTICLE_TYPES or article in seen:
            continue
        seen.add(article)
        chosen.append(passage)
    return chosen


def document(candidates: int = CANDIDATES) -> dict:
    """What `run.json` of a run with the selection records as `selection`: `candidates` is
    the number the search was asked for, the reranker's candidates with a reranker."""
    return {
        "name": SELECTION,
        "candidates": candidates,
        "dropped_article_types": list(DROPPED_ARTICLE_TYPES),
        "per_article": "first-passage",
        "to_generation": "first-top_k",
    }
