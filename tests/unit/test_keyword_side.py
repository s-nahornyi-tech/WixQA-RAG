"""The keyword side and the keyword search, against a real store (task T009 of
specs/006-exp-hybrid-search/tasks.md): `store.make_keyword_side`, `store.keyword_search` and
`store.drop_keyword_side` of `src/wixqa_rag/store.py`.

Covers:

- spec.md, FR-004 and FR-005: the keyword side is not part of the index; it is derived from
  the passage texts of the index, it is not kept after the run, and it holds exactly the pairs
  of article id and passage number of the index, none missing and none extra; FR-007: the
  number of its passages, of its passages without a stem, and the version of the database;
- FR-002, step 2: the stems of the configuration `english`, stop words removed; a passage is
  found when it holds at least one stem of the question; ranked by the frequency ranking
  divided by one plus the logarithm of the length; equal ranks by article id and then passage
  number; at most *n* passages; a question without a stem has an empty keyword list;
- FR-009: each passage of the keyword search carries its similarity to the question, the same
  as dense search gives it;
- data-model.md, "The keyword side": a temporary table `pg_temp.keyword_side`, invisible to
  every other session, dropped by `drop_keyword_side` and in any case at the end of the
  session; never a table, column or index in the schema of the index; the contracts of the
  three functions, `make_keyword_side(connection, index) -> KeywordSide` with `passages`,
  `articles`, `missing`, `extra`, `without_stems`, `postgresql`, and `keyword_search(connection,
  index, question, vector, n, time_left)` -> rows of `(article_id, passage_no, text,
  keyword_rank_value, similarity)`;
- research.md, sections 1, 2 and 9: the SQL; the quoting of each lexeme, so that a lexeme with
  a quote, a backslash, a url or an e-mail address is matched as the configuration produced
  it; the statement limit of the search, as `store.search` has it (spec 3, FR-022).

**Readings these tests rest on.** `make_keyword_side`, `keyword_search` and
`drop_keyword_side` take a connection of `store.connect()`, as `store.search` does. The rows
of `keyword_search` are read as sequences in the order of the contract. Which passages a
question finds is worked out here without the code under test: the stems of every text are
read from the store with `tsvector_to_array(to_tsvector('english', text))`, and a passage is
expected exactly when its stems and the question's stems share one; no `tsquery` is built
here. The order of equal ranks is checked on passages of the same text.

The example index `harness` is built with the command `index build` of spec 1 from
`tests/data/harness` with the stand-in embedder, as the acceptance checks build it (its build
record goes to `data/indexes/harness/`, which Git ignores). A second, throwaway index is made
by the test itself under an identifier of its own and removed afterwards. Nothing here calls a
provider.

Every test is marked `store`: it needs the PostgreSQL that `DATABASE_URL` names. The tests
fail while the three functions do not exist.
"""

import importlib
import json
import os
import re
import subprocess
import sys
import time
import uuid
from contextlib import closing
from pathlib import Path

import pytest

pytestmark = pytest.mark.store

ROOT = Path(__file__).resolve().parents[2]
HARNESS = ROOT / "tests" / "data" / "harness"
STAND_IN = ROOT / "tests" / "data" / "stand-in"
SETS = ROOT / "tests" / "data" / "sets"
HARNESS_INDEX = "harness"
HARNESS_SCHEMA = "idx_harness"
HARNESS_ARTICLES = ["hx-001", "hx-002", "hx-003", "hx-004", "hx-005", "hx-006"]

DID_NOT_ANSWER = re.compile(r"the vector store did not answer within (\d+(?:\.\d+)?) seconds")


def store():
    """Import the store; the three functions are missing until task T013."""
    return importlib.import_module("wixqa_rag.store")


def raw_connection():
    """A connection of psycopg itself, for what the test reads or makes past the store."""
    import psycopg

    address = os.environ.get("DATABASE_URL", "")
    if not address:
        pytest.fail("a test marked `store` needs the environment variable DATABASE_URL")
    try:
        return psycopg.connect(address, autocommit=True, connect_timeout=15)
    except psycopg.Error as error:
        pytest.fail(
            f"the store cannot be reached through DATABASE_URL ({type(error).__name__})",
            pytrace=False,
        )


def tables_and_columns(connection, schema: str) -> dict[str, list[tuple[str, str]]]:
    """Table -> its columns with their types, of one schema, and the indexes as `index:`."""
    rows = connection.execute(
        "SELECT class.relname, class.relkind, attribute.attname,"
        " format_type(attribute.atttypid, attribute.atttypmod)"
        " FROM pg_class AS class"
        " JOIN pg_namespace AS namespace ON namespace.oid = class.relnamespace"
        " LEFT JOIN pg_attribute AS attribute ON attribute.attrelid = class.oid"
        "  AND attribute.attnum > 0 AND NOT attribute.attisdropped"
        " WHERE namespace.nspname = %s ORDER BY 1, 3",
        (schema,),
    ).fetchall()
    found: dict[str, list[tuple[str, str]]] = {}
    for name, kind, column, kind_of_column in rows:
        found.setdefault(f"{kind}:{name}", [])
        if column is not None:
            found[f"{kind}:{name}"].append((column, kind_of_column))
    return found


def temporary_keyword_sides(connection) -> int:
    """How many tables named `keyword_side` stand in a temporary schema of any session."""
    return connection.execute(
        "SELECT count(*) FROM pg_class AS class"
        " JOIN pg_namespace AS namespace ON namespace.oid = class.relnamespace"
        " WHERE class.relname = 'keyword_side' AND namespace.nspname LIKE 'pg\\_temp\\_%'"
    ).fetchone()[0]


def has_own_keyword_side(connection) -> bool:
    return connection.execute("SELECT to_regclass('pg_temp.keyword_side') IS NOT NULL").fetchone()[
        0
    ]


def stems(connection, text: str) -> set[str]:
    """The stems of a text by the configuration `english`, read from the store."""
    row = connection.execute(
        "SELECT tsvector_to_array(to_tsvector('english'::regconfig, %s))", (text,)
    ).fetchone()
    return set(row[0])


def read_rows(file: Path) -> list[dict]:
    return [json.loads(line) for line in file.read_text(encoding="utf-8").split("\n") if line]


def question_of(question_id: str) -> str:
    part, number = question_id.split("-")
    return read_rows(HARNESS / f"{part}.jsonl")[int(number) - 1]["question"]


def vector_of(question_id: str) -> list:
    text = question_of(question_id)
    texts = json.loads((STAND_IN / "embedding.json").read_text(encoding="utf-8"))["texts"]
    (entry,) = [entry for entry in texts if entry["text"] == text]
    return entry["vector"]


# --- The example index -------------------------------------------------------------------------


@pytest.fixture(scope="module")
def harness_index() -> str:
    """The example index `harness`, built by the command of the acceptance checks; a build of
    an index that is already complete changes nothing (spec 1, AC-005)."""
    environment = {key: value for key, value in os.environ.items() if key != "OPENAI_API_KEY"}
    environment["PATH"] = os.pathsep.join(
        [str(Path(sys.executable).parent), environment.get("PATH", "")]
    )
    completed = subprocess.run(
        [
            sys.executable,
            "-m",
            "wixqa_rag",
            "index",
            "build",
            "--data-dir",
            "tests/data/harness",
            "--index",
            HARNESS_INDEX,
            "--stand-in",
            "tests/data/stand-in",
        ],
        cwd=ROOT,
        env=environment,
        capture_output=True,
        text=True,
        check=False,
    )
    assert completed.returncode == 0, (
        f"the example index is built; exit code {completed.returncode}:\n{completed.stdout}"
    )
    return HARNESS_INDEX


# --- A throwaway index -------------------------------------------------------------------------

# Passages whose texts hold what a lexeme must survive: quotes, backslashes, urls, e-mail
# addresses; one passage of stop words only; two articles with the same text, to see the order
# of equal ranks.
THROWAWAY_PASSAGES = [
    ("t-001", 0, "Open https://www.wix.com/my-site/a?b=c, and select O'Brien's plan."),
    ("t-001", 1, "See https://www.wix.com/it's/x and www.wix.com/a%27b?q='x' for help."),
    ("t-002", 0, "Write to me@wix.com or to support+billing@example.org about the refund."),
    ("t-003", 0, "The path C:\\Users\\site\\backup holds a file named it's\\here."),
    ("t-004", 0, 'A quote "like this" and a backslash \\ alone, and the word refund.'),
    ("t-005", 0, "the and of to a an"),
    ("t-006", 0, "refund policy"),
    ("t-006", 1, "refund policy"),
    ("t-007", 0, "refund policy"),
]


@pytest.fixture
def throwaway_index():
    """An index of this test: the two tables of spec 1's data-model.md, "Index", with the
    passages above and vectors of six numbers, made with SQL past the store, and removed when
    the test ends."""
    from psycopg import sql

    index = "t" + uuid.uuid4().hex[:12]
    schema = "idx_" + index
    with closing(raw_connection()) as connection:
        connection.execute("CREATE EXTENSION IF NOT EXISTS vector")
        connection.execute(sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(schema)))
        connection.execute(
            sql.SQL(
                "CREATE TABLE {} (article_id text NOT NULL, passage_no integer NOT NULL,"
                " text text NOT NULL, embedding vector(6) NOT NULL,"
                " PRIMARY KEY (article_id, passage_no))"
            ).format(sql.Identifier(schema, "passages"))
        )
        connection.execute(
            sql.SQL(
                "CREATE TABLE {} (only_row boolean PRIMARY KEY DEFAULT true CHECK (only_row),"
                " record jsonb NOT NULL, completed_at timestamptz NOT NULL)"
            ).format(sql.Identifier(schema, "build"))
        )
        for number, (article, passage_no, text) in enumerate(THROWAWAY_PASSAGES):
            vector = [0.0] * 6
            vector[number % 6] = 1.0
            connection.execute(
                sql.SQL(
                    "INSERT INTO {} (article_id, passage_no, text, embedding)"
                    " VALUES (%s, %s, %s, %s::vector)"
                ).format(sql.Identifier(schema, "passages")),
                (article, passage_no, text, "[" + ",".join(map(str, vector)) + "]"),
            )
        connection.execute(
            sql.SQL("INSERT INTO {} (record, completed_at) VALUES ('{{}}', now())").format(
                sql.Identifier(schema, "build")
            )
        )
    try:
        yield index
    finally:
        with closing(raw_connection()) as connection:
            connection.execute(
                sql.SQL("DROP SCHEMA IF EXISTS {} CASCADE").format(sql.Identifier(schema))
            )


def rows_of(found) -> list[tuple]:
    return [tuple(row) for row in found]


# --- make_keyword_side -------------------------------------------------------------------------


def test_the_keyword_side_of_the_example_holds_its_six_passages(harness_index):
    """FR-005; data-model.md, `make_keyword_side`: 6 passages, 6 articles, 0 missing, 0
    extra; no passage of the example is without a stem; `postgresql` is the server's
    `server_version` (FR-007)."""
    module = store()
    with closing(module.connect()) as connection:
        side = module.make_keyword_side(connection, harness_index)
        version = connection.execute("SELECT current_setting('server_version')").fetchone()[0]
        module.drop_keyword_side(connection)

    assert (side.passages, side.articles, side.missing, side.extra) == (6, 6, 0, 0)
    assert side.without_stems == 0
    assert side.postgresql == version


def test_the_keyword_side_counts_the_passages_without_a_stem(throwaway_index):
    """Edge case "a passage holds no word that survives the reduction": it stays in the
    keyword side and the record counts it (FR-007, `passages_without_stems`)."""
    module = store()
    with closing(module.connect()) as connection:
        side = module.make_keyword_side(connection, throwaway_index)
        module.drop_keyword_side(connection)

    assert side.passages == len(THROWAWAY_PASSAGES)
    assert side.articles == len({article for article, _, _ in THROWAWAY_PASSAGES})
    assert (side.missing, side.extra) == (0, 0)
    assert side.without_stems == 1, "t-005 holds stop words only"


def test_the_keyword_side_is_a_temporary_table_that_another_session_does_not_see(harness_index):
    """data-model.md, "The keyword side": `pg_temp.keyword_side`, made in a transaction of its
    own and committed; research.md, section 1, F1: invisible to every other session."""
    module = store()
    with closing(module.connect()) as connection, closing(raw_connection()) as other:
        module.make_keyword_side(connection, harness_index)
        assert connection.info.transaction_status.name == "IDLE", (
            "the keyword side is made in a transaction of its own, which is committed"
        )
        assert has_own_keyword_side(connection)
        count = connection.execute("SELECT count(*) FROM pg_temp.keyword_side").fetchone()[0]
        assert count == 6
        columns = connection.execute(
            "SELECT attname, format_type(atttypid, atttypmod) FROM pg_attribute"
            " WHERE attrelid = 'pg_temp.keyword_side'::regclass AND attnum > 0"
            " AND NOT attisdropped ORDER BY attnum"
        ).fetchall()
        assert [tuple(row) for row in columns] == [
            ("article_id", "text"),
            ("passage_no", "integer"),
            ("stems", "tsvector"),
        ]
        assert not has_own_keyword_side(other), "another session does not see the keyword side"
        module.drop_keyword_side(connection)


def test_the_keyword_side_is_gone_after_drop_keyword_side(harness_index):
    """data-model.md: `drop_keyword_side` is `DROP TABLE IF EXISTS pg_temp.keyword_side`; a
    second call changes nothing."""
    module = store()
    with closing(module.connect()) as connection:
        module.make_keyword_side(connection, harness_index)
        module.drop_keyword_side(connection)
        assert not has_own_keyword_side(connection)
        module.drop_keyword_side(connection)
        assert not has_own_keyword_side(connection)


def test_the_keyword_side_is_gone_after_the_connection_closes(harness_index):
    """FR-005: the run "MUST NOT keep it after the run"; data-model.md: "in any case at the
    end of the session". The end of a session is seen from another session."""
    module = store()
    with closing(raw_connection()) as other:
        before = temporary_keyword_sides(other)
        connection = module.connect()
        module.make_keyword_side(connection, harness_index)
        assert temporary_keyword_sides(other) == before + 1
        connection.close()
        deadline = time.monotonic() + 10
        while temporary_keyword_sides(other) != before and time.monotonic() < deadline:
            time.sleep(0.1)
        assert temporary_keyword_sides(other) == before


def test_the_schema_of_the_index_is_the_same_before_and_after(harness_index):
    """FR-004: the index keeps its tables and their columns; data-model.md: "Never a table,
    column or index in the schema `idx_…` of the index"."""
    module = store()
    with closing(raw_connection()) as reader:
        before = tables_and_columns(reader, HARNESS_SCHEMA)
        passages_before = reader.execute(
            "SELECT article_id, passage_no, text, embedding::text FROM idx_harness.passages"
            " ORDER BY 1, 2"
        ).fetchall()
        with closing(module.connect()) as connection:
            module.make_keyword_side(connection, harness_index)
            module.keyword_search(
                connection, harness_index, question_of("hxb-002"), vector_of("hxb-002"), 6, 5.0
            )
            during = tables_and_columns(reader, HARNESS_SCHEMA)
            module.drop_keyword_side(connection)
        after = tables_and_columns(reader, HARNESS_SCHEMA)
        passages_after = reader.execute(
            "SELECT article_id, passage_no, text, embedding::text FROM idx_harness.passages"
            " ORDER BY 1, 2"
        ).fetchall()

    assert before == during == after
    assert {name for name in before if name.startswith("r:")} == {"r:build", "r:passages"}
    assert passages_before == passages_after


# --- keyword_search: the example ---------------------------------------------------------------


def test_the_keyword_list_of_hxb_002_holds_exactly_hx_006_and_hx_002(harness_index):
    """spec.md, "Acceptance Checks", the table: the stems of `hxb-002` are `back`, `cancel`,
    `get`, `money`, `plan`; "only these two hold `cancel` or `plan`"."""
    module = store()
    with closing(module.connect()) as connection:
        module.make_keyword_side(connection, harness_index)
        assert stems(connection, question_of("hxb-002")) == {
            "back",
            "cancel",
            "get",
            "money",
            "plan",
        }
        found = rows_of(
            module.keyword_search(
                connection, harness_index, question_of("hxb-002"), vector_of("hxb-002"), 200, 5.0
            )
        )
        module.drop_keyword_side(connection)

    assert sorted(row[0] for row in found) == ["hx-002", "hx-006"]
    assert all(row[1] == 0 for row in found)


def test_the_keyword_list_of_hxa_004_holds_exactly_hx_002_hx_003_and_hx_004(harness_index):
    """spec.md, the table: the stems `browser`, `check`, `mailbox`, `messag`, `new`,
    `receiv`, `say`, `secur`, `site`; "no other passage holds one of these stems"."""
    module = store()
    with closing(module.connect()) as connection:
        module.make_keyword_side(connection, harness_index)
        assert stems(connection, question_of("hxa-004")) == {
            "browser",
            "check",
            "mailbox",
            "messag",
            "new",
            "receiv",
            "say",
            "secur",
            "site",
        }
        found = rows_of(
            module.keyword_search(
                connection, harness_index, question_of("hxa-004"), vector_of("hxa-004"), 200, 5.0
            )
        )
        module.drop_keyword_side(connection)

    assert sorted(row[0] for row in found) == ["hx-002", "hx-003", "hx-004"]


def test_a_row_holds_the_text_a_rank_value_and_the_similarity_of_dense_search(harness_index):
    """data-model.md: rows of `(article_id, passage_no, text, keyword_rank_value,
    similarity)`; FR-009: "its similarity to the question" for every passage, whichever list
    brought it: the same number that `store.search` gives for the same passage."""
    module = store()
    vector = vector_of("hxb-002")
    with closing(module.connect()) as connection:
        module.make_keyword_side(connection, harness_index)
        found = rows_of(
            module.keyword_search(connection, harness_index, question_of("hxb-002"), vector, 6, 5)
        )
        dense = {
            (row[0], row[1]): (row[2], row[3])
            for row in module.search(connection, harness_index, vector, 6, 5.0)
        }
        module.drop_keyword_side(connection)

    assert found, "hxb-002 finds two passages"
    for article, passage_no, text, rank, similarity in found:
        assert text == dense[(article, passage_no)][0]
        assert isinstance(rank, float) and rank > 0
        assert isinstance(similarity, float)
        assert similarity == pytest.approx(dense[(article, passage_no)][1], abs=1e-12)


def test_the_keyword_list_is_ordered_by_its_rank_value_highest_first(harness_index):
    """FR-002, step 2: "highest rank first"."""
    module = store()
    with closing(module.connect()) as connection:
        module.make_keyword_side(connection, harness_index)
        for question in ("hxa-001", "hxa-003", "hxb-001", "hxb-003"):
            found = rows_of(
                module.keyword_search(
                    connection, harness_index, question_of(question), vector_of(question), 6, 5.0
                )
            )
            ranks = [row[3] for row in found]
            assert ranks == sorted(ranks, reverse=True), question
        module.drop_keyword_side(connection)


def test_the_rank_value_is_the_frequency_ranking_divided_by_one_plus_the_log_of_the_length(
    harness_index,
):
    """FR-002, step 2; research.md, section 2: `ts_rank(stems, query, 1)` with the stems of
    the question joined by OR. Here the expected value is computed by the store from a query
    of the question's stems written by this test, for each passage that the search found."""
    module = store()
    with closing(module.connect()) as connection:
        module.make_keyword_side(connection, harness_index)
        question = question_of("hxb-003")
        found = rows_of(
            module.keyword_search(connection, harness_index, question, vector_of("hxb-003"), 6, 5)
        )
        query = " | ".join(sorted(stems(connection, question)))
        for article, passage_no, text, rank, _ in found:
            expected = connection.execute(
                "SELECT ts_rank(to_tsvector('english'::regconfig, %s), %s::tsquery, 1)",
                (text, query),
            ).fetchone()[0]
            assert rank == pytest.approx(float(expected), rel=1e-6), (article, passage_no)
        module.drop_keyword_side(connection)


# --- keyword_search: what the throwaway index shows --------------------------------------------


QUESTIONS_OF_THE_THROWAWAY = [
    "me@wix.com",
    "Where is https://www.wix.com/my-site/a?b=c, now?",
    "O'Brien's plan",
    "C:\\Users\\site\\backup",
    "it's\\here",
    'Say "like this" please',
    "support+billing@example.org refund",
    "a backslash \\ alone",
    "Read https://www.wix.com/it's/x today",
    "www.wix.com/a%27b?q='x'",
]


@pytest.mark.parametrize(
    "question", QUESTIONS_OF_THE_THROWAWAY + [t for _, _, t in THROWAWAY_PASSAGES]
)
def test_every_lexeme_is_matched_as_the_configuration_produced_it(throwaway_index, question):
    """research.md, section 2: each stem is written as a quoted `tsquery` lexeme, embedded
    quotes and backslashes doubled, so that a lexeme such as a url or an e-mail address is
    matched as `to_tsvector` produced it. The passages found are exactly those whose stems
    share one with the question's stems, as the store reads them without a `tsquery`."""
    module = store()
    with closing(module.connect()) as connection:
        module.make_keyword_side(connection, throwaway_index)
        asked = stems(connection, question)
        expected = sorted(
            (article, passage_no)
            for article, passage_no, text in THROWAWAY_PASSAGES
            if stems(connection, text) & asked
        )
        found = rows_of(
            module.keyword_search(connection, throwaway_index, question, [1, 0, 0, 0, 0, 0], 200, 5)
        )
        module.drop_keyword_side(connection)

    assert sorted((row[0], row[1]) for row in found) == expected, (
        f"question {question!r}, stems {sorted(asked)}"
    )


def test_the_throwaway_questions_hold_lexemes_with_quotes_backslashes_urls_and_addresses(
    throwaway_index,
):
    """A guard of the test above: the questions do reach the hard lexemes (an e-mail address,
    a url, a lexeme with a quote), so that the quoting is exercised. The parser of the
    configuration `english` was not seen to give a lexeme with a backslash (task T007, on
    PostgreSQL 16.2): a backslash ends a word there, so the texts with backslashes check that
    nothing breaks, and the doubling of a backslash in a lexeme is not reached by them."""
    with closing(raw_connection()) as connection:
        every = set().union(
            *(stems(connection, question) for question in QUESTIONS_OF_THE_THROWAWAY)
        )
    assert "me@wix.com" in every
    assert any("wix.com/my-site" in lexeme for lexeme in every)
    assert any("'" in lexeme for lexeme in every), sorted(every)


def test_a_question_of_stop_words_gives_an_empty_keyword_list(throwaway_index, harness_index):
    """FR-002, step 2: "A question without any stem has an empty keyword list"; edge case "a
    question consists only of stop words"."""
    module = store()
    for index in (throwaway_index, harness_index):
        with closing(module.connect()) as connection:
            module.make_keyword_side(connection, index)
            found = rows_of(
                module.keyword_search(
                    connection, index, "the and of to a an", [1, 0, 0, 0, 0, 0], 200, 5.0
                )
            )
            nothing = rows_of(
                module.keyword_search(connection, index, "", [1, 0, 0, 0, 0, 0], 200, 5.0)
            )
            module.drop_keyword_side(connection)
        assert found == [], index
        assert nothing == [], index


def test_a_question_of_words_found_in_no_passage_gives_an_empty_keyword_list(harness_index):
    module = store()
    with closing(module.connect()) as connection:
        module.make_keyword_side(connection, harness_index)
        found = rows_of(
            module.keyword_search(
                connection, harness_index, "zebra xylophone quokka", vector_of("hxa-001"), 200, 5
            )
        )
        module.drop_keyword_side(connection)
    assert found == []


def test_equal_ranks_come_by_article_id_and_then_passage_number(throwaway_index):
    """FR-002, step 2: "passages of equal rank by article id and then by passage number".
    `t-006` 0 and 1 and `t-007` 0 hold the same text, so their ranks are equal."""
    module = store()
    with closing(module.connect()) as connection:
        module.make_keyword_side(connection, throwaway_index)
        found = rows_of(
            module.keyword_search(
                connection, throwaway_index, "policy", [1, 0, 0, 0, 0, 0], 200, 5.0
            )
        )
        module.drop_keyword_side(connection)

    assert [(row[0], row[1]) for row in found] == [("t-006", 0), ("t-006", 1), ("t-007", 0)]
    assert found[0][3] == found[1][3] == found[2][3]


def test_a_repeated_word_of_the_question_counts_once(throwaway_index):
    """plan.md, "Points the spec leaves open", point 2: "the distinct stems ...; a repeated
    word counts once". The rank values of `refund` and `refund refund refund` are equal."""
    module = store()
    with closing(module.connect()) as connection:
        module.make_keyword_side(connection, throwaway_index)
        once = rows_of(
            module.keyword_search(connection, throwaway_index, "refund", [1] + [0] * 5, 200, 5)
        )
        thrice = rows_of(
            module.keyword_search(
                connection, throwaway_index, "refund refund refunds", [1] + [0] * 5, 200, 5
            )
        )
        module.drop_keyword_side(connection)
    assert [(row[0], row[1], row[3]) for row in once] == [
        (row[0], row[1], row[3]) for row in thrice
    ]


def test_a_passage_with_one_stem_of_the_question_is_found(throwaway_index):
    """FR-002, step 2: "A passage is found when it holds at least one stem of the question;
    it need not hold all of them": `refund` and `zebra` together find every passage with
    `refund`."""
    module = store()
    with closing(module.connect()) as connection:
        module.make_keyword_side(connection, throwaway_index)
        found = rows_of(
            module.keyword_search(
                connection, throwaway_index, "zebra refund", [1, 0, 0, 0, 0, 0], 200, 5.0
            )
        )
        module.drop_keyword_side(connection)
    assert sorted((row[0], row[1]) for row in found) == [
        ("t-002", 0),
        ("t-004", 0),
        ("t-006", 0),
        ("t-006", 1),
        ("t-007", 0),
    ]


def test_the_search_returns_at_most_n_passages(throwaway_index):
    """FR-002, step 2: "The list holds the same number of passages as the dense list";
    data-model.md: at most *n* rows, the first *n* of the order."""
    module = store()
    with closing(module.connect()) as connection:
        module.make_keyword_side(connection, throwaway_index)
        every = rows_of(
            module.keyword_search(connection, throwaway_index, "refund", [1] + [0] * 5, 200, 5)
        )
        two = rows_of(
            module.keyword_search(connection, throwaway_index, "refund", [1] + [0] * 5, 2, 5)
        )
        module.drop_keyword_side(connection)
    assert len(every) == 5
    assert two == every[:2]


def test_a_keyword_search_that_runs_longer_than_the_time_left_raises_unreachable(harness_index):
    """data-model.md: "under the same statement limit and transaction rules as `search`"
    (spec 3, FR-022): with one second left, the store ends the statement after one second and
    `Unreachable` names the seconds. Another session holds a lock on the table of passages
    that no reader gets past, as spec 3's test of `store.search` does."""
    import psycopg

    module = store()
    with closing(module.connect()) as connection:
        module.make_keyword_side(connection, harness_index)
        with closing(psycopg.connect(os.environ["DATABASE_URL"], connect_timeout=15)) as other:
            other.execute("LOCK TABLE idx_harness.passages IN ACCESS EXCLUSIVE MODE")
            started = time.monotonic()
            with pytest.raises(module.Unreachable) as raised:
                module.keyword_search(
                    connection, harness_index, question_of("hxb-002"), vector_of("hxb-002"), 6, 1.0
                )
            waited = time.monotonic() - started
            other.rollback()
        named = DID_NOT_ANSWER.fullmatch(str(raised.value))
        assert named and float(named.group(1)) == 1.0, str(raised.value)
        assert 0.9 <= waited < 10
        assert connection.execute("SHOW statement_timeout").fetchone()[0] == "1min", (
            "the limit of the keyword search does not outlive its transaction"
        )
        module.drop_keyword_side(connection)
