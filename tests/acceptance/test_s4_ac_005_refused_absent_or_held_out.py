"""Acceptance test of check AC-005 (specs/004-exp-more-passages/spec.md, "Acceptance Checks").

    the first two commands of AC-001,
    && { env -u OPENAI_API_KEY python -m wixqa_rag run make --config
      tests/data/configs/harness-k4.json --data-dir tests/data/harness --sets-dir
      tests/data/sets --set harness --stand-in tests/data/stand-in --runs-dir data/runs
      --name absent --baseline 20261101T100000Z-no-such-run; test $? -eq 2; }
    && { env -u OPENAI_API_KEY python -m wixqa_rag run make --config
      tests/data/configs/harness-k4.json --data-dir tests/data/harness --sets-dir
      tests/data/sets --set harness-hxc --stand-in tests/data/stand-in --runs-dir data/runs
      --name held --baseline "$(ls data/runs | grep -- '-base$')"; test $? -eq 2; }

(one line)

→ exit code 0; the first refused command prints a `reason:` line that names
`20261101T100000Z-no-such-run`; the second prints a `reason:` line that names `harness-hxc`
and states that an experiment run is made on a golden set; both print `run make: refused`;
`data/runs/` holds exactly one directory.

Covers US1, FR-004 and SC-002.

The second test reads the reasons in the wording of data-model.md, "Step 10a": row a for the
first refusal (the runs directory is `data/runs`); for the second, row d, and row e as well,
because the baseline is on `harness` and the run on `harness-hxc`, in the order of the table.
With the leaves under `question_set` left out, the configs differ in `retrieval.top_k` alone,
so rows f and g hold.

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
MAKE_ABSENT = (
    "env -u OPENAI_API_KEY python -m wixqa_rag run make --config"
    " tests/data/configs/harness-k4.json --data-dir tests/data/harness --sets-dir"
    " tests/data/sets --set harness --stand-in tests/data/stand-in --runs-dir data/runs"
    " --name absent --baseline 20261101T100000Z-no-such-run"
)
MAKE_HELD = (
    "env -u OPENAI_API_KEY python -m wixqa_rag run make --config"
    " tests/data/configs/harness-k4.json --data-dir tests/data/harness --sets-dir"
    " tests/data/sets --set harness-hxc --stand-in tests/data/stand-in --runs-dir data/runs"
    " --name held --baseline \"$(ls data/runs | grep -- '-base$')\""
)
COMMAND = (
    f"{BUILD} && {MAKE_BASE} && {{ {MAKE_ABSENT}; test $? -eq 2; }}"
    f" && {{ {MAKE_HELD}; test $? -eq 2; }}"
)


def the_refusals(result) -> tuple[list[str], list[str]]:
    blocks = result.blocks()
    assert len(blocks) == 4, (
        "AC-005: a build, a run and two refused runs, each with its verdict line; got "
        f"{blocks}. Standard error:\n{result.stderr}"
    )
    return blocks[2], blocks[3]


def reasons_of(lines: list[str]) -> list[str]:
    return [line[len("reason: ") :] for line in lines if line.startswith("reason: ")]


def test_ac_005_an_absent_baseline_and_a_held_out_set_are_refused(run_command, made_runs):
    """AC-005: a baseline that is not in the registry, and a run on a held-out set, are each
    refused with a reason, and nothing is recorded."""
    result = run_command(COMMAND)

    assert result.exit_code == 0, (
        f"AC-005: exit code 0 expected, got {result.exit_code}: each refused run ends with "
        f"exit code 2. Standard output:\n{result.stdout}\nStandard error:\n{result.stderr}"
    )
    absent, held = the_refusals(result)

    assert [reason for reason in reasons_of(absent) if "20261101T100000Z-no-such-run" in reason], (
        f"AC-005: a `reason:` line names 20261101T100000Z-no-such-run; got {reasons_of(absent)}"
    )
    assert [
        reason
        for reason in reasons_of(held)
        if "harness-hxc" in reason and "an experiment run is made on a golden set" in reason
    ], (
        "AC-005: a `reason:` line names harness-hxc and states that an experiment run is made "
        f"on a golden set; got {reasons_of(held)}"
    )
    assert absent[-1] == "run make: refused" and held[-1] == "run make: refused"
    for lines in (absent, held):
        assert not [line for line in lines if line.startswith("status,")], "nothing was asked"
    assert len(made_runs.run_ids()) == 1, (
        f"AC-005: `data/runs/` holds exactly one directory; it holds {made_runs.run_ids()}"
    )


def test_ac_005_the_reasons_have_the_wording_of_the_table(run_command, made_runs):
    """data-model.md, "Step 10a": row a, `the baseline <ID> does not exist in <runs
    directory>`; rows d and e, in this order, for the run on `harness-hxc` on a baseline on
    `harness`."""
    result = run_command(COMMAND)
    assert result.exit_code == 0, result.stdout + result.stderr
    absent, held = the_refusals(result)
    base = made_runs.run_named("base")

    assert reasons_of(absent) == [
        "the baseline 20261101T100000Z-no-such-run does not exist in data/runs"
    ]
    assert reasons_of(held) == [
        "the run is an experiment on the held-out set harness-hxc; "
        "an experiment run is made on a golden set",
        f"the baseline {base} is on the question set harness, the run is on harness-hxc",
    ]
