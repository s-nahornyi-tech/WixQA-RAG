"""The rule `rrf-c60-first-top_k` of `to_generation` (specs/015-exp-fused-rerank: spec.md,
FR-001 to FR-006): the search order and the reranker order fused by Reciprocal Rank Fusion with
c = 60, and the first k of the fused order passed to generation.

Covers:

- FR-001: a recipe record may state `"to_generation": "rrf-c60-first-top_k"`; `first-top_k`
  stays sound and any other value is not sound; `Recipe.to_generation` gives the rule read;
- FR-002: the fused score of a candidate is 1/(60 + its rank in the search) + 1/(60 + its rank
  in the reranker order), both ranks counted from 1; the reranker order is that of spec 7
  (score descending, the earlier candidate first on equal scores); the fused order is by fused
  score descending, the earlier candidate of the search first on equal fused scores, compared
  exactly;
- FR-003: `reranked(passages, scores, top_k, rule)` gives the pair (order, first) of the rule,
  `first-top_k` when no rule is given, and refuses a rule it does not know;
- FR-004: with a recipe of that rule, `pipeline.answer` passes the first k of the fused order
  to generation, and `reranked` of the entry names them in that order with their reranker
  scores and positions in the search;
- FR-005: the check of a run record restores the order of the rule of the recorded recipe;
- FR-006: the recipe file `ce-minilm-l6-int8-rrf-n50` is sound, states the rule, 50
  candidates, and the int8 model of the same revision as the recipe of spec 7.

What fails before spec 015 is implemented: `reranked` takes no rule, the recipe has no
`to_generation`, and a record with the rule is not sound.
"""

import dataclasses
import importlib
import json
from fractions import Fraction
from pathlib import Path

import pytest
from _rerank_helpers import real_recipe_record, write_recipe
from _skeleton_helpers import stand_in_vectors
from test_pipeline_rerank import World, passages_of, question, stand_in_reranker
from test_runs_difference_21 import Copy, made, of_question  # noqa: F401

RRF = "rrf-c60-first-top_k"
REAL = "test-cross-encoder-n4"
REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
# The stand-in scores of hxa-001 in the order of its search hx-001 ... hx-006 are 3, 6, 5, 4,
# 2, 1: reranker ranks 4, 1, 2, 3, 5, 6. Fused: hx-002 1/62 + 1/61, hx-001 1/61 + 1/64,
# hx-003 1/63 + 1/62, hx-004 1/64 + 1/63, hx-005 2/65, hx-006 2/66.
FUSED_HXA_001 = ["hx-002", "hx-001", "hx-003"]


def reranking():
    return importlib.import_module("wixqa_rag.reranking")


def passages(count: int) -> list:
    passage = importlib.import_module("wixqa_rag.pipeline").Passage
    return [
        passage(
            article_id=f"a-{number}",
            passage_no=0,
            text=f"the text of passage {number}",
            similarity=1.0 - number / 100,
            url=f"https://example.invalid/{number}",
        )
        for number in range(1, count + 1)
    ]


def fused_by_hand(scores: list[float]) -> list[int]:
    """The positions of the fused order, from the words of FR-002."""
    by_score = sorted(range(len(scores)), key=lambda position: (-scores[position], position))
    rank = {position: number for number, position in enumerate(by_score, start=1)}
    fused = {
        position: Fraction(1, 60 + position + 1) + Fraction(1, 60 + rank[position])
        for position in range(len(scores))
    }
    return sorted(range(len(scores)), key=lambda position: (-fused[position], position))


# =============================================================================================
# The recipe record
# =============================================================================================


def test_a_recipe_with_the_rule_is_read_and_states_it(tmp_path):
    record = real_recipe_record(REAL)
    record["to_generation"] = RRF
    write_recipe(tmp_path, record)
    recipe = reranking().read_recipe(REAL, tmp_path, None)
    assert recipe.to_generation == RRF
    assert recipe.record["to_generation"] == RRF


def test_a_recipe_of_spec_7_keeps_the_rule_first_top_k(tmp_path):
    write_recipe(tmp_path, real_recipe_record(REAL))
    assert reranking().read_recipe(REAL, tmp_path, None).to_generation == "first-top_k"


@pytest.mark.parametrize("value", ["rrf", "rrf-c61-first-top_k", "", None, 60])
def test_another_rule_is_not_sound(tmp_path, value):
    record = real_recipe_record(REAL)
    record["to_generation"] = value
    write_recipe(tmp_path, record)
    module = reranking()
    with pytest.raises(module.NotSound) as raised:
        module.read_recipe(REAL, tmp_path, None)
    assert "to_generation" in raised.value.reason


def test_a_stand_in_recipe_has_the_rule_first_top_k():
    from _rerank_helpers import STAND_IN

    found = importlib.import_module("wixqa_rag.standin").read(STAND_IN)
    recipe = reranking().read_recipe("stand-in-rerank-n6", None, found)
    assert recipe.to_generation == "first-top_k"


# =============================================================================================
# The fused order
# =============================================================================================


def test_the_fused_order_of_the_words_of_the_rule():
    found = passages(6)
    scores = [3.0, 6.0, 5.0, 4.0, 2.0, 1.0]
    order, first = reranking().reranked(found, scores, 3, RRF)
    assert list(order) == [found[1], found[0], found[2], found[3], found[4], found[5]]
    assert list(first) == [found[1], found[0], found[2]]
    assert [found.index(item) for item in order] == fused_by_hand(scores)


def test_equal_fused_scores_put_the_earlier_candidate_of_the_search_first():
    """Candidates 1 and 2 swap their ranks: 1/61 + 1/62 for both."""
    found = passages(3)
    order, _ = reranking().reranked(found, [5.0, 9.0, 1.0], 3, RRF)
    assert list(order) == found


def test_the_fused_order_is_compared_exactly():
    """Sums that are equal as fractions are equal, whatever floats would say; checked against
    the hand-made order on many score lists."""
    import random

    generator = random.Random(15)
    for _ in range(300):
        count = generator.randint(1, 50)
        scores = [float(generator.randint(-5, 5)) for _ in range(count)]
        order, _ = reranking().reranked(passages(count), scores, 20, RRF)
        expected = fused_by_hand(scores)
        assert [int(item.article_id[2:]) - 1 for item in order] == expected


def test_the_fused_order_with_fewer_candidates_than_k_gives_every_candidate():
    found = passages(2)
    order, first = reranking().reranked(found, [1.0, 2.0], 5, RRF)
    assert list(first) == list(order) and len(order) == 2


def test_without_a_rule_the_order_is_that_of_spec_7():
    found = passages(6)
    scores = [3.0, 6.0, 5.0, 4.0, 2.0, 1.0]
    assert reranking().reranked(found, scores, 3) == reranking().reranked(
        found, scores, 3, "first-top_k"
    )
    assert list(reranking().reranked(found, scores, 3)[1]) == [found[1], found[2], found[3]]


def test_the_fused_order_does_not_change_its_arguments():
    found, scores = passages(4), [1.0, 4.0, 3.0, 2.0]
    reranking().reranked(found, scores, 2, RRF)
    assert found == passages(4) and scores == [1.0, 4.0, 3.0, 2.0]


def test_an_unknown_rule_is_refused():
    with pytest.raises(ValueError):
        reranking().reranked(passages(2), [1.0, 2.0], 1, "best-of")


def test_order_positions_gives_the_positions_of_both_rules():
    scores = [3.0, 6.0, 5.0, 4.0, 2.0, 1.0]
    module = reranking()
    assert module.order_positions(scores, "first-top_k") == [1, 2, 3, 0, 4, 5]
    assert module.order_positions(scores, RRF) == [1, 0, 2, 3, 4, 5]


# =============================================================================================
# A question with a recipe of the rule
# =============================================================================================


def fused_reranker(tmp_path):
    reranker = stand_in_reranker(tmp_path)
    recipe = dataclasses.replace(reranker.recipe, to_generation=RRF)
    return reranking().Reranker(recipe, reranker._score)


def test_the_request_holds_the_first_k_of_the_fused_order(tmp_path):
    world = World("harness-rerank", fused_reranker(tmp_path))
    entry = world.answer().entry
    assert entry["status"] == "answered", entry
    assert entry["generation_list"] == FUSED_HXA_001
    vector = stand_in_vectors()[question()]
    pipeline = importlib.import_module("wixqa_rag.pipeline")
    placed = passages_of(FUSED_HXA_001, vector)
    assert world.generator.messages == [
        pipeline.compose_message(pipeline.compose_context(placed), question())
    ]
    assert entry["reranked"] == [
        {"article_id": "hx-002", "passage_no": 0, "score": 6, "retrieved_position": 2},
        {"article_id": "hx-001", "passage_no": 0, "score": 3, "retrieved_position": 1},
        {"article_id": "hx-003", "passage_no": 0, "score": 5, "retrieved_position": 3},
    ]
    assert [item["score"] for item in entry["retrieved"]] == [3, 6, 5, 4, 2, 1]


# =============================================================================================
# The check of a run record
# =============================================================================================


@pytest.fixture
def copy(made, tmp_path) -> Copy:  # noqa: F811
    found = Copy(made, tmp_path / "runs")

    def fused(document):
        document["reranking_recipe"]["to_generation"] = RRF

    found.change_run(fused)
    return found


def test_a_record_of_the_rule_with_the_order_of_spec_7_is_reported(copy):
    """hxa-001 was made with the order of spec 7: hx-002, hx-003, hx-004."""
    assert "hxa-001: the generation list is not the first 3 of its fused order" in (
        copy.differences()
    ), copy.differences()


def test_a_record_of_the_rule_with_the_fused_order_passes(copy):
    def fused(entry):
        retrieved = entry["retrieved"]
        positions = reranking().order_positions([item["score"] for item in retrieved], RRF)[:3]
        entry["generation_list"] = [retrieved[position]["article_id"] for position in positions]
        entry["reranked"] = [
            {
                "article_id": retrieved[position]["article_id"],
                "passage_no": retrieved[position]["passage_no"],
                "score": retrieved[position]["score"],
                "retrieved_position": position + 1,
            }
            for position in positions
        ]

    copy.change_entry("hxa-001", fused)
    (entry,) = [entry for entry in copy.entries() if entry["question_id"] == "hxa-001"]
    assert entry["generation_list"] == FUSED_HXA_001
    assert of_question(copy.differences(), "hxa-001") == [], copy.differences()


def test_a_recorded_recipe_with_an_unknown_rule_is_reported(copy):
    def unknown(document):
        document["reranking_recipe"]["to_generation"] = "best-of"

    copy.change_run(unknown)
    assert any("to_generation" in text for text in copy.differences()), copy.differences()


# =============================================================================================
# The recipe file
# =============================================================================================


def test_the_recipe_file_of_the_experiment():
    recipe = reranking().read_recipe(
        "ce-minilm-l6-int8-rrf-n50", REPOSITORY_ROOT / "evals" / "rerankers", None
    )
    spec_7 = json.loads(
        (REPOSITORY_ROOT / "evals" / "rerankers" / "ce-minilm-l6-n50.json").read_text("utf-8")
    )
    assert recipe.to_generation == RRF
    assert recipe.candidates == 50
    assert recipe.repository == spec_7["reranker"]["repository"]
    assert recipe.revision == spec_7["reranker"]["revision"]
    files = {item.role: item for item in recipe.files}
    assert files["model"].path == "onnx/model_qint8_avx512_vnni.onnx"
    assert (files["model"].bytes, files["model"].sha256) == (
        23200716,
        "3573b6b9593cb2f75987a31815d409ca3dd8808629118fd20451bb1a5d90cec7",
    )
    assert files["tokenizer"] == reranking().RecipeFile(**spec_7["reranker"]["files"][1])
    for key in ("runtime", "input", "score", "ties"):
        assert recipe.record[key] == spec_7[key]


# =============================================================================================
# With the selection of spec 014 (FR-004, FR-005)
# =============================================================================================
#
# The candidates and scores of tests/unit/test_pipeline_selection.py, k = 3. Search ranks 1 to 8,
# scores 5, 3, 2, 6, 8, 1, 7, 4, so reranker ranks 4, 6, 7, 3, 1, 8, 2, 5. The fused order is
# positions 1, 5, 4, 2, 7, 3, 8, 6: hx-005/0, hx-005/1 (feature_request, dropped), hx-002/0,
# hx-001/0, hx-002/1 and hx-001/1 (later passages, dropped), hx-004/0. So the selection keeps
# positions 4, 2 and 8; over the reranked order of spec 7 it keeps 7, 8 and 2.
FUSED_SELECTED = [("hx-002", 0, 4), ("hx-001", 0, 2), ("hx-004", 0, 8)]
RERANKED_SELECTED = [("hx-002", 1, 7), ("hx-004", 0, 8), ("hx-001", 0, 2)]


def selection_world():
    import test_pipeline_selection as selecting

    class FusedReranker(selecting.Reranker):
        recipe = dataclasses.replace(
            reranking().Recipe(name="fused-double", candidates=8, stand_in=True, record={}),
            to_generation=RRF,
        )

    return selecting, selecting.World("harness-rerank-select", reranker=FusedReranker())


def test_with_the_selection_the_selection_is_made_on_the_full_fused_order():
    selecting, world = selection_world()
    entry = world.answer().entry
    assert entry["status"] == "answered", entry
    assert entry["generation_list"] == [article for article, _, _ in FUSED_SELECTED]
    assert entry["selected"] == [
        {"article_id": article, "passage_no": number, "retrieved_position": place}
        for article, number, place in FUSED_SELECTED
    ]
    assert entry["reranked"] == [
        {
            "article_id": article,
            "passage_no": number,
            "score": selecting.SCORES[(article, number)],
            "retrieved_position": place,
        }
        for article, number, place in FUSED_SELECTED
    ]
    assert entry["context"] == selecting.pipeline().compose_context(
        [selecting.passage(article, number, place) for article, number, place in FUSED_SELECTED]
    )


def selection_record(rule: str, chosen: list[tuple[str, int, int]]):
    """A run document, its config and one entry with the selection and a recipe of `rule`."""
    import test_pipeline_selection as selecting

    retrieved = [
        {"article_id": article, "passage_no": number, "similarity": 0.5, "score": score}
        for (article, number), score in (
            (key, selecting.SCORES[key]) for key in selecting.CANDIDATES
        )
    ]
    entry = {
        "question_id": "hxa-001",
        "retrieved_list": [item["article_id"] for item in retrieved],
        "generation_list": [article for article, _, _ in chosen],
        "retrieved": retrieved,
        "reranked": [
            {
                "article_id": article,
                "passage_no": number,
                "score": selecting.SCORES[(article, number)],
                "retrieved_position": place,
            }
            for article, number, place in chosen
        ],
        "selected": [
            {"article_id": article, "passage_no": number, "retrieved_position": place}
            for article, number, place in chosen
        ],
    }
    config = {
        "retrieval": {"top_k": 3, "selection": "articles-v1"},
        "reranking": {"enabled": "fused-double"},
    }
    document = {
        "reranking_recipe": {"name": "fused-double", "candidates": 8, "to_generation": rule},
        "selection": {"name": "articles-v1", "candidates": 8},
    }
    return document, config, [entry]


@pytest.mark.parametrize(
    ("rule", "chosen", "passes"),
    [
        (RRF, FUSED_SELECTED, True),
        (RRF, RERANKED_SELECTED, False),
        ("first-top_k", RERANKED_SELECTED, True),
        ("first-top_k", FUSED_SELECTED, False),
    ],
)
def test_difference_23_reads_the_order_of_the_recorded_rule(rule, chosen, passes):
    runs = importlib.import_module("wixqa_rag.runs")
    document, config, entries = selection_record(rule, chosen)
    found = runs._differences_of_reranking(
        document, config, entries
    ) + runs._differences_of_selection(document, config, entries)
    assert (found == []) == passes, found
