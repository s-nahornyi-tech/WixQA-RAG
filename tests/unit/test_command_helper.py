"""The helper `run_command` of tests/conftest.py does what the acceptance tests rely on (T014).

Covers:

- spec.md, "Assumptions": a command line is typed in a POSIX shell at the repository root, in
  the project's Python environment; the helper passes the line on unchanged;
- research.md, section 4: the workflows read the verdict lines of the commands from the
  output that pytest captured for each test, so the helper prints the command line and the
  standard output of the command to the standard output of the test;
- contracts/cli.md, "Settings", and FR-017: the settings reach a command from the
  environment, a test can change or remove one for a single command, and the helper never
  prints the value of one.

- specs/003-end-to-end-skeleton/contracts/cli.md, "Exit codes" and "Verdict lines", and
  spec 3's spec.md, "Assumptions" (tasks.md of spec 3, T012): `run make` has the verdict lines
  `run make: done`, `run make: stopped`, `run make: refused` and `run make: not carried out`,
  and the exit code 3 for a run that stopped at its budget. The helper knows them: a block of
  a chained command line ends at `run make: stopped`, and the exit code 3 is passed on.

These tests run shell commands only and use no code of the package, so they pass before any
implementation exists. The values of the settings below are invented; none is a credential.
All documents named here are in specs/001-corpus-and-audit/ unless spec 3 is named.
"""

import sys
from pathlib import Path

import pytest

INVENTED_KEY = "invented-key-value-that-is-never-printed-52c8e0"
INVENTED_STORE = "postgresql://store-user@store.invalid:5432/value-that-is-never-printed"

# Prints whether the command received the key, without printing the key.
KEY_IS_SET = 'test -n "${OPENAI_API_KEY:-}" && echo "key: set" || echo "key: not set"'


def test_a_command_is_typed_at_the_repository_root(run_command, repository_root):
    """spec.md, "Assumptions": commands are typed at the repository root."""
    result = run_command("pwd -P && test -f dataset.json && test -f pyproject.toml")

    assert result.exit_code == 0
    assert Path(result.last_line) == repository_root.resolve()


def test_a_command_line_goes_unchanged_through_a_posix_shell(run_command):
    """spec.md, "Acceptance Checks": the checks chain commands with `&&`; the chain stops at
    the first command that fails, and its exit code is the exit code of the line."""
    result = run_command("echo first && sh -c 'exit 2' && echo never")

    assert result.exit_code == 2
    assert result.lines == ["first"]


def test_standard_output_and_standard_error_are_returned_apart(run_command):
    """contracts/cli.md, "Output", rule 1: result lines go to standard output and progress
    messages to standard error; the checks read standard output."""
    result = run_command("echo 'articles: 5' && echo 'reading the corpus' >&2")

    assert result.stdout == "articles: 5\n"
    assert result.stderr == "reading the corpus\n"


def test_the_last_line_of_standard_output_is_at_hand(run_command):
    """contracts/cli.md, "Output", rule 3: the last line of standard output is the verdict."""
    result = run_command("echo 'dataset: example' && echo 'dataset check: passed'")

    assert result.last_line == "dataset check: passed"
    assert run_command("true").last_line == ""


def test_python_in_a_command_line_is_the_interpreter_of_the_test_run(run_command):
    """spec.md, "Assumptions": commands run in the project's Python environment, the one that
    runs the tests and has the package installed."""
    result = run_command('python -c "import sys, wixqa_rag; print(sys.prefix)"')

    assert result.exit_code == 0, result.stderr
    assert result.last_line == sys.prefix


def test_the_command_line_and_its_output_are_printed_for_the_report(run_command, capsys):
    """research.md, section 4: a workflow step reads the verdict lines from the output that
    pytest captured for a test. A verdict line stays a whole line of that output."""
    run_command("echo 'missing from index: 0' && echo 'audit: passed'")

    printed = capsys.readouterr().out.splitlines()
    assert printed[0] == "$ echo 'missing from index: 0' && echo 'audit: passed'"
    assert "missing from index: 0" in printed
    assert "audit: passed" in printed
    assert printed[-1] == "[exit code 0]"


def test_the_standard_error_of_a_command_is_printed_apart(run_command, capsys):
    """A message on standard error, such as the reason why Python could not start the
    program, is shown with the test, apart from the standard output of the command."""
    run_command("echo 'audit: not carried out' && echo 'no such module' >&2 && exit 2")

    captured = capsys.readouterr()
    assert "audit: not carried out" in captured.out.splitlines()
    assert "[exit code 2]" in captured.out.splitlines()
    assert "no such module" not in captured.out.splitlines()
    assert captured.err.splitlines() == ["no such module"]


def test_the_environment_of_the_test_run_reaches_the_command(run_command, monkeypatch):
    """contracts/cli.md, "Settings": a command reads its settings from the environment; the
    helper passes the environment of the test run on."""
    monkeypatch.setenv("OPENAI_API_KEY", INVENTED_KEY)
    monkeypatch.setenv("WIXQA_HELPER_MARK", "passed on")

    assert run_command(KEY_IS_SET).last_line == "key: set"
    assert run_command('echo "$WIXQA_HELPER_MARK"').last_line == "passed on"


def test_a_setting_can_be_removed_for_a_single_command(run_command, monkeypatch):
    """A test of a missing setting removes it for one command; the next command has it again."""
    monkeypatch.setenv("OPENAI_API_KEY", INVENTED_KEY)

    assert run_command(KEY_IS_SET, env={"OPENAI_API_KEY": None}).last_line == "key: not set"
    assert run_command(KEY_IS_SET).last_line == "key: set"


def test_a_setting_can_be_set_for_a_single_command(run_command, monkeypatch):
    """A test sets or replaces a setting for one command; the next command does not see it."""
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    assert run_command(KEY_IS_SET, env={"OPENAI_API_KEY": INVENTED_KEY}).last_line == "key: set"
    assert run_command(KEY_IS_SET).last_line == "key: not set"


def test_a_command_line_can_remove_a_setting_itself(run_command, monkeypatch):
    """spec.md, AC-014: the check writes `env -u OPENAI_API_KEY ...`; the line works as written."""
    monkeypatch.setenv("OPENAI_API_KEY", INVENTED_KEY)

    result = run_command(f"env -u OPENAI_API_KEY sh -c '{KEY_IS_SET}'")

    assert result.exit_code == 0
    assert result.last_line == "key: not set"


def test_the_value_of_the_provider_key_is_never_printed_or_returned(
    run_command, monkeypatch, capsys
):
    """FR-017: no credential appears in the output of a command. When a command prints the
    key all the same, the helper keeps the value out of the output of the test and out of the
    text it returns, and names the setting in `settings_printed`."""
    monkeypatch.setenv("OPENAI_API_KEY", INVENTED_KEY)

    result = run_command('echo "key=$OPENAI_API_KEY" && echo "$OPENAI_API_KEY" >&2')

    captured = capsys.readouterr()
    for text in (captured.out, captured.err, result.stdout, result.stderr, result.command):
        assert INVENTED_KEY not in text
    assert result.stdout == "key=<value of OPENAI_API_KEY>\n"
    assert result.settings_printed == ("OPENAI_API_KEY",)


def test_a_value_set_for_a_single_command_is_hidden_as_well(run_command, monkeypatch, capsys):
    """contracts/cli.md, "Settings": no command prints the value of a setting. The helper
    hides `DATABASE_URL` like the key, also when the value was set for one command only."""
    monkeypatch.delenv("DATABASE_URL", raising=False)

    result = run_command('echo "store: $DATABASE_URL"', env={"DATABASE_URL": INVENTED_STORE})

    assert INVENTED_STORE not in capsys.readouterr().out
    assert result.stdout == "store: <value of DATABASE_URL>\n"
    assert result.settings_printed == ("DATABASE_URL",)


def test_a_command_that_prints_no_setting_names_none(run_command, monkeypatch):
    """The counterpart of the two tests above: `settings_printed` is empty for a command that
    keeps the values to itself, which is what a test of FR-017 expects."""
    monkeypatch.setenv("OPENAI_API_KEY", INVENTED_KEY)
    monkeypatch.setenv("DATABASE_URL", INVENTED_STORE)

    result = run_command(KEY_IS_SET)

    assert result.stdout == "key: set\n"
    assert result.settings_printed == ()


def test_a_command_can_be_typed_in_a_temporary_repository_root(run_command, temporary_root):
    """research.md, section 4: a test never leaves a file in the checkout. A command that
    writes below the current directory is typed in a temporary repository root."""
    result = run_command(
        "pwd -P && test -f dataset.json && echo written > note.txt", cwd=temporary_root
    )

    assert result.exit_code == 0
    assert Path(result.lines[0]) == temporary_root.resolve()
    assert (temporary_root / "note.txt").read_text(encoding="utf-8") == "written\n"


# --- The verdict lines of `run make` (spec 3, contracts/cli.md, "Verdict lines"; T012) --------

# The last lines of a run that stopped at its budget, as spec 3's contracts/cli.md prints
# them for the command of AC-017, and the lines of the registry check that follows it.
STOPPED_RUN = (
    "questions asked: 3",
    "questions not asked: 5",
    "budget_usd: 0.01200000",
    "spent_usd: 0.00400000",
    "record check: passed",
    "reason: the run stopped at its budget of 0.01200000 before hxa-004: 0.00400000 spent, "
    "and one question can cost 0.00900000",
    "run make: stopped",
)
REGISTRY_CHECK = ("runs: 1", "failed runs: 0", "incomplete runs: 1", "run check: passed")


def printing(lines: tuple[str, ...]) -> str:
    """A shell command that prints the lines, each as a line of its own."""
    return "printf '%s\\n' " + " ".join(f"'{line}'" for line in lines)


def test_a_block_ends_at_run_make_stopped(run_command):
    """Spec 3, tasks.md, T012: "a block ends at `run make: stopped`". AC-017 chains a run
    that stops at its budget with a check of the registry; the lines of the run and the lines
    of the check are two blocks, and the first ends with the verdict line of the run."""
    command = (
        f"{{ {printing(STOPPED_RUN)}; (exit 3); test $? -eq 3; }} && {printing(REGISTRY_CHECK)}"
    )
    result = run_command(command)

    assert result.exit_code == 0
    assert result.blocks() == [list(STOPPED_RUN), list(REGISTRY_CHECK)]
    assert result.blocks()[0][-1] == "run make: stopped"
    assert result.last_line == "run check: passed"


@pytest.mark.parametrize(
    "verdict",
    ["run make: done", "run make: stopped", "run make: refused", "run make: not carried out"],
)
def test_every_verdict_line_of_run_make_ends_a_block(run_command, verdict):
    """Spec 3, contracts/cli.md, "Verdict lines": the four verdict lines of `run make`."""
    result = run_command(f"echo 'run: 20261201T093000Z-harness' && echo '{verdict}' && echo next")

    assert result.blocks() == [["run: 20261201T093000Z-harness", verdict], ["next"]]


@pytest.mark.parametrize(
    "line",
    [
        "run make: passed",
        "run make: failed",
        "run check: stopped",
        "run report: stopped",
        "index build: stopped",
        "record check: passed",
        "reason: the run stopped at its budget",
        "run make: stopped at its budget",
        "  run make: stopped",
    ],
)
def test_a_line_that_is_no_verdict_line_of_run_make_does_not_end_a_block(run_command, line):
    """Spec 3, contracts/cli.md, "Verdict lines" and "Exit codes": `stopped` belongs to
    `run make` only, "no other command gets a new exit code", and `run make` is no check: it
    has neither `passed` nor `failed`. The result line `record check: passed` of `run make`
    is not a verdict line, and a verdict line is the whole line."""
    result = run_command(f"echo '{line}' && echo 'run make: done'")

    assert result.blocks() == [[line, "run make: done"]]


def test_the_exit_code_3_of_a_stopped_run_is_passed_on(run_command):
    """Spec 3, contracts/cli.md, "Exit codes": 3 means that the run stopped at its budget and
    the record of an incomplete run was written. The helper returns the code as it is, and
    the reason of the run that stopped is at hand."""
    result = run_command(f"{printing(STOPPED_RUN)}; exit 3")

    assert result.exit_code == 3
    assert result.last_line == "run make: stopped"
    assert result.reasons == [STOPPED_RUN[-2][len("reason: ") :]]


def test_the_test_of_the_exit_code_3_works_as_the_spec_writes_it(run_command):
    """Spec 3, AC-017 and AC-021: `{ <run make>; test $? -eq 3; } && <next command>`. The
    next command runs when the run ended with 3, and does not run after another code."""
    after_3 = run_command("{ sh -c 'exit 3'; test $? -eq 3; } && echo next")
    after_2 = run_command("{ sh -c 'exit 2'; test $? -eq 3; } && echo next")

    assert (after_3.exit_code, after_3.lines) == (0, ["next"])
    assert (after_2.exit_code, after_2.lines) == (1, [])
