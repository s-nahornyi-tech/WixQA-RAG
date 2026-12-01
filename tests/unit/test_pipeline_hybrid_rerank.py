"""The hybrid method hands its fused list to the reranker (task T023 of
specs/008-exp-combination/tasks.md): `answer` of `src/wixqa_rag/pipeline.py` with a stand-in
`Settings.retrieve`, the stand-in reranker of the recipe `stand-in-rerank-n6`, the stand-in
embedder and generator, and a clock of the test.

Covers:

- data-model.md, "What a question does with the method and a recipe", and FR-009, FR-010:
  the question is embedded once; `retrieve` is called once, in place of `search`, and asked
  for the recipe's N candidates (6), not for k; the first N of the fused list are the
  retrieved list, in the fused order; each candidate is scored once; the first k (4) by
  score, equal scores by the earlier place in the fused list, go to generation in one
  request, each passage whole, in the layout of the baseline; contracts/records.md, "Python
  names": `pipeline._answer` "asks `Settings.retrieve` for the recipe's `candidates` passages
  when `Settings.reranker` is set, and for `retrieval.top_k` otherwise";
- FR-012 and contracts/records.md, "An entry of `results.jsonl` with the method and a
  recipe": the items of `retrieved` have the keys `article_id`, `passage_no`, `similarity`,
  `dense_place`, `keyword_place`, `fused_score`, `score` in this order; `candidates` stands
  after `retrieved`, `reranked` last; `reranked` names the k passages with their scores and
  their places among the candidates;
- FR-015 and data-model.md: a failure or the time limit during the searches gives `error` or
  `timeout` with no lists and `candidates` `null`; during the reranking, `timeout` or `error`
  with the retrieved list and `candidates`, `retrieved` without scores, no generation list,
  no context, and `reranked` `null`; the pipeline does not fall back to the fused order;
- FR-016: with only the method, or only a recipe, a question is handled as before this
  feature: `retrieve` asked for k, or `search` asked for N, and the entry has the fields and
  key order of spec 006, or of spec 007, and no other.

**The double of `retrieve`** stands for `making.retrieval_of` over the example: it holds the
fused list of six passages of `hxa-001`, computed in this file with exact fractions from a
dense list (the six passages by the stand-in vectors) and a keyword list written by hand, and
returns its first `top_k` as asked, with the two lists as `candidates`. So a pipeline that
asks for k gets k passages, and one that asks for N gets the six.

**The config.** The config of the combination of the example, `harness-combination.json`,
names the method and a recipe, which `pipelineconfig.read` refuses until T027 removes the
guard of spec 006 (tasks.md, T026). The pipeline reads of its config only k, the limits, the
models, the instructions and `reranking`, the name of the recipe; so these tests read
`harness-rerank-k4.json` (k = 4, `stand-in-rerank-n6`, the limits and models of the
example) and set its `method` to `hybrid-rrf-v1` with `dataclasses.replace`, which gives the
values that `pipelineconfig.read` gives for `harness-combination.json` in every field the
pipeline reads. tests/unit/test_pipelineconfig_method_and_recipe.py tests the reading itself.

What fails before spec 8 is implemented: `retrieve` is asked for k = 4, so the retrieved list
holds four passages, and every test that reads N, the retrieved list or the reranked order of
six fails. The tests of a config with one of the two, and of a failure during the searches,
hold today; they are kept because FR-015 and FR-016 require that they stay so.
"""

import dataclasses
import importlib
import json
import math
from fractions import Fraction
from pathlib import Path

import pytest
from _rerank_helpers import STAND_IN, Through
from _skeleton_helpers import CONFIGS, FakeClock, articles, nearest, questions, stand_in_vectors

QUESTION_ID = "hxa-001"
N = 6
K = 4
TIMEOUT = 2

# Spec 3's entry without `cost_usd`, in the order of `pipeline._entry`.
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
# contracts/records.md: `candidates` after `retrieved`, `reranked` last.
COMBINED_ENTRY_KEYS = [*SPEC_3_ENTRY_KEYS[:10], "candidates", *SPEC_3_ENTRY_KEYS[10:], "reranked"]
ITEM_KEYS = [
    "article_id",
    "passage_no",
    "similarity",
    "dense_place",
    "keyword_place",
    "fused_score",
    "score",
]
# tests/data/stand-in/rerank.json: the scores of `hxa-001` by article.
SCORES_OF_HXA_001 = {
    "hx-001": 3,
    "hx-002": 6,
    "hx-003": 5,
    "hx-004": 4,
    "hx-005": 2,
    "hx-006": 1,
}
# A keyword list written by hand; the rank values are illustrations.
KEYWORD = [("hx-003", 0.0061), ("hx-006", 0.0042), ("hx-001", 0.0013)]


def pipeline():
    return importlib.import_module("wixqa_rag.pipeline")


def store():
    return importlib.import_module("wixqa_rag.store")


def stand_ins():
    return importlib.import_module("wixqa_rag.standin").read(STAND_IN)


def read_config(name: str):
    return importlib.import_module("wixqa_rag.pipelineconfig").read(CONFIGS / f"{name}.json")


def combination_config():
    """The values that `pipelineconfig.read` gives for `harness-combination.json` in every
    field the pipeline reads; see the module's text."""
    return dataclasses.replace(read_config("harness-rerank-k4"), method="hybrid-rrf-v1")


def question(question_id: str = QUESTION_ID) -> str:
    return questions()[question_id]["question"]


URLS = {article["id"]: article["url"] for article in articles()}


def the_lists(question_id: str = QUESTION_ID):
    """The dense list of six and the keyword list of `hxa-001`, as `candidates` records
    them."""
    vector = stand_in_vectors()[question(question_id)]
    dense = [
        {"article_id": article_id, "passage_no": number, "similarity": similarity}
        for article_id, number, _, similarity in nearest(vector, 6)
    ]
    keyword = [
        {"article_id": article_id, "passage_no": 0, "keyword_rank_value": value}
        for article_id, value in KEYWORD
    ]
    return {"dense": dense, "keyword": keyword}


def fused_passages(question_id: str = QUESTION_ID) -> list:
    """Spec 006, FR-002, steps 3 and 4, written here with exact fractions: the fused list of
    six as `Passage` values with their places and fused scores."""
    vector = stand_in_vectors()[question(question_id)]
    found = {
        article_id: (text, similarity) for article_id, _, text, similarity in nearest(vector, 6)
    }
    lists = the_lists(question_id)
    dense = [item["article_id"] for item in lists["dense"]]
    keyword = [item["article_id"] for item in lists["keyword"]]
    scored = []
    for article_id in dict.fromkeys([*dense, *keyword]):
        dense_place = dense.index(article_id) + 1 if article_id in dense else None
        keyword_place = keyword.index(article_id) + 1 if article_id in keyword else None
        score = sum(
            (Fraction(1, 60 + place) for place in (dense_place, keyword_place) if place),
            Fraction(0),
        )
        scored.append((article_id, dense_place, keyword_place, score))
    scored.sort(
        key=lambda item: (
            -item[3],
            item[1] if item[1] is not None else math.inf,
            item[2] if item[2] is not None else math.inf,
        )
    )
    return [
        pipeline().Passage(
            article_id=article_id,
            passage_no=0,
            text=found[article_id][0],
            similarity=found[article_id][1],
            url=URLS[article_id],
            dense_place=dense_place,
            keyword_place=keyword_place,
            fused_score=score,
        )
        for article_id, dense_place, keyword_place, score in scored
    ]


class Retrieve:
    """`retrieve(question, vector, top_k, time_left)`: the first `top_k` of the fused list of
    six, with the two lists before fusion; it lists the `top_k` it was asked for."""

    def __init__(self, clock, fails=None, seconds: float = 0.0) -> None:
        self.clock, self.fails, self.seconds = clock, fails, seconds
        self.asked: list[int] = []

    def __call__(self, asked_question, vector, top_k, time_left):
        self.asked.append(top_k)
        if self.seconds > time_left:
            self.clock.advance(time_left)
            raise store().Unreachable(time_left)
        self.clock.advance(self.seconds)
        if self.fails is not None:
            raise self.fails
        return pipeline().Retrieval(passages=fused_passages()[:top_k], candidates=the_lists())


class Search:
    """Spec 3's `search(vector, top_k, time_left)`, over the example index."""

    def __init__(self) -> None:
        self.asked: list[int] = []

    def __call__(self, vector, top_k, time_left):
        self.asked.append(top_k)
        return [
            pipeline().Passage(
                article_id=article_id,
                passage_no=number,
                text=text,
                similarity=similarity,
                url=URLS[article_id],
            )
            for article_id, number, text, similarity in nearest(vector, top_k)
        ]


class Generator:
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


def stand_in_reranker(tmp_path: Path, recipe: str = "stand-in-rerank-n6"):
    reranking = importlib.import_module("wixqa_rag.reranking")
    found = reranking.read_recipe(recipe, Path("evals/rerankers"), stand_ins())
    return reranking.ready(found, tmp_path / "models")


class World:
    """What one question needs, with the parts a test looks at."""

    def __init__(self, config, *, reranker=None, hybrid: bool = True, **retrieve) -> None:
        found = stand_ins()
        self.clock = FakeClock()
        self.retrieve = Retrieve(self.clock, **retrieve) if hybrid else None
        self.search = Search()
        self.embedder = Embedder(found.question_embedder)
        self.generator = Generator(found.generator("default"))
        self.settings = pipeline().Settings(
            config=config,
            embedder=self.embedder,
            generator=self.generator,
            search=self.search,
            sleep=self.clock.sleep,
            clock=self.clock,
            partial=pipeline().Partial(),
            retrieve=self.retrieve,
            reranker=reranker,
        )

    def answer(self, question_id: str = QUESTION_ID) -> dict:
        return pipeline().answer(question_id, question(question_id), self.settings).entry


def reranked_order(passages) -> list:
    """The candidates by the stand-in scores of `hxa-001`, higher first, equal scores by the
    earlier place."""
    return sorted(
        range(len(passages)),
        key=lambda at: (-SCORES_OF_HXA_001[passages[at].article_id], at),
    )


# =============================================================================================
# The hand-over
# =============================================================================================


def test_the_fused_list_of_the_double_has_six_passages_in_an_order_of_its_own():
    """The double: the fused list holds the six passages, and its order is neither the dense
    order nor the order of the scores, so the tests below see which order the pipeline
    uses."""
    fused = [passage.article_id for passage in fused_passages()]
    assert sorted(fused) == sorted(SCORES_OF_HXA_001)
    assert fused != [item["article_id"] for item in the_lists()["dense"]]
    assert fused[:K] != [fused[at] for at in reranked_order(fused_passages())][:K]


def test_retrieve_is_asked_once_for_the_candidates_of_the_recipe(tmp_path):
    """FR-009 and FR-010; contracts/records.md, `pipeline._answer`: with a reranker,
    `retrieve` is asked for the recipe's N = 6, not for k = 4; `search` is not called; the
    question is embedded once."""
    world = World(combination_config(), reranker=stand_in_reranker(tmp_path))
    world.answer()
    assert world.retrieve.asked == [N], (
        f"retrieve is asked once for the recipe's {N} candidates; it was asked for "
        f"{world.retrieve.asked}"
    )
    assert world.search.asked == []
    assert world.embedder.calls == 1


def test_the_retrieved_list_is_the_first_n_of_the_fused_list_in_its_order(tmp_path):
    """FR-011: "The retrieved list of a question MUST be its N candidates, in the order of the
    fused list"."""
    entry = World(combination_config(), reranker=stand_in_reranker(tmp_path)).answer()
    fused = fused_passages()
    assert entry["status"] == "answered", entry
    assert entry["retrieved_list"] == [passage.article_id for passage in fused[:N]]


def test_every_candidate_is_scored_once(tmp_path):
    """FR-009: "score each candidate once with the reranker"."""
    reranker = Through(stand_in_reranker(tmp_path), lambda number, call: call())
    entry = World(combination_config(), reranker=reranker).answer()
    assert entry["status"] == "answered", entry
    assert reranker.calls == N


def test_the_request_holds_the_first_k_of_the_reranked_order_whole_in_the_layout(tmp_path):
    """FR-009: "pass the first k of that order to generation in one request, each passage
    whole, with the instructions and the layout of the baseline"."""
    world = World(combination_config(), reranker=stand_in_reranker(tmp_path))
    entry = world.answer()
    fused = fused_passages()
    placed = [fused[at] for at in reranked_order(fused)][:K]
    assert [passage.article_id for passage in placed] == ["hx-002", "hx-003", "hx-004", "hx-001"]
    expected = pipeline().compose_message(pipeline().compose_context(placed), question())
    assert world.generator.messages == [expected]
    assert entry["generation_list"] == ["hx-002", "hx-003", "hx-004", "hx-001"]


def test_equal_scores_are_ordered_by_the_earlier_place_in_the_fused_list(tmp_path):
    """FR-009: "equal scores by the earlier place in the fused list"; with one score for every
    candidate, the first k of the fused list go to generation."""
    reranker = Through(stand_in_reranker(tmp_path), lambda number, call: 1.0)
    entry = World(combination_config(), reranker=reranker).answer()
    fused = fused_passages()
    assert entry["generation_list"] == [passage.article_id for passage in fused[:K]]
    assert [item["retrieved_position"] for item in entry["reranked"]] == [1, 2, 3, 4]


# =============================================================================================
# The entry
# =============================================================================================


def test_the_entry_has_the_fields_of_specs_6_and_7_in_their_order(tmp_path):
    """FR-012; contracts/records.md: `candidates` after `retrieved`, `reranked` last; each
    item of `retrieved` with its seven keys in order; `candidates` the two lists as
    `retrieve` gave them; `reranked` the k passages with score and place among the
    candidates."""
    entry = World(combination_config(), reranker=stand_in_reranker(tmp_path)).answer()
    fused = fused_passages()
    assert list(entry) == COMBINED_ENTRY_KEYS
    assert [list(item) for item in entry["retrieved"]] == [ITEM_KEYS] * N
    assert entry["candidates"] == the_lists()
    for item, passage in zip(entry["retrieved"], fused, strict=True):
        assert (item["article_id"], item["dense_place"], item["keyword_place"]) == (
            passage.article_id,
            passage.dense_place,
            passage.keyword_place,
        )
        assert type(item["fused_score"]) is float
        assert item["fused_score"] == float(passage.fused_score)
        assert item["score"] == SCORES_OF_HXA_001[passage.article_id]
    order = reranked_order(fused)[:K]
    assert entry["reranked"] == [
        {
            "article_id": fused[at].article_id,
            "passage_no": 0,
            "score": SCORES_OF_HXA_001[fused[at].article_id],
            "retrieved_position": at + 1,
        }
        for at in order
    ]
    json.dumps(entry)


# =============================================================================================
# The ways out
# =============================================================================================


@pytest.mark.parametrize("how", ["error", "timeout"])
def test_a_failure_or_the_time_limit_during_the_searches_ends_without_lists(tmp_path, how):
    """FR-015 and data-model.md: `error` or `timeout`, no lists, `candidates` `null`; no
    candidate is scored."""
    options = {"fails": RuntimeError("broken")} if how == "error" else {"seconds": 10.0}
    reranker = Through(stand_in_reranker(tmp_path), lambda number, call: call())
    entry = World(combination_config(), reranker=reranker, **options).answer()
    assert entry["status"] == how
    assert entry["retrieved"] is None and entry["retrieved_list"] is None
    assert entry["candidates"] is None
    assert entry["generation_list"] is None and entry["reranked"] is None
    assert reranker.calls == 0


@pytest.mark.parametrize("how", ["error", "timeout"])
def test_a_failure_or_the_time_limit_during_the_reranking_keeps_the_retrieved_list(tmp_path, how):
    """FR-015 and data-model.md: `timeout` or `error` with the retrieved list of N and
    `candidates`, `retrieved` without scores, no generation list, no context, `reranked`
    `null`; the pipeline does not fall back to the fused order."""
    world_clock = {}

    def on_score(number, call):
        if number == 3:
            if how == "error":
                raise RuntimeError("the reranker failed")
            world_clock["clock"].advance(10.0)
        return call()

    reranker = Through(stand_in_reranker(tmp_path), on_score)
    world = World(combination_config(), reranker=reranker)
    world_clock["clock"] = world.clock
    entry = world.answer()
    fused = fused_passages()
    assert entry["status"] == how
    assert entry["retrieved_list"] == [passage.article_id for passage in fused[:N]]
    assert entry["candidates"] == the_lists()
    assert all("score" not in item for item in entry["retrieved"]), entry["retrieved"]
    assert entry["generation_list"] is None
    assert entry["context"] is None
    assert entry["reranked"] is None
    assert world.generator.messages == []


# =============================================================================================
# A config with one of the two
# =============================================================================================


def test_with_the_method_alone_retrieve_is_asked_for_k_and_the_entry_is_that_of_spec_6():
    """FR-016: `harness-hybrid.json` (k = 3) without a reranker: `retrieve` asked for 3; the
    first k of the fused list go to generation; the entry has `candidates` and no `reranked`,
    and its items no `score`."""
    world = World(read_config("harness-hybrid"))
    entry = world.answer()
    fused = fused_passages()
    assert world.retrieve.asked == [3]
    assert list(entry) == [*SPEC_3_ENTRY_KEYS[:10], "candidates", *SPEC_3_ENTRY_KEYS[10:]]
    assert entry["retrieved_list"] == entry["generation_list"]
    assert entry["generation_list"] == [passage.article_id for passage in fused[:3]]
    assert [list(item) for item in entry["retrieved"]] == [ITEM_KEYS[:-1]] * 3


def test_with_the_recipe_alone_search_is_asked_for_n_and_the_entry_is_that_of_spec_7(tmp_path):
    """FR-016: `harness-rerank.json` (k = 3, `stand-in-rerank-n6`) with dense search: `search`
    asked for 6, no `retrieve`; the entry has `reranked` and no `candidates`, and its items
    the four keys of spec 007."""
    world = World(read_config("harness-rerank"), reranker=stand_in_reranker(tmp_path), hybrid=False)
    entry = world.answer()
    assert world.search.asked == [N]
    assert list(entry) == [*SPEC_3_ENTRY_KEYS, "reranked"]
    assert [list(item) for item in entry["retrieved"]] == [
        ["article_id", "passage_no", "similarity", "score"]
    ] * N
    assert entry["generation_list"] == ["hx-002", "hx-003", "hx-004"]
