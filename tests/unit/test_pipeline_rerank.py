"""The step of the reranking in `pipeline.answer` (task T017 of
specs/007-exp-reranker/tasks.md), with the stand-ins of tests/data/stand-in/, the stand-in
reranker of the recipe `stand-in-rerank-n6`, a search of the example index and a clock of the
test.

Covers:

- spec.md, FR-006: the question is embedded once, the index searched once for N candidates,
  every candidate scored once, and the first k of the reranked order passed to generation in
  one request, in the layout of the baseline, each passage whole;
- FR-007: with no reranker, a question is handled exactly as before this feature;
- FR-008: the entry holds the N candidates as the retrieved list with their similarities
  and scores, and for each passage of the generation list its score and its position in the
  retrieved list;
- FR-010 and FR-011: the reranking counts within the time limit; when the limit passes
  during it, the question ends as `timeout` with its retrieved list and no generation list; a
  failure of the reranker ends it as `error`; the reranker is not a model call;
- data-model.md, "What a question does" and "An entry of `results.jsonl`": `retrieved`
  without scores, no generation list, no context and no `reranked` for both ways out;
  research.md, section 5: the work stops between two pairs once the question is abandoned,
  the reason of a failure is `the reranking of the candidates failed (<type of the error>)`,
  and the step is named "the reranking of the candidates";
- contracts/records.md, "Python names": `pipeline.Settings.reranker`, the `Reranker` of the
  run, or `None` without a recipe.

**Readings that these tests rest on.** The reranker of a test is the one that
`reranking.ready` returns for `stand-in-rerank-n6`, or a `Through` around it (tests/unit/
_rerank_helpers.py) that hands every call of `score` on with its arguments as they come: the
tests do not fix how the pipeline passes a pair, nor where it reads N; they count the calls
of `score` and move the clock of the test. The time limit of `harness.json` is 2 seconds;
time passes only on the clock of the test. The reason of a question whose limit passed is
`the time limit of 2 seconds passed during <step>`, as spec 3 writes it, with the step of
research.md, section 5.

What fails before spec 7 is implemented: `Settings` has no field `reranker`, the module
`reranking` does not exist, and `pipelineconfig.read` refuses a recipe name in
`reranking.enabled`. The tests of a question without a reranker pass today; they are kept
because FR-007 requires that this stays so.
"""

import importlib
from pathlib import Path

import pytest
from _rerank_helpers import STAND_IN, Through
from _skeleton_helpers import CONFIGS, FakeClock, articles, nearest, questions, stand_in_vectors

QUESTION_ID = "hxa-001"
TIMEOUT = 2
RERANKED_HXA_001 = ["hx-002", "hx-003", "hx-004"]
RETRIEVED_HXA_001 = ["hx-001", "hx-002", "hx-003", "hx-004", "hx-005", "hx-006"]
# Spec 3's data-model.md, "An entry of `results.jsonl`": the fields of an entry before this
# feature, in their order (`cost_usd` is added by `making`).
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


def pipeline():
    return importlib.import_module("wixqa_rag.pipeline")


def config(name: str):
    return importlib.import_module("wixqa_rag.pipelineconfig").read(CONFIGS / f"{name}.json")


def stand_ins():
    return importlib.import_module("wixqa_rag.standin").read(STAND_IN)


def question(question_id: str = QUESTION_ID) -> str:
    return questions()[question_id]["question"]


class Search:
    """`search(vector, top_k, time_left)`: the nearest passages of the example index, as
    `Passage` values; it lists the `top_k` it was asked for."""

    def __init__(self) -> None:
        self.asked: list[int] = []

    def __call__(self, vector, top_k, time_left):
        self.asked.append(top_k)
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


class Generator:
    """The stand-in generator, which lists the messages it was sent."""

    def __init__(self, real) -> None:
        self._real = real
        self.model = real.model
        self.messages: list[str] = []

    def generate(self, instructions, message, time_left):
        self.messages.append(message)
        return self._real.generate(instructions, message, time_left)


class Embedder:
    def __init__(self, real) -> None:
        self._real = real
        self.model = real.model
        self.calls = 0

    def embed(self, text, time_left):
        self.calls += 1
        return self._real.embed(text, time_left)


def stand_in_reranker(tmp_path: Path):
    reranking = importlib.import_module("wixqa_rag.reranking")
    recipe = reranking.read_recipe("stand-in-rerank-n6", Path("evals/rerankers"), stand_ins())
    return reranking.ready(recipe, tmp_path / "models")


class World:
    """What one question needs, with the parts a test looks at."""

    def __init__(self, config_name: str, reranker=None, *, with_field: bool = True) -> None:
        found = stand_ins()
        self.clock = FakeClock()
        self.search = Search()
        self.embedder = Embedder(found.question_embedder)
        self.generator = Generator(found.generator("default"))
        self.partial = pipeline().Partial()
        options = {"reranker": reranker} if with_field else {}
        self.settings = pipeline().Settings(
            config=config(config_name),
            embedder=self.embedder,
            generator=self.generator,
            search=self.search,
            sleep=self.clock.sleep,
            clock=self.clock,
            partial=self.partial,
            **options,
        )

    def answer(self, question_id: str = QUESTION_ID):
        return pipeline().answer(question_id, question(question_id), self.settings)


def passages_of(article_ids: list[str], vector) -> list:
    """The `Passage` values of these articles, from the search of the example index."""
    found = {passage.article_id: passage for passage in Search()(vector, 6, 1.0)}
    return [found[article_id] for article_id in article_ids]


# =============================================================================================
# A question with the stand-in recipe
# =============================================================================================


def test_settings_has_the_field_reranker_with_none_as_its_default():
    """contracts/records.md, "Python names": `pipeline.Settings.reranker`, the `Reranker` of
    the run, or `None` without a recipe."""
    fields = {field.name: field for field in pipeline().Settings.__dataclass_fields__.values()}
    assert "reranker" in fields, f"Settings has the field reranker; it has {list(fields)}"
    assert fields["reranker"].default is None


def test_the_search_is_asked_once_for_the_candidates_of_the_recipe(tmp_path):
    """FR-006: "search the index once for N candidates"; data-model.md, "What a question
    does": the search "asks for `candidates` passages instead of `top_k`"."""
    world = World("harness-rerank", stand_in_reranker(tmp_path))
    world.answer()
    assert world.search.asked == [6]
    assert world.embedder.calls == 1


def test_every_candidate_is_scored_once(tmp_path):
    """FR-006: "score every candidate once with the reranker"."""
    reranker = Through(stand_in_reranker(tmp_path), lambda number, call: call())
    world = World("harness-rerank", reranker)
    outcome = world.answer()
    assert outcome.entry["status"] == "answered", outcome.entry
    assert reranker.calls == 6


def test_the_request_holds_the_first_k_of_the_reranked_order_in_the_layout(tmp_path):
    """FR-006: "pass the first k to generation in one request, in the layout of the
    baseline. The text of a passage in the generation request is the whole passage"."""
    world = World("harness-rerank", stand_in_reranker(tmp_path))
    world.answer()
    vector = stand_in_vectors()[question()]
    placed = passages_of(RERANKED_HXA_001, vector)
    expected = pipeline().compose_message(pipeline().compose_context(placed), question())
    assert world.generator.messages == [expected], (
        "one request, with hx-002, hx-003 and hx-004 in this order"
    )


def test_the_entry_holds_both_lists_the_scores_and_the_reranked_passages(tmp_path):
    """FR-008; data-model.md, "An entry of `results.jsonl`"; contracts/records.md: the
    retrieved list of six with similarity and score, `score` the fourth key; the generation
    list of three; `reranked` after `generation_usage`, one object per passage of the
    generation list with `article_id`, `passage_no`, `score` and `retrieved_position`
    counted from 1; the context of the three passages; the sources of the three."""
    world = World("harness-rerank", stand_in_reranker(tmp_path))
    entry = world.answer().entry
    assert entry["status"] == "answered"
    assert entry["retrieved_list"] == RETRIEVED_HXA_001
    assert entry["generation_list"] == RERANKED_HXA_001
    assert [list(item) for item in entry["retrieved"]] == [
        ["article_id", "passage_no", "similarity", "score"]
    ] * 6
    assert [item["score"] for item in entry["retrieved"]] == [3, 6, 5, 4, 2, 1]
    assert list(entry) == [*ENTRY_FIELDS, "reranked"]
    assert entry["reranked"] == [
        {"article_id": "hx-002", "passage_no": 0, "score": 6, "retrieved_position": 2},
        {"article_id": "hx-003", "passage_no": 0, "score": 5, "retrieved_position": 3},
        {"article_id": "hx-004", "passage_no": 0, "score": 4, "retrieved_position": 4},
    ]
    vector = stand_in_vectors()[question()]
    assert entry["context"] == pipeline().compose_context(passages_of(RERANKED_HXA_001, vector))
    assert [source["article_id"] for source in entry["sources"]] == RERANKED_HXA_001


def test_a_question_the_stand_in_file_does_not_name_keeps_the_order_of_the_search(tmp_path):
    """data-model.md, "The stand-in reranker": a pair that the file does not name gets 6
    minus the candidate's position, so the first three of the search go to generation."""
    world = World("harness-rerank", stand_in_reranker(tmp_path))
    entry = world.answer("hxa-003").entry
    assert entry["retrieved_list"] == ["hx-001", "hx-004", "hx-003", "hx-002", "hx-005", "hx-006"]
    assert entry["generation_list"] == ["hx-001", "hx-004", "hx-003"]
    assert [item["score"] for item in entry["retrieved"]] == [6, 5, 4, 3, 2, 1]
    assert [item["retrieved_position"] for item in entry["reranked"]] == [1, 2, 3]


def test_the_reranker_is_not_a_model_call(tmp_path):
    """FR-011 and FR-012: `model_calls` counts the embedding and the generation calls only,
    and `tokens` names their two models only: those of the same question without a
    reranker."""
    with_reranker = World("harness-rerank", stand_in_reranker(tmp_path)).answer().entry
    without = World("harness").answer().entry
    assert with_reranker["model_calls"] == without["model_calls"] == 2
    assert with_reranker["tokens"] == without["tokens"]


# =============================================================================================
# The ways out of the reranking
# =============================================================================================


def assert_ended_during_the_reranking(entry: dict) -> None:
    """data-model.md, "What a question does": "The retrieved list and `retrieved` without
    scores; no generation list, no context, no `reranked`"."""
    assert entry["retrieved_list"] == RETRIEVED_HXA_001
    assert [list(item) for item in entry["retrieved"]] == [
        ["article_id", "passage_no", "similarity"]
    ] * 6, "the scores of a question whose candidates were not all scored are not recorded"
    assert entry["generation_list"] is None
    assert entry["context"] is None
    assert entry["answer"] is None
    assert entry.get("reranked") is None
    assert "reranked" in entry, "an entry of a run with a recipe has the field reranked"


def test_a_reranker_slower_than_the_time_left_ends_the_question_as_timeout(tmp_path):
    """FR-010: the time of the reranker counts within the time limit; "When the limit passes
    during reranking, the question ends as `timeout`, with its retrieved list and without a
    generation list". No generation request is sent. Each pair here takes 0.7 seconds of the
    2: before the fourth pair no time is left."""
    holder = {}

    def slow(number, call):
        holder["clock"].advance(0.7)
        return call()

    reranker = Through(stand_in_reranker(tmp_path), slow)
    world = World("harness-rerank", reranker)
    holder["clock"] = world.clock
    entry = world.answer().entry

    assert entry["status"] == "timeout", entry
    assert_ended_during_the_reranking(entry)
    assert world.generator.messages == [], "no generation request is sent"
    assert entry["model_calls"] == 1
    assert entry["reason"] == (
        f"the time limit of {TIMEOUT} seconds passed during the reranking of the candidates"
    )
    assert entry["latency_seconds"] >= TIMEOUT
    assert reranker.calls == 3, "the work stops between two pairs when no time is left"


def test_a_reranker_that_fails_ends_the_question_as_error(tmp_path):
    """FR-011: "A failure of it for one question ends the question as `error` with a
    reason"; research.md, section 5: `the reranking of the candidates failed (<type of the
    error>)`; spec.md, edge cases: no fall back to the order of the search."""

    def fails(number, call):
        if number == 3:
            raise RuntimeError("the runtime failed for this pair")
        return call()

    reranker = Through(stand_in_reranker(tmp_path), fails)
    world = World("harness-rerank", reranker)
    entry = world.answer().entry

    assert entry["status"] == "error", entry
    assert_ended_during_the_reranking(entry)
    assert entry["reason"] == "the reranking of the candidates failed (RuntimeError)"
    assert world.generator.messages == []
    assert entry["model_calls"] == 1


def test_an_abandoned_question_scores_no_further_pair(tmp_path):
    """research.md, section 5: before each pair the pipeline asks whether the question was
    abandoned, "so an abandoned question stops within one pair". The caller abandons the
    question during the second pair: no third pair is scored, and no request is sent."""
    holder = {}

    def abandoned_during_the_second(number, call):
        score = call()
        if number == 2:
            holder["world"].partial.abandon()
        return score

    reranker = Through(stand_in_reranker(tmp_path), abandoned_during_the_second)
    world = World("harness-rerank", reranker)
    holder["world"] = world
    outcome = world.answer()

    assert reranker.calls == 2
    assert world.generator.messages == []
    assert outcome.entry["status"] == "timeout"
    assert outcome.entry["generation_list"] is None


# =============================================================================================
# A question without a recipe (FR-007)
# =============================================================================================


def test_a_question_without_a_recipe_asks_the_search_for_k_passages():
    world = World("harness", None)
    world.answer()
    assert world.search.asked == [3]


@pytest.mark.parametrize("with_field", [False, True], ids=["no-field", "reranker-none"])
def test_an_entry_without_a_recipe_has_the_form_it_had_before_this_feature(with_field):
    """FR-007 and data-model.md: "An entry of a run without a recipe has neither field and no
    `score` key, so its bytes are those of spec 3": the fields of spec 3 in their order, the
    items of `retrieved` with three keys, and the lists of spec 3's table. With
    `with_field`, `Settings` is given `reranker=None`."""
    if with_field:
        fields = pipeline().Settings.__dataclass_fields__
        assert "reranker" in fields, "Settings has the field reranker"
    world = World("harness", None, with_field=with_field)
    entry = world.answer().entry
    assert list(entry) == ENTRY_FIELDS
    assert [list(item) for item in entry["retrieved"]] == [
        ["article_id", "passage_no", "similarity"]
    ] * 3
    assert entry["retrieved_list"] == ["hx-001", "hx-002", "hx-003"]
    assert entry["generation_list"] == ["hx-001", "hx-002", "hx-003"]
    vector = stand_in_vectors()[question()]
    assert world.generator.messages == [
        pipeline().compose_message(
            pipeline().compose_context(passages_of(["hx-001", "hx-002", "hx-003"], vector)),
            question(),
        )
    ]
