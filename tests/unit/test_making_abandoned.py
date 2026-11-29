"""A question whose thread does not return in time (review finding A2 of spec 3):
`_ask` of `src/wixqa_rag/making.py`, with real threads and a generator that ignores its own
time limit, and the counting of its calls by `Budget`.

Covers:

- spec.md, FR-009: "When it passes, what is under way is abandoned, and the question ends as
  `timeout`"; the edge case "What happens when a reply arrives after the time limit of its
  question has passed? It is ignored. The entry was already written with the status
  `timeout`"; FR-021: what a run has spent is the cost of the reported token counts "plus
  the bound of every call that ended without token counts";
- data-model.md, "The budget of a run", rule 3, and "A call that is abandoned at the time
  limit is counted when the limit passes, by rule 3, also if its reply arrives later";
- research.md, section 9: "A question is worked on in a thread of its own, and the run waits
  for it for the time limit of the config. When the limit passes, the run records `timeout`
  and goes on to the next question; what the thread still returns is discarded";
- contracts/cli.md, "`run make`": a failure about the run prints `spent_usd: …` first.

**The seam.** contracts/pipeline.md names `making` and its functions `Budget` and `command`;
`_ask` is not in the contract. The tests here call `making._ask(question_id, question,
settings)` as `making.command` calls it (step 5 of "How `making.command` records a run": "
`pipeline.answer` in a thread, awaited for the time limit"), because the abandoned thread can
be seen only there. A change of that name changes these tests, not the documents.

The generator double sleeps past the limit of the question and does not look at its
`time_left`, as a provider's client that does not keep its timeout could. The config is
`tests/data/configs/harness.json` with a time limit of 0.3 seconds. The documents named are
in specs/003-end-to-end-skeleton/.
"""

import importlib
import threading
import time
from fractions import Fraction

import pytest
from _skeleton_helpers import (
    World,
    articles,
    example_config,
    make_checkout,
    nearest,
    questions,
    write_json,
)

LIMIT = 0.3
LATE = 0.6
EMBEDDING = "stand-in-embedding"
GENERATION = "stand-in-generation"
QUESTION_ID = "hxa-001"
VECTOR = [3, 2, 1, 0, 0, 0]


def modules():
    return (
        importlib.import_module("wixqa_rag.making"),
        importlib.import_module("wixqa_rag.pipeline"),
        importlib.import_module("wixqa_rag.providers"),
        importlib.import_module("wixqa_rag.pipelineconfig"),
    )


class Embedder:
    model = EMBEDDING

    def __init__(self) -> None:
        self.calls = 0

    def embed(self, text, time_left):
        self.calls += 1
        providers = modules()[2]
        return providers.EmbeddingReply(vector=list(VECTOR), input_tokens=10, model=EMBEDDING)


class LateGenerator:
    """Sleeps `LATE` seconds whatever its `time_left`, then replies with token counts, or
    fails temporarily. `done` is set when its last call has returned."""

    model = GENERATION

    def __init__(self, ends_with: str) -> None:
        self.ends_with = ends_with
        self.calls = 0
        self.done = threading.Event()

    def generate(self, instructions, message, time_left):
        self.calls += 1
        try:
            time.sleep(LATE)
            providers = modules()[2]
            if self.ends_with == "a temporary failure":
                raise providers.TemporaryFailure("the provider reported an overload (HTTP 503)")
            return providers.GenerationReply(
                text="A reply that comes too late.",
                input_tokens=1000,
                output_tokens=100,
                model=GENERATION,
                cut_off=False,
                service_tier="default",
                cached_tokens=0,
                cache_write_tokens=0,
                reasoning_tokens=0,
            )
        finally:
            self.done.set()


def config_with_the_limit(tmp_path):
    document = example_config("harness")
    document["name"] = "harness-late"
    document["limits"]["timeout_seconds"] = LIMIT
    file = write_json(tmp_path / "harness-late.json", document)
    return modules()[3].read(file)


def search(vector, top_k, time_left):
    pipeline = modules()[1]
    urls = {article["id"]: article["url"] for article in articles()}
    return [
        pipeline.Passage(
            article_id=article_id,
            passage_no=number,
            text=text,
            similarity=similarity,
            url=urls[article_id],
        )
        for article_id, number, text, similarity in nearest(vector, top_k)
    ]


@pytest.fixture(params=["a reply with token counts", "a temporary failure"])
def late(request, tmp_path):
    """`_ask` on one question whose generation call lasts past the limit, and what it left."""
    making, pipeline, _, _ = modules()
    config = config_with_the_limit(tmp_path)
    embedder, generator = Embedder(), LateGenerator(request.param)
    settings = pipeline.Settings(
        config=config,
        embedder=embedder,
        generator=generator,
        search=search,
        sleep=time.sleep,
        clock=time.monotonic,
    )
    started = time.monotonic()
    entry, calls, failure = making._ask(QUESTION_ID, questions()[QUESTION_ID]["question"], settings)
    waited = time.monotonic() - started
    return {
        "entry": entry,
        "calls": calls,
        "failure": failure,
        "waited": waited,
        "config": config,
        "generator": generator,
        "embedder": embedder,
        "pipeline": pipeline,
        "making": making,
    }


def test_the_question_ends_as_timeout_when_the_limit_passes(late):
    """FR-009 and research.md, section 9: the run waits for the time limit, records `timeout`
    and goes on; the latency is about the limit and not below it."""
    entry = late["entry"]

    assert late["failure"] is None
    assert entry["status"] == "timeout"
    assert entry["latency_seconds"] >= LIMIT
    assert late["waited"] < LATE, "the run does not wait for the thread beyond the limit"
    assert entry["answer"] is None and entry["model_reported"] is None
    assert entry["generation_list"] == ["hx-001", "hx-002", "hx-003"]
    assert entry["context"] is not None, "the request had been sent"


def test_the_call_in_flight_is_a_call_without_token_counts(late):
    """data-model.md: "A call that is abandoned at the time limit is counted when the limit
    passes, by rule 3"; the calls of the question are the embedding call with its tokens
    and the generation call that was in flight, without token counts."""
    pipeline = late["pipeline"]

    assert late["calls"] == [
        pipeline.Call(EMBEDDING, 10, 0),
        pipeline.Call(GENERATION, None, None),
    ]
    assert late["entry"]["model_calls"] == 2
    assert late["entry"]["tokens"] == [{"model": EMBEDDING, "input_tokens": 10, "output_tokens": 0}]


def test_the_call_in_flight_is_counted_at_its_bound(late):
    """data-model.md, "The budget of a run", rule 3: `spent` grows by the bound of the call,
    and `calls_at_bound` by 1; rule 2 for the embedding call: its cost at the prices of
    `harness.json`, 10 tokens at 1.00 per million."""
    making = late["making"]
    budget = making.Budget(Fraction(1), Fraction(0), late["config"].prices)
    bounds = {EMBEDDING: Fraction("0.000128"), GENERATION: Fraction("0.002556")}

    for call in late["calls"]:
        budget.count(call, bounds[call.model])

    assert budget.calls_at_bound == 1
    assert budget.spent == Fraction(10, 10**6) + bounds[GENERATION]


def test_what_the_thread_returns_after_the_limit_is_discarded(late):
    """The edge case: a reply after the time limit "is ignored"; data-model.md: the call is
    counted by rule 3 "also if its reply arrives later". After the late call has returned,
    what `_ask` gave the run is unchanged: no generation call with token counts, no answer;
    and the thread makes no further call to the generation model."""
    generator = late["generator"]
    before = list(late["calls"])

    assert generator.done.wait(LATE * 3), "the late call returns in the end"
    time.sleep(0.2)  # Time for the thread to act on what the call returned.

    assert late["calls"] == before
    assert [call for call in late["calls"] if call.model == GENERATION] == [
        late["pipeline"].Call(GENERATION, None, None)
    ], "the reply that came late is not counted with its tokens"
    assert late["entry"]["answer"] is None
    assert generator.calls == 1, "no call is made for the question after it ended"
    assert late["embedder"].calls == 1


# --- A failure about the run, counted in what was spent -----------------------------------------


@pytest.fixture
def world(temporary_root, monkeypatch):
    found = World(temporary_root)
    make_checkout(temporary_root, ignore=("data/",))
    try:
        found.settle(monkeypatch)
    except ImportError as error:
        pytest.fail(f"a module of the pipeline does not exist yet: {error}")
    return found


def test_the_calls_of_the_question_that_ended_in_a_run_failure_are_counted(world, capsys):
    """FR-021 and data-model.md, "The budget of a run", rules 2 and 3, for the question at
    which a failure about the run ends the run: its embedding call is counted with its
    tokens and its generation call, which ended without token counts, at its bound.
    contracts/cli.md: such a failure prints `spent_usd: …` first. With `harness.json` the two
    answered questions cost 0.00121 each; the third question embeds 10 tokens, 0.00001, and
    its generation call is rejected about the key."""
    world.fail_generation_at = 3

    result = world.command(capsys, config_file=world.quick_config())

    assert result.exit_code == 2, result.stdout
    assert result.last_line == "run make: not carried out"
    bound = Fraction(result.value("bound of a generation call"))
    expected = Fraction("0.00121") * 2 + Fraction("0.00001") + bound
    assert Fraction(result.value("spent_usd")) == Fraction(f"{float(expected):.8f}"), (
        "what was spent holds the calls of the question that ended in the failure: its "
        f"embedding with its tokens and its generation at its bound, {float(bound):.8f}"
    )
