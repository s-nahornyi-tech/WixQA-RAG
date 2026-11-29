"""Acceptance test of check AC-010 (specs/003-end-to-end-skeleton/spec.md, "Acceptance
Checks").

    env -u OPENAI_API_KEY python -m wixqa_rag index build --data-dir tests/data/harness
      --index harness --stand-in tests/data/stand-in
    && env -u OPENAI_API_KEY python -m wixqa_rag run make --config
      tests/data/configs/harness.json --data-dir tests/data/harness --sets-dir tests/data/sets
      --set harness-hxc --stand-in tests/data/stand-in --runs-dir data/runs --name hxc
    && python -m wixqa_rag run check --runs-dir data/runs --sets-dir tests/data/sets

(one line)

→ exit code 0; the output of the run contains `question set: harness-hxc (held-out)`, the line
`held-out set: its questions are not used to choose a setting`,
`status, all questions: 2 questions, answered 2, no_answer 0, error 0, timeout 0,
call_limit 0` and `run make: done`; the check prints `runs on held-out sets: 1`.

Covers US1, FR-011 and FR-017.

`harness-hxc` is the held-out example set of two questions, `hxc-001` and `hxc-002`; the
stand-ins return the prescribed answer for both (spec.md, "The example data"). The command
can make a run on any question set (FR-011), and for a held-out set the command and the
record name the set and state that it is one (User Story 1, scenario 6; FR-017).
contracts/cli.md, "`run make`", places the line of a held-out set after `question set:`.

The test needs the store, carries the marker `store` and runs in the tier `checks`;
`data/runs/` is removed before and after the test by the fixture `made_runs`.
"""

import pytest

pytestmark = pytest.mark.store

COMMAND = (
    "env -u OPENAI_API_KEY python -m wixqa_rag index build --data-dir tests/data/harness"
    " --index harness --stand-in tests/data/stand-in"
    " && env -u OPENAI_API_KEY python -m wixqa_rag run make --config"
    " tests/data/configs/harness.json --data-dir tests/data/harness --sets-dir tests/data/sets"
    " --set harness-hxc --stand-in tests/data/stand-in --runs-dir data/runs --name hxc"
    " && python -m wixqa_rag run check --runs-dir data/runs --sets-dir tests/data/sets"
)

QUESTION_SET = "question set: harness-hxc (held-out)"
HELD_OUT = "held-out set: its questions are not used to choose a setting"
STATUS = (
    "status, all questions: 2 questions, answered 2, no_answer 0, error 0, timeout 0, call_limit 0"
)


def test_ac_010_a_run_on_a_held_out_set_names_the_set_as_held_out(run_command, made_runs):
    """AC-010: a run on the held-out example set is made and recorded; the command names the
    set with its role and states that its questions are not used to choose a setting; the
    registry counts the run as one on a held-out set."""
    result = run_command(COMMAND)

    assert result.exit_code == 0, (
        f"AC-010: exit code 0 expected, got {result.exit_code}. Standard output:\n"
        f"{result.stdout}\nStandard error:\n{result.stderr}"
    )
    blocks = result.blocks()
    assert len(blocks) == 3, (
        f"AC-010: a build, a run and a check, each with its verdict line; got {blocks}"
    )
    run, check = blocks[1], blocks[2]

    for line in (QUESTION_SET, HELD_OUT, STATUS, "run make: done"):
        assert line in run, f"AC-010: the output of the run contains `{line}`; got {run}"
    assert run[-1] == "run make: done"
    assert run[run.index(QUESTION_SET) + 1] == HELD_OUT, (
        'contracts/cli.md, "`run make`": the line of a held-out set follows `question set:`'
    )
    assert "questions: 2" in run

    assert "runs on held-out sets: 1" in check, (
        f"AC-010: the check prints `runs on held-out sets: 1`; it printed {check}"
    )
    assert check[-1] == "run check: passed"

    recorded = made_runs.run_document(made_runs.only_run())["config"]["question_set"]
    assert (recorded["version"], recorded["role"]) == ("harness-hxc", "held-out"), (
        "User Story 1, scenario 6: the record names the set and states that it is a held-out set"
    )
    entries = made_runs.entries(made_runs.only_run())
    assert [(entry["question_id"], entry["status"]) for entry in entries] == [
        ("hxc-001", "answered"),
        ("hxc-002", "answered"),
    ]
