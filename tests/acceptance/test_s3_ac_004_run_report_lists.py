"""Acceptance test of check AC-004 (specs/003-end-to-end-skeleton/spec.md, "Acceptance
Checks").

    env -u OPENAI_API_KEY python -m wixqa_rag index build --data-dir tests/data/harness
      --index harness --stand-in tests/data/stand-in
    && env -u OPENAI_API_KEY python -m wixqa_rag run make --config
      tests/data/configs/harness.json --data-dir tests/data/harness --sets-dir tests/data/sets
      --set harness --stand-in tests/data/stand-in --runs-dir data/runs --name harness
    && python -m wixqa_rag run report --runs-dir data/runs --sets-dir tests/data/sets
      --run "$(ls data/runs)"

(one line: the command of AC-002, followed by the report of the run)

→ exit code 0; the report contains
`generation list, all questions: 7 questions, mean share_found 0.6667, all_found 4 of 7
(0.5714)`,
`generation list, single-article: 3 questions, mean share_found 0.3333, all_found 1 of 3
(0.3333)`,
`generation list, multi-article: 4 questions, mean share_found 0.9167, all_found 3 of 4
(0.7500)`,
the same three lines with `retrieved list` in place of `generation list`, and
`retrieval misses: 3`, followed by `  hxa-002`, `  hxa-004` and `  hxb-002`.

Covers US1, US2, FR-003, FR-004 and SC-001.

The numbers are determined by hand from the table of the example (spec.md, "The example
data"): seven questions have their lists, `hxa-005` has none and is counted under its status,
not as a retrieval miss (Principle VII). In this pipeline nothing stands between retrieval
and generation, so the two lists of a question are equal and both sets of numbers are the
same (FR-004). The shares found are 1, 0, 1, 2/3, 1, 0 and 1.

The test needs the store for the build and the run, carries the marker `store` and runs in the
tier `checks`; `data/runs/` is removed before and after the test by the fixture `made_runs`.
"""

import pytest

pytestmark = pytest.mark.store

COMMAND = (
    "env -u OPENAI_API_KEY python -m wixqa_rag index build --data-dir tests/data/harness"
    " --index harness --stand-in tests/data/stand-in"
    " && env -u OPENAI_API_KEY python -m wixqa_rag run make --config"
    " tests/data/configs/harness.json --data-dir tests/data/harness --sets-dir tests/data/sets"
    " --set harness --stand-in tests/data/stand-in --runs-dir data/runs --name harness"
    " && python -m wixqa_rag run report --runs-dir data/runs --sets-dir tests/data/sets"
    ' --run "$(ls data/runs)"'
)

GENERATION_LIST = (
    "generation list, all questions: 7 questions, mean share_found 0.6667,"
    " all_found 4 of 7 (0.5714)",
    "generation list, single-article: 3 questions, mean share_found 0.3333,"
    " all_found 1 of 3 (0.3333)",
    "generation list, multi-article: 4 questions, mean share_found 0.9167,"
    " all_found 3 of 4 (0.7500)",
)
RETRIEVED_LIST = tuple(
    line.replace("generation list", "retrieved list", 1) for line in GENERATION_LIST
)
MISSES = ["retrieval misses: 3", "  hxa-002", "  hxa-004", "  hxb-002"]


def test_ac_004_the_report_gives_both_retrieval_metrics_on_both_lists(run_command, made_runs):
    """AC-004: the report of the made run gives the share found and the "all found" flag on
    the generation list and on the retrieved list, in the three breakdowns, and names the
    three retrieval misses."""
    result = run_command(COMMAND)

    assert result.exit_code == 0, (
        f"AC-004: exit code 0 expected, got {result.exit_code}. Standard output:\n"
        f"{result.stdout}\nStandard error:\n{result.stderr}"
    )
    blocks = result.blocks()
    assert len(blocks) == 3, (
        f"AC-004: a build, a run and a report, each with its verdict line; got {blocks}"
    )
    report = blocks[2]
    assert report[-1] == "run report: done"
    for line in (*GENERATION_LIST, *RETRIEVED_LIST):
        assert line in report, f"AC-004: the report contains the line `{line}`; got {report}"
    assert MISSES[0] in report, f"AC-004: the report contains `{MISSES[0]}`; got {report}"
    start = report.index(MISSES[0])
    assert report[start : start + len(MISSES)] == MISSES, (
        "AC-004: `retrieval misses: 3` is followed by `  hxa-002`, `  hxa-004` and "
        f"`  hxb-002`; got {report[start : start + len(MISSES) + 1]}"
    )
    following = report[start + len(MISSES) : start + len(MISSES) + 1]
    assert not [line for line in following if line.startswith("  ")], (
        "AC-004: three questions are retrieval misses and no other: `hxa-005`, which failed "
        f"before its lists existed, is not one (Principle VII); got {following}"
    )
