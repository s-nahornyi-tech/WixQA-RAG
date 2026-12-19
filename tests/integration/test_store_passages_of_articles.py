"""`store.passages_of_articles` in a real store (specs/024-exp-whole-articles, FR-002): for each
article id, the texts of its first `limit` passages by `passage_no`, in that order; an article
without passages is absent; no article ids, no query.

Marked `store`: it needs the PostgreSQL with pgvector that `DATABASE_URL` names. The index
`whole-articles-test` belongs to this test only.
"""

import os
from contextlib import closing

import pytest

from wixqa_rag import store

pytestmark = pytest.mark.store

INDEX = "whole-articles-test"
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


def test_the_first_passages_of_each_article_in_order(absent_index):
    rows = [
        ("a-1", number, f"a-1 passage {number}", [1.0, 0.0, 0.0])
        for number in (7, 0, 3, 1, 2, 5, 4, 6)
    ]
    rows += [("a-2", 0, "a-2 passage 0", [0.0, 1.0, 0.0])]
    rows += [("a-3", 0, "a-3 passage 0", [0.0, 0.0, 1.0])]
    with closing(store.connect()) as connection:
        store.create_index(connection, INDEX, SIZE)
        store.insert_passages(connection, INDEX, rows)
        connection.commit()
        found = store.passages_of_articles(connection, INDEX, ["a-2", "a-1", "a-9"], 6)
        empty = store.passages_of_articles(connection, INDEX, [], 6)

    assert found == {
        "a-1": [f"a-1 passage {number}" for number in range(6)],
        "a-2": ["a-2 passage 0"],
    }
    assert empty == {}
