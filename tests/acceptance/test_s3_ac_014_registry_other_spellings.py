"""The study's registry under another spelling of its path (review finding B1 of spec 3):
the command of AC-014, and a run of the study from a changed checkout, with `--runs-dir`
naming `evals/runs` in three other ways.

Covers:

- spec.md, FR-025: "a run written to `evals/runs/` [is] refused when stand-ins are named";
  FR-014: "A run that is written to the study's registry `evals/runs/` MUST be refused when
  the code differs from that commit"; FR-012, steps 2 and 6;
- data-model.md, "The steps before a run": "Step 2 is decided on the runs directory as it
  was given: `evals/runs` is the registry of the study when `--runs-dir` is absent or names
  that directory", with the reasons `a run with stand-ins is not written to evals/runs` and
  `the code differs from its commit <hash>`.

**Reading.** "names that directory" is read as: the path given, typed at the root of the
checkout, leads to the directory `evals/runs` of that checkout, whatever its spelling. The
three spellings are an absolute path, `"$PWD/evals/runs"`; a path through `..`,
`evals/../evals/runs`; and a symbolic link to it, `data/study-runs` (under `data/`, which Git
ignores, so the link is no change of the checkout).

**Where the commands are typed.** The code as it is today writes into the directory that
these spellings name (review finding B1). So each command is typed in a scratch clone of the
repository in a temporary folder, never in the checkout: the clone is the repository root
for the command, and its `evals/runs` is the registry that it would write into. The test
asserts that the clone's `evals/runs/` and the checkout's `evals/` hold what they held. The
package is the one of the test run.

**Settings.** The connection string names a closed port, so that a command that is not
refused cannot reach a store. The run of the study needs a provider key to pass step 5 and
reach step 6: it gets an invented value that is not a key, as tests/unit/test_making_steps.py
does. No provider can be called: the store is reached at step 9, before any model call, and
it does not answer. The helper `run_command` never prints the value.

The test needs neither the store, the provider nor the dataset host and carries no marker.
"""

import subprocess

import pytest

NO_STORE = "postgresql://postgres@127.0.0.1:9/wixqa"
INVENTED_KEY = "sk-invented-key-that-is-never-sent-4b8d1e"

SPELLINGS = {
    "an absolute path": '"$PWD/evals/runs"',
    "a path through ..": "evals/../evals/runs",
    "a symbolic link": "data/study-runs",
}

STAND_INS = (
    "env -u OPENAI_API_KEY python -m wixqa_rag run make --config"
    " tests/data/configs/harness.json --data-dir tests/data/harness --sets-dir tests/data/sets"
    " --set harness --stand-in tests/data/stand-in --runs-dir {runs_dir} --name harness"
)
STAND_INS_REASON = "a run with stand-ins is not written to evals/runs"
OTHER_DATA_REASON = "a run on other data than the pinned dataset is not written to evals/runs"

OF_THE_STUDY = (
    "python -m wixqa_rag run make --config tests/data/configs/harness.json --set harness"
    " --runs-dir {runs_dir} --name changed"
)


def files_below(folder):
    return {
        file.relative_to(folder).as_posix(): file.read_bytes()
        for file in sorted(folder.rglob("*"))
        if file.is_file() or file.is_symlink()
    }


def git(folder, *arguments) -> str:
    done = subprocess.run(
        ["git", *arguments], cwd=folder, capture_output=True, text=True, check=True
    )
    return done.stdout.strip()


@pytest.fixture
def clone(tmp_path, repository_root):
    """A scratch clone of the repository, with the symbolic link `data/study-runs` to its
    `evals/runs`. The checkout's `evals/` is compared before and after the test."""
    folder = tmp_path / "checkout"
    git(tmp_path, "clone", "--quiet", "--no-hardlinks", str(repository_root), str(folder))
    (folder / "data").mkdir(exist_ok=True)
    (folder / "data" / "study-runs").symlink_to("../evals/runs", target_is_directory=True)
    assert git(folder, "status", "--porcelain") == "", "the clone is its commit"
    evals_of_the_checkout = files_below(repository_root / "evals")
    yield folder
    assert files_below(repository_root / "evals") == evals_of_the_checkout, (
        "nothing under `evals/` of the checkout changes"
    )


@pytest.mark.parametrize("spelling", SPELLINGS)
def test_a_run_with_stand_ins_is_refused_for_the_study_registry_under_any_spelling(
    spelling, clone, run_command
):
    """FR-025 and step 2: the command of AC-014 with `--runs-dir` naming `evals/runs` in
    another spelling is refused with the reason about the stand-ins, and nothing is written
    to the registry."""
    before = files_below(clone / "evals" / "runs")

    result = run_command(
        STAND_INS.format(runs_dir=SPELLINGS[spelling]),
        env={"DATABASE_URL": NO_STORE},
        cwd=clone,
        timeout=60,
    )

    assert result.last_line == "run make: refused", (
        f"FR-025: `--runs-dir {SPELLINGS[spelling]}` names the study's registry; the run is "
        f"refused. Exit code {result.exit_code}, output:\n{result.stdout}"
    )
    assert result.exit_code == 2
    assert STAND_INS_REASON in result.reasons, (
        f"the reason of step 2 is `{STAND_INS_REASON}`; got {result.reasons}"
    )
    assert set(result.reasons) <= {STAND_INS_REASON, OTHER_DATA_REASON}
    assert files_below(clone / "evals" / "runs") == before, (
        "no file is written to the study's registry"
    )
    assert result.settings_printed == ()


@pytest.mark.parametrize("spelling", SPELLINGS)
def test_a_run_from_a_changed_checkout_is_refused_for_the_study_registry_under_any_spelling(
    spelling, clone, run_command
):
    """FR-014 and step 6: a run written to the study's registry, from a checkout with a
    changed tracked file, is refused with `the code differs from its commit <hash>`, under
    every spelling of `--runs-dir`; nothing is written to the registry."""
    commit = git(clone, "rev-parse", "HEAD")
    with (clone / "README.md").open("a", encoding="utf-8") as readme:
        readme.write("\nA line that is not in the commit.\n")
    assert git(clone, "status", "--porcelain") != "", "the clone differs from its commit"
    before = files_below(clone / "evals" / "runs")

    result = run_command(
        OF_THE_STUDY.format(runs_dir=SPELLINGS[spelling]),
        env={"DATABASE_URL": NO_STORE, "OPENAI_API_KEY": INVENTED_KEY},
        cwd=clone,
        timeout=60,
    )

    assert result.last_line == "run make: refused", (
        f"FR-014: `--runs-dir {SPELLINGS[spelling]}` names the study's registry, and the "
        f"code differs from its commit. Exit code {result.exit_code}, output:\n{result.stdout}"
    )
    assert result.exit_code == 2
    assert result.reasons == [f"the code differs from its commit {commit}"], (
        f"the reason of step 6; got {result.reasons}"
    )
    assert files_below(clone / "evals" / "runs") == before, (
        "no file is written to the study's registry"
    )
    assert result.settings_printed == ()
