"""Acceptance test of check AC-011 (specs/003-end-to-end-skeleton/spec.md, "Acceptance
Checks").

    mkdir -p data/runs && env -u OPENAI_API_KEY python -m wixqa_rag run make --config
      tests/data/configs/harness-no-index.json --data-dir tests/data/harness --sets-dir
      tests/data/sets --set harness --stand-in tests/data/stand-in --runs-dir data/runs
      --name no-index; test $? -eq 2 && python -m wixqa_rag run check --runs-dir data/runs
      --sets-dir tests/data/sets

(one line)

→ exit code 0; the output of the run contains a `reason:` line that names the index
`no-such-index` and the audit, and `run make: not carried out`; the check prints `runs: 0`.

Covers US1, FR-012 and FR-029.

`harness-no-index.json` is `harness.json` with the index `no-such-index`, which the store does
not hold. The request and the config pass steps 1 to 8 of FR-012; step 9, the audit of the
index through the gate of spec 1, cannot be carried out, so nothing is retrieved, no model is
called and no record is written (User Story 1, scenario 4). data-model.md, "The steps before a
run", fixes the reason of step 9: `the audit of the index <index> was not carried out: <the
audit's reason>`; the audit's reason for an index that the store does not hold is that of
spec 1's contracts/cli.md, "`index audit`": `index <ID> does not exist`.

The test needs the store, to learn that the index does not exist; it carries the marker
`store` and runs in the tier `checks`. No test builds an index `no-such-index`. `data/runs/`
is removed before and after the test by the fixture `made_runs`.
"""

import pytest

pytestmark = pytest.mark.store

COMMAND = (
    "mkdir -p data/runs && env -u OPENAI_API_KEY python -m wixqa_rag run make --config"
    " tests/data/configs/harness-no-index.json --data-dir tests/data/harness --sets-dir"
    " tests/data/sets --set harness --stand-in tests/data/stand-in --runs-dir data/runs"
    " --name no-index; test $? -eq 2 && python -m wixqa_rag run check --runs-dir data/runs"
    " --sets-dir tests/data/sets"
)

REASON = (
    "the audit of the index no-such-index was not carried out: index no-such-index does not exist"
)


def test_ac_011_a_run_on_an_index_that_does_not_exist_is_not_carried_out(run_command, made_runs):
    """AC-011: the audit of an index that does not exist cannot be carried out; the run ends
    as not carried out with a reason that names the index and the audit, and the registry
    holds no run."""
    result = run_command(COMMAND)

    assert result.exit_code == 0, (
        f"AC-011: exit code 0 expected, got {result.exit_code}: the run ends with exit code "
        f"2 and the check with 0. Standard output:\n{result.stdout}\n"
        f"Standard error:\n{result.stderr}"
    )
    blocks = result.blocks()
    assert len(blocks) == 2, f"AC-011: a run and a check, each with its verdict line; got {blocks}"
    run, check = blocks

    assert run[-1] == "run make: not carried out", (
        f"AC-011: the output of the run contains `run make: not carried out`; got {run}"
    )
    reasons = [line[len("reason: ") :] for line in run if line.startswith("reason: ")]
    assert [reason for reason in reasons if "no-such-index" in reason and "audit" in reason], (
        f"AC-011: a `reason:` line names the index `no-such-index` and the audit; got {reasons}"
    )
    assert reasons == [REASON], (
        f'data-model.md, "The steps before a run", step 9: the reason is `{REASON}`; got {reasons}'
    )
    assert run[-2] == f"reason: {REASON}", "the reason is printed before the verdict line"
    assert "audit outcome: passed" not in run

    assert "runs: 0" in check, f"AC-011: the check prints `runs: 0`; it printed {check}"
    assert made_runs.run_ids() == [], (
        f"FR-012: no record is written; `data/runs/` holds {made_runs.run_ids()}"
    )
    assert result.settings_printed == (), "FR-030: no value of a setting is printed"
