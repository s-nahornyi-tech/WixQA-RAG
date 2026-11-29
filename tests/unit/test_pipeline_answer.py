"""One question from its start to its end (task T056 of spec 3): `answer` of
`src/wixqa_rag/pipeline.py`, with doubles for the embedder, the generator, the search, the
wait and the clock.

Covers:

- spec.md, FR-001 (embed once, search once, one request, the answer with its sources),
  FR-004 (both lists from what was actually used), FR-006, FR-007 (the five statuses of a
  question that was asked, each by its cause), FR-008 (a model call; a temporary failure is
  tried again after a wait, while the calls are below the limit and the time is not over),
  FR-009 (the time limit covers the calls, the waits and the search; the latency) and FR-010
  (what the entry holds for each status);
- data-model.md, "How a question ends": one test for every row of the table, and "An entry of
  `results.jsonl`": the fields of the entry by status;
- contracts/pipeline.md, "`wixqa_rag.pipeline`": `Settings`, `answer`, `Outcome`, `Call`,
  and rules 1 to 3.

    Settings(config=, embedder=, generator=, search=, sleep=, clock=)
    answer(question_id, question, settings) -> Outcome      # .entry, .calls
    Call                                                    # model, input_tokens, output_tokens

**Readings that these tests rest on**, where the contract names the parts of `Settings` in
words and not as fields: the six parts are given by the names `config`, `embedder`,
`generator`, `search`, `sleep` and `clock`; the config is the `PipelineConfig` that
`pipelineconfig.read` returns; the clock is a function without arguments that returns
seconds. The doubles keep the rules of `providers`: a call that would last longer than its
`time_left` lasts `time_left` and raises `TemporaryFailure`. Time passes only on the clock of
the test: no test waits. The config is `tests/data/configs/harness.json`: k = 3, a time limit
of 2 seconds, 4 model calls, a wait of 0.1 seconds. The documents named are in
specs/003-end-to-end-skeleton/.
"""

import hashlib
import importlib

import pytest
from _skeleton_helpers import CONFIGS, FakeClock, articles, nearest, questions

QUESTION_ID = "hxa-001"
EMBEDDING_MODEL = "stand-in-embedding"
GENERATION_MODEL = "stand-in-generation"
VECTOR = [3, 2, 1, 0, 0, 0]
ANSWER = "Open Settings > Domains, select Connect a domain, and enter the domain name."
SENTENCE = "I don't know."
USAGE = {
    "service_tier": "default",
    "cached_tokens": 0,
    "cache_write_tokens": 0,
    "reasoning_tokens": 0,
}
ENTRY_FIELDS = {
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
}
TIMEOUT, MAX_CALLS, WAIT, TOP_K = 2, 4, 0.1, 3


def pipeline():
    """Import the module; it fails while `src/wixqa_rag/pipeline.py` does not exist."""
    return importlib.import_module("wixqa_rag.pipeline")


def providers():
    return importlib.import_module("wixqa_rag.providers")


def question() -> str:
    return questions()[QUESTION_ID]["question"]


def sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


class Step:
    """What one call of a double does: how long it lasts, and what it returns or raises."""

    def __init__(self, result, seconds: float = 0.0) -> None:
        self.result = result
        self.seconds = seconds


def out_of_time():
    return providers().TemporaryFailure("the call did not return within the time left")


class ProviderDouble:
    """The common part of the two provider doubles: the steps in order, the last repeated."""

    def __init__(self, clock: FakeClock, steps: list[Step]) -> None:
        self.clock = clock
        self.steps = steps
        self.calls: list[dict] = []

    def _next(self, time_left: float):
        step = self.steps[min(len(self.calls), len(self.steps)) - 1]
        assert time_left > 0, "a call is made only while time is left"
        if step.seconds > time_left:
            # contracts/pipeline.md, rule 2: the call lasts `time_left` and raises.
            self.clock.advance(time_left)
            raise out_of_time()
        self.clock.advance(step.seconds)
        if isinstance(step.result, Exception):
            raise step.result
        return step.result


class EmbedderDouble(ProviderDouble):
    model = EMBEDDING_MODEL

    def embed(self, text, time_left):
        self.calls.append({"text": text, "time_left": time_left, "at": self.clock.now})
        return self._next(time_left)


class GeneratorDouble(ProviderDouble):
    model = GENERATION_MODEL

    def generate(self, instructions, message, time_left):
        self.calls.append(
            {
                "instructions": instructions,
                "message": message,
                "time_left": time_left,
                "at": self.clock.now,
            }
        )
        return self._next(time_left)


class SearchDouble:
    """The function that searches: `search(vector, top_k, time_left)` returns `Passage`
    values, here the nearest passages of the example index, or the passages a test gives."""

    def __init__(self, clock: FakeClock, seconds: float = 0.0, fails=None, passages=None) -> None:
        self.clock = clock
        self.seconds = seconds
        self.fails = fails
        self.passages = passages
        self.calls: list[dict] = []

    def __call__(self, vector, top_k, time_left):
        self.calls.append({"vector": list(vector), "top_k": top_k, "time_left": time_left})
        assert time_left > 0, "the search is made only while time is left"
        if self.seconds > time_left:
            # contracts/pipeline.md, `store.search`: the statement limit is `time_left`.
            self.clock.advance(time_left)
            raise RuntimeError("the vector store did not answer within the time left")
        self.clock.advance(self.seconds)
        if self.fails is not None:
            raise self.fails
        if self.passages is not None:
            return list(self.passages)[:top_k]
        return example_passages(vector, top_k)


def example_passages(vector=VECTOR, top_k: int = TOP_K) -> list:
    urls = {article["id"]: article["url"] for article in articles()}
    return [
        pipeline().Passage(
            article_id=article_id,
            passage_no=number,
            text=text,
            similarity=similarity,
            url=urls[article_id],
        )
        for article_id, number, text, similarity in nearest(vector, top_k)
    ]


def embedded(tokens: int = 10):
    return providers().EmbeddingReply(
        vector=list(VECTOR), input_tokens=tokens, model=EMBEDDING_MODEL
    )


def generated(text: str = ANSWER, tokens=(1000, 100), *, cut_off: bool = False, model=None):
    return providers().GenerationReply(
        text=text,
        input_tokens=tokens[0],
        output_tokens=tokens[1],
        model=model or GENERATION_MODEL,
        cut_off=cut_off,
        service_tier="default",
        cached_tokens=0,
        cache_write_tokens=0,
        reasoning_tokens=0,
    )


def temporary():
    return providers().TemporaryFailure("the provider reported an overload (HTTP 503)")


def for_good():
    return providers().FailureForGood("the provider rejected the request (HTTP 400)")


def about_the_run():
    return providers().RunFailure("the provider rejected the key (HTTP 401)")


class Scene:
    """One question with its doubles; `run()` asks it and keeps the outcome."""

    def __init__(self, embedding=None, generation=None, search=None) -> None:
        self.clock = FakeClock()
        self.embedder = EmbedderDouble(self.clock, embedding or [Step(embedded())])
        self.generator = GeneratorDouble(self.clock, generation or [Step(generated())])
        self.search = search or SearchDouble(self.clock)
        self.search.clock = self.clock
        self.started = self.clock.now

    def run(self):
        config = importlib.import_module("wixqa_rag.pipelineconfig").read(CONFIGS / "harness.json")
        module = pipeline()
        settings = module.Settings(
            config=config,
            embedder=self.embedder,
            generator=self.generator,
            search=self.search,
            sleep=self.clock.sleep,
            clock=self.clock,
        )
        self.outcome = module.answer(QUESTION_ID, question(), settings)
        self.entry = self.outcome.entry
        return self.entry

    @property
    def calls(self) -> list[tuple]:
        return [(call.model, call.input_tokens, call.output_tokens) for call in self.outcome.calls]

    @property
    def passed(self) -> float:
        return self.clock.now - self.started


def search_of(seconds: float = 0.0, fails=None, passages=None) -> SearchDouble:
    return SearchDouble(None, seconds, fails, passages)


EMBEDDING_TOKENS = {"model": EMBEDDING_MODEL, "input_tokens": 10, "output_tokens": 0}
EMBEDDING_CALL = (EMBEDDING_MODEL, 10, 0)
NO_EMBEDDING = (EMBEDDING_MODEL, None, None)
NO_GENERATION = (GENERATION_MODEL, None, None)
LISTS = ["hx-001", "hx-002", "hx-003"]


def assert_nothing_but_the_status(entry: dict, status: str, model_calls: int, tokens: list) -> None:
    """data-model.md, "How a question ends": "Nothing: both lists absent"; "An entry of
    `results.jsonl`", the column of `error`, `timeout`, `call_limit` before the search
    returned."""
    assert set(entry) == ENTRY_FIELDS, "the sixteen fields of an entry without `cost_usd`"
    assert entry["question_id"] == QUESTION_ID
    assert entry["status"] == status
    for field in ("retrieved_list", "retrieved", "generation_list", "context"):
        assert entry[field] is None, field
    assert_no_answer_fields(entry)
    assert entry["tokens"] == tokens
    assert entry["model_calls"] == model_calls
    assert_a_reason(entry)


def assert_no_answer_fields(entry: dict) -> None:
    for field in (
        "answer",
        "answer_sha256",
        "sources",
        "model_reported",
        "answer_cut_off",
        "generation_usage",
    ):
        assert entry[field] is None, field


def assert_a_reason(entry: dict) -> None:
    """FR-010: "a short reason that contains no secret"; data-model.md, `reason`: "what
    happened, in one line"."""
    assert isinstance(entry["reason"], str) and entry["reason"].strip()
    assert "\n" not in entry["reason"]


def assert_lists_and_context(entry: dict, status: str, model_calls: int) -> None:
    """data-model.md, "How a question ends": "Both lists, the retrieved items, the
    context"."""
    assert set(entry) == ENTRY_FIELDS
    assert entry["status"] == status
    assert entry["retrieved_list"] == LISTS
    assert entry["generation_list"] == LISTS
    assert [(item["article_id"], item["passage_no"]) for item in entry["retrieved"]] == [
        (article, 0) for article in LISTS
    ]
    assert entry["context"] == pipeline().compose_context(example_passages())
    assert entry["model_calls"] == model_calls


# --- Read the reply: `answered` and `no_answer` -------------------------------------------------


def test_an_answered_question_has_the_entry_of_the_contract():
    """data-model.md, "How a question ends", "Any other text that is not empty: `answered`";
    "An entry of `results.jsonl`", the column `answered`; contracts/records.md, the entry of
    `hxa-001`, without `cost_usd`, "which the caller computes" (contracts/pipeline.md,
    `Outcome`). The embedder takes 0.5 seconds, the search 0.25 and the generator 1."""
    scene = Scene(
        embedding=[Step(embedded(), 0.5)],
        generation=[Step(generated(), 1.0)],
        search=search_of(0.25),
    )
    passages = example_passages()

    entry = scene.run()

    assert entry == {
        "question_id": QUESTION_ID,
        "status": "answered",
        "retrieved_list": LISTS,
        "generation_list": LISTS,
        "context": pipeline().compose_context(passages),
        "answer": ANSWER,
        "answer_sha256": sha256(ANSWER),
        "tokens": [
            EMBEDDING_TOKENS,
            {"model": GENERATION_MODEL, "input_tokens": 1000, "output_tokens": 100},
        ],
        "latency_seconds": 1.75,
        "retrieved": [
            {"article_id": found.article_id, "passage_no": 0, "similarity": found.similarity}
            for found in passages
        ],
        "sources": [{"article_id": found.article_id, "url": found.url} for found in passages],
        "model_reported": GENERATION_MODEL,
        "answer_cut_off": False,
        "model_calls": 2,
        "reason": None,
        "generation_usage": USAGE,
    }
    assert scene.calls == [EMBEDDING_CALL, (GENERATION_MODEL, 1000, 100)]


def test_an_answered_question_makes_one_embedding_call_one_search_and_one_generation_call():
    """tasks.md, T056: "an answered question makes exactly one embedding call, one search and
    one generation call" (FR-001); FR-008: "A question that is answered at the first attempt
    needs two calls. The search of the index is not a model call." Nothing waits."""
    scene = Scene()

    scene.run()

    assert (len(scene.embedder.calls), len(scene.search.calls), len(scene.generator.calls)) == (
        1,
        1,
        1,
    )
    assert scene.entry["model_calls"] == 2
    assert scene.clock.slept == []


def test_the_question_is_embedded_as_published_and_searched_with_its_vector_and_k():
    """FR-003: retrieval embeds "the text of the question, as published", and returns "the k
    passages"; contracts/pipeline.md, `Settings`: `search(vector, top_k, time_left)`."""
    scene = Scene()

    scene.run()

    assert scene.embedder.calls[0]["text"] == question()
    assert scene.search.calls[0]["vector"] == VECTOR
    assert scene.search.calls[0]["top_k"] == TOP_K


def test_the_request_holds_the_instructions_of_the_config_and_the_composed_message():
    """FR-005: the instructions and one message; contracts/pipeline.md, rule 2: the context
    of the entry is the one that was placed in the message (FR-004: "the context exactly as
    it was passed")."""
    scene = Scene()
    config = importlib.import_module("wixqa_rag.pipelineconfig").read(CONFIGS / "harness.json")

    entry = scene.run()

    request = scene.generator.calls[0]
    assert request["instructions"] == config.instructions
    assert request["message"] == pipeline().compose_message(entry["context"], question())
    assert request["message"] == entry["context"] + "\n\nQuestion: " + question()


def test_every_call_gets_the_time_that_is_left_of_the_question():
    """contracts/pipeline.md, `answer`: "it gives every call the time left"; FR-009: the time
    limit covers "the calls, the waits between them and the search". With 0.5 seconds for the
    embedding and 0.25 for the search, the three limits are 2, 1.5 and 1.25 seconds."""
    scene = Scene(embedding=[Step(embedded(), 0.5)], search=search_of(0.25))

    scene.run()

    assert scene.embedder.calls[0]["time_left"] == pytest.approx(2.0)
    assert scene.search.calls[0]["time_left"] == pytest.approx(1.5)
    assert scene.generator.calls[0]["time_left"] == pytest.approx(1.25)


def test_the_sentence_for_cannot_answer_gives_no_answer_and_no_sources():
    """data-model.md, "How a question ends": "The text, with white space removed at both
    ends, is the sentence for "cannot answer": `no_answer`: Lists, items, context, the answer
    as returned and its hash"; FR-006: "Only a question with the status `answered` has
    sources". The answer is recorded as returned, with its white space (contracts/
    pipeline.md, rule 3)."""
    returned = f"  {SENTENCE}\n"
    scene = Scene(generation=[Step(generated(returned, (2000, 5)))])

    entry = scene.run()

    assert_lists_and_context(entry, "no_answer", 2)
    assert entry["answer"] == returned
    assert entry["answer_sha256"] == sha256(returned)
    assert entry["sources"] is None
    assert entry["model_reported"] == GENERATION_MODEL
    assert entry["answer_cut_off"] is False
    assert entry["generation_usage"] == USAGE
    assert entry["reason"] is None
    assert entry["tokens"] == [
        EMBEDDING_TOKENS,
        {"model": GENERATION_MODEL, "input_tokens": 2000, "output_tokens": 5},
    ]


def test_the_sentence_among_other_text_is_an_answer():
    """spec.md, edge cases: "What happens when the answer contains the agreed sentence among
    other text? The status is `answered`." """
    scene = Scene(generation=[Step(generated(f"{SENTENCE} Ask the support team."))])

    assert scene.run()["status"] == "answered"
    assert scene.entry["sources"] is not None


def test_an_answer_that_was_cut_off_is_an_answer_and_says_so():
    """spec.md, edge cases: "A text that is not empty is an answer: the status is `answered`,
    and the entry states that the answer was cut off"; data-model.md, `answer_cut_off`."""
    scene = Scene(generation=[Step(generated("Open Settings and", (1000, 300), cut_off=True))])

    entry = scene.run()

    assert entry["status"] == "answered"
    assert entry["answer"] == "Open Settings and"
    assert entry["answer_cut_off"] is True


def test_the_entry_records_the_model_that_the_reply_reports():
    """FR-010: "the identifier of the generation model as the provider reported it", which
    may be more specific than the one of the config; the token counts stand under the model
    of the config, whose price they are multiplied with (FR-016)."""
    scene = Scene(generation=[Step(generated(model="stand-in-generation-2026-11-29"))])

    entry = scene.run()

    assert entry["model_reported"] == "stand-in-generation-2026-11-29"
    assert [count["model"] for count in entry["tokens"]] == [EMBEDDING_MODEL, GENERATION_MODEL]


def test_two_passages_of_one_article_stand_twice_in_the_lists_and_once_in_the_sources():
    """spec.md, edge cases: "The lists hold that article's id once per passage"; FR-006: the
    sources name each article once, in the order of its first passage."""
    module = pipeline()
    url = "https://help.example.com/articles/"
    passages = [
        module.Passage(
            article_id="hx-002", passage_no=1, text="B1.", similarity=0.9, url=url + "hx-002"
        ),
        module.Passage(
            article_id="hx-001", passage_no=0, text="A0.", similarity=0.8, url=url + "hx-001"
        ),
        module.Passage(
            article_id="hx-002", passage_no=0, text="B0.", similarity=0.7, url=url + "hx-002"
        ),
    ]
    scene = Scene(search=search_of(passages=passages))

    entry = scene.run()

    assert entry["retrieved_list"] == entry["generation_list"] == ["hx-002", "hx-001", "hx-002"]
    assert entry["retrieved"] == [
        {"article_id": "hx-002", "passage_no": 1, "similarity": 0.9},
        {"article_id": "hx-001", "passage_no": 0, "similarity": 0.8},
        {"article_id": "hx-002", "passage_no": 0, "similarity": 0.7},
    ]
    assert entry["sources"] == [
        {"article_id": "hx-002", "url": url + "hx-002"},
        {"article_id": "hx-001", "url": url + "hx-001"},
    ]
    assert entry["context"] == module.compose_context(passages)


def test_an_index_with_fewer_passages_than_k_gives_shorter_lists():
    """spec.md, edge cases: "What happens when the index holds fewer passages than k? Every
    passage is retrieved, and the lists are shorter than k." """
    scene = Scene(search=search_of(passages=example_passages()[:2]))

    entry = scene.run()

    assert entry["status"] == "answered"
    assert entry["retrieved_list"] == entry["generation_list"] == ["hx-001", "hx-002"]
    assert len(entry["retrieved"]) == len(entry["sources"]) == 2


# --- Embed the question -------------------------------------------------------------------------


def test_an_embedding_that_fails_for_good_ends_the_question_as_error():
    """data-model.md, "How a question ends", "Embed the question: The call fails for good:
    `error`: Nothing: both lists absent". One model call; no search and no generation; the
    call ended without token counts."""
    scene = Scene(embedding=[Step(for_good())])

    entry = scene.run()

    assert_nothing_but_the_status(entry, "error", model_calls=1, tokens=[])
    assert scene.calls == [NO_EMBEDDING]
    assert (len(scene.search.calls), len(scene.generator.calls)) == (0, 0)
    assert scene.clock.slept == []


def test_an_embedding_that_fails_temporarily_every_time_ends_as_call_limit():
    """The row "The call fails temporarily, and calls = `max_calls`: `call_limit`: Nothing".
    Four calls, and the wait of the config between two attempts: three waits of 0.1 seconds,
    none after the last call (tasks.md, T056)."""
    scene = Scene(embedding=[Step(temporary())])

    entry = scene.run()

    assert_nothing_but_the_status(entry, "call_limit", model_calls=MAX_CALLS, tokens=[])
    assert scene.calls == [NO_EMBEDDING] * MAX_CALLS
    assert len(scene.embedder.calls) == MAX_CALLS
    assert scene.clock.slept == pytest.approx([WAIT] * (MAX_CALLS - 1))
    assert (len(scene.search.calls), len(scene.generator.calls)) == (0, 0)


def test_an_embedding_that_fails_temporarily_once_is_made_again_after_the_wait():
    """The row "The call fails temporarily, and calls < `max_calls`: Wait, then this step
    again" (FR-008). The question is answered with three model calls; the token counts are
    those of the call that reported them."""
    scene = Scene(embedding=[Step(temporary()), Step(embedded())])

    entry = scene.run()

    assert entry["status"] == "answered"
    assert entry["model_calls"] == 3
    assert scene.clock.slept == pytest.approx([WAIT])
    assert scene.calls == [NO_EMBEDDING, EMBEDDING_CALL, (GENERATION_MODEL, 1000, 100)]
    assert entry["tokens"][0] == EMBEDDING_TOKENS
    assert [call["text"] for call in scene.embedder.calls] == [question(), question()]


def test_a_failure_of_the_embedding_about_the_run_is_raised():
    """The row "The failure is about the run: The run ends as not carried out: No record";
    contracts/pipeline.md, `answer`: "It raises `providers.RunFailure` and nothing else"
    (FR-007)."""
    scene = Scene(embedding=[Step(about_the_run())])

    with pytest.raises(providers().RunFailure) as failed:
        scene.run()

    assert failed.value.reason == "the provider rejected the key (HTTP 401)"
    assert (len(scene.search.calls), len(scene.generator.calls)) == (0, 0)


# --- Search the index ---------------------------------------------------------------------------


def test_a_search_that_fails_ends_the_question_as_error():
    """The row "Search the index: The search fails: `error`: Nothing". The embedding call
    reported its tokens, so the entry holds them; the search is not a model call (FR-008), and
    the generator is not called."""
    scene = Scene(search=search_of(fails=RuntimeError("the vector store cannot be reached")))

    entry = scene.run()

    assert_nothing_but_the_status(entry, "error", model_calls=1, tokens=[EMBEDDING_TOKENS])
    assert scene.calls == [EMBEDDING_CALL]
    assert len(scene.search.calls) == 1, "the index is searched once (FR-001)"
    assert len(scene.generator.calls) == 0


# --- Compose the context, send the request ------------------------------------------------------


def test_a_generation_that_fails_for_good_ends_as_error_with_lists_and_context():
    """The row "Compose the context, send the request: The call fails for good, or the reply
    has no text: `error`: Both lists, the retrieved items, the context". A reply without text
    reaches the pipeline as `FailureForGood` (contracts/pipeline.md, rule 4)."""
    scene = Scene(generation=[Step(for_good())])

    entry = scene.run()

    assert_lists_and_context(entry, "error", 2)
    assert_no_answer_fields(entry)
    assert_a_reason(entry)
    assert entry["tokens"] == [EMBEDDING_TOKENS]
    assert scene.calls == [EMBEDDING_CALL, NO_GENERATION]
    assert scene.clock.slept == []


def test_a_generation_that_fails_temporarily_every_time_ends_as_call_limit():
    """The row "The call fails temporarily, and calls = `max_calls`: `call_limit`: The same".
    One embedding call and three attempts at generation (spec.md: "`hxb-002` makes four, one
    embedding and three attempts at generation"); two waits of 0.1 seconds between the three
    attempts; the same message every time."""
    scene = Scene(generation=[Step(temporary())])

    entry = scene.run()

    assert_lists_and_context(entry, "call_limit", MAX_CALLS)
    assert_no_answer_fields(entry)
    assert_a_reason(entry)
    assert entry["tokens"] == [EMBEDDING_TOKENS]
    assert scene.calls == [EMBEDDING_CALL] + [NO_GENERATION] * 3
    assert scene.clock.slept == pytest.approx([WAIT, WAIT])
    assert len({call["message"] for call in scene.generator.calls}) == 1
    assert (len(scene.embedder.calls), len(scene.search.calls)) == (1, 1)


def test_a_generation_that_fails_temporarily_once_is_made_again_after_the_wait():
    """The row "The call fails temporarily, and calls < `max_calls`: Wait, then the request
    again". The question is embedded and searched once only (FR-001)."""
    scene = Scene(generation=[Step(temporary()), Step(generated())])

    entry = scene.run()

    assert entry["status"] == "answered"
    assert entry["model_calls"] == 3
    assert scene.clock.slept == pytest.approx([WAIT])
    assert scene.calls == [EMBEDDING_CALL, NO_GENERATION, (GENERATION_MODEL, 1000, 100)]
    assert entry["tokens"][1] == {
        "model": GENERATION_MODEL,
        "input_tokens": 1000,
        "output_tokens": 100,
    }
    assert (len(scene.embedder.calls), len(scene.search.calls)) == (1, 1)


def test_the_calls_of_both_models_count_against_the_one_limit():
    """FR-008: "the limit on model calls for one question": two failed embedding calls and
    the third that succeeds leave one call for the generation; when it fails temporarily, the
    limit of four is reached."""
    scene = Scene(
        embedding=[Step(temporary()), Step(temporary()), Step(embedded())],
        generation=[Step(temporary())],
    )

    entry = scene.run()

    assert entry["status"] == "call_limit"
    assert entry["model_calls"] == MAX_CALLS
    assert scene.calls == [NO_EMBEDDING, NO_EMBEDDING, EMBEDDING_CALL, NO_GENERATION]
    assert entry["retrieved_list"] == LISTS and entry["context"] is not None


def test_a_failure_of_the_generation_about_the_run_is_raised():
    """The row "The failure is about the run: The run ends as not carried out: No record",
    for the request to the generation model."""
    scene = Scene(generation=[Step(about_the_run())])

    with pytest.raises(providers().RunFailure):
        scene.run()


# --- Anywhere: the time limit of the question passes --------------------------------------------


def test_a_generation_that_does_not_return_in_time_ends_as_timeout():
    """The row "Anywhere: The time limit of the question passes: `timeout`: What existed by
    then: the retrieved list once the search had returned, the generation list and the
    context once the first request had been sent"; spec.md, the table: `hxb-001`,
    "Generation does not answer for 10 seconds". The latency is about the limit (US2,
    scenario 3), and the call ended without token counts."""
    scene = Scene(
        embedding=[Step(embedded(), 0.25)],
        generation=[Step(generated(), 10.0)],
        search=search_of(0.25),
    )

    entry = scene.run()

    assert_lists_and_context(entry, "timeout", 2)
    assert_no_answer_fields(entry)
    assert_a_reason(entry)
    assert entry["tokens"] == [EMBEDDING_TOKENS]
    assert entry["latency_seconds"] == pytest.approx(TIMEOUT)
    assert scene.calls == [EMBEDDING_CALL, NO_GENERATION]
    assert len(scene.generator.calls) == 1, "no further attempt when the time is over"
    assert scene.passed == pytest.approx(TIMEOUT), "nothing waits after the limit"


def test_an_embedding_that_does_not_return_in_time_ends_as_timeout_with_nothing():
    """The same row, before the search: nothing existed by then."""
    scene = Scene(embedding=[Step(embedded(), 10.0)])

    entry = scene.run()

    assert_nothing_but_the_status(entry, "timeout", model_calls=1, tokens=[])
    assert entry["latency_seconds"] == pytest.approx(TIMEOUT)
    assert scene.calls == [NO_EMBEDDING]
    assert (len(scene.search.calls), len(scene.generator.calls)) == (0, 0)


def test_a_search_that_does_not_return_in_time_ends_as_timeout():
    """The same row, during the search: the time limit "MUST cover ... the search" (FR-009).
    The retrieved list does not exist: the search had not returned."""
    scene = Scene(search=search_of(10.0))

    entry = scene.run()

    assert_nothing_but_the_status(entry, "timeout", model_calls=1, tokens=[EMBEDDING_TOKENS])
    assert entry["latency_seconds"] == pytest.approx(TIMEOUT)
    assert len(scene.generator.calls) == 0


def test_no_further_attempt_is_made_when_the_time_is_over():
    """tasks.md, T056: "no further attempt when ... the time is over"; FR-008: a temporary
    failure is tried again "as long as ... the time limit has not passed". Two attempts at
    generation that fail after 0.95 seconds each, and the two waits, use up the 2 seconds:
    three model calls, below the limit of four, and the status is `timeout`, not
    `call_limit`."""
    scene = Scene(generation=[Step(temporary(), 0.95)])

    entry = scene.run()

    assert entry["status"] == "timeout"
    assert len(scene.generator.calls) == 2
    assert entry["model_calls"] == 3
    assert scene.calls == [EMBEDDING_CALL, NO_GENERATION, NO_GENERATION]
    assert entry["generation_list"] == LISTS and entry["context"] is not None
    assert entry["latency_seconds"] >= TIMEOUT - 1e-9
    assert scene.passed <= TIMEOUT + WAIT + 1e-9


def test_a_reply_that_arrives_after_the_time_limit_is_discarded():
    """tasks.md, T056: "a reply after the time limit is discarded"; spec.md, edge cases:
    "What happens when a reply arrives after the time limit of its question has passed? It is
    ignored." Here a generator that does not keep its limit returns its reply 3 seconds
    after the start."""

    class LateGenerator(GeneratorDouble):
        def generate(self, instructions, message, time_left):
            self.calls.append({"message": message, "time_left": time_left})
            self.clock.advance(3.0)
            return generated()

    scene = Scene()
    scene.generator = LateGenerator(scene.clock, [])

    entry = scene.run()

    assert_lists_and_context(entry, "timeout", 2)
    assert_no_answer_fields(entry)
    assert_a_reason(entry)


def test_the_latency_is_the_time_between_receiving_the_question_and_returning():
    """FR-009: "The latency of a question is the wall-clock time between the same two
    moments", with the calls, the waits and the search: 0.25 + 0.5 (a failed attempt) + 0.1
    (the wait) + 0.5 + 0.125 seconds."""
    scene = Scene(
        embedding=[Step(embedded(), 0.25)],
        generation=[Step(temporary(), 0.5), Step(generated(), 0.5)],
        search=search_of(0.125),
    )

    entry = scene.run()

    assert entry["status"] == "answered"
    assert entry["latency_seconds"] == pytest.approx(0.25 + 0.125 + 0.5 + WAIT + 0.5)
    assert entry["latency_seconds"] == pytest.approx(scene.passed)


# --- What `answer` leaves alone -----------------------------------------------------------------


def test_the_entry_has_no_cost():
    """contracts/pipeline.md, `Outcome`: the entry is "the document of the line of
    `results.jsonl`, without `cost_usd`, which the caller computes with
    `metrics.entry_cost`"."""
    assert "cost_usd" not in Scene().run()


@pytest.mark.parametrize(
    "scene",
    [
        lambda: Scene(),
        lambda: Scene(embedding=[Step(for_good())]),
        lambda: Scene(generation=[Step(temporary())]),
        lambda: Scene(generation=[Step(generated(), 10.0)]),
    ],
    ids=["answered", "error", "call_limit", "timeout"],
)
def test_model_calls_is_the_number_of_calls_that_were_made(scene):
    """FR-010: "The number of model calls is recorded for every entry"; contracts/
    pipeline.md, `Outcome`: `calls` holds "the `Call` values of the question, in order": one
    for each request to a provider, whatever its outcome (FR-008)."""
    made = scene()

    entry = made.run()

    assert entry["model_calls"] == len(made.outcome.calls)
    assert entry["model_calls"] == len(made.embedder.calls) + len(made.generator.calls)


# --- Found in the review of 587de06 -------------------------------------------------------------


def test_no_call_is_sent_when_the_limit_on_model_calls_is_already_reached():
    """Review finding A1; spec.md, FR-008, and the fifth clarification after the approval
    (owner's decision of 2026-11-29): "no call is ever sent beyond `max_calls`; when the
    embedding has used every call, the request is not sent and the question ends as
    `call_limit`, with its lists and its context"; data-model.md, "How a question ends": the
    row "Calls = `max_calls` already ...: `call_limit`: Both lists, the retrieved items, the
    context; no request is sent". The embedding fails temporarily `max_calls − 1` times and
    then succeeds."""
    scene = Scene(embedding=[Step(temporary())] * (MAX_CALLS - 1) + [Step(embedded())])

    entry = scene.run()

    made = len(scene.embedder.calls) + len(scene.generator.calls)
    assert made <= MAX_CALLS, (
        f"FR-008: at most {MAX_CALLS} model calls for one question; {made} were made: "
        f"{len(scene.embedder.calls)} to the embedding model and {len(scene.generator.calls)} "
        "to the generation model"
    )
    assert scene.generator.calls == [], "no call is left for the generation model"
    assert entry["status"] == "call_limit"
    assert entry["model_calls"] == MAX_CALLS
    assert scene.calls == [NO_EMBEDDING] * (MAX_CALLS - 1) + [EMBEDDING_CALL]
    assert entry["retrieved_list"] == LISTS and entry["generation_list"] == LISTS
    assert [item["article_id"] for item in entry["retrieved"]] == LISTS
    assert entry["context"] is not None and entry["context"].startswith("Passages:")
    assert_no_answer_fields(entry)
    assert_a_reason(entry)
    assert entry["tokens"] == [EMBEDDING_TOKENS]


class AbandoningClock(FakeClock):
    """A clock of the test that abandons the `Partial` of the question at one reading of the
    clock: the moment between the check of the time that is left and the sending of a call
    (review finding A3)."""

    def __init__(self) -> None:
        super().__init__()
        self.partial = None
        self.abandon_at: int | None = None
        self.readings = 0

    def __call__(self) -> float:
        self.readings += 1
        if self.partial is not None and self.readings == self.abandon_at:
            self.partial.abandon()
        return super().__call__()


def scene_with_partial(abandon_at_reading=None):
    """A scene whose question is given a `Partial` that the caller has begun, as
    `making._ask` does, and a clock that abandons it at one reading."""
    scene = Scene()
    clock = AbandoningClock()
    scene.clock = clock
    for double in (scene.embedder, scene.generator, scene.search):
        double.clock = clock
    config = importlib.import_module("wixqa_rag.pipelineconfig").read(CONFIGS / "harness.json")
    module = pipeline()
    partial = module.Partial()
    partial.begin(config, clock)
    clock.partial = partial
    clock.readings = 0
    clock.abandon_at = abandon_at_reading
    settings = module.Settings(
        config=config,
        embedder=scene.embedder,
        generator=scene.generator,
        search=scene.search,
        sleep=clock.sleep,
        clock=clock,
        partial=partial,
    )
    return scene, module, settings, partial


def answer_abandoned(module, settings):
    """Ask the question and keep what `answer` raised: the calls are asserted first, so that
    a test fails on the call that was sent and not on what followed it. contracts/
    pipeline.md, `answer`: "It raises `providers.RunFailure` and nothing else"."""
    try:
        module.answer(QUESTION_ID, question(), settings)
    except Exception as error:  # noqa: BLE001 - asserted by the caller after the calls
        return error
    return None


def test_no_call_is_sent_after_the_question_was_abandoned_before_the_send():
    """Review finding A3; research.md, section 9: when the limit passes "what is under way is
    abandoned" and the run goes on; data-model.md, "The budget of a run": a call is counted
    by rule 2 or 3. A call that is sent after the question was abandoned is counted by
    neither. Here the `Partial` is abandoned at the first reading of the clock inside
    `answer`: the reading of the time that is left before the embedding call, while nothing
    is in flight. The embedding model is not called."""
    scene, module, settings, partial = scene_with_partial(abandon_at_reading=1)

    raised = answer_abandoned(module, settings)

    assert partial.abandoned, "the clock of the test abandoned the question"
    assert scene.embedder.calls == [], (
        "no model call is sent for a question that was abandoned: such a call would be "
        "counted neither with its tokens nor at its bound"
    )
    assert scene.generator.calls == []
    assert raised is None or isinstance(raised, providers().RunFailure), repr(raised)


def test_no_generation_call_is_sent_after_the_question_was_abandoned_after_the_search():
    """Review finding A3, at the second call: the question is abandoned while the search is
    made, so between two model calls, with nothing in flight. The generation model is not
    called."""
    scene, module, settings, partial = scene_with_partial()

    real_search = scene.search

    def search(vector, top_k, time_left):
        found = real_search(vector, top_k, time_left)
        partial.abandon()
        return found

    settings = module.Settings(
        config=settings.config,
        embedder=settings.embedder,
        generator=settings.generator,
        search=search,
        sleep=settings.sleep,
        clock=settings.clock,
        partial=partial,
    )

    raised = answer_abandoned(module, settings)

    assert len(scene.embedder.calls) == 1
    assert scene.generator.calls == [], (
        "no model call is sent for a question that was abandoned between two calls"
    )
    assert raised is None or isinstance(raised, providers().RunFailure), repr(raised)


def test_the_time_that_is_left_is_checked_before_every_call():
    """Review finding A2, the time check; FR-008: a call is made again only while "the time
    limit has not passed"; contracts/pipeline.md, `answer`: "it gives every call the time
    left and returns a `timeout` entry when no time is left". The first attempt at
    generation fails temporarily 0.05 seconds before the limit; the wait of 0.1 seconds is cut
    to what is left, and then no time is left: the generation model is not called again."""
    scene = Scene(generation=[Step(temporary(), TIMEOUT - 0.05), Step(generated())])

    entry = scene.run()

    assert entry["status"] == "timeout"
    assert len(scene.generator.calls) == 1, "no call is sent when no time is left"
    assert scene.clock.slept == pytest.approx([0.05])
    assert scene.calls == [EMBEDDING_CALL, NO_GENERATION]
