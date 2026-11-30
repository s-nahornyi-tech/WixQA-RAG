"""Acceptance test of check AC-004 (specs/004-exp-more-passages/spec.md, "Acceptance Checks").

    the first two commands of AC-001,
    && { env -u OPENAI_API_KEY python -m wixqa_rag run make --config
      tests/data/configs/harness.json --data-dir tests/data/harness --sets-dir tests/data/sets
      --set harness --stand-in tests/data/stand-in --runs-dir data/runs --name same
      --baseline "$(ls data/runs | grep -- '-base$')"; test $? -eq 2; }

(one line)

→ exit code 0; the output of the third command contains a `reason:` line that states that the
config does not differ from the baseline in any parameter, and `run make: refused`;
`data/runs/` holds exactly one directory.

Covers US1, FR-004 and SC-002.

The wording of the reason is that of data-model.md, "Step 10a", row f: `the config does not
differ from the baseline <ID> in any parameter`; the first test reads the statement of the
check, the second the wording of the table.

The test needs the store, carries the marker `store` and runs in the tier `checks`; the
records go to `data/runs/` of the checkout, which the fixture `made_runs` removes before and
after the test.
"""

import pytest

pytestmark = pytest.mark.store

BUILD = (
    "env -u OPENAI_API_KEY python -m wixqa_rag index build --data-dir tests/data/harness"
    " --index harness --stand-in tests/data/stand-in"
)
MAKE_BASE = (
    "env -u OPENAI_API_KEY python -m wixqa_rag run make --config"
    " tests/data/configs/harness.json --data-dir tests/data/harness --sets-dir tests/data/sets"
    " --set harness --stand-in tests/data/stand-in --runs-dir data/runs --name base"
)
MAKE_SAME = (
    "env -u OPENAI_API_KEY python -m wixqa_rag run make --config"
    " tests/data/configs/harness.json --data-dir tests/data/harness --sets-dir tests/data/sets"
    " --set harness --stand-in tests/data/stand-in --runs-dir data/runs --name same"
    " --baseline \"$(ls data/runs | grep -- '-base$')\""
)
COMMAND = f"{BUILD} && {MAKE_BASE} && {{ {MAKE_SAME}; test $? -eq 2; }}"


def the_refusal(result) -> list[str]:
    blocks = result.blocks()
    assert len(blocks) == 3, (
        f"AC-004: a build, a run and a refused run, each with its verdict line; got {blocks}. "
        f"Standard error:\n{result.stderr}"
    )
    return blocks[2]


def test_ac_004_a_config_that_does_not_differ_from_the_baseline_is_refused(run_command, made_runs):
    """AC-004: the run with the baseline's own config is refused with a reason that says it
    differs in no parameter, and nothing is recorded."""
    result = run_command(COMMAND)

    assert result.exit_code == 0, (
        f"AC-004: exit code 0 expected, got {result.exit_code}: the refused run ends with exit "
        f"code 2. Standard output:\n{result.stdout}\nStandard error:\n{result.stderr}"
    )
    lines = the_refusal(result)
    reasons = [line[len("reason: ") :] for line in lines if line.startswith("reason: ")]
    assert [
        reason for reason in reasons if "does not differ" in reason and "any parameter" in reason
    ], (
        "AC-004: a `reason:` line states that the config does not differ from the baseline in "
        f"any parameter; got {reasons}"
    )
    assert lines[-1] == "run make: refused"
    assert not [line for line in lines if line.startswith("status,")], "nothing was asked"
    assert len(made_runs.run_ids()) == 1, (
        f"AC-004: `data/runs/` holds exactly one directory; it holds {made_runs.run_ids()}"
    )


def test_ac_004_the_reason_has_the_wording_of_row_f(run_command, made_runs):
    """data-model.md, "Step 10a", row f: the one reason of the refusal."""
    result = run_command(COMMAND)
    assert result.exit_code == 0, result.stdout + result.stderr
    lines = the_refusal(result)
    base = made_runs.run_named("base")
    reasons = [line[len("reason: ") :] for line in lines if line.startswith("reason: ")]
    assert reasons == [f"the config does not differ from the baseline {base} in any parameter"]
