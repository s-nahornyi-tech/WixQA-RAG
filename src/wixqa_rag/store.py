"""The vector store: PostgreSQL with pgvector, one schema per index (data-model.md, "Index").

Every SQL statement of the project lives in this file. A build uses one connection and one
transaction: until the commit no other connection sees any of it, and a build that stops is
rolled back.
"""

import math
import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass

import psycopg
from psycopg import sql
from psycopg.types.json import Jsonb

from wixqa_rag import settings
from wixqa_rag.hybrid import TEXT_SEARCH_CONFIGURATION as _TEXT_SEARCH_CONFIGURATION

# Lower-case letters, digits and single hyphens; at most 40 characters.
_IDENTIFIER = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")
_LONGEST_IDENTIFIER = 40

# The limits of every wait on the store (spec 3, FR-022; research.md, section 11): seconds
# for the exchange that opens a session, and for one statement of a session.
CONNECT_SECONDS = 10
STATEMENT_SECONDS = 60

ABSENT = "absent"
NOT_COMPLETE = "not complete"
COMPLETE = "complete"


class Unreachable(Exception):
    """The store cannot be reached, or did not answer within a limit: `seconds` is then the
    limit that passed. The message never holds the text of the library's error, which could
    carry a part of the connection string."""

    def __init__(self, seconds: float | None = None) -> None:
        if seconds is None:
            super().__init__("the vector store cannot be reached")
        else:
            super().__init__(f"the vector store did not answer within {seconds:g} seconds")
        self.seconds = seconds


class _Connection(psycopg.Connection):
    """A session of `connect`. A statement that the store ends at the statement limit of the
    session raises `Unreachable` with that limit, for every command alike (FR-022)."""

    def execute(self, *arguments, **keywords):
        try:
            return super().execute(*arguments, **keywords)
        except psycopg.errors.QueryCanceled:
            raise Unreachable(STATEMENT_SECONDS) from None


def is_valid_identifier(index: str) -> bool:
    """Whether a text is an index identifier (data-model.md, "Index", "Identifier")."""
    return len(index) <= _LONGEST_IDENTIFIER and _IDENTIFIER.fullmatch(index) is not None


def schema_name(index: str) -> str:
    """`idx_` and the identifier with each hyphen replaced by an underscore."""
    if not is_valid_identifier(index):
        raise ValueError("not a valid index identifier")
    return "idx_" + index.replace("-", "_")


def connect() -> psycopg.Connection:
    """Connect to the store that `DATABASE_URL` names, with the two limits: the session is
    opened within `CONNECT_SECONDS`, and every statement of it ends after
    `STATEMENT_SECONDS`. Nothing is committed until `commit`."""
    address = settings.database_url()
    try:
        return _Connection.connect(
            address,
            connect_timeout=CONNECT_SECONDS,
            options=f"-c statement_timeout={STATEMENT_SECONDS * 1000}",
        )
    except psycopg.errors.ConnectionTimeout:
        raise Unreachable(CONNECT_SECONDS) from None
    except psycopg.Error:
        raise Unreachable() from None


def state_of(connection: psycopg.Connection, index: str) -> tuple[str, dict | None]:
    """Whether the index is absent, not complete or complete, and the build record of a
    complete index. The `build` row is the mark of completion."""
    schema = schema_name(index)
    exists = connection.execute(
        "SELECT 1 FROM pg_namespace WHERE nspname = %s", (schema,)
    ).fetchone()
    if exists is None:
        return ABSENT, None
    has_table = connection.execute("SELECT to_regclass(%s) IS NOT NULL", (f"{schema}.build",))
    if not has_table.fetchone()[0]:
        return NOT_COMPLETE, None
    row = connection.execute(
        sql.SQL("SELECT record FROM {}").format(sql.Identifier(schema, "build"))
    ).fetchone()
    if row is None:
        return NOT_COMPLETE, None
    return COMPLETE, row[0]


def create_index(connection: psycopg.Connection, index: str, dimensions: int) -> None:
    """Enable pgvector and create the schema of an index with its two tables."""
    schema = schema_name(index)
    connection.execute("CREATE EXTENSION IF NOT EXISTS vector")
    connection.execute(sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(schema)))
    connection.execute(
        sql.SQL(
            "CREATE TABLE {} ("
            " article_id text NOT NULL,"
            " passage_no integer NOT NULL CHECK (passage_no >= 0),"
            " text text NOT NULL CHECK (text <> ''),"
            " embedding vector({}) NOT NULL,"
            " PRIMARY KEY (article_id, passage_no))"
        ).format(sql.Identifier(schema, "passages"), sql.SQL(str(int(dimensions))))
    )
    connection.execute(
        sql.SQL(
            "CREATE TABLE {} ("
            " only_row boolean PRIMARY KEY DEFAULT true CHECK (only_row),"
            " record jsonb NOT NULL,"
            " completed_at timestamptz NOT NULL)"
        ).format(sql.Identifier(schema, "build"))
    )


def insert_passages(
    connection: psycopg.Connection,
    index: str,
    passages: Iterable[tuple[str, int, str, Sequence[float]]],
) -> None:
    """Insert passages: article id, passage number, text and vector. A vector is sent in
    pgvector's text form."""
    rows = [
        (article_id, passage_no, text, "[" + ",".join(repr(float(x)) for x in vector) + "]")
        for article_id, passage_no, text, vector in passages
    ]
    try:
        with connection.cursor() as cursor:
            cursor.executemany(
                sql.SQL(
                    "INSERT INTO {} (article_id, passage_no, text, embedding)"
                    " VALUES (%s, %s, %s, %s::vector)"
                ).format(sql.Identifier(schema_name(index), "passages")),
                rows,
            )
    except psycopg.errors.QueryCanceled:
        raise Unreachable(STATEMENT_SECONDS) from None


def insert_build_row(connection: psycopg.Connection, index: str, record: dict) -> None:
    """Insert the build record, the mark of completion; it is the last statement of a build."""
    connection.execute(
        sql.SQL("INSERT INTO {} (record, completed_at) VALUES (%s, now())").format(
            sql.Identifier(schema_name(index), "build")
        ),
        (Jsonb(record),),
    )


def article_ids(connection: psycopg.Connection, index: str) -> set[str]:
    """The article ids of an index: the distinct `article_id` values of its `passages` table,
    the table that retrieval queries."""
    rows = connection.execute(
        sql.SQL("SELECT DISTINCT article_id FROM {}").format(
            sql.Identifier(schema_name(index), "passages")
        )
    ).fetchall()
    return {row[0] for row in rows}


def search(
    connection: psycopg.Connection,
    index: str,
    vector: Sequence[float],
    top_k: int,
    time_left: float,
) -> list[tuple[str, int, str, float]]:
    """The `top_k` passages of an index that are most similar to a vector, most similar
    first, as tuples of article id, passage number, text and similarity: one minus the cosine
    distance. Passages of equal distance come by article id and then by passage number.

    The search is exact: every passage is compared (spec 3, research.md, section 10). The
    statement runs in a transaction of its own, with `time_left` seconds as its statement
    limit, when the connection is in no transaction; inside one, it runs in a savepoint.
    Raises `Unreachable` when the limit passed.
    """
    table = sql.Identifier(schema_name(index), "passages")
    sent = "[" + ",".join(repr(float(x)) for x in vector) + "]"
    milliseconds = max(1, math.ceil(time_left * 1000))
    try:
        with connection.transaction():
            connection.execute("SET LOCAL enable_indexscan = off")
            connection.execute(
                "SELECT set_config('statement_timeout', %s, true)", (str(milliseconds),)
            )
            rows = connection.execute(
                sql.SQL(
                    "SELECT article_id, passage_no, text,"
                    " 1 - (embedding <=> %s::vector) AS similarity"
                    " FROM {}"
                    " ORDER BY embedding <=> %s::vector, article_id, passage_no"
                    " LIMIT %s"
                ).format(table),
                (sent, sent, top_k),
            ).fetchall()
    except psycopg.errors.QueryCanceled:
        raise Unreachable(time_left) from None
    except Unreachable as error:
        # The statement was ended at the limit of this search, not of the session.
        raise Unreachable(time_left if error.seconds is not None else None) from None
    except psycopg.OperationalError:
        raise Unreachable() from None
    return [(row[0], row[1], row[2], float(row[3])) for row in rows]


def passages_of_articles(
    connection: psycopg.Connection, index: str, article_ids: Sequence[str], limit: int
) -> dict[str, list[str]]:
    """For each article id, the texts of its first `limit` passages by `passage_no`, in that
    order (specs/024-exp-whole-articles, FR-002). An article without passages is absent."""
    if not article_ids:
        return {}
    table = sql.Identifier(schema_name(index), "passages")
    try:
        rows = connection.execute(
            sql.SQL(
                "SELECT article_id, text FROM ("
                " SELECT article_id, passage_no, text,"
                " row_number() OVER (PARTITION BY article_id ORDER BY passage_no) AS place"
                " FROM {} WHERE article_id = ANY(%s)) AS numbered"
                " WHERE place <= %s ORDER BY article_id, passage_no"
            ).format(table),
            (list(article_ids), limit),
        ).fetchall()
    except psycopg.errors.QueryCanceled:
        raise Unreachable(STATEMENT_SECONDS) from None
    except psycopg.OperationalError:
        raise Unreachable() from None
    found: dict[str, list[str]] = {}
    for article_id, text in rows:
        found.setdefault(article_id, []).append(text)
    return found


def longest_passage_bytes(connection: psycopg.Connection, index: str) -> int:
    """The largest number of UTF-8 bytes of a passage text of an index; 0 for an index
    without passages."""
    row = connection.execute(
        sql.SQL("SELECT coalesce(max(octet_length(convert_to(text, 'UTF8'))), 0) FROM {}").format(
            sql.Identifier(schema_name(index), "passages")
        )
    ).fetchone()
    return int(row[0])


# The keyword side of the recipe `hybrid-rrf-v1` (specs/006-exp-hybrid-search: data-model.md,
# "The keyword side"; research.md, sections 1, 2 and 9). A temporary table of the session: no
# statement other than `SELECT` touches the schema of the index.


@dataclass(frozen=True)
class KeywordSide:
    """What the keyword side of a session holds, checked against the `passages` table of its
    index: its passages, its distinct article ids, the passages of the index it lacks, the
    passages it holds that the index lacks, its passages without a stem, and the server's
    `server_version`."""

    passages: int
    articles: int
    missing: int
    extra: int
    without_stems: int
    postgresql: str


def make_keyword_side(connection: psycopg.Connection, index: str) -> KeywordSide:
    """Make the temporary table `pg_temp.keyword_side` of the session from the passage texts
    of an index, reduced to stems by the configuration `english`, in a transaction of its own
    that is committed; then check it against the `passages` table. A keyword side made
    before in the session is replaced. Raises `Unreachable` as every function of the store."""
    passages = sql.Identifier(schema_name(index), "passages")
    try:
        with connection.transaction():
            connection.execute("DROP TABLE IF EXISTS pg_temp.keyword_side")
            connection.execute(
                sql.SQL(
                    "CREATE TEMPORARY TABLE keyword_side ON COMMIT PRESERVE ROWS AS"
                    " SELECT article_id, passage_no,"
                    " to_tsvector({}::regconfig, text) AS stems"
                    " FROM {}"
                ).format(sql.Literal(_TEXT_SEARCH_CONFIGURATION), passages)
            )
        with connection.transaction():
            row = connection.execute(
                sql.SQL(
                    "SELECT"
                    " (SELECT count(*) FROM pg_temp.keyword_side),"
                    " (SELECT count(DISTINCT article_id) FROM pg_temp.keyword_side),"
                    " (SELECT count(*) FROM (SELECT article_id, passage_no FROM {passages}"
                    "  EXCEPT SELECT article_id, passage_no FROM pg_temp.keyword_side) AS m),"
                    " (SELECT count(*) FROM (SELECT article_id, passage_no"
                    "  FROM pg_temp.keyword_side"
                    "  EXCEPT SELECT article_id, passage_no FROM {passages}) AS e),"
                    " (SELECT count(*) FROM pg_temp.keyword_side WHERE stems = ''::tsvector),"
                    " current_setting('server_version')"
                ).format(passages=passages)
            ).fetchone()
    except psycopg.errors.QueryCanceled:
        raise Unreachable(STATEMENT_SECONDS) from None
    except psycopg.OperationalError:
        raise Unreachable() from None
    return KeywordSide(
        passages=int(row[0]),
        articles=int(row[1]),
        missing=int(row[2]),
        extra=int(row[3]),
        without_stems=int(row[4]),
        postgresql=str(row[5]),
    )


def _question_query() -> sql.Composed:
    """The common table `q` of a keyword query: the distinct stems of the question
    `%(question)s` by the configuration `english`, each written as a quoted `tsquery` lexeme
    with embedded quotes and backslashes doubled, joined by OR; `NULL` for a question without
    a stem (research.md, section 2)."""
    return sql.SQL(
        "WITH q AS ("
        " SELECT string_agg("
        "  '''' || replace(replace(lexeme, '\\', '\\\\'), '''', '''''') || '''',"
        "  ' | ' ORDER BY lexeme)::tsquery AS query"
        " FROM unnest(tsvector_to_array(to_tsvector({}::regconfig, %(question)s))) AS lexeme)"
    ).format(sql.Literal(_TEXT_SEARCH_CONFIGURATION))


def keyword_search(
    connection: psycopg.Connection,
    index: str,
    question: str,
    vector: Sequence[float],
    n: int,
    time_left: float,
) -> list[tuple[str, int, str, float, float]]:
    """The keyword list of a question (spec 006, FR-002, step 2): the passages of the keyword
    side that hold at least one stem of the question, ranked by `ts_rank` with the
    normalization 1, highest first, equal ranks by article id and then passage number, at
    most `n` of them. Rows of article id, passage number, text, keyword rank value and the
    similarity to the vector of the question, as `search` gives it. A question without a
    stem has an empty list.

    The statement runs under the rules of `search`: a transaction of its own, or a savepoint
    inside one, with `time_left` seconds as its statement limit. Raises `Unreachable` when
    the limit passed."""
    table = sql.Identifier(schema_name(index), "passages")
    sent = "[" + ",".join(repr(float(x)) for x in vector) + "]"
    milliseconds = max(1, math.ceil(time_left * 1000))
    try:
        with connection.transaction():
            connection.execute(
                "SELECT set_config('statement_timeout', %s, true)", (str(milliseconds),)
            )
            rows = connection.execute(
                sql.SQL(
                    "{question_query}"
                    " SELECT k.article_id, k.passage_no, p.text,"
                    " ts_rank(k.stems, q.query, 1) AS keyword_rank_value,"
                    " 1 - (p.embedding <=> %(vector)s::vector) AS similarity"
                    " FROM pg_temp.keyword_side AS k"
                    " JOIN {table} AS p USING (article_id, passage_no)"
                    " CROSS JOIN q"
                    " WHERE q.query IS NOT NULL AND k.stems @@ q.query"
                    " ORDER BY keyword_rank_value DESC, k.article_id, k.passage_no"
                    " LIMIT %(n)s"
                ).format(question_query=_question_query(), table=table),
                {"question": question, "vector": sent, "n": n},
            ).fetchall()
    except psycopg.errors.QueryCanceled:
        raise Unreachable(time_left) from None
    except Unreachable as error:
        # The statement was ended at the limit of this search, not of the session.
        raise Unreachable(time_left if error.seconds is not None else None) from None
    except psycopg.OperationalError:
        raise Unreachable() from None
    return [(row[0], row[1], row[2], float(row[3]), float(row[4])) for row in rows]


def drop_keyword_side(connection: psycopg.Connection) -> None:
    """Drop the keyword side of the session, if there is one."""
    try:
        with connection.transaction():
            connection.execute("DROP TABLE IF EXISTS pg_temp.keyword_side")
    except psycopg.errors.QueryCanceled:
        raise Unreachable(STATEMENT_SECONDS) from None
    except psycopg.OperationalError:
        raise Unreachable() from None


def articles_holding_a_stem(
    connection: psycopg.Connection,
    question: str,
    article_ids: Sequence[str],
    time_left: float,
) -> set[str]:
    """Of the given article ids, those of which some passage of the keyword side holds at
    least one stem of the question (spec 006, FR-022, "whether any passage of the article
    shares a stem with the question at all"), whatever its place in the keyword list. Under
    the statement limit and transaction rules of `keyword_search`."""
    milliseconds = max(1, math.ceil(time_left * 1000))
    try:
        with connection.transaction():
            connection.execute(
                "SELECT set_config('statement_timeout', %s, true)", (str(milliseconds),)
            )
            rows = connection.execute(
                sql.SQL(
                    "{question_query}"
                    " SELECT DISTINCT k.article_id"
                    " FROM pg_temp.keyword_side AS k CROSS JOIN q"
                    " WHERE q.query IS NOT NULL AND k.article_id = ANY(%(articles)s)"
                    " AND k.stems @@ q.query"
                ).format(question_query=_question_query()),
                {"question": question, "articles": list(article_ids)},
            ).fetchall()
    except psycopg.errors.QueryCanceled:
        raise Unreachable(time_left) from None
    except Unreachable as error:
        raise Unreachable(time_left if error.seconds is not None else None) from None
    except psycopg.OperationalError:
        raise Unreachable() from None
    return {row[0] for row in rows}


def longest_passages(connection: psycopg.Connection, index: str, n: int) -> list[str]:
    """The `n` passage texts of an index with the most UTF-8 bytes, most bytes first;
    passages of equal size by article id and then by passage number (specs/007-exp-reranker,
    contracts/records.md, "Python names"). Fewer when the index holds fewer passages."""
    rows = connection.execute(
        sql.SQL(
            "SELECT text FROM {}"
            " ORDER BY octet_length(convert_to(text, 'UTF8')) DESC, article_id, passage_no"
            " LIMIT %s"
        ).format(sql.Identifier(schema_name(index), "passages")),
        (n,),
    ).fetchall()
    return [row[0] for row in rows]
