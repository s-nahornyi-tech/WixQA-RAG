"""The option `--embedding-model` of `index build` and the embedding models of the embedder
(specs/018-exp-embedding-large, FR-001 to FR-004; check AC-001).

Covers:

- FR-001: `embedding.MODELS` names exactly the two models `text-embedding-3-small` (1536
  numbers, 0.02 US dollar per million tokens) and `text-embedding-3-large` (3072 numbers, its
  full size, 0.13 US dollar per million tokens); `embedding.MODEL` is the small one;
- FR-002: `embedding.Embedder(client, model=...)` sends that model in every request and has
  its size and price; without `model` it is the embedder of spec 1, unchanged; an unknown
  model is refused before any request; a vector whose size is not that of the model stops
  the work;
- FR-003: `index build` has the option `--embedding-model MODEL` with the two choices; without
  it the build is that of spec 1 and spec 5; an unknown model is a wrong argument that names
  the value and the two models (exit code 2, `index build: not carried out`); the option with
  `--stand-in` is a wrong argument, because a stand-in directory names its own model;
- FR-004: the record and the store of a build with the large model: the vector column of 3072
  numbers, `embedding` `{"provider": "openai", "model_requested": "text-embedding-3-large",
  "model_reported": ..., "dimensions": 3072}`, the price 0.13 and its cost, and the line
  `embedding model: text-embedding-3-large`; an index that exists with the other model is
  refused as one that "exists with other settings".

No provider and no store is reached: a double stands for the provider's client, and the store
is replaced as in `tests/unit/test_index_build_splitting_option.py`.

What fails before spec 018 is implemented: `embedding.MODELS` does not exist, `Embedder`
takes no keyword `model`, and the parser does not know `--embedding-model`.
"""

import argparse
import json
from pathlib import Path
from types import SimpleNamespace

import pytest
from _skeleton_helpers import ConnectionDouble, make_checkout

from wixqa_rag import cli, embedding, index, store

DATA = Path(__file__).resolve().parents[1] / "data"
TITLED = DATA / "titled"
STAND_IN = DATA / "stand-in"
SMALL, LARGE = "text-embedding-3-small", "text-embedding-3-large"
MODELS = (SMALL, LARGE)


# --- The models of the embedder ---------------------------------------------------------------


def models():
    found = getattr(embedding, "MODELS", None)
    if found is None:
        pytest.fail("`embedding.MODELS` does not exist yet (FR-001)")
    return found


def test_the_two_models_their_sizes_and_their_prices():
    """FR-001: the full size of each model, and the price per million tokens read from the
    provider's pricing page on 2026-12-15."""
    assert {
        model: (value["dimensions"], value["price_usd_per_million_tokens"])
        for model, value in models().items()
    } == {SMALL: (1536, 0.02), LARGE: (3072, 0.13)}
    assert embedding.MODEL == SMALL


class ClientDouble:
    """Stands for `openai.OpenAI`: answers each text with a vector of `size` numbers."""

    def __init__(self, size: int) -> None:
        self.size = size
        self.requests: list[dict] = []
        self.embeddings = SimpleNamespace(create=self._create)

    def _create(self, **request):
        self.requests.append(request)
        inputs = request["input"]
        return SimpleNamespace(
            model=request["model"] + "-as-reported",
            data=[
                SimpleNamespace(index=place, embedding=[float(len(text))] + [0.0] * (self.size - 1))
                for place, text in enumerate(inputs)
            ],
            usage=SimpleNamespace(total_tokens=10 * len(inputs), prompt_tokens=10 * len(inputs)),
        )


def large_embedder(client):
    try:
        return embedding.Embedder(client, model=LARGE)
    except TypeError as error:
        pytest.fail(f"`embedding.Embedder` takes no keyword `model` yet (FR-002): {error}")


def test_the_large_embedder_names_its_model_size_and_price_and_sends_its_model():
    client = ClientDouble(3072)
    embedder = large_embedder(client)

    assert (embedder.provider, embedder.model) == ("openai", LARGE)
    assert embedder.dimensions == 3072
    assert embedder.price_usd_per_million_tokens == 0.13
    embedded = embedder.embed([f"passage {number}" for number in range(100)])
    assert [request["model"] for request in client.requests] == [LARGE, LARGE]
    assert all(len(vector) == 3072 for vector in embedded.vectors)
    assert embedded.tokens == 1000
    assert embedded.model == LARGE + "-as-reported"


def test_without_a_model_the_embedder_is_that_of_spec_1():
    """FR-002: nothing changes for a build that names no model."""
    embedder = embedding.Embedder(ClientDouble(1536))
    assert (embedder.model, embedder.dimensions, embedder.price_usd_per_million_tokens) == (
        SMALL,
        1536,
        0.02,
    )


def test_an_unknown_model_is_refused_before_any_request():
    models()
    client = ClientDouble(1536)
    with pytest.raises(ValueError, match="no-such-model"):
        embedding.Embedder(client, model="no-such-model")
    assert client.requests == []


def test_a_vector_of_another_size_stops_the_work():
    """FR-002: the provider answers the large model with 1536 numbers: an error, not a
    vector stored in a column of another size."""
    embedder = large_embedder(ClientDouble(1536))
    with pytest.raises(RuntimeError, match="3072"):
        embedder.embed(["one passage"])


# --- The option of the command ------------------------------------------------------------------


def index_build_parser() -> argparse.ArgumentParser:
    def commands(parser):
        (action,) = [a for a in parser._actions if isinstance(a, argparse._SubParsersAction)]
        return action.choices

    return commands(commands(cli.build_parser())["index"])["build"]


def model_action():
    found = [a for a in index_build_parser()._actions if "--embedding-model" in a.option_strings]
    if not found:
        pytest.fail("`index build` has no option `--embedding-model` yet (FR-003)")
    return found[0]


def test_index_build_has_the_option_embedding_model_with_the_two_models():
    action = model_action()
    assert set(action.choices) == set(MODELS)
    assert action.metavar == "MODEL"


def main(argv: list[str]) -> int:
    try:
        return cli.main(argv)
    except SystemExit as stop:
        return stop.code


@pytest.fixture
def root(temporary_root, monkeypatch):
    monkeypatch.chdir(temporary_root)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.setenv("DATABASE_URL", "postgresql://nobody@invalid.example/none")
    return temporary_root


@pytest.fixture
def builds(monkeypatch):
    """The calls of the two build functions, with the model of the embedder given."""
    seen = []

    def build(index_id, data_dir, embedder, rule="line-pack-v1"):
        seen.append(("build", index_id, embedder.model, embedder.dimensions, rule))
        return cli.verdict("index build", "done")

    def build_with_stand_ins(index_id, data_dir, stand_in, rule="line-pack-v1"):
        seen.append(("build_with_stand_ins", index_id, rule))
        return cli.verdict("index build", "done")

    monkeypatch.setattr(index, "build", build)
    monkeypatch.setattr(index, "build_with_stand_ins", build_with_stand_ins)
    return seen


@pytest.mark.parametrize("model, size", [(SMALL, 1536), (LARGE, 3072)])
def test_the_command_builds_with_the_embedder_of_the_model(root, builds, capsys, model, size):
    model_action()
    code = main(["index", "build", "--index", "wixqa-x", "--embedding-model", model])
    assert code == 0, capsys.readouterr().out
    assert builds == [("build", "wixqa-x", model, size, "line-pack-v1")]


def test_without_the_option_the_command_builds_with_the_small_model(root, builds, capsys):
    """FR-003: a build that names no model is that of spec 1."""
    model_action()
    assert main(["index", "build", "--index", "wixqa-x"]) == 0, capsys.readouterr().out
    assert builds == [("build", "wixqa-x", SMALL, 1536, "line-pack-v1")]


def test_the_option_and_the_rule_go_together(root, builds, capsys):
    model_action()
    argv = ["index", "build", "--index", "wixqa-x", "--embedding-model", LARGE]
    assert main([*argv, "--splitting", "title-line-pack-v1"]) == 0, capsys.readouterr().out
    assert builds == [("build", "wixqa-x", LARGE, 3072, "title-line-pack-v1")]


def test_an_unknown_model_is_a_wrong_argument_that_names_it_and_the_two_models(
    root, builds, capsys
):
    model_action()
    code = main(["index", "build", "--index", "wixqa-x", "--embedding-model", "no-such-model"])

    lines = capsys.readouterr().out.splitlines()
    assert code == 2
    assert lines[-1] == "index build: not carried out"
    (reason,) = [line for line in lines if line.startswith("reason: ")]
    for word in ("no-such-model", *MODELS):
        assert word in reason, f"the reason names `{word}`; got {reason!r}"
    assert builds == []


def test_the_option_with_a_stand_in_is_a_wrong_argument(root, builds, capsys):
    """FR-003: a stand-in directory names its own embedding model."""
    model_action()
    code = main(
        [
            "index",
            "build",
            "--index",
            "titled-b",
            "--data-dir",
            str(TITLED),
            "--stand-in",
            str(STAND_IN),
            "--embedding-model",
            LARGE,
        ]
    )

    lines = capsys.readouterr().out.splitlines()
    assert code == 2
    assert lines[-2:] == [
        "reason: --embedding-model is given with --stand-in, whose directory names its own "
        "embedding model",
        "index build: not carried out",
    ]
    assert builds == []


# --- The build with the large model -------------------------------------------------------------


class StoreDouble:
    def __init__(self, state: str = store.ABSENT, stored: dict | None = None) -> None:
        self.state, self.stored = state, stored
        self.created: list[tuple[str, int]] = []
        self.sizes: list[int] = []
        self.build_rows: list[dict] = []

    def settle(self, monkeypatch) -> None:
        monkeypatch.setattr(store, "connect", lambda *a, **k: ConnectionDouble())
        monkeypatch.setattr(store, "state_of", lambda connection, name: (self.state, self.stored))
        monkeypatch.setattr(
            store, "create_index", lambda c, name, size: self.created.append((name, size))
        )
        monkeypatch.setattr(
            store,
            "insert_passages",
            lambda c, name, rows: self.sizes.extend(len(vector) for *_, vector in rows),
        )
        monkeypatch.setattr(
            store, "insert_build_row", lambda c, name, record: self.build_rows.append(record)
        )


@pytest.fixture
def checkout(root):
    make_checkout(root, ignore=("data/",))
    return root


def test_a_build_with_the_large_model_records_it(checkout, monkeypatch, capsys):
    """FR-004: the column of 3072 numbers, the record and the lines of the build."""
    double = StoreDouble()
    double.settle(monkeypatch)

    code = index.build("titled-a", TITLED, large_embedder(ClientDouble(3072)))

    lines = capsys.readouterr().out.splitlines()
    assert code == 0, lines
    assert "embedding model: text-embedding-3-large" in lines
    assert "splitting rule: line-pack-v1 (max_chars=2000)" in lines
    assert double.created == [("titled-a", 3072)]
    assert double.sizes and set(double.sizes) == {3072}
    record = json.loads((checkout / "data/indexes/titled-a/build.json").read_text("utf-8"))
    assert record["embedding"] == {
        "provider": "openai",
        "model_requested": LARGE,
        "model_reported": LARGE + "-as-reported",
        "dimensions": 3072,
    }
    assert record["price_usd_per_million_tokens"] == 0.13
    assert record["cost_usd"] == record["tokens_embedded"] * 0.13 / 1_000_000
    assert double.build_rows == [record]


@pytest.mark.parametrize("stored_model, model", [(SMALL, LARGE), (LARGE, SMALL)])
def test_an_index_that_exists_with_the_other_model_is_refused(
    checkout, monkeypatch, capsys, stored_model, model
):
    first = StoreDouble()
    first.settle(monkeypatch)
    size = models()[stored_model]["dimensions"]
    stored_with = embedding.Embedder(ClientDouble(size), model=stored_model)
    assert index.build("titled-a", TITLED, stored_with) == 0
    capsys.readouterr()

    again = StoreDouble(state=store.COMPLETE, stored=first.build_rows[0])
    again.settle(monkeypatch)
    other = models()[model]["dimensions"]
    code = index.build("titled-a", TITLED, embedding.Embedder(ClientDouble(other), model=model))

    lines = capsys.readouterr().out.splitlines()
    assert code == 2
    assert lines[-2:] == [
        "reason: index titled-a exists with other settings",
        "index build: refused",
    ]
    assert again.created == [] and again.sizes == [] and again.build_rows == []
