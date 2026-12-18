"""`store.passages_by_number` in a real store (specs/027-exp-neighbor-passages, FR-002, AC-003):
the texts of the asked `(article_id, passage_no)` pairs that the index holds, keyed by the pair;
a pair the index does not hold is absent; no pairs, no query.

Marked `store`: it needs the PostgreSQL with pgvector that `DATABASE_URL` names. The index
`neighbor-passages-test` belongs to this test only.
"""

import os
from contextlib import closing

import pytest

from wixqa_rag import store

pytestmark = pytest.mark.store

INDEX = "neighbor-passages-test"
SIZE = 3


@pytest.fixture
def absent_index():
    import psycopg

    address = os.environ.get("DATABASE_URL", "")
    if not address:
        pytest.fail("a test marked `store` needs the environment variable DATABASE_URL")

    def drop():
        with psycopg.connect(address, autocommit=True, connect_timeout=15) as connection:
            connection.execute(f"DROP SCHEMA IF EXISTS {store.schema_name(INDEX)} CASCADE")

    drop()
    yield
    drop()


def test_the_asked_pairs_that_exist(absent_index):
    rows = [("a-1", number, f"a-1 passage {number}", [1.0, 0.0, 0.0]) for number in range(4)]
    rows += [("a-2", 0, "a-2 passage 0", [0.0, 1.0, 0.0])]
    with closing(store.connect()) as connection:
        store.create_index(connection, INDEX, SIZE)
        store.insert_passages(connection, INDEX, rows)
        connection.commit()
        found = store.passages_by_number(
            connection, INDEX, [("a-1", 2), ("a-1", 3), ("a-1", 4), ("a-2", 0), ("a-9", 0)]
        )
        empty = store.passages_by_number(connection, INDEX, [])

    assert found == {
        ("a-1", 2): "a-1 passage 2",
        ("a-1", 3): "a-1 passage 3",
        ("a-2", 0): "a-2 passage 0",
    }
    assert empty == {}
