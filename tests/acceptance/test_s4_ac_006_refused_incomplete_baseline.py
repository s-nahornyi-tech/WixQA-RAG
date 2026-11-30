"""Acceptance test of check AC-006 (specs/004-exp-more-passages/spec.md, "Acceptance Checks").

    env -u OPENAI_API_KEY python -m wixqa_rag index build --data-dir tests/data/harness
      --index harness --stand-in tests/data/stand-in
    && { env -u OPENAI_API_KEY python -m wixqa_rag run make --config
      tests/data/configs/harness-budget.json --data-dir tests/data/harness --sets-dir
      tests/data/sets --set harness --stand-in tests/data/stand-in --runs-dir data/runs-budget
      --budget-usd 0.012 --name stopped; test $? -eq 3; }
    && { env -u OPENAI_API_KEY python -m wixqa_rag run make --config
      tests/data/configs/harness-budget-k4.json --data-dir tests/data/harness --sets-dir
      tests/data/sets --set harness --stand-in tests/data/stand-in --runs-dir data/runs-budget
      --name on-stopped --baseline "$(ls data/runs-budget | grep -- '-stopped$')";
      test $? -eq 2; }

(one line)

→ exit code 0; the output of the last command contains a `reason:` line that names the
identifier of the stopped run as an incomplete run, and `run make: refused`;
`data/runs-budget/` holds exactly one directory.

Covers US1, FR-004, FR-018 and SC-002.

The numbers of the stopped run are those of spec 3's AC-017: with a budget of 0.012 three of
the eight questions are asked and the run stops with exit code 3, leaving the record of an
incomplete run that passes its check. `harness-budget-k4` differs from `harness-budget` in
`retrieval.top_k` alone, so the one reason is that of data-model.md, "Step 10a", row c:
`the baseline <ID> is an incomplete run: 3 of 8 questions asked`.

The test needs the store, carries the marker `store` and runs in the tier `checks`; the
records go to `data/runs-budget/` of the checkout, which Git ignores and which the fixture
`budget_runs` removes before and after the test.
"""

import pytest

pytestmark = pytest.mark.store

BUILD = (
    "env -u OPENAI_API_KEY python -m wixqa_rag index build --data-dir tests/data/harness"
    " --index harness --stand-in tests/data/stand-in"
)
MAKE_STOPPED = (
    "env -u OPENAI_API_KEY python -m wixqa_rag run make --config"
    " tests/data/configs/harness-budget.json --data-dir tests/data/harness --sets-dir"
    " tests/data/sets --set harness --stand-in tests/data/stand-in --runs-dir data/runs-budget"
    " --budget-usd 0.012 --name stopped"
)
MAKE_ON_STOPPED = (
    "env -u OPENAI_API_KEY python -m wixqa_rag run make --config"
    " tests/data/configs/harness-budget-k4.json --data-dir tests/data/harness --sets-dir"
    " tests/data/sets --set harness --stand-in tests/data/stand-in --runs-dir data/runs-budget"
    " --name on-stopped --baseline \"$(ls data/runs-budget | grep -- '-stopped$')\""
)
COMMAND = (
    f"{BUILD} && {{ {MAKE_STOPPED}; test $? -eq 3; }} && {{ {MAKE_ON_STOPPED}; test $? -eq 2; }}"
)


def the_refusal(result) -> list[str]:
    blocks = result.blocks()
    assert len(blocks) == 3, (
        "AC-006: a build, a run that stopped at its budget and a refused run, each with its "
        f"verdict line; got {blocks}. Standard error:\n{result.stderr}"
    )
    assert blocks[1][-1] == "run make: stopped"
    return blocks[2]


def test_ac_006_an_incomplete_baseline_is_refused(run_command, budget_runs):
    """AC-006: the run on the baseline that stopped at its budget is refused, with a reason
    that names the stopped run as an incomplete run, and nothing more is recorded."""
    result = run_command(COMMAND)

    assert result.exit_code == 0, (
        f"AC-006: exit code 0 expected, got {result.exit_code}: the first run ends with exit "
        f"code 3, the second with 2. Standard output:\n{result.stdout}\nStandard error:\n"
        f"{result.stderr}"
    )
    lines = the_refusal(result)
    stopped = budget_runs.only_run()
    assert stopped.endswith("-stopped"), (
        f"AC-006: `data/runs-budget/` holds exactly one directory, the stopped run; it holds "
        f"{budget_runs.run_ids()}"
    )
    reasons = [line[len("reason: ") :] for line in lines if line.startswith("reason: ")]
    assert [reason for reason in reasons if stopped in reason and "incomplete run" in reason], (
        f"AC-006: a `reason:` line names {stopped} as an incomplete run; got {reasons}"
    )
    assert lines[-1] == "run make: refused"
    assert not [line for line in lines if line.startswith("status,")], "nothing was asked"


def test_ac_006_the_reason_has_the_wording_of_row_c(run_command, budget_runs):
    """data-model.md, "Step 10a", row c: the one reason of the refusal, with the three of
    eight questions that the stopped run asked."""
    result = run_command(COMMAND)
    assert result.exit_code == 0, result.stdout + result.stderr
    lines = the_refusal(result)
    stopped = budget_runs.only_run()
    reasons = [line[len("reason: ") :] for line in lines if line.startswith("reason: ")]
    assert reasons == [f"the baseline {stopped} is an incomplete run: 3 of 8 questions asked"]
