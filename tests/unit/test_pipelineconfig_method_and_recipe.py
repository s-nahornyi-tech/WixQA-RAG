"""A config that names both the method `hybrid-rrf-v1` and a reranking recipe (task T024 of
specs/008-exp-combination/tasks.md): `pipelineconfig.read` of
`src/wixqa_rag/pipelineconfig.py`, step 4 of the steps before a run.

Covers:

- FR-008: "A config that names both the method `hybrid-rrf-v1` and a reranking recipe MUST
  be sound, and every other rule of a config stays as it is"; data-model.md, "The setting
  `retrieval.method` with a reranking recipe"; contracts/records.md, "Python names":
  `pipelineconfig.read` "no longer refuses `retrieval.method` with a recipe in
  `reranking.enabled`; every other rule unchanged"; contracts/cli.md: no command prints the
  reason line of the guard of spec 006;
- the example configs of spec 8 that name both, `harness-combination.json`,
  `harness-combination-unmeasured.json` and `harness-hybrid-rerank-n2.json`, are sound and
  read both values, and k, the index and the limit on output tokens of their rows; the
  method stands in `document` after `top_k`, and the recipe in `reranking.enabled`;
- spec 006's rules for `retrieval.method` stay, with a recipe as without one: `"dense"`
  written and an unknown method are refused with spec 006's reasons, word for word.

The tests of tests/unit/test_pipelineconfig.py and tests/unit/test_pipelineconfig_method.py
are not changed and keep passing (tasks.md, T024).

No store, no provider: these tests read files alone. A config written by a test is a copy of
an example config with its name and its file name changed together, as spec 3's rules
require. What fails before spec 8 is implemented: every config that names both is refused
with the reason of the guard of spec 006; the tests of the refusals of `"dense"` and of an
unknown method hold today, and are kept because FR-008 keeps those rules.
"""

import importlib
import json
from pathlib import Path

import pytest

CONFIGS = Path(__file__).resolve().parents[1] / "data" / "configs"

DENSE_REASON = (
    "retrieval.method: dense is the method of a config without this setting; "
    "write no setting for it"
)


def unknown_reason(value) -> str:
    return (
        f"retrieval.method: {json.dumps(value)} is not a method; "
        "the one method that is written is hybrid-rrf-v1"
    )


def pipelineconfig():
    return importlib.import_module("wixqa_rag.pipelineconfig")


def read_example(name: str):
    module = pipelineconfig()
    try:
        return module.read(CONFIGS / f"{name}.json")
    except module.NotSound as error:
        pytest.fail(
            f"FR-008: {name}.json names the method and a recipe and is sound; it was refused "
            f"with the reason `{error.reason}`",
            pytrace=False,
        )


def written(tmp_path: Path, source: str, name: str, change) -> Path:
    """A copy of an example config under its own name, changed by `change`."""
    document = json.loads((CONFIGS / f"{source}.json").read_text(encoding="utf-8"))
    document["name"] = name
    change(document)
    file = tmp_path / f"{name}.json"
    file.write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")
    return file


# (config, k, index, recipe, limit on output tokens): the rows of data-model.md, "Example data
# for the checks".
EXAMPLES = {
    "harness-combination": (4, "harness-titled", "stand-in-rerank-n6", 300),
    "harness-combination-unmeasured": (4, "harness-titled", "stand-in-rerank-n6", 200),
    "harness-hybrid-rerank-n2": (2, "harness", "stand-in-rerank-n2", 300),
}


@pytest.mark.parametrize("name", EXAMPLES)
def test_an_example_config_with_the_method_and_a_recipe_is_sound_and_reads_both(name):
    """FR-008: sound, with the method and the recipe read, and the other values of its
    row."""
    top_k, index, recipe, max_output_tokens = EXAMPLES[name]
    config = read_example(name)
    assert config.name == name
    assert config.method == "hybrid-rrf-v1"
    assert config.reranking == recipe
    assert config.top_k == top_k
    assert config.index == index
    assert config.max_output_tokens == max_output_tokens


@pytest.mark.parametrize("name", EXAMPLES)
def test_the_document_keeps_the_method_after_top_k_and_the_recipe(name):
    """What goes into `config` of `run.json`: `"method": "hybrid-rrf-v1"` after `top_k`, as
    spec 006 records it, and the recipe in `reranking.enabled`, as spec 007 records it."""
    document = read_example(name).document
    assert list(document["retrieval"])[-2:] == ["top_k", "method"]
    assert document["retrieval"]["method"] == "hybrid-rrf-v1"
    assert document["reranking"] == {"enabled": EXAMPLES[name][2]}


@pytest.mark.parametrize("recipe", ["stand-in-rerank-n6", "stand-in-rerank-n2", "a-recipe-name"])
def test_the_method_with_any_recipe_name_is_sound(tmp_path, recipe):
    """FR-008: the guard is removed for every value of `reranking.enabled` that is a recipe
    name; whether the recipe exists is step 4b of `run make` (spec 007), not step 4. With
    k = 2, not above the candidates of any of these names."""

    def with_recipe(document):
        document["retrieval"]["top_k"] = 2
        document["reranking"]["enabled"] = recipe

    file = written(tmp_path, "harness-hybrid", "hybrid-with-recipe", with_recipe)
    module = pipelineconfig()
    try:
        config = module.read(file)
    except module.NotSound as error:
        pytest.fail(f"FR-008: the config is sound; it was refused: `{error.reason}`")
    assert (config.method, config.reranking) == ("hybrid-rrf-v1", recipe)


@pytest.mark.parametrize("recipe", [False, "stand-in-rerank-n6"], ids=["no-recipe", "recipe"])
def test_dense_written_is_refused_with_or_without_a_recipe(tmp_path, recipe):
    """FR-008, "every other rule of a config stays as it is": spec 006's refusal of
    `"method": "dense"`, word for word, whether or not a recipe is named."""

    def dense(document):
        document["retrieval"]["method"] = "dense"
        document["reranking"]["enabled"] = recipe

    file = written(tmp_path, "harness-hybrid", "dense-written", dense)
    module = pipelineconfig()
    with pytest.raises(module.NotSound) as caught:
        module.read(file)
    assert caught.value.reason == DENSE_REASON


@pytest.mark.parametrize("recipe", [False, "stand-in-rerank-n6"], ids=["no-recipe", "recipe"])
@pytest.mark.parametrize("value", ["bm25", None, 1])
def test_an_unknown_method_is_refused_with_or_without_a_recipe(tmp_path, recipe, value):
    """FR-008: spec 006's refusal of any other value, with the value as JSON, whether or not
    a recipe is named."""

    def unknown(document):
        document["retrieval"]["method"] = value
        document["reranking"]["enabled"] = recipe

    file = written(tmp_path, "harness-hybrid", "unknown-method", unknown)
    module = pipelineconfig()
    with pytest.raises(module.NotSound) as caught:
        module.read(file)
    assert caught.value.reason == unknown_reason(value)
