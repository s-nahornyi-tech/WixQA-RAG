"""Acceptance test of check AC-001 (specs/005-exp-title-in-passage/spec.md, "Acceptance Checks").

    env -u OPENAI_API_KEY python -m wixqa_rag index build --data-dir tests/data/titled
      --index titled-a --stand-in tests/data/stand-in
    && env -u OPENAI_API_KEY python -m wixqa_rag index build --data-dir tests/data/titled
      --index titled-b --splitting title-line-pack-v1 --stand-in tests/data/stand-in
    && python -c "import json, sys; a = json.load(open('data/indexes/titled-a/build.json'));
      b = json.load(open('data/indexes/titled-b/build.json')); assert a['splitting'] ==
      {'rule': 'line-pack-v1', 'max_chars': 2000} and b['splitting'] == {'rule':
      'title-line-pack-v1', 'max_chars': 2000}; same = ('dataset', 'embedding',
      'price_usd_per_million_tokens', 'articles', 'articles_without_passages', 'passages');
      sys.exit(0 if all(a[k] == b[k] for k in same) and a['passages'] == 3 else 1)"

(one line)

→ exit code 0; the output of the first build contains `splitting rule: line-pack-v1
(max_chars=2000)` and `passages: 3`, that of the second `splitting rule: title-line-pack-v1
(max_chars=2000)` and `passages: 3`; both end with `index build: done`.

Covers US1, FR-001, FR-004, FR-007 and SC-001.

The second test reads SC-001 in the store: "the second passage of the long example article
starts with its title in one index and not in the other, and every other passage is the same
in both". It reads the passages of the two schemas with a query of its own, and works out the
expected texts from `splitting.split` of `line-pack-v1`, which exists before spec 5, and
data-model.md, "The splitting rule `title-line-pack-v1`".

The test needs the store, carries the marker `store` and runs in the tier `checks`. The
fixture `titled_indexes_absent` removes the indexes `titled-a`, `titled-b` and `titled-x` and
their build records under `data/indexes/`, which Git ignores, before and after the test.

What fails before spec 5 is implemented: the second build ends as a wrong argument, because
`index build` has no option `--splitting`, so the command ends with exit code 2.
"""

import json
import os

import pytest

from wixqa_rag import splitting

pytestmark = pytest.mark.store

BUILD_A = (
    "env -u OPENAI_API_KEY python -m wixqa_rag index build --data-dir tests/data/titled"
    " --index titled-a --stand-in tests/data/stand-in"
)
BUILD_B = (
    "env -u OPENAI_API_KEY python -m wixqa_rag index build --data-dir tests/data/titled"
    " --index titled-b --splitting title-line-pack-v1 --stand-in tests/data/stand-in"
)
COMPARE = (
    "python -c \"import json, sys; a = json.load(open('data/indexes/titled-a/build.json'));"
    " b = json.load(open('data/indexes/titled-b/build.json')); assert a['splitting'] =="
    " {'rule': 'line-pack-v1', 'max_chars': 2000} and b['splitting'] == {'rule':"
    " 'title-line-pack-v1', 'max_chars': 2000}; same = ('dataset', 'embedding',"
    " 'price_usd_per_million_tokens', 'articles', 'articles_without_passages', 'passages');"
    " sys.exit(0 if all(a[k] == b[k] for k in same) and a['passages'] == 3 else 1)\""
)
COMMAND = f"{BUILD_A} && {BUILD_B} && {COMPARE}"

TITLE = "Move a site to another account"


def the_builds(result) -> tuple[list[str], list[str]]:
    """The lines of the two builds; the comparison prints nothing."""
    blocks = result.blocks()
    assert len(blocks) == 2, (
        f"AC-001: two builds, each with its verdict line; got {blocks}. Standard error:\n"
        f"{result.stderr}"
    )
    return blocks[0], blocks[1]


def test_ac_001_two_indexes_of_one_data_directory_differ_in_their_rule_alone(
    run_command, titled_indexes_absent
):
    """AC-001: one index with each rule; the lines name the rule and three passages; the two
    build records agree in every field that FR-007 lists."""
    result = run_command(COMMAND)

    assert result.exit_code == 0, (
        f"AC-001: exit code 0 expected, got {result.exit_code}. Standard output:\n"
        f"{result.stdout}\nStandard error:\n{result.stderr}"
    )
    first, second = the_builds(result)
    for lines, rule in ((first, "line-pack-v1"), (second, "title-line-pack-v1")):
        for line in (f"splitting rule: {rule} (max_chars=2000)", "passages: 3"):
            assert line in lines, f"AC-001: the build with {rule} prints `{line}`; got {lines}"
        assert lines[-1] == "index build: done", f"AC-001: the build with {rule} is done"
    assert result.settings_printed == (), "no value of a setting is printed"


def passages_in_the_store(index: str) -> list[tuple[str, int, str]]:
    """The passages of an index as the store holds them, by article and number; spec 1's
    data-model.md, "Index": the schema `idx_<identifier>` and its table `passages`."""
    import psycopg

    schema = "idx_" + index.replace("-", "_")
    with psycopg.connect(os.environ["DATABASE_URL"], connect_timeout=15) as connection:
        rows = connection.execute(
            f"SELECT article_id, passage_no, text FROM {schema}.passages"
            " ORDER BY article_id, passage_no"
        ).fetchall()
    return [tuple(row) for row in rows]


def test_ac_001_only_the_second_passage_of_tt_001_differs_and_it_starts_with_the_title(
    run_command, titled_indexes_absent, repository_root
):
    """SC-001: the second passage of `tt-001` starts with its title in `titled-b` and not in
    `titled-a`, and every other passage is the same in both; FR-001: it is the title, one
    line feed, and the passage of `line-pack-v1` at that place. FR-007: the records differ in
    `index`, `splitting.rule`, and the facts of the build only."""
    result = run_command(COMMAND)
    assert result.exit_code == 0, result.stdout + result.stderr

    rows = (repository_root / "tests/data/titled/tt.jsonl").read_text("utf-8").splitlines()
    contents = {json.loads(row)["id"]: json.loads(row)["contents"] for row in rows}
    plain = passages_in_the_store("titled-a")
    titled = passages_in_the_store("titled-b")
    expected_plain = [
        (article, number, text)
        for article in ("tt-001", "tt-002")
        for number, text in enumerate(splitting.split(contents[article]))
    ]
    assert plain == expected_plain, "titled-a holds the passages of line-pack-v1"
    assert [(a, n) for a, n, _ in titled] == [(a, n) for a, n, _ in plain]
    differing = [(a, n) for (a, n, x), (_, _, y) in zip(plain, titled, strict=True) if x != y]
    assert differing == [("tt-001", 1)], "only the second passage of tt-001 differs"
    assert titled[1][2] == f"{TITLE}\n{plain[1][2]}"
    assert not plain[1][2].startswith(TITLE)

    def record(index: str) -> dict:
        file = repository_root / "data/indexes" / index / "build.json"
        return json.loads(file.read_text(encoding="utf-8"))

    a, b = record("titled-a"), record("titled-b")
    # data-model.md, "What the records of `wixqa-001` and `wixqa-002` must share": the fields
    # that describe the build, and the rule.
    may_differ = {
        "index",
        "splitting",
        "tokens_embedded",
        "cost_usd",
        "started_at",
        "commit",
        "uncommitted_changes",
    }
    assert list(a) == list(b), "the two records have the same fields in the same order"
    assert {key for key in a if a[key] != b[key]} <= may_differ, (
        "FR-007: the records differ only in the rule and the facts of the build"
    )
    assert a["splitting"]["max_chars"] == b["splitting"]["max_chars"] == 2000
