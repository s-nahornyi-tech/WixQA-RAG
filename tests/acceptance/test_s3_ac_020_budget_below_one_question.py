"""Acceptance test of check AC-020 (specs/003-end-to-end-skeleton/spec.md, "Acceptance
Checks").

    mkdir -p data/runs-budget && env -u OPENAI_API_KEY python -m wixqa_rag index build
      --data-dir tests/data/harness --index harness --stand-in tests/data/stand-in
    && { env -u OPENAI_API_KEY python -m wixqa_rag run make --config
      tests/data/configs/harness-budget.json --data-dir tests/data/harness --sets-dir
      tests/data/sets --set harness --stand-in tests/data/stand-in --runs-dir data/runs-budget
      --budget-usd 0.005 --name too-little; test $? -eq 2; }
    && python -m wixqa_rag run check --runs-dir data/runs-budget --sets-dir tests/data/sets

(one line)

→ exit code 0; the output of the run contains `run make: refused`, with a reason that names
the budget `0.005` and the bound of a question, `0.009`; the check prints `runs: 0`.

Covers US3, FR-018 and FR-019.

With `harness-budget.json` the bound of a question is 3 × 0.003 = 0.009 (spec.md, "The
example data"). A budget of 0.005 does not cover it, so the run is refused before anything is
retrieved, and nothing is recorded: "a record in which no question was asked would show
nothing" (spec.md, "Edge Cases"). The refusal is step 11 of FR-012. The bound needs the
config and the index, so the step comes after the audit of step 9, which passes here.

data-model.md, "The steps before a run", fixes the reason: `the budget <X> does not cover one
question, whose bound is <Y>`. contracts/cli.md, "Numbers in the output", writes a budget and
a bound with eight digits after the decimal point and lets the budget stand as it was typed
"in the reason lines of steps 1 and 2" only; this is step 11, so the test reads both numbers
with eight digits: `0.00500000` and `0.00900000`. Both name `0.005` and `0.009`, as the check
asks.

The test needs the store, carries the marker `store` and runs in the tier `checks`;
`data/runs-budget/` is removed before and after the test by the fixture `budget_runs`.
"""

import pytest

pytestmark = pytest.mark.store

COMMAND = (
    "mkdir -p data/runs-budget && env -u OPENAI_API_KEY python -m wixqa_rag index build"
    " --data-dir tests/data/harness --index harness --stand-in tests/data/stand-in"
    " && { env -u OPENAI_API_KEY python -m wixqa_rag run make --config"
    " tests/data/configs/harness-budget.json --data-dir tests/data/harness --sets-dir"
    " tests/data/sets --set harness --stand-in tests/data/stand-in --runs-dir data/runs-budget"
    " --budget-usd 0.005 --name too-little; test $? -eq 2; }"
    " && python -m wixqa_rag run check --runs-dir data/runs-budget --sets-dir tests/data/sets"
)

VERDICT = "run make: refused"
REASON = "the budget 0.00500000 does not cover one question, whose bound is 0.00900000"


def parts(result) -> tuple[list[str], list[str]]:
    """The lines of the run and of the check: the second and the third block."""
    blocks = result.blocks()
    assert len(blocks) == 3, (
        f"AC-020: a build, a run and a check, each with its verdict line; got {blocks}. "
        f"Standard error:\n{result.stderr}"
    )
    return blocks[1], blocks[2]


def test_ac_020_a_budget_that_does_not_cover_one_question_is_refused(run_command, budget_runs):
    """AC-020: a budget below the bound of one question is refused, with a reason that names
    the budget and the bound; the registry holds no run."""
    result = run_command(COMMAND)

    assert result.exit_code == 0, (
        f"AC-020: exit code 0 expected, got {result.exit_code}: the build ends with exit code "
        f"0, the run with 2 and the check with 0. Standard output:\n{result.stdout}\n"
        f"Standard error:\n{result.stderr}"
    )
    run, check = parts(result)

    assert VERDICT in run, f"AC-020: the output of the run contains `{VERDICT}`; got {run}"
    assert run[-1] == VERDICT
    reasons = [line[len("reason: ") :] for line in run if line.startswith("reason: ")]
    assert [reason for reason in reasons if "0.005" in reason and "0.009" in reason], (
        "AC-020: the reason names the budget `0.005` and the bound of a question, `0.009`; "
        f"got {reasons}"
    )
    assert len(reasons) == 1 and run[-2] == f"reason: {reasons[0]}", (
        f"one reason, printed before the verdict line; got {run[-3:]}"
    )

    assert "runs: 0" in check, f"AC-020: the check prints `runs: 0`; it printed {check}"
    assert check[-1] == "run check: passed"
    assert budget_runs.run_ids() == [], (
        f"FR-012: no record is written; `data/runs-budget/` holds {budget_runs.run_ids()}"
    )
    assert result.settings_printed == (), "FR-030: no value of a setting is printed"


def test_ac_020_the_refusal_is_step_11_after_the_audit_with_the_reason_of_the_data_model(
    run_command, budget_runs
):
    """FR-012, step 11: "The bound needs the config and the index, so this step comes after
    the audit"; data-model.md, "The steps before a run": the reason of step 11, with the
    numbers as contracts/cli.md, "Numbers in the output", writes them. No question is asked:
    nothing is spent and no status is counted."""
    result = run_command(COMMAND)
    assert result.exit_code == 0, result.stdout + result.stderr
    run, _ = parts(result)

    assert "audit outcome: passed" in run, (
        f"FR-012: step 11 comes after the audit of step 9, which passed; got {run}"
    )
    reasons = [line[len("reason: ") :] for line in run if line.startswith("reason: ")]
    assert reasons == [REASON], (
        f'data-model.md, "The steps before a run", step 11: the reason is `{REASON}`; got {reasons}'
    )
    for start in ("status,", "questions asked:", "spent_usd:", "record:", "record check:"):
        assert not [line for line in run if line.startswith(start)], (
            f"a run that is refused before its first question prints no line `{start} ...`; "
            f"got {run}"
        )
    asked = [line for line in result.stderr.splitlines() if " of 8: " in line]
    assert asked == [], f"no question is asked; standard error shows {asked}"
