"""A config of a method of spec 006 with a reranking recipe of spec 007:
`pipelineconfig.read` of `src/wixqa_rag/pipelineconfig.py`, step 4 of the steps before a run.

Spec 006 (`retrieval.method`) and spec 007 (`reranking.enabled`) each define one setting
against the dense baseline; no spec yet defines a config that sets both. The merge of `main`
with specs 005 and 007 into the branch of spec 006 makes such a config not sound: a config
whose `retrieval.method` is not `dense` and whose `reranking.enabled` is not `false` is
refused with `NotSound` and the reason

    retrieval.method and reranking.enabled together are not defined by any spec yet

This is the behaviour of the code at that merge, as the owner's lead states it; it is not
yet written in a spec. These tests hold it so that the two settings are not combined by
accident before a spec defines them together. The example config
`tests/data/configs/harness-hybrid-rerank.json` is `harness-hybrid.json` (spec 006) with its
name and with `reranking.enabled` set to the stand-in recipe `stand-in-rerank-n6` of spec 007's
example data (`harness-rerank.json`).

The other cases stay sound: a method with `reranking.enabled: false` (`harness-hybrid.json`)
and a reranking recipe without `retrieval.method` (`harness-rerank.json`).

No store, no provider: these tests read files alone.
"""

import json
from pathlib import Path

import pytest

from wixqa_rag import hybrid, pipelineconfig

CONFIGS = Path(__file__).resolve().parents[1] / "data" / "configs"

REASON = "retrieval.method and reranking.enabled together are not defined by any spec yet"
# The stand-in recipe of spec 007's example data (tests/data/configs/harness-rerank.json).
STAND_IN_RECIPE = "stand-in-rerank-n6"


def read_json(name: str) -> dict:
    return json.loads((CONFIGS / f"{name}.json").read_text(encoding="utf-8"))


def test_the_example_config_is_harness_hybrid_with_the_stand_in_recipe():
    """The example data: `harness-hybrid-rerank.json` differs from `harness-hybrid.json` in
    `name` and `reranking.enabled` alone, and is written as every config is written (two
    spaces, a line feed at the end, no carriage return)."""
    data = (CONFIGS / "harness-hybrid-rerank.json").read_bytes()
    assert b"\r" not in data
    document = json.loads(data.decode("utf-8"))
    assert data == (json.dumps(document, indent=2, ensure_ascii=False) + "\n").encode("utf-8")

    source = read_json("harness-hybrid")
    assert source["retrieval"]["method"] == hybrid.METHOD
    assert read_json("harness-rerank")["reranking"]["enabled"] == STAND_IN_RECIPE
    expected = json.loads(json.dumps(source))
    expected["name"] = "harness-hybrid-rerank"
    expected["reranking"]["enabled"] = STAND_IN_RECIPE
    assert document == expected


def test_a_method_with_a_reranking_recipe_is_not_sound():
    """Step 4: `retrieval.method` not `dense` and `reranking.enabled` not `false` together
    raise `NotSound` with the reason of the merge, word for word."""
    with pytest.raises(pipelineconfig.NotSound) as caught:
        pipelineconfig.read(CONFIGS / "harness-hybrid-rerank.json")
    assert caught.value.reason == REASON


@pytest.mark.parametrize("recipe", [STAND_IN_RECIPE, "no-such-recipe"])
def test_the_refusal_does_not_depend_on_which_recipe(tmp_path, recipe):
    """Any value of `reranking.enabled` other than `false` is refused with the method: the
    rule is on the two settings together, whether the recipe is known or not."""
    document = read_json("harness-hybrid-rerank")
    document["reranking"]["enabled"] = recipe
    file = tmp_path / "harness-hybrid-rerank.json"
    file.write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")

    with pytest.raises(pipelineconfig.NotSound) as caught:
        pipelineconfig.read(file)
    assert caught.value.reason == REASON


def test_a_method_without_reranking_stays_sound():
    """`harness-hybrid.json`: the method with `reranking.enabled: false` is read as spec 006
    says, with no reranking."""
    config = pipelineconfig.read(CONFIGS / "harness-hybrid.json")
    assert config.method == hybrid.METHOD
    assert config.reranking is None


def test_a_reranking_recipe_without_a_method_stays_sound():
    """`harness-rerank.json`: the recipe without `retrieval.method` is read as spec 007 says,
    with the dense method."""
    config = pipelineconfig.read(CONFIGS / "harness-rerank.json")
    assert config.method == pipelineconfig.DENSE
    assert config.reranking == STAND_IN_RECIPE
