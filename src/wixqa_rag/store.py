"""The vector store: PostgreSQL with pgvector, one schema per index (data-model.md, "Index").

Every SQL statement of the project lives in this file. A build uses one connection and one
transaction: until the commit no other connection sees any of it, and a build that stops is
rolled back.
"""

import math
import re
from collections.abc import Iterable, Sequence

import psycopg
from psycopg import sql
from psycopg.types.json import Jsonb

from wixqa_rag import settings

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


def longest_passage_bytes(connection: psycopg.Connection, index: str) -> int:
    """The largest number of UTF-8 bytes of a passage text of an index; 0 for an index
    without passages."""
    row = connection.execute(
        sql.SQL("SELECT coalesce(max(octet_length(convert_to(text, 'UTF8'))), 0) FROM {}").format(
            sql.Identifier(schema_name(index), "passages")
        )
    ).fetchone()
    return int(row[0])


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
