"""Acceptance test of check AC-006 (specs/005-exp-title-in-passage/spec.md, "Acceptance Checks").

    python -m wixqa_rag index build --index wixqa-002 --splitting title-line-pack-v1

→ exit code 0; the output contains `index: wixqa-002`, `splitting rule: title-line-pack-v1
(max_chars=2000)`, `articles: 6221`, `passages: 11656`, `articles without passages: 0`, a line
`cost_usd:` and `index build: done`; afterwards the workflow has added
`evals/indexes/wixqa-002/build.json`, `audit.json` and `snapshot.json` to the branch in one
commit, as for `wixqa-001`.

Covers US2, FR-005 and SC-004.

The check is "made once, not repeated by a test suite". The plan reads that as "embedded
once" (plan.md, "Points the spec leaves open", 1; research.md, section 4), and so does this
test:

- after a build that embeds, the output holds every line of AC-006 above, and a line
  `tokens embedded:`; the build record `evals/indexes/wixqa-002/build.json` names the rule
  `title-line-pack-v1`, `max_chars` 2000, no article without passages and a `cost_usd`;
- after a build that finds the index restored from its snapshot and complete, as every later
  run of the scope `full` does, the output holds `index: wixqa-002 (already complete)`,
  `articles: 6221`, `passages: 11656`, `tokens embedded: 0` and `index build: done`, and the
  build record holds what the lines of a build that embeds would have shown.

The commit of the workflow (`build.json`, `audit.json` and `snapshot.json` in one commit) is a
step of the workflow, not of the command, and the test does not check it; AC-008 checks the
three records once they are on the branch.

The command builds the index of the published dataset, which the provider charges for, so the
test runs only in the scope `full` on GitHub Actions (markers `real_data`, `store` and
`provider`, as spec 1's AC-004). It relies on the copy of the dataset that spec 1's AC-001
left. It sets no time limit. The build record under `evals/` of the checkout is the one file
it may leave.

What fails before spec 5 is implemented: `index build` has no option `--splitting`, so the
command ends as a wrong argument, `index build: not carried out`, exit code 2, and nothing is
embedded (tasks.md, T016).
"""

import json

import pytest

pytestmark = [pytest.mark.real_data, pytest.mark.store, pytest.mark.provider]

COMMAND = "python -m wixqa_rag index build --index wixqa-002 --splitting title-line-pack-v1"
BUILD_RECORD = "evals/indexes/wixqa-002/build.json"

LINES_OF_A_BUILD = (
    "index: wixqa-002",
    "splitting rule: title-line-pack-v1 (max_chars=2000)",
    "articles: 6221",
    "passages: 11656",
    "articles without passages: 0",
    "index build: done",
)
LINES_OF_A_COMPLETE_INDEX = (
    "index: wixqa-002 (already complete)",
    "articles: 6221",
    "passages: 11656",
    "tokens embedded: 0",
    "index build: done",
)


def test_ac_006_the_index_wixqa_002_is_built_with_the_title_before_each_passage(
    run_command, repository_root
):
    """AC-006: `wixqa-002` holds the 6,221 articles in 11,656 passages under
    `title-line-pack-v1`, and its build record says how it was built and what it cost."""
    pinned = json.loads((repository_root / "dataset.json").read_text(encoding="utf-8"))

    result = run_command(COMMAND)

    assert result.exit_code == 0, (
        f"AC-006: exit code 0 expected, got {result.exit_code}. Standard output:\n"
        f"{result.stdout}\nStandard error:\n{result.stderr}"
    )
    assert result.last_line == "index build: done"
    if result.lines and result.lines[0] == LINES_OF_A_COMPLETE_INDEX[0]:
        expected = LINES_OF_A_COMPLETE_INDEX
    else:
        expected = LINES_OF_A_BUILD
        for start in ("tokens embedded: ", "cost_usd: "):
            assert [line for line in result.lines if line.startswith(start)], (
                f"AC-006: the output of a build that embeds has a line `{start.strip()}`"
            )
    for line in expected:
        assert line in result.lines, f"AC-006: the output contains `{line}`; got {result.lines}"
    assert result.settings_printed == (), "no value of a setting is printed"

    file = repository_root / BUILD_RECORD
    assert file.is_file(), f"AC-006: afterwards the file {BUILD_RECORD} exists"
    record = json.loads(file.read_text(encoding="utf-8"))
    assert record["index"] == "wixqa-002"
    assert record["splitting"] == {"rule": "title-line-pack-v1", "max_chars": 2000}, (
        "AC-006: the build record names the rule and its parameter (FR-004, FR-005)"
    )
    assert record["dataset"]["revision"] == pinned["revision"], "the pinned revision"
    assert record["embedding"]["model_requested"] == "text-embedding-3-small"
    assert record["articles"] == 6221 and record["passages"] == 11656
    assert record["articles_without_passages"] == [], "AC-006: no article without passages"
    assert "cost_usd" in record, "AC-006: the build record names `cost_usd`"
