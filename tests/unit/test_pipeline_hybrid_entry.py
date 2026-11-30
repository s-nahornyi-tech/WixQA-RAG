"""The entry of one question when the run retrieves with the hybrid recipe (task T021 of
specs/006-exp-hybrid-search/tasks.md): `answer` of `src/wixqa_rag/pipeline.py`, with doubles
for the embedder, the generator, the two retrieval functions, the wait and the clock.

Covers:

- contracts/records.md, "Python names": `Settings.search` is unchanged, `search(vector, top_k,
  time_left)` returning `Passage` values (spec 3), and a dense run sets only it;
  `Settings.retrieve` is new, with the default `None`: `retrieve(question, vector, top_k,
  time_left)` returning a `Retrieval` of `passages` and `candidates`; a hybrid run sets it and
  the pipeline calls it in place of `search`; when it is `None`, the pipeline calls `search`
  and writes the entry as today; `Passage` gains `dense_place`, `keyword_place`,
  `fused_score`, all `None` for dense, and an entry writes them only when they are not `None`;
- spec.md, FR-008 and FR-009, and contracts/records.md, "An entry of `results.jsonl` of a
  hybrid run": the entry of a hybrid run has `candidates` and, in each item of `retrieved`,
  `dense_place`, `keyword_place` and `fused_score`, in this order after spec 3's three fields;
  `fused_score` is the `float` of the exact score (for `hx-006` of `hxb-002`, 127/4026,
  0.03154495777446597);
- FR-011: for a dense run the entry is byte for byte that of spec 3: no `candidates`, no
  places;
- FR-010 and the edge cases "the embedding of a question fails" and "either search fails or
  does not answer in time": after a failed embedding neither function is called; a failed or
  timed-out `retrieve` ends the question as spec 3's "Search the index" does, with no lists,
  and `candidates` is `null` (data-model.md: "`null` exactly when `retrieved` is `null`";
  AC-001: "the entry of `hxa-005` has `candidates` `null`").

**Readings these tests rest on.** `Retrieval` is made with the keywords `passages` and
`candidates`; the `candidates` of a `Retrieval` is given in the form that the entry records
(`{"dense": [...], "keyword": [...]}`, contracts/records.md) and the entry holds it as given.
Whether an entry carries `candidates` follows from `Settings.retrieve` being set, as the
contract says, and not from the config: these tests use the config `harness.json` (k = 3, a
time limit of 2 seconds) for both kinds of run, so they need neither `wixqa_rag.hybrid` nor a
value of *N*. `Passage` takes the three new fields as keywords.

The tests of spec 3 that use `search` (tests/unit/test_pipeline_answer.py,
tests/unit/test_making_abandoned.py) are not changed (tasks.md, T021). The documents named are
in specs/006-exp-hybrid-search/ unless another spec is named.
"""

import importlib
import json
from dataclasses import dataclass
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
    """Spec 3's function that searches: `search(vector, top_k, time_left)` -> passages."""

    def __init__(self, clock, result=None, fails=None) -> None:
        self.clock, self.result, self.fails = clock, result, fails
        self.calls: list[tuple] = []

    def __call__(self, vector, top_k, time_left):
        self.calls.append((list(vector), top_k, time_left))
        if self.fails is not None:
            raise self.fails
        return list(self.result)


class Retrieve:
    """The function of a hybrid run: `retrieve(question, vector, top_k, time_left)` ->
    `Retrieval`."""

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


def config_of(name: str = "harness"):
    return importlib.import_module("wixqa_rag.pipelineconfig").read(CONFIGS / f"{name}.json")


@dataclass
class Asked:
    entry: dict
    search: Search
    retrieve: Retrieve | None
    generator: Generator


def ask(*, retrieve_of=None, embedder=None, give_retrieve=True) -> Asked:
    """`answer` of `hxb-002`. Without `retrieve_of` the run is dense: `search` alone, and
    `retrieve` given as `None` (or not given at all when `give_retrieve` is false)."""
    clock = FakeClock()
    search = Search(clock, dense_passages())
    retrieve = None if retrieve_of is None else retrieve_of(clock)
    generator = Generator()
    module = pipeline()
    parts = {
        "config": config_of(),
        "embedder": embedder or Embedder(),
        "generator": generator,
        "search": search,
        "sleep": clock.sleep,
        "clock": clock,
    }
    if give_retrieve or retrieve is not None:
        parts["retrieve"] = retrieve
    outcome = module.answer(QUESTION_ID, question(), module.Settings(**parts))
    return Asked(outcome.entry, search, retrieve, generator)


def retrieval(passages, candidates):
    return pipeline().Retrieval(passages=passages, candidates=candidates)


def hybrid(clock, **keywords):
    keywords.setdefault("result", retrieval(hybrid_passages(), CANDIDATES))
    return Retrieve(clock, **keywords)


# --- The new types ------------------------------------------------------------------------------


def test_a_passage_of_dense_search_has_no_places_and_no_fused_score():
    """contracts/records.md: `Passage` gains `dense_place`, `keyword_place`, `fused_score`,
    "all `None` for dense"."""
    made = passage("hx-003", 0.8)
    assert (made.dense_place, made.keyword_place, made.fused_score) == (None, None, None)


def test_a_retrieval_holds_passages_and_candidates():
    made = retrieval(hybrid_passages(), CANDIDATES)
    assert [item.article_id for item in made.passages] == ["hx-002", "hx-006", "hx-003"]
    assert made.candidates == CANDIDATES


def test_retrieve_is_none_when_it_is_not_given():
    """contracts/records.md: `Settings.retrieve` is new, "with the default `None`"."""
    clock = FakeClock()
    settings = pipeline().Settings(
        config=config_of(),
        embedder=Embedder(),
        generator=Generator(),
        search=Search(clock, dense_passages()),
        sleep=clock.sleep,
        clock=clock,
    )
    assert settings.retrieve is None


# --- A dense run --------------------------------------------------------------------------------


@pytest.mark.parametrize("give_retrieve", [True, False], ids=["retrieve-none", "not-given"])
def test_a_dense_entry_is_that_of_spec_3(give_retrieve):
    """FR-011; contracts/records.md: with `retrieve` `None`, the pipeline calls `search`
    (spec 3's signature) and writes the entry as today: the sixteen fields in their order,
    no `candidates`, each item of `retrieved` with its three fields only."""
    asked = ask(give_retrieve=give_retrieve)
    entry = asked.entry
    assert len(asked.search.calls) == 1
    vector, top_k, time_left = asked.search.calls[0]
    assert vector == VECTOR and top_k == 3 and 0 < time_left <= 2
    assert list(entry) == SPEC_3_ENTRY_KEYS, "no field of spec 006 in a dense entry"
    assert entry["retrieved_list"] == entry["generation_list"] == ["hx-003", "hx-002", "hx-001"]
    assert entry["retrieved"] == [
        {"article_id": "hx-003", "passage_no": 0, "similarity": 0.8017837257372732},
        {"article_id": "hx-002", "passage_no": 0, "similarity": 0.5345224838248488},
        {"article_id": "hx-001", "passage_no": 0, "similarity": 0.2672612419124244},
    ]
    assert entry["context"] == pipeline().compose_context(dense_passages())
    assert asked.generator.messages == [pipeline().compose_message(entry["context"], question())]
    json.dumps(entry)


@pytest.mark.parametrize("fails", ["unreachable", "other"], ids=["store-unreachable", "other"])
def test_a_failed_dense_search_is_ended_as_today_without_candidates(fails):
    """FR-010 and FR-011: as spec 3's "Search the index": status `error`, no lists, and no
    field `candidates`, with `retrieve` given as `None`."""
    error = store().Unreachable() if fails == "unreachable" else RuntimeError("broken")
    clock = FakeClock()
    search = Search(clock, fails=error)
    module = pipeline()
    settings = module.Settings(
        config=config_of(),
        embedder=Embedder(),
        generator=Generator(),
        search=search,
        sleep=clock.sleep,
        clock=clock,
        retrieve=None,
    )
    entry = module.answer(QUESTION_ID, question(), settings).entry
    assert len(search.calls) == 1
    assert list(entry) == SPEC_3_ENTRY_KEYS
    assert entry["status"] == "error"
    assert entry["retrieved"] is None and entry["retrieved_list"] is None


# --- A hybrid run -------------------------------------------------------------------------------


def test_retrieve_gets_the_question_the_vector_k_and_the_time_left_and_search_is_not_called():
    """contracts/records.md: `retrieve(question, vector, top_k, time_left)`, "called in place
    of `search`": the question as published, its vector, k of the config and the time left."""
    asked = ask(retrieve_of=hybrid)
    assert asked.entry["status"] == "answered"
    assert asked.search.calls == [], "the pipeline calls `retrieve` in place of `search`"
    assert len(asked.retrieve.calls) == 1
    asked_question, vector, top_k, time_left = asked.retrieve.calls[0]
    assert asked_question == question()
    assert vector == VECTOR
    assert top_k == 3
    assert 0 < time_left <= 2


def test_a_hybrid_entry_has_candidates_and_the_places_of_each_passage():
    """FR-009; contracts/records.md, "An entry of `results.jsonl` of a hybrid run": the
    lists of the first k fused passages, `candidates` as `retrieve` gave it, and in each item
    of `retrieved` the three fields of spec 3 followed by `dense_place`, `keyword_place` and
    `fused_score`."""
    asked = ask(retrieve_of=hybrid)
    entry = asked.entry
    assert entry["status"] == "answered"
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
    assert [item["fused_score"] for item in entry["retrieved"]] == [
        0.03225806451612903,
        0.03154495777446597,
        0.01639344262295082,
    ], "contracts/records.md, the entry of hxb-002: the float of each exact score"
    assert entry["context"] == pipeline().compose_context(hybrid_passages())
    assert asked.generator.messages == [pipeline().compose_message(entry["context"], question())]
    assert set(SPEC_3_ENTRY_KEYS) | {"candidates"} == set(entry)
    json.dumps(entry)


def test_a_hybrid_entry_with_an_empty_keyword_list_keeps_it():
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
    asked = ask(retrieve_of=lambda clock: hybrid(clock, result=retrieval(passages, candidates)))
    assert asked.entry["candidates"] == {"dense": CANDIDATES["dense"], "keyword": []}
    assert [item["keyword_place"] for item in asked.entry["retrieved"]] == [None, None, None]


def test_after_a_failed_embedding_neither_function_is_called():
    """FR-010 and the edge case "the embedding of a question fails": "Neither search is
    made"; the entry is that of spec 3 with `candidates` `null`."""
    failing = Embedder(fails=providers().FailureForGood("the stand-in fails for good"))
    asked = ask(retrieve_of=hybrid, embedder=failing)
    assert asked.retrieve.calls == [] and asked.search.calls == []
    assert asked.generator.messages == []
    assert asked.entry["status"] == "error"
    assert asked.entry["retrieved"] is None and asked.entry["retrieved_list"] is None
    assert "candidates" in asked.entry and asked.entry["candidates"] is None


@pytest.mark.parametrize("fails", ["unreachable", "other"], ids=["store-unreachable", "other"])
def test_a_failed_retrieve_ends_the_question_as_error_with_candidates_null(fails):
    """FR-010: "when either search fails ... the question ends as it does today when the
    search fails", `error`, without lists; data-model.md: `candidates` "`null` exactly when
    `retrieved` is `null`"."""
    error = store().Unreachable() if fails == "unreachable" else RuntimeError("broken")
    asked = ask(retrieve_of=lambda clock: hybrid(clock, fails=error))
    entry = asked.entry
    assert [call[0] for call in asked.retrieve.calls] == [question()]
    assert asked.search.calls == []
    assert entry["status"] == "error"
    assert entry["reason"].startswith("the search of the index failed")
    for field in ("retrieved", "retrieved_list", "generation_list", "context"):
        assert entry[field] is None, field
    assert "candidates" in entry and entry["candidates"] is None
    assert asked.generator.messages == []


def test_a_retrieve_that_passes_the_time_limit_ends_as_timeout_with_candidates_null():
    """FR-010: "when ... the time of the question passes during the searches, the question
    ends as it does today when ... the time passes, without lists"."""
    asked = ask(retrieve_of=lambda clock: hybrid(clock, seconds=5.0))
    entry = asked.entry
    assert entry["status"] == "timeout"
    for field in ("retrieved", "retrieved_list", "generation_list", "context"):
        assert entry[field] is None, field
    assert "candidates" in entry and entry["candidates"] is None
    assert asked.generator.messages == []
