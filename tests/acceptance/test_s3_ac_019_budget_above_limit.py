"""Acceptance test of check AC-019 (specs/003-end-to-end-skeleton/spec.md, "Acceptance
Checks").

    env -u OPENAI_API_KEY python -m wixqa_rag run make --config
      tests/data/configs/harness.json --data-dir tests/data/harness --sets-dir tests/data/sets
      --set harness --stand-in tests/data/stand-in --runs-dir data/runs --budget-usd 1.5
      --name too-much

(one line)

→ exit code 2 and the line `run make: refused`, with a reason that names the budget `1.5` and
the limit `1.00`.

Covers US3 and FR-018.

A request above 1.00 US dollar is refused: the limit is the owner's, and it is raised only by
a new decision of the owner (FR-018). The refusal is step 2 of FR-012, "the request keeps the
limits of this spec", which needs neither the settings, the dataset nor the store: the
request is refused before anything is spent, and nothing is recorded (User Story 3,
scenario 5). data-model.md, "The steps before a run", fixes the reason: `the budget <X> is
above the limit 1.00`, with the budget as it was typed (contracts/cli.md, "Numbers in the
output").

The test types the command with the connection string of the store as the test run has it,
without it, and with one that names a place where no store answers: the verdict is the same.
It needs neither the store, the provider nor the dataset host and carries no marker.
`data/runs/` is removed before and after the test by the fixture `made_runs`.
"""

import pytest

COMMAND = (
    "env -u OPENAI_API_KEY python -m wixqa_rag run make --config"
    " tests/data/configs/harness.json --data-dir tests/data/harness --sets-dir tests/data/sets"
    " --set harness --stand-in tests/data/stand-in --runs-dir data/runs --budget-usd 1.5"
    " --name too-much"
)

VERDICT = "run make: refused"
REASON = "the budget 1.5 is above the limit 1.00"

# The connection string of the store as the command may find it. The port 9 of this machine
# is closed: a command that tried to reach the store there would not be refused but not
# carried out.
STORE_SETTINGS = {
    "as the test run has it": {},
    "DATABASE_URL absent": {"DATABASE_URL": None},
    "DATABASE_URL names no store": {"DATABASE_URL": "postgresql://postgres@127.0.0.1:9/wixqa"},
}


def files_below(folder):
    return {
        file.relative_to(folder).as_posix(): file.read_bytes()
        for file in sorted(folder.rglob("*"))
        if file.is_file()
    }


@pytest.mark.parametrize("setting", STORE_SETTINGS)
def test_ac_019_a_budget_above_the_limit_of_the_owner_is_refused(
    setting, run_command, made_runs, repository_root
):
    """AC-019: a budget of 1.5 US dollars is refused at step 2, with a reason that names the
    budget and the limit, whatever the state of the settings and of the store; nothing is
    recorded."""
    before = files_below(repository_root / "evals")

    result = run_command(COMMAND, env=STORE_SETTINGS[setting], timeout=60)

    assert result.exit_code == 2, (
        f"AC-019: exit code 2 expected, got {result.exit_code}. Standard output:\n"
        f"{result.stdout}\nStandard error:\n{result.stderr}"
    )
    assert VERDICT in result.lines, f"AC-019: the output contains `{VERDICT}`; got {result.lines}"
    assert result.last_line == VERDICT, "the verdict line is the last line of the output"
    assert [reason for reason in result.reasons if "1.5" in reason and "1.00" in reason], (
        f"AC-019: the reason names the budget `1.5` and the limit `1.00`; got {result.reasons}"
    )
    assert result.reasons == [REASON], (
        f'data-model.md, "The steps before a run", step 2: the reason is `{REASON}`; '
        f"got {result.reasons}"
    )
    assert result.lines == [f"reason: {REASON}", VERDICT], (
        'contracts/cli.md, "`run make`": a request that ends at step 1 to 3 prints its '
        f"reason and the verdict only; got {result.lines}"
    )
    assert made_runs.run_ids() == [], (
        f"FR-012: no record is written; `data/runs/` holds {made_runs.run_ids()}"
    )
    assert files_below(repository_root / "evals") == before, "nothing under `evals/` changes"
    assert result.settings_printed == (), "FR-030: no value of a setting is printed"
