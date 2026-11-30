"""Acceptance test of check AC-003 (specs/004-exp-more-passages/spec.md, "Acceptance Checks").

    the first two commands of AC-001,
    && { env -u OPENAI_API_KEY python -m wixqa_rag run make --config
      tests/data/configs/harness-k4-two-changes.json --data-dir tests/data/harness --sets-dir
      tests/data/sets --set harness --stand-in tests/data/stand-in --runs-dir data/runs
      --name two --baseline "$(ls data/runs | grep -- '-base$')"; test $? -eq 2; }

(one line)

→ exit code 0; the output of the third command contains a `reason:` line that names
`generation.max_output_tokens` and `retrieval.top_k`, and the line `run make: refused`, and no
line that starts with `status,`; `data/runs/` holds exactly one directory.

Covers US1, FR-004 and SC-002.

That the refused run ends with exit code 2 is part of the command: `test $? -eq 2`. The second
test reads the output against contracts/cli.md, "A refusal, the command of AC-003": the lines
up to `audit outcome:`, the one reason in the wording of data-model.md, "Step 10a", row g,
and the verdict.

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
MAKE_TWO = (
    "env -u OPENAI_API_KEY python -m wixqa_rag run make --config"
    " tests/data/configs/harness-k4-two-changes.json --data-dir tests/data/harness --sets-dir"
    " tests/data/sets --set harness --stand-in tests/data/stand-in --runs-dir data/runs"
    " --name two --baseline \"$(ls data/runs | grep -- '-base$')\""
)
COMMAND = f"{BUILD} && {MAKE_BASE} && {{ {MAKE_TWO}; test $? -eq 2; }}"

# contracts/cli.md, "A refusal, the command of AC-003", by the text before the value.
LINES_OF_THE_REFUSAL = [
    "run",
    "config",
    "stand-ins",
    "question set",
    "questions",
    "index",
    "audit outcome",
    "reason",
    "run make",
]


def the_refusal(result) -> list[str]:
    blocks = result.blocks()
    assert len(blocks) == 3, (
        f"AC-003: a build, a run and a refused run, each with its verdict line; got {blocks}. "
        f"Standard error:\n{result.stderr}"
    )
    return blocks[2]


def test_ac_003_a_config_with_two_changes_is_refused(run_command, made_runs):
    """AC-003: the refused run names both parameters, prints no status line, and leaves the
    runs directory with the baseline alone."""
    result = run_command(COMMAND)

    assert result.exit_code == 0, (
        f"AC-003: exit code 0 expected, got {result.exit_code}: the refused run ends with exit "
        f"code 2. Standard output:\n{result.stdout}\nStandard error:\n{result.stderr}"
    )
    lines = the_refusal(result)
    reasons = [line[len("reason: ") :] for line in lines if line.startswith("reason: ")]
    assert [
        reason
        for reason in reasons
        if "generation.max_output_tokens" in reason and "retrieval.top_k" in reason
    ], f"AC-003: a `reason:` line names both parameters; got {reasons}"
    assert "run make: refused" in lines and lines[-1] == "run make: refused"
    assert not [line for line in lines if line.startswith("status,")], (
        f"AC-003: no line starts with `status,`; got {lines}"
    )
    assert len(made_runs.run_ids()) == 1, (
        f"AC-003: `data/runs/` holds exactly one directory; it holds {made_runs.run_ids()}"
    )
    assert made_runs.run_ids() == [made_runs.run_named("base")]


def test_ac_003_the_refusal_is_that_of_the_contract(run_command, made_runs):
    """contracts/cli.md, "A refusal, the command of AC-003"; data-model.md, "Step 10a", row
    g: `the config differs from the baseline <ID> in 2 parameters:
    generation.max_output_tokens, retrieval.top_k; an experiment run differs in exactly
    one`."""
    result = run_command(COMMAND)
    assert result.exit_code == 0, result.stdout + result.stderr
    lines = the_refusal(result)
    base = made_runs.run_named("base")

    assert [line.split(": ", 1)[0] for line in lines] == LINES_OF_THE_REFUSAL, (
        f"contracts/cli.md: the lines of the refusal of AC-003; got {lines}"
    )
    assert lines[1] == "config: harness-k4-two-changes"
    assert lines[3] == "question set: harness (golden)"
    assert lines[6] == "audit outcome: passed"
    assert lines[7] == (
        f"reason: the config differs from the baseline {base} in 2 parameters: "
        "generation.max_output_tokens, retrieval.top_k; an experiment run differs in exactly one"
    )
