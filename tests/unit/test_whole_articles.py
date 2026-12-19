"""Whole articles in the context: `context.passages` `articles-whole-v1`
(specs/024-exp-whole-articles: spec.md, FR-001 to FR-005, AC-001, AC-002 and AC-004).

- AC-001: `pipelineconfig.read` accepts `all-retrieved` and `articles-whole-v1` and refuses
  any other value, naming `context.passages`;
- AC-002: with `articles-whole-v1` the context holds one block per article of the
  generation list, in its order, with the article's first passages by `passage_no`, at most
  `WHOLE_ARTICLE_PASSAGES`; the generation list is that of `all-retrieved`;
- FR-005: with `all-retrieved` the request is byte for byte that of before;
- AC-004: the bound of a generation call of `articles-whole-v1` covers 6 x top_k passages.
"""

import dataclasses
import importlib
import json
from pathlib import Path

import pytest
import test_pipeline_selection as selection_test

REPOSITORY = Path(__file__).resolve().parents[2]
CONFIGS = REPOSITORY / "tests" / "data" / "configs"


def pipelineconfig():
    return importlib.import_module("wixqa_rag.pipelineconfig")


def written(tmp_path: Path, value) -> Path:
    document = json.loads((CONFIGS / "harness.json").read_text(encoding="utf-8"))
    document["name"] = "harness-whole"
    document["context"]["passages"] = value
    file = tmp_path / "harness-whole.json"
    file.write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")
    return file


# --- AC-001 -------------------------------------------------------------------------------------


@pytest.mark.parametrize("value", ["all-retrieved", "articles-whole-v1"])
def test_the_two_values_are_read(tmp_path, value):
    assert pipelineconfig().read(written(tmp_path, value)).context_passages == value


@pytest.mark.parametrize("value", ["articles-whole-v2", "", None, 6])
def test_another_value_is_refused_naming_the_field(tmp_path, value):
    module = pipelineconfig()
    with pytest.raises(module.NotSound) as raised:
        module.read(written(tmp_path, value))
    assert "context.passages" in raised.value.reason


def test_a_config_of_before_reads_as_all_retrieved():
    assert pipelineconfig().read(CONFIGS / "harness.json").context_passages == "all-retrieved"


# --- AC-002 and FR-005 --------------------------------------------------------------------------


def whole_texts(article_id: str) -> list[str]:
    """Eight passages of each article, as an index could hold them."""
    return [f"Whole passage {number} of {article_id}." for number in range(8)]


class ArticlePassages:
    def __init__(self) -> None:
        self.asked: list[list[str]] = []

    def __call__(self, article_ids):
        self.asked.append(list(article_ids))
        limit = pipelineconfig().WHOLE_ARTICLE_PASSAGES
        return {article_id: whole_texts(article_id)[:limit] for article_id in article_ids}


def world(context_passages: str, article_passages=None):
    made = selection_test.World("harness-select")
    config = dataclasses.replace(made.settings.config, context_passages=context_passages)
    made.settings = dataclasses.replace(
        made.settings, config=config, article_passages=article_passages
    )
    return made


def test_the_context_holds_each_article_whole_in_the_order_of_the_generation_list():
    reader = ArticlePassages()
    made = world("articles-whole-v1", reader)
    entry = made.answer().entry
    articles = list(dict.fromkeys(entry["generation_list"]))
    assert reader.asked == [articles]
    urls = {article["id"]: article["url"] for article in selection_test.articles()}
    blocks = entry["context"].split("\n\n")
    assert blocks[0] == "Passages:"
    assert len(blocks) == 1 + len(articles)
    for number, (block, article_id) in enumerate(zip(blocks[1:], articles, strict=True), 1):
        lines = block.split("\n")
        assert lines[0] == f"[{number}] {urls[article_id]}"
        assert lines[1:] == whole_texts(article_id)[:6]


def test_the_generation_list_is_that_of_all_retrieved():
    whole = world("articles-whole-v1", ArticlePassages()).answer().entry
    before = world("all-retrieved").answer().entry
    assert whole["generation_list"] == before["generation_list"]
    assert whole["retrieved_list"] == before["retrieved_list"]


def test_all_retrieved_sends_the_message_of_before():
    made = world("all-retrieved", ArticlePassages())
    before = selection_test.World("harness-select")
    made.answer()
    before.answer()
    assert made.generator.messages == before.generator.messages


def test_a_failing_read_of_the_articles_ends_the_question_as_error():
    def fails(article_ids):
        raise RuntimeError("the store double fails")

    outcome = world("articles-whole-v1", fails).answer()
    assert outcome.entry["status"] == "error"


# --- AC-004 -------------------------------------------------------------------------------------


def test_the_bound_covers_six_passages_per_article():
    bounds = importlib.import_module("wixqa_rag.bounds")
    one = bounds.generation_input_limit(100, 20, 2000, 80, 300)
    six = bounds.generation_input_limit(100, 20 * 6, 2000, 80, 300)
    assert six - one == 20 * 5 * (2000 + 80 + bounds.PER_PASSAGE_BYTES)
