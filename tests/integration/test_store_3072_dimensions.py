"""An index of 3072 numbers per vector in a real store (specs/018-exp-embedding-large, FR-005;
check AC-001).

The schema of an index stores each vector in a column `vector(<dimensions>)` and the search is
exact, with no index on the column (spec 3, research.md, section 10). pgvector limits an HNSW or
IVFFlat index to 2,000 numbers, and not the column itself, so an index of
`text-embedding-3-large` at its full size, 3072, is built and searched as one of 1536 is. This
test creates such an index through `store.create_index` and `store.insert_passages`, searches it
with `store.search`, and removes it.

Marked `store`: it needs the PostgreSQL with pgvector that `DATABASE_URL` names. The index
`dims-3072-test` belongs to this test only; no index of the study has this name.
"""

import os
from contextlib import closing

import pytest

from wixqa_rag import store

pytestmark = pytest.mark.store

INDEX = "dims-3072-test"
SIZE = 3072


def unit(position: int, weight: float = 1.0) -> list[float]:
    vector = [0.0] * SIZE
    vector[position] = weight
    return vector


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


def test_an_index_of_3072_numbers_is_built_and_searched_exactly(absent_index):
    near = unit(3071, 1.0)
    near[0] = 0.1
    with closing(store.connect()) as connection:
        store.create_index(connection, INDEX, SIZE)
        store.insert_passages(
            connection,
            INDEX,
            [
                ("a-1", 0, "the first passage", unit(0)),
                ("a-2", 0, "the second passage", near),
                ("a-3", 0, "the third passage", unit(1500)),
            ],
        )
        connection.commit()
        found = store.search(connection, INDEX, unit(3071), 2, 5.0)

    assert [(row[0], row[1]) for row in found] == [("a-2", 0), ("a-1", 0)]
    assert found[0][3] == pytest.approx(1 / (1 + 0.01) ** 0.5)


def test_a_vector_of_another_size_is_refused_by_the_column(absent_index):
    import psycopg

    with closing(store.connect()) as connection:
        store.create_index(connection, INDEX, SIZE)
        with pytest.raises(psycopg.errors.DataException):
            store.insert_passages(connection, INDEX, [("a-1", 0, "a passage", [1.0] * 1536)])
        connection.rollback()
