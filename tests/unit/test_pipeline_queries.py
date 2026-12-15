"""The setting `retrieval.queries` in `pipeline.answer` (specs/017-exp-query-decomposition:
spec.md, FR-002 to FR-007), with doubles of this file for the embedder, the generator, the
search and the reranker, and a clock of the test.

Covers:

- FR-002: before the embedding, one call to the generation model with the instructions of
  the recipe and the question as its message; the queries of its reply are searched;
- FR-003: the queries are embedded in one embedding call (one query: `embed`, as before);
  each query is searched for the candidates (the reranker's with a reranker);
- FR-004: the lists are merged by `queries.merge`; the retrieved list is the merged list;
  each item of `retrieved` has `query_places`;
- FR-005: the reranker scores the candidates against the question as published, not a query;
  the message to the generation model holds the question as published;
- FR-006: the decomposition counts: its call is one of `model_calls`, its tokens are in
  `tokens` with those of the generation model, its latency in the question's; the entry has
  `queries` last, with the queries, whether they come from the reply, the reason of a
  fallback and the tokens of the decomposition;
- FR-007: a reply that is not sound, a failure of the call (temporary or for good) and a
  call that runs out of its own time limit all fall back to the question itself, searched as
  before; the question goes on and is answered; the failed call is counted without tokens;
- without the setting, no decomposition call and no key `queries`.

What fails before the feature is implemented: the config has no attribute `queries`, and the
module `wixqa_rag.queries` does not exist.
"""

import dataclasses
import importlib
import json

import pytest
from _skeleton_helpers import CONFIGS, FakeClock

QUESTION = "How do I connect my domain and set up a mailbox for it?"


def pipeline():
    return importlib.import_module("wixqa_rag.pipeline")


def providers():
    return importlib.import_module("wixqa_rag.providers")


def config(queries="decompose-luna-v1", **changes):
    read = importlib.import_module("wixqa_rag.pipelineconfig").read
    found = read(CONFIGS / "harness.json")
    if queries is not None:
        found = dataclasses.replace(found, queries=queries)
    return dataclasses.replace(found, **changes)


# Each query's list: (article, passage number), best first; a vector names its query.
LISTS = {
    QUESTION: [("hx-001", 0), ("hx-002", 0), ("hx-003", 0), ("hx-004", 0)],
    "connect a domain": [("hx-001", 0), ("hx-001", 1), ("hx-003", 0), ("hx-005", 0)],
    "create a mailbox": [("hx-002", 0), ("hx-001", 0), ("hx-004", 0), ("hx-006", 0)],
}


class Embedder:
    model = "stand-in-embedding"

    def __init__(self) -> None:
        self.single: list[str] = []
        self.batches: list[list[str]] = []

    def embed(self, text, time_left):
        self.single.append(text)
        return providers().EmbeddingReply(vector=[text], input_tokens=7, model=self.model)

    def embed_all(self, texts, time_left):
        self.batches.append(list(texts))
        return providers().EmbeddingsReply(
            vectors=[[text] for text in texts], input_tokens=5 * len(texts), model=self.model
        )


def reply(text, input_tokens=100, output_tokens=10):
    return providers().GenerationReply(
        text=text,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        model="stand-in-generation",
        cut_off=False,
        service_tier="default",
        cached_tokens=0,
        cache_write_tokens=0,
        reasoning_tokens=0,
    )


class Generator:
    """The first call is the decomposition: `decomposition` is its reply text or an exception
    to raise; every later call answers."""

    model = "stand-in-generation"

    def __init__(self, clock, decomposition, seconds=0.0) -> None:
        self.clock = clock
        self.decomposition = decomposition
        self.seconds = seconds
        self.calls: list[tuple[str, str, float]] = []

    def generate(self, instructions, message, time_left):
        self.calls.append((instructions, message, time_left))
        if len(self.calls) == 1 and self.decomposition is not None:
            self.clock.advance(self.seconds)
            if isinstance(self.decomposition, Exception):
                raise self.decomposition
            return reply(self.decomposition, 40, 12)
        return reply("Open Settings > Domains.", 1000, 100)


class Search:
    def __init__(self) -> None:
        self.asked: list[tuple[str, int]] = []

    def __call__(self, vector, top_k, time_left):
        (query,) = vector
        self.asked.append((query, top_k))
        return [
            pipeline().Passage(
                article_id=article,
                passage_no=number,
                text=f"Passage {number} of {article}.",
                similarity=1.0 - place / 100,
                url=f"https://example.com/{article}",
            )
            for place, (article, number) in enumerate(LISTS[query][:top_k], 1)
        ]


class Reranker:
    candidates = 4

    def __init__(self) -> None:
        self.questions: list[str] = []

    def score(self, question, text, *, article_id=None, position=0):
        self.questions.append(question)
        return float(-position)


class World:
    def __init__(self, decomposition, *, seconds=0.0, reranker=None, **changes) -> None:
        self.clock = FakeClock()
        self.embedder = Embedder()
        self.generator = Generator(self.clock, decomposition, seconds)
        self.search = Search()
        self.settings = pipeline().Settings(
            config=config(**changes),
            embedder=self.embedder,
            generator=self.generator,
            search=self.search,
            sleep=self.clock.sleep,
            clock=self.clock,
            reranker=reranker,
        )

    def answer(self):
        return pipeline().answer("hxa-001", QUESTION, self.settings)


TWO = json.dumps({"queries": ["connect a domain", "create a mailbox"]})


# --- The decomposition --------------------------------------------------------------------------


def test_the_first_call_is_the_decomposition_of_the_question():
    queries = importlib.import_module("wixqa_rag.queries")
    world = World(TWO)
    world.answer()
    instructions, message, time_left = world.generator.calls[0]
    assert instructions == queries.INSTRUCTIONS
    assert message == QUESTION
    assert time_left <= queries.TIME_LIMIT_SECONDS


def test_the_queries_are_embedded_in_one_call_and_each_is_searched():
    world = World(TWO)
    world.answer()
    assert world.embedder.batches == [["connect a domain", "create a mailbox"]]
    assert world.embedder.single == []
    # Without a reranker and a selection, each query is searched for k = 3.
    assert world.search.asked == [("connect a domain", 3), ("create a mailbox", 3)]


def test_one_query_is_embedded_as_before():
    world = World(json.dumps({"queries": [QUESTION]}))
    world.answer()
    assert world.embedder.single == [QUESTION]
    assert world.embedder.batches == []


def test_the_retrieved_list_is_the_merged_list_with_the_places():
    outcome = World(TWO).answer()
    entry = outcome.entry
    assert entry["status"] == "answered", entry
    # connect: hx-001/0, hx-001/1, hx-003/0; mailbox: hx-002/0, hx-001/0, hx-004/0.
    # hx-001/0: 1/61 + 1/62; then hx-002/0 (1/61, query 2); hx-001/1 and hx-004... cut at 3.
    assert entry["retrieved_list"] == ["hx-001", "hx-002", "hx-001"]
    assert [item["query_places"] for item in entry["retrieved"]] == [
        [1, 2],
        [None, 1],
        [2, None],
    ]
    assert entry["generation_list"] == ["hx-001", "hx-002", "hx-001"]


def test_the_calls_tokens_and_the_entry_record_the_decomposition():
    outcome = World(TWO).answer()
    entry = outcome.entry
    assert [call.model for call in outcome.calls] == [
        "stand-in-generation",
        "stand-in-embedding",
        "stand-in-generation",
    ]
    assert entry["model_calls"] == 3
    assert entry["tokens"] == [
        {"model": "stand-in-embedding", "input_tokens": 10, "output_tokens": 0},
        {"model": "stand-in-generation", "input_tokens": 1040, "output_tokens": 112},
    ]
    assert list(entry)[-1] == "queries"
    assert entry["queries"] == {
        "queries": ["connect a domain", "create a mailbox"],
        "decomposed": True,
        "fallback": None,
        "input_tokens": 40,
        "output_tokens": 12,
    }


def test_the_latency_holds_the_decomposition():
    entry = World(TWO, seconds=1.5).answer().entry
    assert entry["latency_seconds"] == pytest.approx(1.5)


def test_the_reranker_scores_against_the_question_and_the_message_holds_it():
    reranker = Reranker()
    world = World(TWO, reranker=reranker, reranking="stand-in")
    entry = world.answer().entry
    assert entry["status"] == "answered", entry
    assert set(reranker.questions) == {QUESTION}
    # Each query is searched for the reranker's candidates.
    assert world.search.asked == [("connect a domain", 4), ("create a mailbox", 4)]
    assert len(entry["retrieved"]) == 4
    assert world.generator.calls[-1][1].endswith("Question: " + QUESTION)


# --- The fallback -------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("decomposition", "fallback", "tokens"),
    [
        ("connect a domain", "the reply is not a JSON object", (40, 12)),
        ('{"queries": []}', "the reply has not 1 to 3 queries", (40, 12)),
    ],
)
def test_an_unsound_reply_falls_back_to_the_question(decomposition, fallback, tokens):
    world = World(decomposition)
    outcome = world.answer()
    entry = outcome.entry
    assert entry["status"] == "answered", entry
    assert world.embedder.single == [QUESTION]
    assert world.search.asked == [(QUESTION, 3)]
    assert entry["retrieved_list"] == ["hx-001", "hx-002", "hx-003"]
    assert [item["query_places"] for item in entry["retrieved"]] == [[1], [2], [3]]
    assert entry["model_calls"] == 3
    assert entry["queries"] == {
        "queries": [QUESTION],
        "decomposed": False,
        "fallback": fallback,
        "input_tokens": tokens[0],
        "output_tokens": tokens[1],
    }


def test_a_failed_call_falls_back_and_counts_without_tokens():
    failure = providers().TemporaryFailure("the provider reported an overload (HTTP 503)")
    world = World(failure)
    outcome = world.answer()
    entry = outcome.entry
    assert entry["status"] == "answered", entry
    assert outcome.calls[0].input_tokens is None
    assert entry["model_calls"] == 3
    assert len(world.generator.calls) == 2, "the decomposition is not tried again"
    assert entry["queries"] == {
        "queries": [QUESTION],
        "decomposed": False,
        "fallback": "the call failed: the provider reported an overload (HTTP 503)",
        "input_tokens": None,
        "output_tokens": None,
    }


def test_a_failure_for_good_falls_back_as_well():
    failure = providers().FailureForGood("the provider rejected the request (HTTP 400)")
    entry = World(failure).answer().entry
    assert entry["status"] == "answered", entry
    assert entry["queries"]["fallback"] == (
        "the call failed: the provider rejected the request (HTTP 400)"
    )


def test_a_failure_about_the_run_is_raised():
    failure = providers().RunFailure("the provider rejected the key (HTTP 401)")
    with pytest.raises(providers().RunFailure):
        World(failure).answer()


def test_a_question_whose_time_ends_during_the_decomposition_ends_as_timeout():
    entry = World(TWO, seconds=5.0).answer().entry
    assert entry["status"] == "timeout"
    assert "the decomposition of the question" in entry["reason"]
    assert entry["retrieved_list"] is None
    assert entry["queries"] is None


# --- Without the setting ------------------------------------------------------------------------


def test_without_the_setting_there_is_no_decomposition():
    world = World(None, queries=None)
    entry = world.answer().entry
    assert len(world.generator.calls) == 1
    assert world.embedder.single == [QUESTION]
    assert "queries" not in entry
    assert all("query_places" not in item for item in entry["retrieved"])
    assert entry["model_calls"] == 2
