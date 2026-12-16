"""Acceptance test of check AC-004 (specs/018-exp-embedding-large/spec.md, "Acceptance
Checks").

    python -m wixqa_rag index build --index wixqa-003 --embedding-model text-embedding-3-large

→ exit code 0; the output contains `index: wixqa-003`, `embedding model:
text-embedding-3-large`, `splitting rule: line-pack-v1 (max_chars=2000)`, `articles: 6221`,
`passages: 11656`, `articles without passages: 0`, a line `cost_usd:` and `index build: done`;
afterwards the workflow has added `evals/indexes/wixqa-003/build.json`, `audit.json` and
`snapshot.json` to the branch in one commit, as for `wixqa-001` and `wixqa-002`.

Covers US1, FR-006. Read as spec 005's AC-006 is read (specs/005-exp-title-in-passage/plan.md,
"Points the spec leaves open", 1): "made once" means embedded once.

- after a build that embeds, the output holds every line above and a line `tokens embedded:`;
  the build record `evals/indexes/wixqa-003/build.json` names the model
  `text-embedding-3-large` with 3072 numbers, the price 0.13, the rule `line-pack-v1` with
  `max_chars` 2000, no article without passages and a `cost_usd`;
- after a build that finds the index restored from its snapshot and complete, as every later
  run of the scope `full` does, the output holds `index: wixqa-003 (already complete)`,
  `articles: 6221`, `passages: 11656`, `tokens embedded: 0` and `index build: done`, and the
  build record holds the same.

The commit of the workflow is a step of the workflow, not of the command; check AC-005 reads
the three records once they are on the branch.

The command builds the index of the published dataset, which the provider charges for, so the
test runs only in the scope `full` on GitHub Actions (markers `real_data`, `store` and
`provider`, as spec 1's AC-004 and spec 005's AC-006). It relies on the copy of the dataset
that spec 1's AC-001 left. It sets no time limit. The build record under `evals/` of the
checkout is the one file it may leave.

What fails before spec 018 is implemented: `index build` has no option `--embedding-model`, so
the command ends as a wrong argument, `index build: not carried out`, exit code 2, and nothing
is embedded.
"""

import json

import pytest
from _s18_checks import AC_004, failure_text

pytestmark = [pytest.mark.real_data, pytest.mark.store, pytest.mark.provider]

BUILD_RECORD = "evals/indexes/wixqa-003/build.json"

LINES_OF_A_BUILD = (
    "index: wixqa-003",
    "embedding model: text-embedding-3-large",
    "splitting rule: line-pack-v1 (max_chars=2000)",
    "articles: 6221",
    "passages: 11656",
    "articles without passages: 0",
    "index build: done",
)
LINES_OF_A_COMPLETE_INDEX = (
    "index: wixqa-003 (already complete)",
    "articles: 6221",
    "passages: 11656",
    "tokens embedded: 0",
    "index build: done",
)


def test_ac_004_the_index_wixqa_003_is_built_with_the_large_embedding_model(
    run_command, repository_root
):
    pinned = json.loads((repository_root / "dataset.json").read_text(encoding="utf-8"))

    result = run_command(AC_004)

    assert result.exit_code == 0, f"AC-004: exit code 0 expected; {failure_text(result)}"
    assert result.last_line == "index build: done"
    if result.lines and result.lines[0] == LINES_OF_A_COMPLETE_INDEX[0]:
        expected = LINES_OF_A_COMPLETE_INDEX
    else:
        expected = LINES_OF_A_BUILD
        for start in ("tokens embedded: ", "cost_usd: "):
            assert [line for line in result.lines if line.startswith(start)], (
                f"AC-004: the output of a build that embeds has a line `{start.strip()}`"
            )
    for line in expected:
        assert line in result.lines, f"AC-004: the output contains `{line}`; got {result.lines}"
    assert result.settings_printed == (), "no value of a setting is printed"

    file = repository_root / BUILD_RECORD
    assert file.is_file(), f"AC-004: afterwards the file {BUILD_RECORD} exists"
    record = json.loads(file.read_text(encoding="utf-8"))
    assert record["index"] == "wixqa-003"
    assert record["dataset"]["revision"] == pinned["revision"], "the pinned revision"
    assert record["embedding"]["provider"] == "openai"
    assert record["embedding"]["model_requested"] == "text-embedding-3-large"
    assert record["embedding"]["dimensions"] == 3072, "the full size of the model"
    assert record["price_usd_per_million_tokens"] == 0.13
    assert record["splitting"] == {"rule": "line-pack-v1", "max_chars": 2000}, (
        "the splitting of wixqa-001"
    )
    assert record["articles"] == 6221 and record["passages"] == 11656
    assert record["articles_without_passages"] == [], "AC-004: no article without passages"
    assert "cost_usd" in record, "AC-004: the build record names `cost_usd`"
