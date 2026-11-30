"""Acceptance test of check AC-008 (specs/005-exp-title-in-passage/spec.md, "Acceptance Checks").

    python -c "import json, sys; a = json.load(open('evals/indexes/wixqa-001/build.json'));
      b = json.load(open('evals/indexes/wixqa-002/build.json'));
      u = json.load(open('evals/indexes/wixqa-002/audit.json'));
      s = json.load(open('evals/indexes/wixqa-002/snapshot.json')); same = ('dataset',
      'embedding', 'price_usd_per_million_tokens', 'articles', 'articles_without_passages',
      'passages'); ok = all(a[k] == b[k] for k in same) and a['splitting'] == {'rule':
      'line-pack-v1', 'max_chars': 2000} and b['splitting'] == {'rule': 'title-line-pack-v1',
      'max_chars': 2000} and b['index'] == 'wixqa-002' and not b['uncommitted_changes'] and
      u['outcome'] == 'passed' and u['articles_in_index'] == 6221 and s['index'] ==
      'wixqa-002' and s['release_tag'] == 'index-wixqa-002'; sys.exit(0 if ok else 1)"
    && git diff --exit-code 67e2066 -- evals/indexes/wixqa-001

(one line)

→ exit code 0.

Covers US2, FR-006, FR-007, SC-004 and SC-007: the build records of `wixqa-001` and
`wixqa-002` are equal in every field that fixes the passages and their vectors except the
rule; the new index passed its audit and has a snapshot record under its release; the records
of `wixqa-001` are those of the commit that recorded them.

The second test reads the same files field by field, so that a failure names the field, and
reads contracts/records.md for the snapshot record (`file` `wixqa-002.dump`) and data-model.md,
"The index `wixqa-002`", for what is expected of the record: 6,221 articles and 11,656 passages
(SC-004).

The command reads the records of the study under `evals/indexes/` and the history of the
checkout, and writes nothing. It passes only once the workflow has recorded `wixqa-002` on
the branch (tasks.md, T035): until then `evals/indexes/wixqa-002/build.json` does not exist,
`open` raises and the command ends with exit code 1. The test carries the marker `experiment`
and is left out of every tier until T040.
"""

import json

import pytest

pytestmark = pytest.mark.experiment

COMMAND = (
    "python -c \"import json, sys; a = json.load(open('evals/indexes/wixqa-001/build.json'));"
    " b = json.load(open('evals/indexes/wixqa-002/build.json'));"
    " u = json.load(open('evals/indexes/wixqa-002/audit.json'));"
    " s = json.load(open('evals/indexes/wixqa-002/snapshot.json')); same = ('dataset',"
    " 'embedding', 'price_usd_per_million_tokens', 'articles', 'articles_without_passages',"
    " 'passages'); ok = all(a[k] == b[k] for k in same) and a['splitting'] == {'rule':"
    " 'line-pack-v1', 'max_chars': 2000} and b['splitting'] == {'rule': 'title-line-pack-v1',"
    " 'max_chars': 2000} and b['index'] == 'wixqa-002' and not b['uncommitted_changes'] and"
    " u['outcome'] == 'passed' and u['articles_in_index'] == 6221 and s['index'] =="
    " 'wixqa-002' and s['release_tag'] == 'index-wixqa-002'; sys.exit(0 if ok else 1)\""
    " && git diff --exit-code 67e2066 -- evals/indexes/wixqa-001"
)

SAME = (
    "dataset",
    "embedding",
    "price_usd_per_million_tokens",
    "articles",
    "articles_without_passages",
    "passages",
)


def test_ac_008_the_two_build_records_differ_in_the_rule_and_wixqa_001_is_unchanged(
    run_command,
):
    """AC-008: the command ends with exit code 0."""
    result = run_command(COMMAND)
    assert result.exit_code == 0, (
        f"AC-008: exit code 0 expected, got {result.exit_code}. Standard output:\n"
        f"{result.stdout}\nStandard error:\n{result.stderr}"
    )


def test_ac_008_field_by_field(repository_root):
    """FR-007, field by field; SC-004: 6,221 articles and 11,656 passages; contracts/
    records.md, "`evals/indexes/wixqa-002/audit.json` and `snapshot.json`"."""
    folder = repository_root / "evals/indexes"

    def read(index: str, name: str) -> dict:
        file = folder / index / name
        assert file.is_file(), f"SC-004: {file.relative_to(repository_root)} exists"
        return json.loads(file.read_text(encoding="utf-8"))

    a, b = read("wixqa-001", "build.json"), read("wixqa-002", "build.json")
    for key in SAME:
        assert a[key] == b[key], f"FR-007: `{key}` is equal in the two build records"
    assert a["splitting"] == {"rule": "line-pack-v1", "max_chars": 2000}
    assert b["splitting"] == {"rule": "title-line-pack-v1", "max_chars": 2000}
    assert b["index"] == "wixqa-002"
    assert b["uncommitted_changes"] is False, "the build ran on a clean checkout of its commit"
    assert b["articles"] == 6221 and b["passages"] == 11656, "SC-004"
    assert b["articles_without_passages"] == []

    audit = read("wixqa-002", "audit.json")
    assert audit["outcome"] == "passed"
    assert audit["articles_in_index"] == 6221

    snapshot = read("wixqa-002", "snapshot.json")
    assert snapshot["index"] == "wixqa-002"
    assert snapshot["release_tag"] == "index-wixqa-002"
    assert snapshot["file"] == "wixqa-002.dump"
