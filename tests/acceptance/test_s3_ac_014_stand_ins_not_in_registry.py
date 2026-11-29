"""Acceptance test of check AC-014 (specs/003-end-to-end-skeleton/spec.md, "Acceptance
Checks").

    env -u OPENAI_API_KEY python -m wixqa_rag run make --config
      tests/data/configs/harness.json --data-dir tests/data/harness --sets-dir tests/data/sets
      --set harness --stand-in tests/data/stand-in --name harness; test $? -eq 2
      && git status --porcelain evals/runs/

(one line)

→ exit code 0; the output contains `run make: refused`, with the reason that a run with
stand-ins is not written to `evals/runs`, and nothing after that line: no file under
`evals/runs/` is added. The command names no `--runs-dir`, so the registry is `evals/runs/`;
the refusal is that of step 2 of FR-012, which comes before the settings, the dataset and the
store are looked at, so the verdict is `refused` whatever their state.

Covers US1 and FR-025.

Stand-ins are not combined with the study's registry (FR-025): a record made with stand-ins
holds no measurement and never enters `evals/runs/`. data-model.md, "The steps before a run",
fixes the reason of step 2: `a run with stand-ins is not written to evals/runs`. The command
also names other data than the pinned dataset, which step 2 refuses for `evals/runs` with a
reason of its own; the check asks for the reason about the stand-ins, and the test allows the
other one next to it and no third line.

"Whatever their state": the test types the command with the connection string of the store as
the test run has it, without it, and with one that names a place where no store answers. The
verdict is the same, and it comes at once.

The test needs neither the store, the provider nor the dataset host and carries no marker. It
writes nothing: `evals/runs/` is read before and after the command.
"""

import pytest

COMMAND = (
    "env -u OPENAI_API_KEY python -m wixqa_rag run make --config"
    " tests/data/configs/harness.json --data-dir tests/data/harness --sets-dir tests/data/sets"
    " --set harness --stand-in tests/data/stand-in --name harness; test $? -eq 2"
    " && git status --porcelain evals/runs/"
)

VERDICT = "run make: refused"
REASON = "a run with stand-ins is not written to evals/runs"
# The other reason of step 2 that this request gives cause for: it names `--data-dir`.
REASON_OF_OTHER_DATA = "a run on other data than the pinned dataset is not written to evals/runs"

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
def test_ac_014_a_run_with_stand_ins_is_not_written_to_the_registry_of_the_study(
    setting, run_command, repository_root
):
    """AC-014: a run with stand-ins that names no runs directory is refused at step 2, with
    the reason that such a run is not written to `evals/runs`, whatever the state of the
    settings and of the store; no file under `evals/runs/` is added."""
    before = files_below(repository_root / "evals")

    result = run_command(COMMAND, env=STORE_SETTINGS[setting], timeout=60)

    assert result.exit_code == 0, (
        f"AC-014: exit code 0 expected, got {result.exit_code}: the run ends with exit code 2, "
        f"and `git status` with 0. Standard output:\n{result.stdout}\n"
        f"Standard error:\n{result.stderr}"
    )
    assert VERDICT in result.lines, f"AC-014: the output contains `{VERDICT}`; got {result.lines}"
    assert REASON in result.reasons, (
        f"AC-014: the reason is that a run with stand-ins is not written to `evals/runs`: "
        f"`reason: {REASON}`; got {result.reasons}"
    )
    assert result.last_line == VERDICT, (
        "AC-014: nothing follows the verdict line: `git status --porcelain evals/runs/` "
        f"prints no file; got {result.lines[result.lines.index(VERDICT) + 1 :]}"
    )
    before_the_verdict = result.lines[:-1]
    assert set(before_the_verdict) <= {f"reason: {REASON}", f"reason: {REASON_OF_OTHER_DATA}"}, (
        'contracts/cli.md, "`run make`": a request that ends at step 2 prints its reason and '
        f"the verdict only; got {before_the_verdict}"
    )
    assert files_below(repository_root / "evals") == before, (
        "AC-014: no file under `evals/` is added or changed"
    )
    assert result.settings_printed == (), "FR-030: no value of a setting is printed"
