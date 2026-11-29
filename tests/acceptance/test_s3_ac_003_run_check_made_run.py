"""Acceptance test of check AC-003 (specs/003-end-to-end-skeleton/spec.md, "Acceptance
Checks").

    env -u OPENAI_API_KEY python -m wixqa_rag index build --data-dir tests/data/harness
      --index harness --stand-in tests/data/stand-in
    && env -u OPENAI_API_KEY python -m wixqa_rag run make --config
      tests/data/configs/harness.json --data-dir tests/data/harness --sets-dir tests/data/sets
      --set harness --stand-in tests/data/stand-in --runs-dir data/runs --name harness
    && env -u DATABASE_URL -u OPENAI_API_KEY python -m wixqa_rag run check --runs-dir data/runs
      --sets-dir tests/data/sets

(one line: the command of AC-002, followed by the check of the registry)

→ exit code 0; the output of the check contains `runs: 1`, `failed runs: 0`,
`runs on golden sets: 1` and `run check: passed`.

Covers US1, FR-013, FR-015 and SC-001.

The record that `run make` wrote is checked by the run check of spec 2 as a registry of its
own: the three files, the config, every entry, and the summary against the one computation
(FR-013). The check itself is typed without the two settings: it reads the record and the
question-set record and nothing else. The run is complete, so the check prints no line on
incomplete runs (FR-034).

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
    " && env -u DATABASE_URL -u OPENAI_API_KEY python -m wixqa_rag run check --runs-dir data/runs"
    " --sets-dir tests/data/sets"
)

EXPECTED_LINES = ("runs: 1", "failed runs: 0", "runs on golden sets: 1", "run check: passed")


def test_ac_003_the_record_of_the_made_run_passes_the_run_check(run_command, made_runs):
    """AC-003: the registry that holds the record of the run on the example passes the run
    check: one run, on a golden set, and none failed."""
    result = run_command(COMMAND)

    assert result.exit_code == 0, (
        f"AC-003: exit code 0 expected, got {result.exit_code}. Standard output:\n"
        f"{result.stdout}\nStandard error:\n{result.stderr}"
    )
    blocks = result.blocks()
    assert len(blocks) == 3, (
        f"AC-003: a build, a run and a check, each with its verdict line; got {blocks}"
    )
    check = blocks[2]
    for line in EXPECTED_LINES:
        assert line in check, f"AC-003: the check prints `{line}`; it printed {check}"
    assert check[-1] == "run check: passed"
    assert not [line for line in check if line.startswith(("difference:", "incomplete runs:"))], (
        "AC-003: the record has no difference, and the run is complete (FR-034); the check "
        f"printed {check}"
    )
    assert len(made_runs.run_ids()) == 1, "AC-003: the check changes nothing in the registry"
