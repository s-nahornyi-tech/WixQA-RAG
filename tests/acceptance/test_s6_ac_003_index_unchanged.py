"""Acceptance test of check AC-003 (specs/006-exp-hybrid-search/spec.md, "Acceptance Checks").

    env -u OPENAI_API_KEY python -m wixqa_rag index build --data-dir tests/data/harness
      --index harness --stand-in tests/data/stand-in
    && env -u OPENAI_API_KEY python -m wixqa_rag run make --config
      tests/data/configs/harness.json --data-dir tests/data/harness --sets-dir tests/data/sets
      --set harness --stand-in tests/data/stand-in --runs-dir data/runs --name before
    && env -u OPENAI_API_KEY python -m wixqa_rag run make --config
      tests/data/configs/harness-hybrid.json --data-dir tests/data/harness --sets-dir
      tests/data/sets --set harness --stand-in tests/data/stand-in --runs-dir data/runs
      --name hybrid
    && env -u OPENAI_API_KEY python -m wixqa_rag run make --config
      tests/data/configs/harness.json --data-dir tests/data/harness --sets-dir tests/data/sets
      --set harness --stand-in tests/data/stand-in --runs-dir data/runs --name after
    && python -m wixqa_rag index audit --data-dir tests/data/harness --index harness

(one line)

→ exit code 0; the audit prints `audit outcome: passed`; the schema of the index `harness`
holds the tables `build` and `passages` and no other, `passages` has the columns
`article_id`, `passage_no`, `text` and `embedding` and no other, and no other schema or table
that the hybrid run made remains in the database; for every question, the entries of the runs
`before` and `after` have the same status, lists, `retrieved`, context, answer and token
counts.

Covers US1, FR-004, FR-005, FR-011 and SC-003.

**How "no other schema or table that the hybrid run made remains" is read.** The test lists
the schemas and the relations of the database before the command and after it. After it, the
only schema that may be new is `idx_harness` (the build makes it when it is absent), and the
only relations that may be new are those of that schema; no relation named `keyword_side`
stands in any temporary schema of any session (data-model.md, "The keyword side": a temporary
table, dropped after the last question and in any case at the end of the session). PostgreSQL
keeps the empty temporary schemas `pg_temp_<n>` and `pg_toast_temp_<n>` of ended sessions for
reuse, so those schemas are not counted as made by the run; what they hold is.

The second test also reads FR-004 and FR-011 further: the rows of `passages`, with their
texts and vectors, are the same after the command as after a build made before it, and the
records of the two dense runs have no field of this feature.

**Red until the owner's *N*,** as AC-001: the hybrid run is refused while
`hybrid.CANDIDATES_PER_LIST` is not set (tasks.md, T026 and T048).

The test needs the store, carries the marker `store` and runs in the tier `checks`; the
records go to `data/runs/` of the checkout, which the fixture `made_runs` removes before and
after the test.
"""

import os
import re
from contextlib import closing

import pytest

pytestmark = pytest.mark.store

BUILD = (
    "env -u OPENAI_API_KEY python -m wixqa_rag index build --data-dir tests/data/harness"
    " --index harness --stand-in tests/data/stand-in"
)


def make(config: str, name: str) -> str:
    return (
        "env -u OPENAI_API_KEY python -m wixqa_rag run make --config"
        f" tests/data/configs/{config}.json --data-dir tests/data/harness --sets-dir"
        " tests/data/sets --set harness --stand-in tests/data/stand-in --runs-dir data/runs"
        f" --name {name}"
    )


AUDIT = "python -m wixqa_rag index audit --data-dir tests/data/harness --index harness"
COMMAND = (
    f"{BUILD} && {make('harness', 'before')} && {make('harness-hybrid', 'hybrid')}"
    f" && {make('harness', 'after')} && {AUDIT}"
)

SAME_FIELDS = (
    "status",
    "retrieved_list",
    "generation_list",
    "retrieved",
    "context",
    "answer",
    "answer_sha256",
    "tokens",
)
TEMPORARY_SCHEMA = re.compile(r"pg_(toast_)?temp_\d+")


def connection():
    import psycopg

    address = os.environ.get("DATABASE_URL", "")
    if not address:
        pytest.fail("a test marked `store` needs the environment variable DATABASE_URL")
    return psycopg.connect(address, autocommit=True, connect_timeout=15)


def schemas_and_relations(reader) -> tuple[set[str], set[tuple[str, str, str]]]:
    """The schemas of the database, and its relations as (schema, name, kind), without the
    catalogs."""
    schemas = {
        row[0]
        for row in reader.execute("SELECT nspname FROM pg_namespace").fetchall()
        if row[0] not in ("pg_catalog", "information_schema", "pg_toast")
    }
    relations = {
        (row[0], row[1], row[2])
        for row in reader.execute(
            "SELECT namespace.nspname, class.relname, class.relkind::text FROM pg_class AS class"
            " JOIN pg_namespace AS namespace ON namespace.oid = class.relnamespace"
            " WHERE namespace.nspname NOT IN ('pg_catalog', 'information_schema', 'pg_toast')"
        ).fetchall()
    }
    return schemas, relations


def columns_of(reader, schema: str, table: str) -> list[str]:
    rows = reader.execute(
        "SELECT attribute.attname FROM pg_attribute AS attribute"
        " JOIN pg_class AS class ON class.oid = attribute.attrelid"
        " JOIN pg_namespace AS namespace ON namespace.oid = class.relnamespace"
        " WHERE namespace.nspname = %s AND class.relname = %s"
        " AND attribute.attnum > 0 AND NOT attribute.attisdropped",
        (schema, table),
    ).fetchall()
    return sorted(row[0] for row in rows)


def passages_of(reader) -> list[tuple]:
    exists = reader.execute("SELECT to_regclass('idx_harness.passages') IS NOT NULL").fetchone()
    if not exists[0]:
        return []
    return reader.execute(
        "SELECT article_id, passage_no, text, embedding::text FROM idx_harness.passages"
        " ORDER BY 1, 2"
    ).fetchall()


def the_blocks(result) -> list[list[str]]:
    blocks = result.blocks()
    assert len(blocks) == 5, (
        "AC-003: a build, three runs and an audit, each with its verdict line; got "
        f"{blocks}. Standard error:\n{result.stderr}"
    )
    return blocks


def test_ac_003_the_index_is_unchanged_and_a_dense_run_gives_the_same_lists(run_command, made_runs):
    """AC-003, every result that the check names."""
    with closing(connection()) as reader:
        schemas_before, relations_before = schemas_and_relations(reader)

    result = run_command(COMMAND)

    assert result.exit_code == 0, (
        f"AC-003: exit code 0 expected, got {result.exit_code}. Standard output:\n"
        f"{result.stdout}\nStandard error:\n{result.stderr}"
    )
    blocks = the_blocks(result)
    # `index audit` ends with the verdict line `audit: passed` (spec 1's
    # specs/001-corpus-and-audit/contracts/cli.md, verdict lines and `index audit`); the
    # `audit outcome: passed` of the AC-003 text is a slip, being amended in the spec.
    assert "audit: passed" in blocks[4], f"AC-003: the audit; got {blocks[4]}"

    with closing(connection()) as reader:
        schemas_after, relations_after = schemas_and_relations(reader)
        tables = sorted(
            name
            for schema, name, kind in relations_after
            if schema == "idx_harness" and kind in ("r", "p", "v", "m", "f")
        )
        assert tables == ["build", "passages"], (
            f"AC-003: the schema of the index `harness` holds the tables `build` and "
            f"`passages` and no other; it holds {tables}"
        )
        assert columns_of(reader, "idx_harness", "passages") == [
            "article_id",
            "embedding",
            "passage_no",
            "text",
        ], "AC-003: `passages` has the four columns and no other"

    new_schemas = {
        schema
        for schema in schemas_after - schemas_before
        if not TEMPORARY_SCHEMA.fullmatch(schema)
    }
    assert new_schemas <= {"idx_harness"}, (
        f"AC-003: no other schema that the hybrid run made remains; new: {sorted(new_schemas)}"
    )
    new_relations = {
        relation for relation in relations_after - relations_before if relation[0] != "idx_harness"
    }
    assert new_relations == set(), (
        f"AC-003: no other table that the hybrid run made remains; new: {sorted(new_relations)}"
    )
    assert not [relation for relation in relations_after if relation[1] == "keyword_side"], (
        "AC-003: no keyword side remains in any session"
    )

    before, after = made_runs.run_named("before"), made_runs.run_named("after")
    entries_before = {entry["question_id"]: entry for entry in made_runs.entries(before)}
    entries_after = {entry["question_id"]: entry for entry in made_runs.entries(after)}
    assert list(entries_before) == list(entries_after)
    for question, entry in entries_before.items():
        for field in SAME_FIELDS:
            assert entries_after[question][field] == entry[field], (
                f"AC-003: {question}, `{field}` is the same in the runs before and after"
            )


def test_ac_003_the_passages_of_the_index_are_those_before_the_hybrid_run(run_command, made_runs):
    """FR-004: the index keeps "its passages, its vectors, its tables and their columns";
    here the index `harness` of the example: the rows of `passages`, with their texts and
    vectors, after the command are those of a build made before it. FR-011: the records of
    the dense runs have no `keyword_side` and no `candidates`."""
    result = run_command(BUILD)
    assert result.exit_code == 0, result.stdout + result.stderr
    with closing(connection()) as reader:
        passages_before = passages_of(reader)
    assert len(passages_before) == 6

    result = run_command(COMMAND)
    assert result.exit_code == 0, result.stdout + result.stderr

    with closing(connection()) as reader:
        assert passages_of(reader) == passages_before
    before, after = made_runs.run_named("before"), made_runs.run_named("after")
    for document in (made_runs.run_document(before), made_runs.run_document(after)):
        assert "keyword_side" not in document, "FR-011: a dense run has no `keyword_side`"
    for run in (before, after):
        assert not [entry for entry in made_runs.entries(run) if "candidates" in entry]
