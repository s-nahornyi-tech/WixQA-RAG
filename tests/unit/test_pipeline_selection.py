"""The selection `articles-v1` in `pipeline.answer` (specs/014-exp-article-selection: spec.md,
FR-002 to FR-006; plan.md, "What a question does"), with the stand-in embedder and generator
of tests/data/stand-in/, a search double that returns passages written in this file, the
article types of the example corpus `tests/data/harness/hx.jsonl` (`hx-004` is a
`known_issue`, `hx-005` a `feature_request`, the others `article`), and a clock of the test.

Covers:

- FR-002: with the selection and no reranker the search is asked for the 50 candidates of
  the recipe, not for k; the retrieved list is every candidate;
- FR-003: the generation list is the selection of the candidates: no `feature_request`
  article, the first passage of each article, the first k that remain; the context holds
  those passages in that order;
- FR-004: with a reranker, the search is asked for the reranker's candidates, and the
  selection is made on the full reranked order before the cut to k, so a passage below the
  k-th place of the reranked order can reach generation; `reranked` names the passages that
  went to generation with their scores and positions;
- FR-005: an entry of a run with the selection has the key `selected`, last, naming each
  passage of the generation list with its number and its position among the candidates
  (from 1); `null` when there is no generation list;
- FR-006: without the selection a question is handled exactly as before: the search asked
  for k, no key `selected`.

The configs `harness-select` and `harness-rerank-select` of this file are `harness.json` and
`harness-rerank.json` (k = 3) with `selection` set to `articles-v1`.

What fails before the feature is implemented: `pipeline.Settings` has no field
`article_types`, and the module `wixqa_rag.selection` does not exist.
"""

import dataclasses
import importlib

from _rerank_helpers import STAND_IN
from _skeleton_helpers import CONFIGS, FakeClock, articles, questions

QUESTION_ID = "hxa-001"

ENTRY_FIELDS = [
    "question_id",
    "status",
    "retrieved_list",
    "generation_list",
    "context",
    "answer",
    "answer_sha256",
    "tokens",
    "latency_seconds",
    "retrieved",
    "sources",
    "model_reported",
    "answer_cut_off",
    "model_calls",
    "reason",
    "generation_usage",
]

# The candidates of the search double, best first: (article, passage number).
CANDIDATES = [
    ("hx-005", 0),  # 1, feature_request
    ("hx-001", 0),  # 2
    ("hx-001", 1),  # 3, a later passage of hx-001
    ("hx-002", 0),  # 4
    ("hx-005", 1),  # 5, feature_request
    ("hx-003", 0),  # 6
    ("hx-002", 1),  # 7, a later passage of hx-002
    ("hx-004", 0),  # 8, known_issue: kept
]
# Scores of the reranker double by candidate; the reranked order is
# hx-005/1, hx-002/1, hx-002/0, hx-005/0, hx-004/0, hx-001/0, hx-001/1, hx-003/0.
SCORES = {
    ("hx-005", 0): 5.0,
    ("hx-001", 0): 3.0,
    ("hx-001", 1): 2.0,
    ("hx-002", 0): 6.0,
    ("hx-005", 1): 8.0,
    ("hx-003", 0): 1.0,
    ("hx-002", 1): 7.0,
    ("hx-004", 0): 4.0,
}


def pipeline():
    return importlib.import_module("wixqa_rag.pipeline")


def config(name: str):
    """The config of an example; `<name>-select` is that of `<name>` with the selection, as
    `pipelineconfig.read` gives it for a file with `retrieval.selection` `articles-v1`
    (tests/unit/test_pipelineconfig_selection.py tests the reading itself)."""
    read = importlib.import_module("wixqa_rag.pipelineconfig").read
    if name.endswith("-select"):
        return dataclasses.replace(
            read(CONFIGS / f"{name.removesuffix('-select')}.json"), selection="articles-v1"
        )
    return read(CONFIGS / f"{name}.json")


def stand_ins():
    return importlib.import_module("wixqa_rag.standin").read(STAND_IN)


def article_types() -> dict[str, str]:
    return {article["id"]: article["article_type"] for article in articles()}


def passage(article_id: str, number: int, place: int):
    urls = {article["id"]: article["url"] for article in articles()}
    return pipeline().Passage(
        article_id=article_id,
        passage_no=number,
        text=f"Passage {number} of {article_id}.",
        similarity=1.0 - place / 100,
        url=urls[article_id],
    )


class Search:
    """`search(vector, top_k, time_left)`: the first `top_k` of `CANDIDATES`."""

    def __init__(self, fails: bool = False) -> None:
        self.asked: list[int] = []
        self.fails = fails

    def __call__(self, vector, top_k, time_left):
        self.asked.append(top_k)
        if self.fails:
            raise RuntimeError("the search double fails")
        return [
            passage(article_id, number, place)
            for place, (article_id, number) in enumerate(CANDIDATES[:top_k], 1)
        ]


class Reranker:
    """A reranker double: `candidates` and `score`, as `reranking.Reranker` has them."""

    candidates = 8

    def __init__(self) -> None:
        self.scored: list[tuple[str, int]] = []

    def score(self, question, text, *, article_id=None, position=0):
        key = CANDIDATES[position]
        assert key[0] == article_id
        self.scored.append(key)
        return SCORES[key]


class Generator:
    def __init__(self, real) -> None:
        self._real = real
        self.model = real.model
        self.messages: list[str] = []

    def generate(self, instructions, message, time_left):
        self.messages.append(message)
        return self._real.generate(instructions, message, time_left)


class World:
    def __init__(self, config_name: str, *, reranker=None, search=None, types=True) -> None:
        found = stand_ins()
        self.clock = FakeClock()
        self.search = Search() if search is None else search
        self.generator = Generator(found.generator("default"))
        options = {"article_types": article_types()} if types else {}
        self.settings = pipeline().Settings(
            config=config(config_name),
            embedder=found.question_embedder,
            generator=self.generator,
            search=self.search,
            sleep=self.clock.sleep,
            clock=self.clock,
            reranker=reranker,
            **options,
        )

    def answer(self):
        question = questions()[QUESTION_ID]["question"]
        return pipeline().answer(QUESTION_ID, question, self.settings)


def test_settings_has_the_field_article_types_with_none_as_its_default():
    fields = pipeline().Settings.__dataclass_fields__
    assert "article_types" in fields
    assert fields["article_types"].default is None


# --- Without a reranker -------------------------------------------------------------------------


def test_the_search_is_asked_for_the_50_candidates_of_the_selection():
    world = World("harness-select")
    world.answer()
    assert world.search.asked == [50]


def test_the_retrieved_list_is_every_candidate():
    entry = World("harness-select").answer().entry
    assert entry["status"] == "answered", entry
    assert entry["retrieved_list"] == [article_id for article_id, _ in CANDIDATES]
    assert len(entry["retrieved"]) == len(CANDIDATES)


def test_the_generation_list_is_the_selection_of_the_candidates():
    """k = 3: feature requests dropped, one passage per article, the first three that
    remain."""
    world = World("harness-select")
    entry = world.answer().entry
    assert entry["generation_list"] == ["hx-001", "hx-002", "hx-003"]
    placed = [passage("hx-001", 0, 2), passage("hx-002", 0, 4), passage("hx-003", 0, 6)]
    assert entry["context"] == pipeline().compose_context(placed)
    question = questions()[QUESTION_ID]["question"]
    assert world.generator.messages == [
        pipeline().compose_message(pipeline().compose_context(placed), question)
    ]
    assert [source["article_id"] for source in entry["sources"]] == ["hx-001", "hx-002", "hx-003"]


def test_the_entry_records_the_selected_passages_with_their_positions_last():
    entry = World("harness-select").answer().entry
    assert list(entry) == [*ENTRY_FIELDS, "selected"]
    assert entry["selected"] == [
        {"article_id": "hx-001", "passage_no": 0, "retrieved_position": 2},
        {"article_id": "hx-002", "passage_no": 0, "retrieved_position": 4},
        {"article_id": "hx-003", "passage_no": 0, "retrieved_position": 6},
    ]


def test_an_entry_without_a_generation_list_has_selected_null():
    entry = World("harness-select", search=Search(fails=True)).answer().entry
    assert entry["status"] == "error"
    assert entry["generation_list"] is None
    assert entry["selected"] is None
    assert list(entry) == [*ENTRY_FIELDS, "selected"]


def test_a_known_issue_is_kept():
    """Only `feature_request` is dropped: with k = 3 and the first candidates taken, the
    known issue hx-004 at place 8 is the fourth that remains; a selection over the whole list
    lists it after hx-003."""
    selection = importlib.import_module("wixqa_rag.selection")
    found = Search()(None, 50, 1.0)
    chosen = selection.select(found, article_types(), 10)
    assert [item.article_id for item in chosen] == ["hx-001", "hx-002", "hx-003", "hx-004"]


# --- Without the selection, as before -----------------------------------------------------------


def test_without_the_selection_a_question_is_handled_as_before():
    world = World("harness", types=False)
    entry = world.answer().entry
    assert world.search.asked == [3]
    assert entry["generation_list"] == ["hx-005", "hx-001", "hx-001"]
    assert list(entry) == ENTRY_FIELDS


# --- With a reranker ----------------------------------------------------------------------------


def test_with_a_reranker_the_search_is_asked_for_its_candidates_and_each_is_scored_once():
    reranker = Reranker()
    world = World("harness-rerank-select", reranker=reranker)
    world.answer()
    assert world.search.asked == [8]
    assert reranker.scored == CANDIDATES


def test_with_a_reranker_the_selection_is_made_on_the_full_reranked_order():
    """The first three of the reranked order are hx-005/1, hx-002/1 and hx-002/0; a cut
    before the selection would leave only hx-002. Selected over the full order: hx-002/1,
    hx-004/0, hx-001/0."""
    entry = World("harness-rerank-select", reranker=Reranker()).answer().entry
    assert entry["status"] == "answered", entry
    assert entry["retrieved_list"] == [article_id for article_id, _ in CANDIDATES]
    assert entry["generation_list"] == ["hx-002", "hx-004", "hx-001"]
    assert entry["context"] == pipeline().compose_context(
        [passage("hx-002", 1, 7), passage("hx-004", 0, 8), passage("hx-001", 0, 2)]
    )
    assert list(entry) == [*ENTRY_FIELDS, "reranked", "selected"]
    assert entry["reranked"] == [
        {"article_id": "hx-002", "passage_no": 1, "score": 7.0, "retrieved_position": 7},
        {"article_id": "hx-004", "passage_no": 0, "score": 4.0, "retrieved_position": 8},
        {"article_id": "hx-001", "passage_no": 0, "score": 3.0, "retrieved_position": 2},
    ]
    assert entry["selected"] == [
        {"article_id": "hx-002", "passage_no": 1, "retrieved_position": 7},
        {"article_id": "hx-004", "passage_no": 0, "retrieved_position": 8},
        {"article_id": "hx-001", "passage_no": 0, "retrieved_position": 2},
    ]
    assert [item["score"] for item in entry["retrieved"]] == [SCORES[key] for key in CANDIDATES]


def test_with_a_reranker_and_no_selection_the_first_k_of_the_order_go_as_before():
    entry = World("harness-rerank", reranker=Reranker(), types=False).answer().entry
    assert entry["generation_list"] == ["hx-005", "hx-002", "hx-002"]
    assert list(entry) == [*ENTRY_FIELDS, "reranked"]
