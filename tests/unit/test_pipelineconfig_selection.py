"""The setting `retrieval.selection` of a pipeline config (specs/014-exp-article-selection:
spec.md, FR-001; plan.md, "The setting `retrieval.selection`"): `pipelineconfig.read` of
`src/wixqa_rag/pipelineconfig.py`.

- the key absent: sound; no key `selection` in `config` of `run.json`, byte for byte as
  before;
- `"articles-v1"`: sound; `"selection": "articles-v1"` after `top_k` (after `method` when
  both);
- any other value, `null` included: not sound, with the reason `retrieval.selection: <value
  as JSON> is not a selection; the one selection that is written is articles-v1`;
- `"articles-v1"` with k above 50: not sound, with the reason `retrieval.selection: the
  selection articles-v1 has 50 candidates, fewer than k = <k>`.

What fails before the feature is implemented: `pipelineconfig.read` refuses the field
`retrieval.selection` as a further field, with another reason, and `PipelineConfig` has no
attribute `selection`.
"""

import importlib
import json
from pathlib import Path

import pytest

REPOSITORY = Path(__file__).resolve().parents[2]
CONFIGS = REPOSITORY / "tests" / "data" / "configs"


def pipelineconfig():
    return importlib.import_module("wixqa_rag.pipelineconfig")


def write_config(tmp_path: Path, name: str, value=None, *, absent=False, top_k=None) -> Path:
    document = json.loads((CONFIGS / "harness.json").read_text(encoding="utf-8"))
    document["name"] = name
    if top_k is not None:
        document["retrieval"]["top_k"] = top_k
    if not absent:
        document["retrieval"]["selection"] = value
    file = tmp_path / f"{name}.json"
    file.write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")
    return file


def refused(file: Path) -> str:
    module = pipelineconfig()
    with pytest.raises(module.NotSound) as raised:
        module.read(file)
    return raised.value.reason


def test_a_config_without_the_setting_is_read_as_before():
    """FR-001: absent means today's behaviour; the document has no key `selection`."""
    file = CONFIGS / "harness.json"
    config = pipelineconfig().read(file)
    expected = json.loads(file.read_text(encoding="utf-8"))
    expected.pop("name")
    assert config.selection is None
    assert "selection" not in config.document["retrieval"]
    assert json.dumps(config.document) == json.dumps(expected)


def test_the_baseline_config_has_no_selection():
    config = pipelineconfig().read(REPOSITORY / "evals" / "configs" / "baseline-003.json")
    assert config.selection is None
    assert "selection" not in config.document["retrieval"]


def test_articles_v1_is_read_and_recorded_after_top_k(tmp_path):
    config = pipelineconfig().read(write_config(tmp_path, "with-selection", "articles-v1"))
    assert config.selection == "articles-v1"
    assert list(config.document["retrieval"]) == ["similarity", "search", "top_k", "selection"]
    assert config.document["retrieval"]["selection"] == "articles-v1"


def test_the_selection_with_a_reranking_recipe_is_sound(tmp_path):
    document = json.loads((CONFIGS / "harness-rerank.json").read_text(encoding="utf-8"))
    document["name"] = "rerank-select"
    document["retrieval"]["selection"] = "articles-v1"
    file = tmp_path / "rerank-select.json"
    file.write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")
    both = pipelineconfig().read(file)
    assert both.selection == "articles-v1"
    assert both.reranking == "stand-in-rerank-n6"


def test_the_config_of_the_experiment_is_sound():
    config = pipelineconfig().read(REPOSITORY / "evals" / "configs" / "exp-select-k20.json")
    assert config.selection == "articles-v1"
    assert config.top_k == 20


@pytest.mark.parametrize("value", [None, "articles-v2", "", "true", True, 1, ["articles-v1"]])
def test_any_other_value_is_refused_with_a_reason_naming_the_setting(tmp_path, value):
    reason = refused(write_config(tmp_path, "other-selection", value))
    assert reason == (
        f"retrieval.selection: {json.dumps(value)} is not a selection; "
        "the one selection that is written is articles-v1"
    )


def test_k_above_the_candidates_of_the_selection_is_refused(tmp_path):
    reason = refused(write_config(tmp_path, "too-many", "articles-v1", top_k=51))
    assert reason == (
        "retrieval.selection: the selection articles-v1 has 50 candidates, fewer than k = 51"
    )


def test_k_of_50_is_sound(tmp_path):
    config = pipelineconfig().read(write_config(tmp_path, "fifty", "articles-v1", top_k=50))
    assert config.top_k == 50
