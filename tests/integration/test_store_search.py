"""The search of the index, the longest passage and the time limits of the store, against a
real store (tasks T060 of specs/003-end-to-end-skeleton/tasks.md).

Covers:

- FR-003: retrieval returns the k passages most similar to the question, most similar first;
  the comparison is exact; passages of equal similarity are ordered by article id and then by
  their position in the article; the edge case "the index holds fewer passages than k";
- FR-022: every wait on the store has a limit: a statement of a session, 60 seconds; a search
  made for a question, the time that is left of that question's limit;
- contracts/pipeline.md, "`wixqa_rag.store`: additions and changes": `CONNECT_SECONDS`,
  `STATEMENT_SECONDS`, `connect()`, `search(connection, index, vector, top_k, time_left)`,
  which returns a list of tuples `(article_id, passage_no, text, similarity)` and raises
  `Unreachable` when the limit passed, and `longest_passage_bytes(connection, index)`;
- research.md, section 10 (the similarity is one minus the cosine distance; the statement
  runs in a transaction of its own) and section 11 (the limits; the message of `Unreachable`
  names the number of seconds).

The indexes are built by `index.build` of spec 1, called as the command `index build` calls
it (the fixture `build` of tests/integration/conftest.py): once with the stand-in embedder of
`tests/data/stand-in` from `tests/data/harness`, and, where the example has no such case, with
an embedder of this file from a corpus of this file. Nothing here calls a provider.

Every test is marked `store`: it needs the PostgreSQL that `DATABASE_URL` names. Each test
builds under identifiers of its own and works in a temporary repository root. The documents
named here are in specs/003-end-to-end-skeleton/ unless spec 1 is named.
"""

import hashlib
import importlib
import json
import math
import os
import re
import shutil
import time
from contextlib import closing
from pathlib import Path
from types import SimpleNamespace

import pytest

pytestmark = pytest.mark.store

HARNESS_ARTICLES = ["hx-001", "hx-002", "hx-003", "hx-004", "hx-005", "hx-006"]

# data-model.md, "`tests/data/stand-in/`": the vector of a question has 3 at the position of
# its nearest article, 2 at the second and 1 at the third.
QUESTION_VECTORS = {
    "hxa-001": ([3, 2, 1, 0, 0, 0], ["hx-001", "hx-002", "hx-003"]),
    "hxa-002": ([2, 0, 3, 1, 0, 0], ["hx-003", "hx-001", "hx-004"]),
    "hxb-001": ([1, 0, 0, 3, 2, 0], ["hx-004", "hx-005", "hx-001"]),
    "hxb-003": ([2, 1, 0, 0, 0, 3], ["hx-006", "hx-001", "hx-002"]),
}

# research.md, section 11: the message of `Unreachable` when a limit passed.
DID_NOT_ANSWER = re.compile(r"the vector store did not answer within (\d+(?:\.\d+)?) seconds")


def store_module():
    return importlib.import_module("wixqa_rag.store")


def searched(index: str, vector: list, top_k: int, time_left: float = 5.0) -> list[tuple]:
    """`store.search` on a connection of `store.connect()`, as tuples."""
    module = store_module()
    with closing(module.connect()) as connection:
        return [tuple(row) for row in module.search(connection, index, vector, top_k, time_left)]


class FixedEmbedder:
    """An embedder for `index.build` with the attributes and the method of
    `embedding.Embedder`: it gives every text the vector that `vector_of` returns."""

    provider = "fixed-embedder"
    model = "fixed-embedder"
    price_usd_per_million_tokens = 0.0

    def __init__(self, dimensions: int, vector_of) -> None:
        self.dimensions = dimensions
        self._vector_of = vector_of

    def embed(self, texts):
        texts = list(texts)
        return SimpleNamespace(
            vectors=[self._vector_of(text) for text in texts], tokens=len(texts), model=self.model
        )


def corpus_directory(source: Path, target: Path, contents: dict[str, str]) -> Path:
    """A copy of the example data directory of spec 1 whose corpus holds these articles, id ->
    contents, in this order; its manifest is written again from its files, so the copy passes
    the dataset check."""
    shutil.copytree(source, target)
    rows = [
        {
            "id": article,
            "url": f"https://help.example.com/articles/{article}",
            "contents": text,
            "article_type": "article",
        }
        for article, text in contents.items()
    ]
    data = "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows).encode("utf-8")
    (target / "ex.jsonl").write_bytes(data)
    manifest = json.loads((target / "manifest.json").read_text(encoding="utf-8"))
    for part in manifest["parts"]:
        if part["name"] == "ex":
            part.update(rows=len(rows), bytes=len(data), sha256=hashlib.sha256(data).hexdigest())
    (target / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return target


@pytest.fixture
def harness_index(store, build, examples) -> str:
    """An index of this test, built from `tests/data/harness` with the stand-in embedder: six
    passages, the passage of `hx-00i` with 1 at position i and 0 elsewhere."""
    standin = importlib.import_module("wixqa_rag.standin")
    index = store.new_index("harness")
    built = build(index, examples / "harness", standin.read(examples / "stand-in").index_embedder)
    assert built.exit_code == 0, "\n".join(built.lines)
    assert store.article_ids(index) == HARNESS_ARTICLES
    return index


@pytest.fixture
def passages_of_the_harness(examples):
    """Article id -> its one passage, by hand from the corpus file `hx.jsonl`."""
    rows = [
        json.loads(line)
        for line in (examples / "harness" / "hx.jsonl").read_text("utf-8").split("\n")
        if line.strip()
    ]
    passages = {}
    for row in rows:
        lines = [line.strip() for line in row["contents"].split("\n") if line.strip()]
        passages[row["id"]] = "\n".join(lines)
    return passages


# --- The nearest passages, in order, with their similarity (FR-003) ----------------------------


@pytest.mark.parametrize("question", QUESTION_VECTORS)
def test_search_returns_the_nearest_passages_most_similar_first(
    question, harness_index, passages_of_the_harness
):
    """FR-003 and contracts/pipeline.md: `search` returns the k passages of the index that are
    most similar to the vector, most similar first, as tuples `(article_id, passage_no, text,
    similarity)`; the similarity is one minus the cosine distance: 3, 2 and 1 divided by √14
    for the vector of a question of the example."""
    vector, nearest = QUESTION_VECTORS[question]

    rows = searched(harness_index, vector, 3)

    assert [len(row) for row in rows] == [4, 4, 4]
    assert [row[0] for row in rows] == nearest
    assert [row[1] for row in rows] == [0, 0, 0], "a passage number counts from 0"
    assert [row[2] for row in rows] == [passages_of_the_harness[article] for article in nearest], (
        "the text is the passage as the index stores it"
    )
    for row, weight in zip(rows, (3, 2, 1), strict=True):
        assert row[3] == pytest.approx(weight / math.sqrt(14), abs=1e-6), (
            f"the similarity of {row[0]} is one minus the cosine distance"
        )


def test_the_similarity_is_one_for_the_same_direction_and_zero_for_none_in_common(
    harness_index,
):
    """research.md, section 10: `1 - (embedding <=> vector)`. The vector of `hx-006` scaled
    by 2 has the similarity 1 to that passage and 0 to the other five, which have equal
    similarity and come in the order of their article ids (FR-003)."""
    rows = searched(harness_index, [0, 0, 0, 0, 0, 2], 6)

    assert [row[0] for row in rows] == ["hx-006", "hx-001", "hx-002", "hx-003", "hx-004", "hx-005"]
    assert [row[3] for row in rows] == pytest.approx([1.0, 0.0, 0.0, 0.0, 0.0, 0.0], abs=1e-6)


def test_top_k_limits_the_passages_returned(harness_index):
    """FR-003: the k most similar passages, and no more."""
    assert [row[0] for row in searched(harness_index, [3, 2, 1, 0, 0, 0], 1)] == ["hx-001"]
    assert [row[0] for row in searched(harness_index, [3, 2, 1, 0, 0, 0], 2)] == [
        "hx-001",
        "hx-002",
    ]


# --- Passages of equal similarity (FR-003) ------------------------------------------------------


def test_passages_of_equal_similarity_come_in_the_order_of_their_article_ids(harness_index):
    """FR-003: "Passages of equal similarity are ordered by article id". The vector has the
    same similarity to `hx-001` and `hx-002`, and the same, lower one to the other four; with
    k = 4 the two of the second group that are returned are the first two by article id."""
    rows = searched(harness_index, [1, 1, 0, 0, 0, 0], 4)

    assert [row[0] for row in rows] == ["hx-001", "hx-002", "hx-003", "hx-004"]
    assert rows[0][3] == pytest.approx(rows[1][3], abs=1e-9)
    assert rows[0][3] == pytest.approx(1 / math.sqrt(2), abs=1e-6)
    assert [row[3] for row in rows[2:]] == pytest.approx([0.0, 0.0], abs=1e-6)


def test_passages_of_equal_similarity_come_by_article_id_and_then_by_passage_number(
    store, build, examples, tmp_path
):
    """FR-003: "ordered by article id and then by their position in the article". Every
    passage of this index has the same vector. The article `tie-b` stands first in the corpus
    and is one passage; `tie-a` is two lines of 1,500 characters, which `line-pack-v1` with
    2,000 characters to a passage keeps apart as the passages 0 and 1."""
    first, second = "a" * 1500, "b" * 1500
    directory = corpus_directory(
        examples / "example",
        tmp_path / "ties",
        {"tie-b": "One line.", "tie-a": f"{first}\n{second}"},
    )
    index = store.new_index("ties")
    built = build(index, directory, FixedEmbedder(3, lambda text: [1.0, 2.0, 2.0]))
    assert built.exit_code == 0, "\n".join(built.lines)
    assert [(p.article_id, p.passage_no) for p in store.passages(index)] == [
        ("tie-a", 0),
        ("tie-a", 1),
        ("tie-b", 0),
    ], "the corpus of this test gives three passages"

    rows = searched(index, [1, 2, 2], 3)

    assert [(row[0], row[1]) for row in rows] == [("tie-a", 0), ("tie-a", 1), ("tie-b", 0)]
    assert [row[2] for row in rows] == [first, second, "One line."]
    assert [row[3] for row in rows] == pytest.approx([1.0, 1.0, 1.0], abs=1e-6)
    assert [(row[0], row[1]) for row in searched(index, [1, 2, 2], 2)] == [
        ("tie-a", 0),
        ("tie-a", 1),
    ], "with k = 2 the two passages of the first article id are returned"


# --- Fewer passages than k (spec.md, "Edge Cases") ----------------------------------------------


def test_an_index_with_fewer_passages_than_k_returns_all_of_them(harness_index):
    """The edge case "the index holds fewer passages than k": every passage is retrieved, and
    the list is shorter than k."""
    rows = searched(harness_index, [3, 2, 1, 0, 0, 0], 10)

    assert len(rows) == 6
    assert [row[0] for row in rows] == ["hx-001", "hx-002", "hx-003", "hx-004", "hx-005", "hx-006"]


# --- The longest passage (contracts/pipeline.md; data-model.md, "The bounds") -------------------


def test_longest_passage_bytes_of_the_harness_index(harness_index, passages_of_the_harness):
    """contracts/pipeline.md: `longest_passage_bytes` is the largest number of UTF-8 bytes of
    a passage text of the index."""
    module = store_module()
    expected = max(len(text.encode("utf-8")) for text in passages_of_the_harness.values())

    with closing(module.connect()) as connection:
        assert module.longest_passage_bytes(connection, harness_index) == expected


def test_longest_passage_bytes_counts_bytes_and_not_characters(store, build, examples, tmp_path):
    """data-model.md, "The bounds": *B(x)* is the number of UTF-8 bytes of *x*. The passage
    with the most characters here is not the one with the most bytes."""
    plain, accented = "x" * 30, "é" * 20
    directory = corpus_directory(
        examples / "example", tmp_path / "bytes", {"by-001": plain, "by-002": accented}
    )
    index = store.new_index("bytes")
    built = build(index, directory, FixedEmbedder(3, lambda text: [1.0, 0.0, 0.0]))
    assert built.exit_code == 0, "\n".join(built.lines)
    module = store_module()

    with closing(module.connect()) as connection:
        assert module.longest_passage_bytes(connection, index) == 40


def test_longest_passage_bytes_of_an_index_without_passages_is_0(store, build, examples, tmp_path):
    """contracts/pipeline.md: "0 for an index without passages". No article of this corpus
    has text, so the build stores no passage (spec 1, the edge case "an article has no
    text"); a search of such an index returns nothing."""
    directory = corpus_directory(
        examples / "example", tmp_path / "no-text", {"nt-001": "", "nt-002": "  \n\t\n"}
    )
    index = store.new_index("no-text")
    built = build(index, directory, FixedEmbedder(3, lambda text: [1.0, 0.0, 0.0]))
    assert built.exit_code == 0, "\n".join(built.lines)
    assert store.passages(index) == []
    module = store_module()

    with closing(module.connect()) as connection:
        assert module.longest_passage_bytes(connection, index) == 0
    assert searched(index, [1, 0, 0], 3) == []


# --- The time limits (FR-022; research.md, section 11) ------------------------------------------


def test_the_limits_of_the_store_are_10_and_60_seconds():
    """FR-022 and contracts/pipeline.md: `CONNECT_SECONDS` and `STATEMENT_SECONDS` are the
    whole numbers 10 and 60."""
    module = store_module()

    assert (module.CONNECT_SECONDS, module.STATEMENT_SECONDS) == (10, 60)


def test_a_session_of_connect_ends_a_statement_after_60_seconds():
    """FR-022: "a statement of the audit or of a build, 60 seconds". research.md, section 11:
    `store.connect` sets `statement_timeout` to 60 seconds for the session. PostgreSQL shows
    60,000 milliseconds as `1min`."""
    module = store_module()

    with closing(module.connect()) as connection:
        shown = connection.execute("SHOW statement_timeout").fetchone()[0]

    assert shown == "1min", f"the statement limit of the session is 60 seconds; got {shown}"


def test_a_search_lowers_the_limit_for_its_own_transaction_only(harness_index):
    """research.md, section 10: the search runs "in a transaction of its own" and sets the
    statement limit to the time left for that transaction. Afterwards the session has its
    limit of 60 seconds again, and a second search on the same connection works."""
    module = store_module()

    with closing(module.connect()) as connection:
        first = module.search(connection, harness_index, [3, 2, 1, 0, 0, 0], 3, 1.5)
        shown = connection.execute("SHOW statement_timeout").fetchone()[0]
        second = module.search(connection, harness_index, [2, 1, 0, 0, 0, 3], 3, 1.5)

    assert [row[0] for row in first] == ["hx-001", "hx-002", "hx-003"]
    assert shown == "1min", f"the limit of the search does not outlive its transaction: {shown}"
    assert [row[0] for row in second] == ["hx-006", "hx-001", "hx-002"]


def test_a_search_that_runs_longer_than_the_time_left_raises_unreachable(harness_index):
    """FR-022: the limit of a search made for a question is the time that is left of that
    question's limit. contracts/pipeline.md: `search` raises `Unreachable` when the limit
    passed, with the message that names the seconds: `the vector store did not answer within
    <n> seconds`.

    Another session holds a lock on the table of passages that no reader gets past, so the
    statement of the search waits; with one second left, the store ends it after one second.
    The message never holds the text of the library's error."""
    import psycopg
    from psycopg import sql

    module = store_module()
    table = sql.Identifier("idx_" + harness_index.replace("-", "_"), "passages")

    with closing(psycopg.connect(os.environ["DATABASE_URL"], connect_timeout=15)) as other:
        other.execute(sql.SQL("LOCK TABLE {} IN ACCESS EXCLUSIVE MODE").format(table))
        with closing(module.connect()) as connection:
            started = time.monotonic()
            with pytest.raises(module.Unreachable) as raised:
                module.search(connection, harness_index, [3, 2, 1, 0, 0, 0], 3, 1.0)
            waited = time.monotonic() - started
        other.rollback()

    message = str(raised.value)
    named = DID_NOT_ANSWER.fullmatch(message)
    assert named, f"the message names the seconds; got {message!r}"
    assert float(named.group(1)) == 1.0, f"the limit of this search was 1 second; got {message!r}"
    assert 0.9 <= waited < 10, f"the search waited for its limit and no longer; waited {waited}"
    assert "statement timeout" not in message and "canceling" not in message, (
        "the message never holds the text of the library's error"
    )


def test_a_store_that_refuses_the_connection_is_still_one_that_cannot_be_reached(monkeypatch):
    """contracts/pipeline.md, "`connect()`": the message `the vector store did not answer
    within <n> seconds` is for a limit that passed; `Unreachable` "keeps `the vector store
    cannot be reached` otherwise". The port 9 of this machine is closed, so the connection is
    refused at once."""
    module = store_module()
    monkeypatch.setenv("DATABASE_URL", "postgresql://postgres@127.0.0.1:9/wixqa")

    started = time.monotonic()
    with pytest.raises(module.Unreachable) as raised:
        module.connect()

    assert str(raised.value) == "the vector store cannot be reached"
    assert time.monotonic() - started < 10
