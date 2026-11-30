"""The real runtime of the recipe `ce-minilm-l6-n50` (task T021 of
specs/007-exp-reranker/tasks.md): `reranking.ready` with `onnxruntime`, `tokenizers` and
`numpy`, on the files that `rerank fetch` puts under `data/models/ce-minilm-l6-n50/`.

Covers research.md, section 1, the settings of the runtime, and "Not checked here, and what
confirms it": the names of the inputs and the output of `onnx/model.onnx` (`input_ids`,
`attention_mask`, `token_type_ids`; `logits`, one number per pair); the session options read
back from the session that `ready` opened are those of the recipe (the CPU execution
provider, 4 intra-op threads, 1 inter-op thread, sequential execution, graph optimisation
`ORT_ENABLE_ALL`); FR-003: a pair whose passage is longer than 512 tokens is cut to 512 by
shortening the passage, the question whole; one pair per pass, without padding; the same pair
scored twice gives the same float.

**When they run.** The tests carry the marker `reranker` and run in the job of the label
`rerank:check` (contracts/workflow.md), after `rerank fetch`. Where the extra `rerank` or the
files are absent they are skipped with that reason, unless the environment variable
`WIXQA_RERANKER_REQUIRED` is `1`, which that job sets: then an absence fails them, so the job
cannot pass without running them (tasks.md, T021; research.md, section 10).

**How the session is read back.** The contract does not expose the session of a `Reranker`.
The tests replace `onnxruntime.InferenceSession` for the duration of a test by a subclass of
the real one that keeps every session it opens and the inputs of every pass, so that the
options, the providers and the arrays are those of the session that `ready` opened. They rest
on `ready` reaching the class as an attribute of the module `onnxruntime` when it is called.
`Reranker.score(question, text)` is called as contracts/records.md writes it.
"""

import importlib
import importlib.util
import os
from pathlib import Path

import pytest

pytestmark = pytest.mark.reranker

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
RECIPE = "ce-minilm-l6-n50"
MODELS = REPOSITORY_ROOT / "data" / "models"
RERANKERS = REPOSITORY_ROOT / "evals" / "rerankers"
FILES = ("onnx/model.onnx", "tokenizer.json")
QUESTION = "How do I connect a domain that I already own to my site?"


def what_is_absent() -> list[str]:
    absent = [
        f"the package {name} (uv sync --extra rerank)"
        for name in ("onnxruntime", "tokenizers", "numpy")
        if importlib.util.find_spec(name) is None
    ]
    if not (RERANKERS / f"{RECIPE}.json").is_file():
        absent.append(f"the recipe file evals/rerankers/{RECIPE}.json")
    absent.extend(
        f"the file data/models/{RECIPE}/{path} (rerank fetch --recipe {RECIPE})"
        for path in FILES
        if not (MODELS / RECIPE / path).is_file()
    )
    return absent


@pytest.fixture(autouse=True)
def the_runtime_and_the_files():
    absent = what_is_absent()
    if absent:
        reason = "the runtime of the reranker or its files are absent: " + "; ".join(absent)
        if os.environ.get("WIXQA_RERANKER_REQUIRED") == "1":
            pytest.fail(reason, pytrace=False)
        pytest.skip(reason)


@pytest.fixture
def opened(monkeypatch):
    """The sessions that `onnxruntime.InferenceSession` opens during the test, and the
    inputs of every pass."""
    onnxruntime = importlib.import_module("onnxruntime")
    sessions, feeds = [], []

    class Kept(onnxruntime.InferenceSession):
        def __init__(self, *arguments, **options):
            super().__init__(*arguments, **options)
            sessions.append(self)

        def run(self, output_names, input_feed, *arguments, **options):
            feeds.append({name: value.copy() for name, value in input_feed.items()})
            return super().run(output_names, input_feed, *arguments, **options)

    monkeypatch.setattr(onnxruntime, "InferenceSession", Kept)
    return sessions, feeds


def the_reranker():
    reranking = importlib.import_module("wixqa_rag.reranking")
    recipe = reranking.read_recipe(RECIPE, RERANKERS, None)
    return reranking.ready(recipe, MODELS)


def test_the_session_has_the_inputs_and_the_output_of_the_model(opened):
    sessions, feeds = opened
    reranker = the_reranker()
    assert len(sessions) == 1, "ready opens one session"
    session = sessions[0]
    assert sorted(item.name for item in session.get_inputs()) == [
        "attention_mask",
        "input_ids",
        "token_type_ids",
    ]
    assert [item.name for item in session.get_outputs()] == ["logits"]
    reranker.score(QUESTION, "Open Settings > Domains and select Connect a domain.")
    assert len(feeds) == 1, "one pass for one pair"
    output = session.run(["logits"], feeds[0])[0]
    assert output.shape == (1, 1), "one number per pair"


def test_the_session_options_are_those_of_the_recipe(opened):
    """research.md, section 1, "Settings of the runtime, part of the recipe"."""
    onnxruntime = importlib.import_module("onnxruntime")
    sessions, _ = opened
    the_reranker()
    session = sessions[0]
    options = session.get_session_options()
    assert session.get_providers() == ["CPUExecutionProvider"]
    assert options.intra_op_num_threads == 4
    assert options.inter_op_num_threads == 1
    assert options.execution_mode == onnxruntime.ExecutionMode.ORT_SEQUENTIAL
    assert options.graph_optimization_level == onnxruntime.GraphOptimizationLevel.ORT_ENABLE_ALL


def test_a_long_passage_is_cut_to_512_tokens_with_the_question_whole(opened):
    """FR-003: "the pair cut at 512 tokens of the model's tokenizer by shortening the passage
    only"; research.md, section 1: padding off."""
    tokenizers = importlib.import_module("tokenizers")
    _, feeds = opened
    reranker = the_reranker()
    long_text = " ".join(["domain"] * 2000)
    reranker.score(QUESTION, long_text)
    feed = feeds[-1]
    assert feed["input_ids"].shape == (1, 512)
    assert int(feed["attention_mask"].sum()) == 512, "no padding"
    tokenizer = tokenizers.Tokenizer.from_file(str(MODELS / RECIPE / "tokenizer.json"))
    tokenizer.no_truncation()
    tokenizer.no_padding()
    question_ids = tokenizer.encode(QUESTION).ids
    assert list(feed["input_ids"][0][: len(question_ids)]) == question_ids, (
        "the question, with [CLS] before it and [SEP] after it, is whole"
    )
    assert list(feed["token_type_ids"][0][: len(question_ids)]) == [0] * len(question_ids)
    assert int(feed["token_type_ids"][0][-1]) == 1, "the passage stands last and is cut"


def test_a_short_pair_is_not_padded(opened):
    _, feeds = opened
    reranker = the_reranker()
    reranker.score(QUESTION, "Open Settings.")
    assert feeds[-1]["input_ids"].shape[1] < 64
    assert int(feeds[-1]["attention_mask"].sum()) == feeds[-1]["input_ids"].shape[1]


def test_the_same_pair_scored_twice_gives_the_same_float():
    reranker = the_reranker()
    text = "Open Settings > Domains, select Connect a domain, and enter the domain name."
    first, second = reranker.score(QUESTION, text), reranker.score(QUESTION, text)
    assert isinstance(first, float)
    assert first == second
