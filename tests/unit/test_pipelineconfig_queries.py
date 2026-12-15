"""The setting `retrieval.queries` of a pipeline config (specs/017-exp-query-decomposition:
spec.md, FR-001): `pipelineconfig.read`.

- the key absent: sound; no key `queries` in `config` of `run.json`, byte for byte as before;
- `"decompose-luna-v1"`: sound; `"queries": "decompose-luna-v1"` last in `retrieval`;
- any other value, `null` included: not sound, with the reason `retrieval.queries: <value as
  JSON> is not a setting of the queries; the one setting that is written is
  decompose-luna-v1`;
- with the method `hybrid-rrf-v1`: not sound (the merge is over dense lists);
- with `limits.max_calls` below 3: not sound (the decomposition, the embedding and the
  generation are three calls).

What fails before the feature is implemented: `pipelineconfig.read` refuses the field
`retrieval.queries` as a further field, and `PipelineConfig` has no attribute `queries`.
"""

import importlib
import json
from pathlib import Path

import pytest

REPOSITORY = Path(__file__).resolve().parents[2]
CONFIGS = REPOSITORY / "tests" / "data" / "configs"


def pipelineconfig():
    return importlib.import_module("wixqa_rag.pipelineconfig")


def write_config(tmp_path: Path, name: str, value=None, *, source="harness", change=None):
    document = json.loads((CONFIGS / f"{source}.json").read_text(encoding="utf-8"))
    document["name"] = name
    document["retrieval"]["queries"] = value
    if change is not None:
        change(document)
    file = tmp_path / f"{name}.json"
    file.write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")
    return file


def refused(file: Path) -> str:
    module = pipelineconfig()
    with pytest.raises(module.NotSound) as raised:
        module.read(file)
    return raised.value.reason


def test_a_config_without_the_setting_is_read_as_before():
    file = CONFIGS / "harness.json"
    config = pipelineconfig().read(file)
    expected = json.loads(file.read_text(encoding="utf-8"))
    expected.pop("name")
    assert config.queries is None
    assert json.dumps(config.document) == json.dumps(expected)


def test_the_baseline_config_has_no_queries():
    config = pipelineconfig().read(REPOSITORY / "evals" / "configs" / "baseline-004.json")
    assert config.queries is None
    assert "queries" not in config.document["retrieval"]


def test_decompose_luna_v1_is_read_and_recorded_last_in_retrieval(tmp_path):
    config = pipelineconfig().read(write_config(tmp_path, "with-queries", "decompose-luna-v1"))
    assert config.queries == "decompose-luna-v1"
    assert list(config.document["retrieval"]) == ["similarity", "search", "top_k", "queries"]


def test_with_the_selection_the_queries_stand_after_it(tmp_path):
    def select(document):
        document["retrieval"] = {
            "similarity": "cosine",
            "search": "exact",
            "queries": "decompose-luna-v1",
            "top_k": 3,
            "selection": "articles-v1",
        }

    config = pipelineconfig().read(write_config(tmp_path, "q-select", change=select))
    assert list(config.document["retrieval"]) == [
        "similarity",
        "search",
        "top_k",
        "selection",
        "queries",
    ]


@pytest.mark.parametrize("value", [None, "decompose-luna-v2", "", True, ["decompose-luna-v1"]])
def test_another_value_is_not_sound(tmp_path, value):
    reason = refused(write_config(tmp_path, "other-queries", value))
    assert reason == (
        f"retrieval.queries: {json.dumps(value)} is not a setting of the queries; "
        "the one setting that is written is decompose-luna-v1"
    )


def test_the_queries_with_the_hybrid_method_are_not_sound(tmp_path, monkeypatch):
    hybrid = importlib.import_module("wixqa_rag.hybrid")
    monkeypatch.setattr(hybrid, "CANDIDATES_PER_LIST", 50)

    def hybrid_method(document):
        document["retrieval"]["method"] = "hybrid-rrf-v1"

    reason = refused(write_config(tmp_path, "q-hybrid", "decompose-luna-v1", change=hybrid_method))
    assert reason == (
        "retrieval.queries: the setting decompose-luna-v1 merges dense lists and is not "
        "written with the method hybrid-rrf-v1"
    )


def test_the_queries_with_fewer_than_three_calls_are_not_sound(tmp_path):
    def two_calls(document):
        document["limits"]["max_calls"] = 2

    reason = refused(write_config(tmp_path, "q-two", "decompose-luna-v1", change=two_calls))
    assert reason == (
        "retrieval.queries: the setting decompose-luna-v1 needs at least 3 model calls of a "
        "question, and limits.max_calls is 2"
    )
