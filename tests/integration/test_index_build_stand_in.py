"""The build of an index with the stand-in embedder, against a real store (tasks T061 of
specs/003-end-to-end-skeleton/tasks.md).

Covers:

- FR-025: a build of an index can use a stand-in in place of the embedding provider; the
  stand-in returns the vector and the token count that a directory of files prescribes; with
  stand-ins the command reads no provider key and spends nothing; the model of a build made
  with stand-ins carries a name that shows it;
- spec 1's contracts/cli.md, "`index build`", as edited by spec 3: with `--stand-in` step 5 is
  skipped, the build record names the stand-in's model, its vector size and its price; a
  stand-in directory that cannot be read, or that prescribes no vector for a passage, ends
  the build as not carried out; "Without the option the command does what it did before";
- contracts/cli.md, "`index build`: the option `--stand-in`": the lines of the first build;
- contracts/pipeline.md, "`wixqa_rag.standin`": `read(directory).index_embedder` is an object
  with the attributes and the method of `embedding.Embedder`, for `index.build`;
- data-model.md, "`tests/data/stand-in/`": the passage of `hx-00i` has 1 at position i and 0
  elsewhere, and 50 tokens.

The first tests call the build as the command `index build` calls it, with the stand-in
embedder passed in (the fixture `build` of tests/integration/conftest.py). The others type the
command in a temporary repository root, a Git checkout of its own, so the build record of a
build with `--data-dir` goes to `data/indexes/` of that root and never into the checkout.

Every test is marked `store`: it needs the PostgreSQL that `DATABASE_URL` names. Each test
builds under identifiers of its own. Nothing here calls a provider, and no test needs a key.
The documents named here are in specs/003-end-to-end-skeleton/ unless spec 1 is named.
"""

import importlib
import json

import pytest

pytestmark = pytest.mark.store

ARTICLES = ["hx-001", "hx-002", "hx-003", "hx-004", "hx-005", "hx-006"]

# Six passages of 50 tokens at 1.00 US dollar per million tokens.
TOKENS = 300
COST = 0.0003


def stand_in_embedder(examples):
    standin = importlib.import_module("wixqa_rag.standin")
    return standin.read(examples / "stand-in").index_embedder


def passages_of(directory) -> dict[str, str]:
    """Article id -> its one passage, by hand from the corpus file `hx.jsonl`."""
    rows = [
        json.loads(line)
        for line in (directory / "hx.jsonl").read_text("utf-8").split("\n")
        if line.strip()
    ]
    return {
        row["id"]: "\n".join(line.strip() for line in row["contents"].split("\n") if line.strip())
        for row in rows
    }


def lines_of_a_first_build(index: str) -> list[str]:
    """contracts/cli.md, "`index build`: the option `--stand-in`": "Output of the first build
    of AC-001", for an index of this test."""
    return [
        f"index: {index}",
        "dataset: harness",
        "revision: none",
        "embedding model: stand-in-embedding",
        "splitting rule: line-pack-v1 (max_chars=2000)",
        "articles: 6",
        "passages: 6",
        "articles without passages: 0",
        "tokens embedded: 300",
        "cost_usd: 0.00030000",
        f"build record: data/indexes/{index}/build.json",
        "index build: done",
    ]


# --- The build with the stand-in embedder -------------------------------------------------------


def test_the_stand_in_embedder_has_what_a_build_reads_of_an_embedder(examples):
    """contracts/pipeline.md, "`wixqa_rag.standin`": `index_embedder` has the attributes
    `provider`, `model`, `dimensions`, `price_usd_per_million_tokens` and the method
    `embed(texts)` of `embedding.Embedder`; model, size and price are those of
    `tests/data/stand-in/embedding.json`."""
    embedder = stand_in_embedder(examples)

    assert embedder.model == "stand-in-embedding"
    assert embedder.dimensions == 6
    assert embedder.price_usd_per_million_tokens == 1.0
    assert isinstance(embedder.provider, str) and embedder.provider
    assert callable(embedder.embed)


def test_a_build_with_the_stand_in_stores_six_passages_with_the_prescribed_vectors(
    store, build, examples
):
    """FR-025 and data-model.md, "`tests/data/stand-in/`": the index holds one passage for
    each of the six articles, with the text of the passage and the vector that the stand-in
    prescribes for it: 1 at the position of the article and 0 elsewhere."""
    index = store.new_index("stand-in")

    built = build(index, examples / "harness", stand_in_embedder(examples))

    assert built.exit_code == 0, "\n".join(built.lines)
    assert built.last_line == "index build: done"
    passages = store.passages(index)
    assert [(passage.article_id, passage.passage_no) for passage in passages] == [
        (article, 0) for article in ARTICLES
    ]
    expected = passages_of(examples / "harness")
    for position, passage in enumerate(passages):
        assert passage.text == expected[passage.article_id], passage.article_id
        assert passage.vector == [1.0 if place == position else 0.0 for place in range(6)], (
            f"the vector stored for {passage.article_id} is not the one that the stand-in "
            "prescribes"
        )
    assert store.columns(index, "passages")["embedding"] == "vector(6)", (
        "the vectors of the index have the size of the stand-in: 6"
    )


def test_a_build_with_the_stand_in_prints_the_lines_of_the_contract(store, build, examples):
    """contracts/cli.md, "`index build`: the option `--stand-in`": the embedding model is the
    stand-in's, 300 tokens are embedded, and they are priced at the stand-in's price."""
    index = store.new_index("stand-in")

    built = build(index, examples / "harness", stand_in_embedder(examples))

    assert built.lines == lines_of_a_first_build(index)
    assert built.settings_printed == ()


def test_the_build_record_names_the_model_the_size_and_the_price_of_the_stand_in(
    store, build, build_root, examples
):
    """Spec 1's contracts/cli.md, as edited: "The build record names the stand-in's model, its
    vector size and its price." The record file and the `build` row of the index hold the same
    document (spec 1's contracts/records.md, "`build.json`"). FR-025: the model of a build
    made with stand-ins carries a name that shows it."""
    index = store.new_index("stand-in")

    built = build(index, examples / "harness", stand_in_embedder(examples))

    assert built.exit_code == 0, "\n".join(built.lines)
    file = build_root.record_file(index, with_data_dir=True)
    record = json.loads(file.read_text(encoding="utf-8"))
    assert record["index"] == index
    assert record["dataset"]["name"] == "harness"
    assert record["embedding"]["model_requested"] == "stand-in-embedding"
    assert record["embedding"]["model_reported"] == "stand-in-embedding"
    assert record["embedding"]["dimensions"] == 6
    assert record["price_usd_per_million_tokens"] == 1.0
    assert record["tokens_embedded"] == TOKENS
    assert record["cost_usd"] == pytest.approx(COST, abs=1e-12)
    assert (record["articles"], record["passages"]) == (6, 6)
    assert record["articles_without_passages"] == []
    rows = store.build_rows(index)
    assert len(rows) == 1 and rows[0].record == record, (
        "the `build` row of the index holds the document of the record file"
    )


def test_a_stand_in_that_prescribes_nothing_for_a_passage_ends_the_build(
    store, build, build_root, examples
):
    """Spec 1's contracts/cli.md, as edited: a stand-in directory "that prescribes no vector
    for a passage, ends the build as `index build: not carried out`". The corpus of
    `harness-one-more-article` holds `hx-007`, for whose passage `tests/data/stand-in`
    prescribes nothing. The store holds no index afterwards, and no record file is written."""
    index = store.new_index("no-vector")

    built = build(index, examples / "harness-one-more-article", stand_in_embedder(examples))

    assert built.exit_code == 2, "\n".join(built.lines)
    assert built.last_line == "index build: not carried out"
    assert len(built.reasons) == 1
    assert not store.holds(index)
    assert build_root.files_below("data/indexes") == {}


# --- The command line: `index build --stand-in` -------------------------------------------------


def command(index: str, examples, *, stand_in=None, data="harness") -> str:
    line = f"python -m wixqa_rag index build --data-dir {examples / data} --index {index}"
    return line if stand_in is None else f"{line} --stand-in {stand_in}"


def test_the_command_with_stand_in_builds_without_a_provider_key(
    store, build_root, examples, run_command
):
    """FR-025 and spec 1's contracts/cli.md, as edited: with `--stand-in` step 5 is skipped:
    `OPENAI_API_KEY` is not read, and nothing is spent. The command is typed without the key,
    in the temporary repository root; a second build reports the index as already complete and
    embeds nothing."""
    index = store.new_index("command")
    line = command(index, examples, stand_in=examples / "stand-in")

    first = run_command(line, env={"OPENAI_API_KEY": None}, cwd=build_root.root)
    second = run_command(line, env={"OPENAI_API_KEY": None}, cwd=build_root.root)

    assert first.exit_code == 0, first.stdout + first.stderr
    assert first.lines == lines_of_a_first_build(index)
    assert first.settings_printed == ()
    assert store.article_ids(index) == ARTICLES
    record = json.loads(
        build_root.record_file(index, with_data_dir=True).read_text(encoding="utf-8")
    )
    assert record["embedding"]["model_requested"] == "stand-in-embedding"
    assert record["embedding"]["dimensions"] == 6
    assert record["price_usd_per_million_tokens"] == 1.0

    assert second.exit_code == 0, second.stdout + second.stderr
    assert second.lines == [
        f"index: {index} (already complete)",
        "articles: 6",
        "passages: 6",
        "tokens embedded: 0",
        f"build record: data/indexes/{index}/build.json",
        "index build: done",
    ]


def test_a_stand_in_directory_that_cannot_be_read_ends_the_build(
    store, build_root, examples, run_command, tmp_path
):
    """Spec 1's contracts/cli.md, as edited: "A stand-in directory that cannot be read ...
    ends the build as `index build: not carried out`." The directory named here does not
    exist."""
    index = store.new_index("no-dir")

    result = run_command(
        command(index, examples, stand_in=tmp_path / "no-such-stand-in"),
        env={"OPENAI_API_KEY": None},
        cwd=build_root.root,
    )

    assert result.exit_code == 2, result.stdout + result.stderr
    assert result.last_line == "index build: not carried out"
    assert len(result.reasons) == 1
    assert "no-such-stand-in" in result.reasons[0], (
        "the reason names the stand-in directory that cannot be read "
        f'(contracts/cli.md, "General rules"); got {result.reasons}'
    )
    assert not store.holds(index)
    assert build_root.files_below("data/indexes") == {}


def test_without_stand_in_the_command_still_needs_the_provider_key(
    store, build_root, examples, run_command
):
    """Spec 1's contracts/cli.md, as edited: "Without the option the command does what it did
    before." Step 5 of a build is unchanged: when passages have to be embedded and
    `OPENAI_API_KEY` is not set, the build is not carried out and names the variable; the
    stand-in is not used unless it is named. The store holds no index afterwards."""
    index = store.new_index("no-option")

    result = run_command(
        command(index, examples), env={"OPENAI_API_KEY": None}, cwd=build_root.root
    )

    assert result.exit_code == 2, result.stdout + result.stderr
    assert result.lines == [
        "reason: the environment variable OPENAI_API_KEY is not set",
        "index build: not carried out",
    ]
    assert not store.holds(index)
    assert build_root.files_below("data/indexes") == {}


def test_without_stand_in_a_build_with_another_embedder_is_as_before(
    store, build, build_root, examples, embedder_double, double_helpers
):
    """ "Without the option the command does what it did before": a build of the same corpus
    with the embedder double of spec 1 stores the vectors of that embedder and records its
    model, size and price, not those of the stand-in."""
    index = store.new_index("double")
    double = embedder_double()

    built = build(index, examples / "harness", double)

    assert built.exit_code == 0, "\n".join(built.lines)
    assert "embedding model: embedder-double" in built.lines
    passages = store.passages(index)
    assert [passage.article_id for passage in passages] == ARTICLES
    for passage in passages:
        assert passage.vector == double_helpers.vector_of(passage.text)
    record = json.loads(
        build_root.record_file(index, with_data_dir=True).read_text(encoding="utf-8")
    )
    assert record["embedding"]["model_requested"] == "embedder-double"
    assert record["embedding"]["dimensions"] == 1536
    assert record["price_usd_per_million_tokens"] == 0.5
