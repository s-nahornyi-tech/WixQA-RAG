"""The keyword candidates `fts-top10-v1` (specs/019-exp-keyword-candidates: spec.md, FR-001 to
FR-006): the module `wixqa_rag.keywordcandidates`, the setting `retrieval.keyword_candidates`
of `pipelineconfig.read`, and `pipeline.answer` with doubles of the search, the keyword search
and the reranker, the stand-in embedder and generator of tests/data/stand-in/, and a clock of
the test.

Covers:

- FR-001: the setting is optional; absent, a config is read as before; `fts-top10-v1` is read
  and recorded after `selection`; any other value is refused; the setting without a reranking
  recipe, or with `retrieval.method` `hybrid-rrf-v1`, is refused; the config
  `exp-keyword-k20` is `baseline-004` with its name and the setting;
- FR-002: `keywordcandidates.add` appends the keyword passages that are not among the dense
  candidates, by article and passage number, in their keyword order, after the dense ones;
  the record names every keyword passage with its keyword place, its position among the
  candidates and whether it was added;
- FR-003: with the setting the keyword search is asked for 10 passages of the question; the
  reranker scores every candidate, the added ones included; their rank in the search for the
  fused order is their position after the dense candidates, so an added passage can reach
  generation; with the selection, the selection is made on that full order;
- FR-004: the entry has `keyword_candidates`, last; without the setting nothing changes;
- FR-005: a failed keyword search ends the question as `error`.

What fails before the feature is implemented: the module `wixqa_rag.keywordcandidates` does
not exist, `pipelineconfig.read` refuses the field, and `pipeline.Settings` has no field
`keyword`.
"""

import dataclasses
import importlib
import json
from pathlib import Path
from types import SimpleNamespace

import pytest
from _rerank_helpers import STAND_IN
from _skeleton_helpers import CONFIGS, FakeClock, articles, questions

REPOSITORY = Path(__file__).resolve().parents[2]
QUESTION_ID = "hxa-001"
FUSED = "rrf-c60-first-top_k"


def module():
    return importlib.import_module("wixqa_rag.keywordcandidates")


def pipelineconfig():
    return importlib.import_module("wixqa_rag.pipelineconfig")


def pipeline():
    return importlib.import_module("wixqa_rag.pipeline")


# --- The module ---------------------------------------------------------------------------------


@dataclasses.dataclass(frozen=True)
class P:
    article_id: str
    passage_no: int


def test_the_name_and_the_count():
    assert module().NAME == "fts-top10-v1"
    assert module().COUNT == 10


def test_add_appends_the_keyword_passages_missing_from_the_dense_ones_in_keyword_order():
    dense = [P("a", 0), P("b", 0), P("a", 1)]
    keyword = [P("c", 0), P("a", 1), P("d", 2), P("b", 1)]
    candidates, record = module().add(dense, keyword)
    assert candidates == [P("a", 0), P("b", 0), P("a", 1), P("c", 0), P("d", 2), P("b", 1)]
    assert candidates[:3] == dense
    assert record == [
        {"article_id": "c", "passage_no": 0, "keyword_place": 1, "retrieved_position": 4,
         "added": True},
        {"article_id": "a", "passage_no": 1, "keyword_place": 2, "retrieved_position": 3,
         "added": False},
        {"article_id": "d", "passage_no": 2, "keyword_place": 3, "retrieved_position": 5,
         "added": True},
        {"article_id": "b", "passage_no": 1, "keyword_place": 4, "retrieved_position": 6,
         "added": True},
    ]  # fmt: skip


def test_add_keeps_the_given_passages_and_changes_neither_argument():
    dense = [P("a", 0)]
    keyword = [P("a", 0), P("b", 0)]
    candidates, _ = module().add(dense, keyword)
    assert candidates[0] is dense[0] and candidates[1] is keyword[1]
    assert dense == [P("a", 0)] and keyword == [P("a", 0), P("b", 0)]


def test_add_with_no_keyword_passage():
    dense = [P("a", 0), P("b", 0)]
    assert module().add(dense, []) == (dense, [])


def test_the_document_of_run_json():
    assert module().document() == {
        "name": "fts-top10-v1",
        "count": 10,
        "text_search_configuration": "english",
        "rank": "ts_rank, normalization 1",
        "deduplication": "article_id, passage_no",
        "added": "after-the-dense-candidates",
        "search_rank_of_added": "dense-candidates-plus-keyword-order",
    }


# --- The setting --------------------------------------------------------------------------------


def write_config(tmp_path: Path, source: str, value=None, *, absent=False, **retrieval) -> Path:
    document = json.loads((CONFIGS / f"{source}.json").read_text(encoding="utf-8"))
    document["name"] = f"{source}-keyword"
    document["retrieval"].update(retrieval)
    if not absent:
        document["retrieval"]["keyword_candidates"] = value
    file = tmp_path / f"{document['name']}.json"
    file.write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")
    return file


def refused(file: Path) -> str:
    with pytest.raises(pipelineconfig().NotSound) as raised:
        pipelineconfig().read(file)
    return raised.value.reason


def test_a_config_without_the_setting_is_read_as_before():
    file = CONFIGS / "harness-rerank.json"
    config = pipelineconfig().read(file)
    expected = json.loads(file.read_text(encoding="utf-8"))
    expected.pop("name")
    assert config.keyword_candidates is None
    assert json.dumps(config.document) == json.dumps(expected)


def test_the_baseline_config_has_no_keyword_candidates():
    config = pipelineconfig().read(REPOSITORY / "evals" / "configs" / "baseline-004.json")
    assert config.keyword_candidates is None
    assert "keyword_candidates" not in config.document["retrieval"]


def test_fts_top10_v1_is_read_and_recorded_last_in_retrieval(tmp_path):
    file = write_config(tmp_path, "harness-rerank", "fts-top10-v1", selection="articles-v1")
    config = pipelineconfig().read(file)
    assert config.keyword_candidates == "fts-top10-v1"
    assert list(config.document["retrieval"]) == [
        "similarity",
        "search",
        "top_k",
        "selection",
        "keyword_candidates",
    ]


@pytest.mark.parametrize("value", [None, "fts-top20-v1", "", True, 10, ["fts-top10-v1"]])
def test_any_other_value_is_refused(tmp_path, value):
    assert refused(write_config(tmp_path, "harness-rerank", value)) == (
        f"retrieval.keyword_candidates: {json.dumps(value)} is not a setting of keyword "
        "candidates; the one value that is written is fts-top10-v1"
    )


def test_the_setting_without_a_reranking_recipe_is_refused(tmp_path):
    assert refused(write_config(tmp_path, "harness", "fts-top10-v1")) == (
        "retrieval.keyword_candidates: fts-top10-v1 needs a reranking recipe in reranking.enabled"
    )


def test_the_setting_with_the_hybrid_method_is_refused(tmp_path):
    file = write_config(tmp_path, "harness-rerank", "fts-top10-v1", method="hybrid-rrf-v1")
    assert refused(file) == (
        "retrieval.keyword_candidates: fts-top10-v1 is not written with retrieval.method "
        "hybrid-rrf-v1"
    )


def test_the_config_of_the_experiment_is_the_baseline_with_the_setting():
    configs = REPOSITORY / "evals" / "configs"
    experiment = json.loads((configs / "exp-keyword-k20.json").read_text(encoding="utf-8"))
    baseline = json.loads((configs / "baseline-004.json").read_text(encoding="utf-8"))
    assert experiment["name"] == "exp-keyword-k20"
    assert experiment["retrieval"].pop("keyword_candidates") == "fts-top10-v1"
    experiment["name"] = baseline["name"]
    assert experiment == baseline
    config = pipelineconfig().read(configs / "exp-keyword-k20.json")
    assert config.keyword_candidates == "fts-top10-v1"


# --- The pipeline -------------------------------------------------------------------------------

DENSE = ["hx-001", "hx-002", "hx-003", "hx-004"]
KEYWORD = ["hx-003", "hx-006", "hx-001", "hx-005"]
SCORES = {"hx-001": 3.0, "hx-002": 6.0, "hx-003": 5.0, "hx-004": 4.0, "hx-005": 2.0, "hx-006": 9.0}


def passage(article_id: str, place: int):
    urls = {article["id"]: article["url"] for article in articles()}
    return pipeline().Passage(
        article_id=article_id,
        passage_no=0,
        text=f"Passage 0 of {article_id}.",
        similarity=1.0 - place / 100,
        url=urls[article_id],
    )


class Search:
    def __init__(self) -> None:
        self.asked: list[int] = []

    def __call__(self, vector, top_k, time_left):
        self.asked.append(top_k)
        return [passage(article, place) for place, article in enumerate(DENSE[:top_k], 1)]


class Keyword:
    def __init__(self, fails: bool = False) -> None:
        self.asked: list[tuple[str, int]] = []
        self.fails = fails

    def __call__(self, question, vector, n, time_left):
        self.asked.append((question, n))
        if self.fails:
            raise RuntimeError("the keyword double fails")
        return [passage(article, 50 + place) for place, article in enumerate(KEYWORD[:n], 1)]


class Reranker:
    candidates = 4

    def __init__(self, rule: str = FUSED) -> None:
        self.recipe = SimpleNamespace(to_generation=rule, candidates=4)
        self.scored: list[tuple[str, int]] = []

    def score(self, question, text, *, article_id=None, position=0):
        self.scored.append((article_id, position))
        return SCORES[article_id]


def config(top_k: int = 3, keyword: bool = True, selection: str | None = None):
    read = pipelineconfig().read(CONFIGS / "harness-rerank.json")
    changes = {"top_k": top_k, "selection": selection}
    if keyword:
        changes["keyword_candidates"] = "fts-top10-v1"
    return dataclasses.replace(read, **changes)


class World:
    def __init__(self, *, keyword=True, rule=FUSED, top_k=3, selection=None, fails=False):
        found = importlib.import_module("wixqa_rag.standin").read(STAND_IN)
        self.clock = FakeClock()
        self.search = Search()
        self.keyword = Keyword(fails)
        self.reranker = Reranker(rule)
        self.settings = pipeline().Settings(
            config=config(top_k, keyword, selection),
            embedder=found.question_embedder,
            generator=found.generator("default"),
            search=self.search,
            sleep=self.clock.sleep,
            clock=self.clock,
            reranker=self.reranker,
            keyword=self.keyword,
            article_types={article["id"]: article["article_type"] for article in articles()},
        )

    def answer(self):
        question = questions()[QUESTION_ID]["question"]
        return pipeline().answer(QUESTION_ID, question, self.settings).entry


def test_settings_has_the_field_keyword_with_none_as_its_default():
    assert pipeline().Settings.__dataclass_fields__["keyword"].default is None


def test_the_keyword_search_is_asked_for_ten_passages_of_the_question():
    world = World()
    world.answer()
    assert world.search.asked == [4]
    assert world.keyword.asked == [(questions()[QUESTION_ID]["question"], 10)]


def test_the_retrieved_list_is_the_dense_candidates_then_the_added_ones():
    entry = World().answer()
    assert entry["retrieved_list"] == DENSE + ["hx-006", "hx-005"]


def test_the_reranker_scores_every_candidate_the_added_ones_included():
    world = World()
    world.answer()
    assert world.reranker.scored == [
        ("hx-001", 0),
        ("hx-002", 1),
        ("hx-003", 2),
        ("hx-004", 3),
        ("hx-006", 4),
        ("hx-005", 5),
    ]


def test_an_added_passage_reaches_generation_by_the_fused_order():
    """Search ranks 1..6 (hx-006 is 5th, after the 4 dense candidates), reranker ranks
    006, 002, 003, 004, 001, 005: fused 002 (2/62), then 001 and 006 (1/61 + 1/65 each, the
    earlier in the search first), then 003, 004, 005."""
    entry = World().answer()
    assert entry["status"] == "answered"
    assert entry["generation_list"] == ["hx-002", "hx-001", "hx-006"]
    assert [item["retrieved_position"] for item in entry["reranked"]] == [2, 1, 5]
    assert [item["score"] for item in entry["reranked"]] == [6.0, 3.0, 9.0]


def test_the_rule_of_spec_7_orders_by_score_alone():
    entry = World(rule="first-top_k").answer()
    assert entry["generation_list"] == ["hx-006", "hx-002", "hx-003"]


def test_with_the_selection_it_is_made_on_the_full_fused_order():
    entry = World(top_k=6, selection="articles-v1").answer()
    # hx-005 is a feature_request: dropped.
    assert entry["generation_list"] == ["hx-002", "hx-001", "hx-006", "hx-003", "hx-004"]
    assert [item["retrieved_position"] for item in entry["selected"]] == [2, 1, 5, 3, 4]


def test_the_entry_names_every_keyword_passage_last():
    entry = World().answer()
    assert list(entry)[-1] == "keyword_candidates"
    assert entry["keyword_candidates"] == [
        {"article_id": "hx-003", "passage_no": 0, "keyword_place": 1, "retrieved_position": 3,
         "added": False},
        {"article_id": "hx-006", "passage_no": 0, "keyword_place": 2, "retrieved_position": 5,
         "added": True},
        {"article_id": "hx-001", "passage_no": 0, "keyword_place": 3, "retrieved_position": 1,
         "added": False},
        {"article_id": "hx-005", "passage_no": 0, "keyword_place": 4, "retrieved_position": 6,
         "added": True},
    ]  # fmt: skip


def test_without_the_setting_nothing_changes():
    world = World(keyword=False)
    entry = world.answer()
    assert world.keyword.asked == []
    assert "keyword_candidates" not in entry
    assert entry["retrieved_list"] == DENSE


def test_a_failed_keyword_search_ends_the_question_as_an_error():
    entry = World(fails=True).answer()
    assert entry["status"] == "error"
    assert entry["reason"] == "the keyword search of the index failed (RuntimeError)"
    assert entry["retrieved_list"] is None
    assert entry["keyword_candidates"] is None
