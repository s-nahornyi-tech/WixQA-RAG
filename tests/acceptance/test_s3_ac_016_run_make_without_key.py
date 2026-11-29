"""Acceptance test of check AC-016 (specs/003-end-to-end-skeleton/spec.md, "Acceptance
Checks").

    env -u OPENAI_API_KEY python -m wixqa_rag run make --config
      evals/configs/baseline-001.json --set golden-001 --name baseline; test $? -eq 2
      && git status --porcelain evals/runs/

(one line)

→ exit code 0; the output contains a `reason:` line that names `OPENAI_API_KEY` and
`run make: not carried out`, and nothing after that line. The request and the config
`baseline-001` pass steps 1 to 4 of FR-012, and the command ends at step 5, the settings,
because the key is missing: a missing setting is not carried out and not refused, and it is
found before the code, the registry, the dataset and the store are looked at. When the
connection string of the store is missing too, it is named as well. This command cannot spend
anything: it has no key.

Covers US4, FR-002, FR-012, FR-028 and FR-030.

This is the command of the baseline run (AC-033) without the provider key. It names no
`--runs-dir`, no `--data-dir` and no `--stand-in`: the registry is `evals/runs/` of the study,
the data is the pinned dataset, and the providers are the real ones. The key is read from the
environment (FR-030) and reaches a command only on GitHub Actions (FR-028); an agent that
types the command in a workspace gets this outcome and spends nothing.

data-model.md, "The steps before a run", fixes the reason of step 5: one line per missing
setting, `the environment variable <NAME> is not set`. contracts/cli.md, "`run make`": "The
lines `run:` and `config:` are printed once steps 1 to 4 hold", so the output is those two
lines, the reason line or lines, and the verdict.

"Before the code, the registry, the dataset and the store are looked at": the test types the
command with the connection string of the store as the test run has it, without it, and with
one that names a place where no store answers. The verdict is the same and comes at once.
Step 6, which refuses a run of the study when the code differs from its commit, is not
reached either: the outcome is the same in a checkout with uncommitted changes.

The test needs neither the store, the provider nor the dataset host and carries no marker. It
writes nothing: `evals/` is read before and after the command.
"""

import os
import re

import pytest

COMMAND = (
    "env -u OPENAI_API_KEY python -m wixqa_rag run make --config"
    " evals/configs/baseline-001.json --set golden-001 --name baseline; test $? -eq 2"
    " && git status --porcelain evals/runs/"
)

VERDICT = "run make: not carried out"
KEY_REASON = "the environment variable OPENAI_API_KEY is not set"
STORE_REASON = "the environment variable DATABASE_URL is not set"

# The connection string of the store as the command may find it. The port 9 of this machine
# is closed: a command that tried to reach the store there would end with another reason.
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


def store_is_named(setting: str) -> bool:
    """Whether the command finds a connection string of the store in its environment."""
    changes = STORE_SETTINGS[setting]
    if "DATABASE_URL" in changes:
        return bool(changes["DATABASE_URL"])
    return bool(os.environ.get("DATABASE_URL"))


@pytest.mark.parametrize("setting", STORE_SETTINGS)
def test_ac_016_without_the_key_the_baseline_run_is_not_carried_out(
    setting, run_command, repository_root
):
    """AC-016: the command of the baseline run, typed without the provider key, ends at
    step 5 as not carried out, names `OPENAI_API_KEY`, and adds no file under `evals/runs/`,
    whatever the state of the store."""
    before = files_below(repository_root / "evals")

    result = run_command(COMMAND, env=STORE_SETTINGS[setting], timeout=60)

    assert result.exit_code == 0, (
        f"AC-016: exit code 0 expected, got {result.exit_code}: the run ends with exit code 2, "
        f"and `git status` with 0. Standard output:\n{result.stdout}\n"
        f"Standard error:\n{result.stderr}"
    )
    assert VERDICT in result.lines, f"AC-016: the output contains `{VERDICT}`; got {result.lines}"
    assert [reason for reason in result.reasons if "OPENAI_API_KEY" in reason], (
        f"AC-016: a `reason:` line names `OPENAI_API_KEY`; got {result.reasons}"
    )
    assert result.last_line == VERDICT, (
        "AC-016: nothing follows the verdict line: `git status --porcelain evals/runs/` "
        f"prints no file; got {result.lines[result.lines.index(VERDICT) + 1 :]}"
    )
    assert "run make: refused" not in result.lines, (
        "AC-016: a missing setting is not carried out and not refused"
    )
    assert files_below(repository_root / "evals") == before, (
        "AC-016: no file under `evals/` is added or changed"
    )
    assert result.settings_printed == (), "FR-030: no value of a setting is printed"


@pytest.mark.parametrize("setting", STORE_SETTINGS)
def test_ac_016_the_command_ends_at_step_5_and_names_every_missing_setting(
    setting, run_command, repository_root
):
    """AC-016: "The request and the config `baseline-001` pass steps 1 to 4 of FR-012, and
    the command ends at step 5"; "When the connection string of the store is missing too, it
    is named as well." data-model.md, "The steps before a run", step 5: one line per missing
    setting; contracts/cli.md: the lines `run:` and `config:` are printed once steps 1 to 4
    hold, and nothing of a later step is printed."""
    result = run_command(COMMAND, env=STORE_SETTINGS[setting], timeout=60)
    assert result.exit_code == 0, result.stdout + result.stderr

    expected = [KEY_REASON] if store_is_named(setting) else [STORE_REASON, KEY_REASON]
    assert sorted(result.reasons) == sorted(expected), (
        'data-model.md, "The steps before a run", step 5: one line per missing setting, '
        f"`the environment variable <NAME> is not set`; expected {expected}, "
        f"got {result.reasons}"
    )

    before_the_reasons = [line for line in result.lines if not line.startswith("reason: ")][:-1]
    assert len(before_the_reasons) == 2, (
        'contracts/cli.md, "`run make`": the lines `run:` and `config:`, the reason and the '
        f"verdict; got {result.lines}"
    )
    assert re.fullmatch(r"run: \d{8}T\d{6}Z-baseline", before_the_reasons[0]), (
        f"the first line names the run; got {before_the_reasons[0]!r}"
    )
    assert before_the_reasons[1] == "config: baseline-001", (
        "FR-002: the config of the baseline is `baseline-001`; steps 3 and 4 hold for "
        f"`evals/configs/baseline-001.json`; got {before_the_reasons[1]!r}"
    )
    assert result.lines[-1 - len(expected) : -1] == [
        line for line in result.lines if line.startswith("reason: ")
    ], "the reason lines stand together, before the verdict line"
    for start in ("stand-ins:", "question set:", "questions:", "index:", "audit outcome:"):
        assert not [line for line in result.lines if line.startswith(start)], (
            f"the command ends at step 5: no line `{start} ...` of a later step; got {result.lines}"
        )
