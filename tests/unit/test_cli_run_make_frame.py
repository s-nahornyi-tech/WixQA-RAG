"""The frame of `run make` and of `index build --stand-in` on the command line (task T013).

Covers, before the pipeline exists:

- contracts/cli.md, "`run make`": the group `run` has the command `make`, with the required
  options `--config FILE`, `--set V` and `--name NAME` and the options `--budget-usd X`,
  `--stand-in DIR`, `--data-dir DIR`, `--sets-dir DIR` and `--runs-dir DIR`;
- contracts/cli.md, "`index build`: the option `--stand-in`": `index build` takes
  `--stand-in STAND_IN_DIR`;
- contracts/cli.md, "Exit codes" and "Verdict lines", and contracts/pipeline.md,
  "`wixqa_rag.cli`: additions": `EXIT_CODES` gains `"stopped": 3`, so the verdict line
  `run make: stopped` ends with exit code 3, and no other verdict gets a new exit code;
- contracts/cli.md, "General rules" and "`run make`", with spec 1's contracts/cli.md,
  "Output", rule 7: "An unknown option, a missing required option and a value that is
  missing are wrong arguments": a `reason:` line, the verdict `run make: not carried out`
  and exit code 2;
- contracts/pipeline.md, "`wixqa_rag.cli`: additions": both are "carried out through
  `carry_out`", so each typed where no `dataset.json` exists is not carried out, with the
  reason that names the file.

What these tests do not cover: what `run make` and a build with stand-ins do once their
arguments are right. Until Phase 4 both end as not carried out (tasks.md, T015); the steps
before a run, the name of the wrong form and the budget that is not a number above 0 (step 1
of data-model.md, "The steps before a run") are tested with the pipeline (T058).

No test here reaches a store or a provider: a command line with wrong arguments ends before
its command starts, and the two commands that are typed with sound arguments are typed in an
empty temporary directory, where no command starts. The documents named here are in
specs/003-end-to-end-skeleton/ unless spec 1 is named.
"""

import pytest

from wixqa_rag import cli

# contracts/cli.md, "`run make`": the three required options, with a value each.
REQUIRED = {
    "--config": "tests/data/configs/harness.json",
    "--set": "harness",
    "--name": "harness",
}
# The same table: the options that may be left out, with a value each.
OPTIONAL = {
    "--budget-usd": "0.5",
    "--stand-in": "tests/data/stand-in",
    "--data-dir": "tests/data/harness",
    "--sets-dir": "tests/data/sets",
    "--runs-dir": "data/runs",
}
NO_SETTINGS = {"DATABASE_URL": None, "OPENAI_API_KEY": None}


def required_arguments(without: str | None = None) -> list[str]:
    """The three required options of `run make` with their values, or all but one."""
    return [
        word for option, value in REQUIRED.items() if option != without for word in (option, value)
    ]


def parsed(arguments: list[str]):
    """What the parser of the command line makes of the arguments: the parsed arguments and
    the words it does not know. A command line that the parser ends, because it names no
    command or lacks a required option, fails the test with what the parser printed."""
    try:
        return cli.build_parser().parse_known_args(arguments)
    except SystemExit as stopped:
        pytest.fail(
            f"the command line does not accept `{' '.join(arguments)}`: the parser ended it "
            f"with exit code {stopped.code}"
        )


def assert_wrong_arguments(result, name: str) -> None:
    """Spec 1's contracts/cli.md, "Output", rule 7: a `reason:` line, the verdict
    `not carried out` of the command as the last line, and exit code 2."""
    assert result.exit_code == 2, (
        f"`{result.command}` ended with {result.exit_code}. Standard output:\n{result.stdout}"
    )
    assert result.last_line == f"{name}: not carried out", (
        f"standard output of `{result.command}`:\n{result.stdout}\nstandard error:\n{result.stderr}"
    )
    assert result.reasons and all(result.reasons), "a `reason:` line gives the reason"
    assert not any(
        line.endswith((": done", ": stopped", ": passed", ": failed", ": refused"))
        for line in result.lines
    )
    assert result.settings_printed == ()


# --- `run make` is a command of the group `run`, with the options of the contract --------------


def test_the_group_run_has_the_command_make(capsys):
    """contracts/pipeline.md, "`wixqa_rag.cli`: additions": "The command `make` joins the
    group `run`". The parser takes the command with its three required options and finds no
    word that it does not know."""
    _, unknown = parsed(["run", "make", *required_arguments()])

    assert unknown == []
    assert capsys.readouterr().out == "", "parsing prints no line to standard output"


@pytest.mark.parametrize("option", OPTIONAL)
def test_run_make_takes_an_option_of_the_contract(option):
    """contracts/cli.md, "`run make`": `[--budget-usd X] [--stand-in DIR] [--data-dir DIR]
    [--sets-dir DIR] [--runs-dir DIR]`, each with one value."""
    _, unknown = parsed(["run", "make", *required_arguments(), option, OPTIONAL[option]])

    assert unknown == [], f"`run make` does not know {option}"


def test_run_make_takes_all_its_options_together_in_any_order():
    """contracts/cli.md, "`run make`": the eight options of the synopsis in one command
    line, here the optional ones first."""
    optional = [word for option, value in OPTIONAL.items() for word in (option, value)]
    _, unknown = parsed(["run", "make", *optional, *required_arguments()])

    assert unknown == []


def test_run_make_without_arguments_ends_with_its_own_verdict(run_command):
    """Spec 1's contracts/cli.md, "Output", rule 7: `run make` names a command, so the
    command line gets the verdict of that command and not the usage message of the group
    `run`, which is what a word that is no command of the group gets."""
    result = run_command("python -m wixqa_rag run make", env=NO_SETTINGS)

    assert_wrong_arguments(result, "run make")


# --- Wrong arguments of `run make` ----------------------------------------------------------------


def typed(arguments: list[str]) -> str:
    return " ".join(["python -m wixqa_rag run make", *arguments])


def test_an_unknown_option_of_run_make_is_not_carried_out(run_command):
    """tasks.md, T013, and contracts/cli.md, "`run make`": "an unknown option of `run make`
    ... end[s] with a `reason:` line, `run make: not carried out` and exit code 2"."""
    result = run_command(typed([*required_arguments(), "--no-such-option"]), env=NO_SETTINGS)

    assert_wrong_arguments(result, "run make")


@pytest.mark.parametrize("option", REQUIRED)
def test_a_missing_required_option_of_run_make_is_not_carried_out(run_command, option):
    """tasks.md, T013, and contracts/cli.md, "`run make`": `--config`, `--set` and `--name`
    are required; without one of them the command line has wrong arguments."""
    result = run_command(typed(required_arguments(without=option)), env=NO_SETTINGS)

    assert_wrong_arguments(result, "run make")


@pytest.mark.parametrize("option", [*REQUIRED, *OPTIONAL])
def test_an_option_of_run_make_without_its_value_is_not_carried_out(run_command, option):
    """contracts/cli.md, "`run make`": "a value that is missing" is a wrong argument, for
    each of the eight options. The option stands last, so that nothing follows it."""
    result = run_command(typed([*required_arguments(without=option), option]), env=NO_SETTINGS)

    assert_wrong_arguments(result, "run make")


@pytest.mark.parametrize(
    "more",
    [
        ["unexpected-argument"],
        ["--run", "20261101T100000Z-example-a"],
        ["--per-question"],
        ["--index", "harness"],
        ["--json", "result.json"],
    ],
    ids=[
        "an argument too many",
        "--run, which belongs to run report and run check",
        "--per-question, which belongs to run report",
        "--index: the index is named by the config",
        "--json, which belongs to index audit",
    ],
)
def test_an_argument_that_run_make_does_not_take_is_not_carried_out(run_command, more):
    """contracts/cli.md, "`run make`": the synopsis lists every option; spec 1's rule 7
    counts "an argument too many" among the wrong arguments. The index of a run is the one
    of its config (data-model.md, "Pipeline config", `index`), not an option."""
    result = run_command(typed([*required_arguments(), *more]), env=NO_SETTINGS)

    assert_wrong_arguments(result, "run make")


def test_wrong_arguments_of_run_make_leave_no_run_directory(run_command, tmp_path):
    """contracts/cli.md, "`run make`": "After exit code 2 the runs directory holds what it
    held before." A command line with wrong arguments does not even create the directory."""
    runs_dir = tmp_path / "runs"
    result = run_command(
        typed([*required_arguments(), "--runs-dir", str(runs_dir), "--no-such-option"]),
        env=NO_SETTINGS,
    )

    assert_wrong_arguments(result, "run make")
    assert not runs_dir.exists()


def test_the_main_function_returns_2_for_wrong_arguments_of_run_make(capsys):
    """contracts/cli.md, "Exit codes": 2 for a command that was not carried out. `cli.main`
    returns the code and prints the reason and the verdict to standard output."""
    try:
        exit_code = cli.main(["run", "make", *required_arguments(), "--no-such-option"])
    except SystemExit as stopped:
        pytest.fail(
            "the command line does not know `run make`: the parser ended it with exit code "
            f"{stopped.code} and no verdict line"
        )

    lines = capsys.readouterr().out.splitlines()
    assert exit_code == 2
    assert lines[-1] == "run make: not carried out"
    assert [line for line in lines[:-1] if line.startswith("reason: ")]


# --- `index build --stand-in` -------------------------------------------------------------


def test_index_build_has_the_option_stand_in():
    """contracts/cli.md, "`index build`: the option `--stand-in`": `index build --index ID
    --data-dir DIR --stand-in STAND_IN_DIR`. The parser knows the option with its value."""
    _, unknown = parsed(
        [
            "index",
            "build",
            "--index",
            "harness",
            "--data-dir",
            "tests/data/harness",
            "--stand-in",
            "tests/data/stand-in",
        ]
    )

    assert unknown == [], "`index build` does not know --stand-in"


def test_index_build_takes_stand_in_without_a_data_directory_as_arguments():
    """AC-015: `index build --index harness --stand-in tests/data/stand-in` is refused by the
    command, with the reason that stand-ins are not used with the pinned dataset. So the
    command line without `--data-dir` is not one of wrong arguments: the parser takes it."""
    _, unknown = parsed(
        ["index", "build", "--index", "harness", "--stand-in", "tests/data/stand-in"]
    )

    assert unknown == []


def test_stand_in_of_index_build_needs_its_value(run_command):
    """Spec 1's contracts/cli.md, "Output", rule 7: an option without its value is a wrong
    argument. `--stand-in` is an option of `index build` that takes a directory; without the
    directory the reason is that the value is missing, not that the option is unknown."""
    _, unknown = parsed(
        ["index", "build", "--index", "harness", "--stand-in", "tests/data/stand-in"]
    )
    assert unknown == [], "`index build` does not know --stand-in"

    result = run_command(
        "python -m wixqa_rag index build --index harness --data-dir tests/data/harness --stand-in",
        env=NO_SETTINGS,
    )

    assert_wrong_arguments(result, "index build")


def test_an_audit_has_no_option_stand_in(run_command):
    """contracts/cli.md: `--stand-in` is an option of `run make` and of `index build`; the
    audit embeds nothing and has none. Stated together with the option of `index build`, so
    that the option is not added to the whole group `index`."""
    _, unknown = parsed(
        ["index", "build", "--index", "harness", "--stand-in", "tests/data/stand-in"]
    )
    assert unknown == [], "`index build` does not know --stand-in"

    result = run_command(
        "python -m wixqa_rag index audit --index harness --data-dir tests/data/harness "
        "--stand-in tests/data/stand-in",
        env=NO_SETTINGS,
    )

    assert_wrong_arguments(result, "audit")


# --- The exit code 3 and the verdict word `stopped` ----------------------------------------------


def test_the_exit_code_of_stopped_is_3():
    """tasks.md, T013: "`cli.EXIT_CODES["stopped"]` is 3" (contracts/pipeline.md,
    "`wixqa_rag.cli`: additions"; contracts/cli.md, "Exit codes")."""
    assert cli.EXIT_CODES.get("stopped") == 3


def test_no_other_verdict_gets_a_new_exit_code():
    """contracts/cli.md, "Exit codes", and spec 2's contracts/cli.md as edited: "no other
    command gets a new exit code". The table of exit codes is that of specs 1 and 2 with
    `stopped` added, and 3 is the code of `stopped` alone."""
    assert cli.EXIT_CODES == {
        "done": 0,
        "passed": 0,
        "failed": 1,
        "refused": 2,
        "not carried out": 2,
        "stopped": 3,
    }


def test_the_verdict_line_of_a_stopped_run_ends_with_exit_code_3(capsys):
    """contracts/cli.md, "Verdict lines": `run make: stopped` with exit code 3. `cli.verdict`
    prints the verdict line and returns the exit code of its outcome."""
    try:
        exit_code = cli.verdict("run make", "stopped")
    except KeyError:
        pytest.fail("the command line does not know the verdict `stopped`")

    assert exit_code == 3
    assert capsys.readouterr().out == "run make: stopped\n"


@pytest.mark.parametrize(
    ("outcome", "exit_code"), [("done", 0), ("refused", 2), ("not carried out", 2)]
)
def test_the_other_verdict_lines_of_run_make_keep_their_exit_codes(capsys, outcome, exit_code):
    """contracts/cli.md, "Verdict lines": `run make: done` with exit code 0, `run make:
    refused` and `run make: not carried out` with 2: by the exit code alone a program tells
    a complete run (0), an incomplete one (3) and no record (2) apart (FR-029)."""
    assert cli.EXIT_CODES.get("stopped") == 3, "the exit code of `stopped` is not known yet"

    assert cli.verdict("run make", outcome) == exit_code
    assert capsys.readouterr().out == f"run make: {outcome}\n"


# --- Both commands are carried out through `carry_out` ------------------------------------


@pytest.fixture
def empty_directory(tmp_path):
    """A directory without `dataset.json`: no command starts there (spec 1's contracts/
    cli.md, "Where a command is typed"), so nothing is read, reached or written."""
    directory = tmp_path / "not-a-repository-root"
    directory.mkdir()
    return directory


def test_run_make_typed_where_no_dataset_json_exists_is_not_carried_out(
    run_command, empty_directory
):
    """contracts/pipeline.md, "`wixqa_rag.cli`: additions": `run make` is "carried out
    through `carry_out`", which does not start a command where `dataset.json` is absent:
    a `reason:` line that names the file, `run make: not carried out` and exit code 2."""
    result = run_command(typed(required_arguments()), cwd=empty_directory, env=NO_SETTINGS)

    assert_wrong_arguments(result, "run make")
    assert any("dataset.json" in reason for reason in result.reasons), result.reasons
    assert list(empty_directory.iterdir()) == [], "the command left a file behind"


def test_a_build_with_stand_ins_typed_where_no_dataset_json_exists_is_not_carried_out(
    run_command, empty_directory
):
    """The same for `index build --stand-in`: the option is an argument of the command, so
    the command line reaches `carry_out`, and the reason is the missing `dataset.json`, not
    an argument that the command does not know."""
    result = run_command(
        "python -m wixqa_rag index build --index harness --data-dir tests/data/harness "
        "--stand-in tests/data/stand-in",
        cwd=empty_directory,
        env=NO_SETTINGS,
    )

    assert_wrong_arguments(result, "index build")
    assert any("dataset.json" in reason for reason in result.reasons), result.reasons
    assert list(empty_directory.iterdir()) == [], "the command left a file behind"
