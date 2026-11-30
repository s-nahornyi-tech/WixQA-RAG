"""The entry of one question when the search is a hybrid search (task T021 of
specs/006-exp-hybrid-search/tasks.md): `answer` of `src/wixqa_rag/pipeline.py`, with doubles
for the embedder, the generator, the search, the wait and the clock.

Covers:

- contracts/records.md, "Python names": `Settings.search` becomes `search(question, vector,
  top_k, time_left)` returning a `Retrieval` of `passages` and `candidates` (`None` for dense);
  `Passage` gains `dense_place`, `keyword_place`, `fused_score`, all `None` for dense, and an
  entry writes them only when they are not `None`;
- spec.md, FR-008 and FR-009, and contracts/records.md, "An entry of `results.jsonl` of a
  hybrid run": for a hybrid search, the entry has `candidates` (the dense and the keyword list
  before fusion) and, in each item of `retrieved`, `dense_place`, `keyword_place` and
  `fused_score`, in this order after spec 3's three fields; `fused_score` is the `float` of the
  exact score (data-model.md, "An entry of `results.jsonl`");
- FR-011: for a dense search the entry is byte for byte that of spec 3: no `candidates`, no
  places;
- FR-010 and the edge cases "the embedding of a question fails" and "either search fails or
  does not answer in time": after a failed embedding no search is called; a failed or
  timed-out search ends the question as spec 3's "Search the index" does, with no lists, and
  in a hybrid run `candidates` is `null` (data-model.md: "`null` exactly when `retrieved` is
  `null`"; AC-001: "the entry of `hxa-005` has `candidates` `null`").

**Readings these tests rest on.** `Retrieval` is made with the keywords `passages` and
`candidates`; the `candidates` of a hybrid `Retrieval` is given in the form that the entry
records (`{"dense": [...], "keyword": [...]}`, contracts/records.md) and the entry holds it
as given. The pipeline knows that a run is hybrid from its config, `retrieval.method`, also
for a question whose search never returned: the config is `tests/data/configs/
harness-hybrid.json`, read with `hybrid.CANDIDATES_PER_LIST` set by `monkeypatch`, as it will
be read once the owner's value is in the code. `Passage` takes the three new fields as
keywords and has them `None` when they are not given.

**A gap that these tests do not close.** The doubles of spec 3's unit tests
(tests/unit/test_pipeline_answer.py, tests/unit/test_making_abandoned.py) are
`search(vector, top_k, time_left)` returning a list of `Passage`. The new signature of the
contract breaks them; the tests of specs 1 to 004 are not changed here. See the report of
task T022.

The documents named are in specs/006-exp-hybrid-search/ unless another spec is named.
"""

import importlib
import json
from fractions import Fraction

import pytest
from _skeleton_helpers import CONFIGS, FakeClock, articles, nearest, questions

QUESTION_ID = "hxb-002"
EMBEDDING_MODEL = "stand-in-embedding"
GENERATION_MODEL = "stand-in-generation"
VECTOR = [2, 3, 1, 0, 0, 0]
ANSWER = "Open Settings > Plans and select Cancel plan."

# Spec 3's entry without `cost_usd`, in the order of `_entry` today.
SPEC_3_ENTRY_KEYS = [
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


def pipeline():
    return importlib.import_module("wixqa_rag.pipeline")


def providers():
    return importlib.import_module("wixqa_rag.providers")


def store():
    return importlib.import_module("wixqa_rag.store")


def question() -> str:
    return questions()[QUESTION_ID]["question"]


URLS = {article["id"]: article["url"] for article in articles()}
TEXTS = {article_id: text for article_id, _, text, _ in nearest([1, 1, 1, 1, 1, 1], 6)}


def passage(article_id: str, similarity: float, **places):
    return pipeline().Passage(
        article_id=article_id,
        passage_no=0,
        text=TEXTS[article_id],
        similarity=similarity,
        url=URLS[article_id],
        **places,
    )


# The hybrid lists of `hxb-002` in the example (spec.md, "Acceptance Checks", the table;
# contracts/records.md, "An entry of `results.jsonl` of a hybrid run"); the rank values are
# illustrations.
CANDIDATES = {
    "dense": [
        {"article_id": "hx-003", "passage_no": 0, "similarity": 0.8017837257372732},
        {"article_id": "hx-002", "passage_no": 0, "similarity": 0.5345224838248488},
        {"article_id": "hx-001", "passage_no": 0, "similarity": 0.2672612419124244},
        {"article_id": "hx-004", "passage_no": 0, "similarity": 0.0},
        {"article_id": "hx-005", "passage_no": 0, "similarity": 0.0},
        {"article_id": "hx-006", "passage_no": 0, "similarity": 0.0},
    ],
    "keyword": [
        {"article_id": "hx-006", "passage_no": 0, "keyword_rank_value": 0.0065},
        {"article_id": "hx-002", "passage_no": 0, "keyword_rank_value": 0.0024},
    ],
}
SCORES = {"hx-002": Fraction(1, 31), "hx-006": Fraction(127, 4026), "hx-003": Fraction(1, 61)}


def hybrid_passages():
    return [
        passage(
            "hx-002",
            0.5345224838248488,
            dense_place=2,
            keyword_place=2,
            fused_score=SCORES["hx-002"],
        ),
        passage("hx-006", 0.0, dense_place=6, keyword_place=1, fused_score=SCORES["hx-006"]),
        passage(
            "hx-003",
            0.8017837257372732,
            dense_place=1,
            keyword_place=None,
            fused_score=SCORES["hx-003"],
        ),
    ]


def dense_passages():
    return [
        passage("hx-003", 0.8017837257372732),
        passage("hx-002", 0.5345224838248488),
        passage("hx-001", 0.2672612419124244),
    ]


class Search:
    """The function that searches: `search(question, vector, top_k, time_left)`."""

    def __init__(self, clock, result=None, fails=None, seconds: float = 0.0) -> None:
        self.clock, self.result, self.fails, self.seconds = clock, result, fails, seconds
        self.calls: list[tuple] = []

    def __call__(self, question, vector, top_k, time_left):
        self.calls.append((question, list(vector), top_k, time_left))
        if self.seconds > time_left:
            self.clock.advance(time_left)
            raise store().Unreachable(time_left)
        self.clock.advance(self.seconds)
        if self.fails is not None:
            raise self.fails
        return self.result


class Embedder:
    model = EMBEDDING_MODEL

    def __init__(self, fails=None) -> None:
        self.fails = fails
        self.calls = 0

    def embed(self, text, time_left):
        self.calls += 1
        if self.fails is not None:
            raise self.fails
        return providers().EmbeddingReply(vector=list(VECTOR), input_tokens=10, model=self.model)


class Generator:
    model = GENERATION_MODEL

    def __init__(self) -> None:
        self.messages: list[str] = []

    def generate(self, instructions, message, time_left):
        self.messages.append(message)
        return providers().GenerationReply(
            text=ANSWER,
            input_tokens=1000,
            output_tokens=100,
            model=GENERATION_MODEL,
            cut_off=False,
            service_tier="default",
            cached_tokens=0,
            cache_write_tokens=0,
            reasoning_tokens=0,
        )


@pytest.fixture
def n_set(monkeypatch):
    monkeypatch.setattr("wixqa_rag.hybrid.CANDIDATES_PER_LIST", 50)


def config_of(name: str):
    return importlib.import_module("wixqa_rag.pipelineconfig").read(CONFIGS / f"{name}.json")


def ask(config_name: str, search_of, embedder=None):
    """`answer` of `hxb-002` with the doubles; returns the entry, the search and the
    generator."""
    clock = FakeClock()
    search = search_of(clock)
    generator = Generator()
    module = pipeline()
    settings = module.Settings(
        config=config_of(config_name),
        embedder=embedder or Embedder(),
        generator=generator,
        search=search,
        sleep=clock.sleep,
        clock=clock,
    )
    outcome = module.answer(QUESTION_ID, question(), settings)
    return outcome.entry, search, generator


def retrieval(passages, candidates):
    return pipeline().Retrieval(passages=passages, candidates=candidates)


# --- The new types ------------------------------------------------------------------------------


def test_a_passage_of_dense_search_has_no_places_and_no_fused_score():
    """contracts/records.md: `Passage` gains `dense_place`, `keyword_place`, `fused_score`,
    "all `None` for dense"."""
    made = passage("hx-003", 0.8)
    assert (made.dense_place, made.keyword_place, made.fused_score) == (None, None, None)


def test_a_retrieval_holds_passages_and_candidates():
    made = retrieval(dense_passages(), None)
    assert [item.article_id for item in made.passages] == ["hx-003", "hx-002", "hx-001"]
    assert made.candidates is None


# --- A dense search -----------------------------------------------------------------------------


def test_the_search_gets_the_question_the_vector_k_and_the_time_left():
    """contracts/records.md: `search(question, vector, top_k, time_left)`: the question as
    published, its vector, k of the config and the time that is left."""
    entry, search, _ = ask(
        "harness", lambda clock: Search(clock, retrieval(dense_passages(), None))
    )
    assert entry["status"] == "answered"
    assert len(search.calls) == 1
    asked, vector, top_k, time_left = search.calls[0]
    assert asked == question()
    assert vector == VECTOR
    assert top_k == 3
    assert 0 < time_left <= 2


def test_a_dense_entry_is_that_of_spec_3():
    """FR-011: for a dense search the entry is byte for byte that of spec 3: the sixteen
    fields in their order, no `candidates`, and each item of `retrieved` with its three
    fields only."""
    entry, _, generator = ask(
        "harness", lambda clock: Search(clock, retrieval(dense_passages(), None))
    )
    assert list(entry) == SPEC_3_ENTRY_KEYS, "no field of spec 006 in a dense entry"
    assert entry["retrieved_list"] == entry["generation_list"] == ["hx-003", "hx-002", "hx-001"]
    assert entry["retrieved"] == [
        {"article_id": "hx-003", "passage_no": 0, "similarity": 0.8017837257372732},
        {"article_id": "hx-002", "passage_no": 0, "similarity": 0.5345224838248488},
        {"article_id": "hx-001", "passage_no": 0, "similarity": 0.2672612419124244},
    ]
    assert entry["context"] == pipeline().compose_context(dense_passages())
    assert generator.messages == [pipeline().compose_message(entry["context"], question())]
    json.dumps(entry)


@pytest.mark.parametrize(
    "fails", ["unreachable", "other"], ids=["store unreachable", "another error"]
)
def test_a_failed_dense_search_is_ended_as_today_without_candidates(fails):
    """FR-010 and FR-011: as spec 3's "Search the index": status `error`, no lists, and no
    field `candidates` in a dense run."""
    error = store().Unreachable() if fails == "unreachable" else RuntimeError("broken")
    entry, search, generator = ask("harness", lambda clock: Search(clock, fails=error))
    assert [call[0] for call in search.calls] == [question()], "the search was called once"
    assert list(entry) == SPEC_3_ENTRY_KEYS
    assert entry["status"] == "error"
    assert entry["retrieved"] is None and entry["retrieved_list"] is None
    assert generator.messages == []


# --- A hybrid search ----------------------------------------------------------------------------


def test_a_hybrid_entry_has_candidates_and_the_places_of_each_passage(n_set):
    """FR-009; contracts/records.md, "An entry of `results.jsonl` of a hybrid run": the lists
    of the first k fused passages, `candidates` as the search gave it, and in each item of
    `retrieved` the three fields of spec 3 followed by `dense_place`, `keyword_place` and
    `fused_score`."""
    entry, search, generator = ask(
        "harness-hybrid", lambda clock: Search(clock, retrieval(hybrid_passages(), CANDIDATES))
    )
    assert entry["status"] == "answered"
    assert search.calls[0][2] == 3, "the search is asked for k passages"
    assert entry["retrieved_list"] == ["hx-002", "hx-006", "hx-003"]
    assert entry["generation_list"] == ["hx-002", "hx-006", "hx-003"], (
        "FR-008: the generation list is the retrieved list, passed whole and in that order"
    )
    assert entry["candidates"] == CANDIDATES
    assert [list(item) for item in entry["retrieved"]] == [
        ["article_id", "passage_no", "similarity", "dense_place", "keyword_place", "fused_score"]
    ] * 3
    assert [
        (item["article_id"], item["dense_place"], item["keyword_place"])
        for item in entry["retrieved"]
    ] == [("hx-002", 2, 2), ("hx-006", 6, 1), ("hx-003", 1, None)]
    for item in entry["retrieved"]:
        assert type(item["fused_score"]) is float
        assert item["fused_score"] == float(SCORES[item["article_id"]])
    assert entry["context"] == pipeline().compose_context(hybrid_passages())
    assert generator.messages == [pipeline().compose_message(entry["context"], question())]
    assert set(SPEC_3_ENTRY_KEYS) | {"candidates"} == set(entry)
    json.dumps(entry)


def test_a_hybrid_entry_with_an_empty_keyword_list_keeps_it(n_set):
    """User Story 1, scenario 3: a question that shares no word with any passage has an
    empty keyword list, and its record keeps it as such."""
    candidates = {"dense": CANDIDATES["dense"], "keyword": []}
    passages = [
        passage(
            "hx-003",
            0.8017837257372732,
            dense_place=1,
            keyword_place=None,
            fused_score=Fraction(1, 61),
        ),
        passage(
            "hx-002",
            0.5345224838248488,
            dense_place=2,
            keyword_place=None,
            fused_score=Fraction(1, 62),
        ),
        passage(
            "hx-001",
            0.2672612419124244,
            dense_place=3,
            keyword_place=None,
            fused_score=Fraction(1, 63),
        ),
    ]
    entry, _, _ = ask(
        "harness-hybrid", lambda clock: Search(clock, retrieval(passages, candidates))
    )
    assert entry["candidates"] == {"dense": CANDIDATES["dense"], "keyword": []}
    assert [item["keyword_place"] for item in entry["retrieved"]] == [None, None, None]


def test_after_a_failed_embedding_no_search_is_made(n_set):
    """FR-010 and the edge case "the embedding of a question fails": "Neither search is
    made"; the entry is that of spec 3 with `candidates` `null`."""
    failing = Embedder(fails=providers().FailureForGood("the stand-in fails for good"))
    entry, search, generator = ask(
        "harness-hybrid",
        lambda clock: Search(clock, retrieval(hybrid_passages(), CANDIDATES)),
        embedder=failing,
    )
    assert search.calls == []
    assert generator.messages == []
    assert entry["status"] == "error"
    assert entry["retrieved"] is None and entry["retrieved_list"] is None
    assert "candidates" in entry and entry["candidates"] is None


@pytest.mark.parametrize(
    "fails", ["unreachable", "other"], ids=["store unreachable", "another error"]
)
def test_a_failed_hybrid_search_ends_the_question_as_error_with_candidates_null(n_set, fails):
    """FR-010: "when either search fails ... the question ends as it does today when the
    search fails", `error`, without lists; data-model.md: `candidates` "`null` exactly when
    `retrieved` is `null`"."""
    error = store().Unreachable() if fails == "unreachable" else RuntimeError("broken")
    entry, search, generator = ask("harness-hybrid", lambda clock: Search(clock, fails=error))
    assert [call[0] for call in search.calls] == [question()], "the search was called once"
    assert entry["status"] == "error"
    assert entry["reason"].startswith("the search of the index failed")
    for field in ("retrieved", "retrieved_list", "generation_list", "context"):
        assert entry[field] is None, field
    assert "candidates" in entry and entry["candidates"] is None
    assert generator.messages == []


def test_a_hybrid_search_that_passes_the_time_limit_ends_as_timeout_with_candidates_null(n_set):
    """FR-010: "when ... the time of the question passes during the searches, the question
    ends as it does today when ... the time passes, without lists"."""
    entry, _, generator = ask(
        "harness-hybrid",
        lambda clock: Search(clock, retrieval(hybrid_passages(), CANDIDATES), seconds=5.0),
    )
    assert entry["status"] == "timeout"
    for field in ("retrieved", "retrieved_list", "generation_list", "context"):
        assert entry[field] is None, field
    assert "candidates" in entry and entry["candidates"] is None
    assert generator.messages == []
