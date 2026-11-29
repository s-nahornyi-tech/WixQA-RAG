"""Acceptance test of check AC-012 (specs/003-end-to-end-skeleton/spec.md, "Acceptance
Checks").

    mkdir -p data/runs && env -u OPENAI_API_KEY python -m wixqa_rag index build --data-dir
      tests/data/harness --index harness --stand-in tests/data/stand-in
    && { env -u OPENAI_API_KEY python -m wixqa_rag run make --config
      tests/data/configs/harness.json --data-dir tests/data/harness-one-more-article
      --sets-dir tests/data/sets --set harness --stand-in tests/data/stand-in --runs-dir
      data/runs --name one-more; test $? -eq 2; }
    && python -m wixqa_rag run check --runs-dir data/runs --sets-dir tests/data/sets

(one line)

→ exit code 0; the output of the run contains `missing from index: 1`, the id `hx-007`,
`audit outcome: failed` and `run make: not carried out`; the check prints `runs: 0`.

Covers US1 and FR-012.

The index `harness` is built from `tests/data/harness`, six articles. The run names
`tests/data/harness-one-more-article`: the same dataset name and the same question parts, with
the article `hx-007` on top in the corpus. The audit of the gate finds that article missing
from the index and fails, so nothing is retrieved, no model is called and no record is written
(Principle I; User Story 1, scenario 4). contracts/cli.md, "`run make`", gives the output: the
lines of the audit as `index audit` prints them, with `audit outcome: failed` in place of the
audit's own verdict line, then `reason: the audit of the index harness failed`.

The test needs the store, carries the marker `store` and runs in the tier `checks`;
`data/runs/` is removed before and after the test by the fixture `made_runs`.
"""

import re

import pytest

pytestmark = pytest.mark.store

COMMAND = (
    "mkdir -p data/runs && env -u OPENAI_API_KEY python -m wixqa_rag index build --data-dir"
    " tests/data/harness --index harness --stand-in tests/data/stand-in"
    " && { env -u OPENAI_API_KEY python -m wixqa_rag run make --config"
    " tests/data/configs/harness.json --data-dir tests/data/harness-one-more-article"
    " --sets-dir tests/data/sets --set harness --stand-in tests/data/stand-in --runs-dir"
    " data/runs --name one-more; test $? -eq 2; }"
    " && python -m wixqa_rag run check --runs-dir data/runs --sets-dir tests/data/sets"
)

# contracts/cli.md, "`run make`": the output "when the audit of step 9 failed", after the
# line `run:` with its identifier. The contract's example and its sentence "its lines are
# printed ... as `index audit` prints them" differ in which lines of the audit are shown (the
# example has no `articles in corpus:`), so the test asks for these lines in this order and
# allows other lines of the audit between them.
AFTER_THE_RUN_LINE = [
    "config: harness",
    "stand-ins: tests/data/stand-in",
    "question set: harness (golden)",
    "questions: 8",
    "index: harness",
    "missing from index: 1",
    "  hx-007",
    "not in corpus: 0",
    "unknown question references: 0",
    "audit outcome: failed",
    "reason: the audit of the index harness failed",
    "run make: not carried out",
]


def test_ac_012_a_run_whose_audit_fails_is_not_carried_out(run_command, made_runs):
    """AC-012: the audit finds an article of the corpus missing from the index; the run
    states the audit's differences and its outcome, ends as not carried out, and the registry
    holds no run."""
    result = run_command(COMMAND)

    assert result.exit_code == 0, (
        f"AC-012: exit code 0 expected, got {result.exit_code}: the build ends with exit code "
        f"0, the run with 2 and the check with 0. Standard output:\n{result.stdout}\n"
        f"Standard error:\n{result.stderr}"
    )
    blocks = result.blocks()
    assert len(blocks) == 3, (
        f"AC-012: a build, a run and a check, each with its verdict line; got {blocks}"
    )
    run, check = blocks[1], blocks[2]

    for line in ("missing from index: 1", "audit outcome: failed", "run make: not carried out"):
        assert line in run, f"AC-012: the output of the run contains `{line}`; got {run}"
    assert run[run.index("missing from index: 1") + 1] == "  hx-007", (
        f"AC-012: the output of the run names the id `hx-007` as missing from the index; got {run}"
    )
    assert run[-1] == "run make: not carried out"
    assert re.fullmatch(r"run: \d{8}T\d{6}Z-one-more", run[0]), (
        f"the first line names the run; got {run[0]!r}"
    )
    rest = iter(run[1:])
    missing = [line for line in AFTER_THE_RUN_LINE if line not in rest]
    assert not missing, (
        'contracts/cli.md, "`run make`": the lines of a run whose audit failed, in this '
        f"order; not found in their place: {missing}; got {run[1:]}"
    )
    assert run[-2:] == AFTER_THE_RUN_LINE[-2:], (
        "the reason of step 9 is printed after the lines of the audit and before the "
        f"verdict line; got {run[-2:]}"
    )
    assert "audit: failed" not in run, (
        'contracts/cli.md, "`run make`": `audit outcome: failed` stands in place of the '
        "audit's own verdict line"
    )

    assert "runs: 0" in check, f"AC-012: the check prints `runs: 0`; it printed {check}"
    assert made_runs.run_ids() == [], (
        f"FR-012: no record is written; `data/runs/` holds {made_runs.run_ids()}"
    )
