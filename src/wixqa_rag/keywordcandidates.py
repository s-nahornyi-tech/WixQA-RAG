"""The keyword candidates `fts-top10-v1` (specs/019-exp-keyword-candidates: spec.md, FR-002 and
FR-003; plan.md, "The rule").

The dense search gives the reranker's candidates. The keyword search of spec 006 (the keyword
side of `hybrid-rrf-v1`: PostgreSQL full-text search, configuration `english`, `ts_rank` with
normalization 1) gives its first 10 passages of the question. A keyword passage that is not
among the dense candidates, by article id and passage number, is added after them, in its
keyword order. Every candidate is then scored by the reranker as before.

The rank in the search of an added passage is its position in the list of candidates: the
number of dense candidates plus its place among the added passages. The fused order of
`rrf-c60-first-top_k` (spec 015) uses that rank, so the run and its check need no rule of
their own for it.

The module reads no file and imports nothing of the project: the run, the check and the tests
use the same function.
"""

from collections.abc import Sequence

# The one written value of `retrieval.keyword_candidates`.
NAME = "fts-top10-v1"
# The passages of the keyword search added at most; chosen as a starting point, no run.
COUNT = 10
# The fields of an item of `keyword_candidates` of an entry, in their order.
ITEM_FIELDS = ("article_id", "passage_no", "keyword_place", "retrieved_position", "added")


def add(dense: Sequence, keyword: Sequence) -> tuple[list, list[dict]]:
    """The pair (candidates, record). `candidates`: the dense passages, then the keyword
    passages that are not among them, by `(article_id, passage_no)`, in their keyword order,
    each once. `record`: for every keyword passage, in keyword order, its article, its number,
    its keyword place (from 1), its position among the candidates (from 1) and whether it was
    added. Neither argument is changed; the passages returned are those given."""
    candidates = list(dense)
    positions = {}
    for position, passage in enumerate(candidates, start=1):
        positions.setdefault((passage.article_id, passage.passage_no), position)
    record = []
    for place, passage in enumerate(keyword, start=1):
        key = (passage.article_id, passage.passage_no)
        added = key not in positions
        if added:
            candidates.append(passage)
            positions[key] = len(candidates)
        record.append(
            {
                "article_id": passage.article_id,
                "passage_no": passage.passage_no,
                "keyword_place": place,
                "retrieved_position": positions[key],
                "added": added,
            }
        )
    return candidates, record


def document() -> dict:
    """What `run.json` of a run with the setting records as `keyword_candidates`."""
    return {
        "name": NAME,
        "count": COUNT,
        "text_search_configuration": "english",
        "rank": "ts_rank, normalization 1",
        "deduplication": "article_id, passage_no",
        "added": "after-the-dense-candidates",
        "search_rank_of_added": "dense-candidates-plus-keyword-order",
    }
