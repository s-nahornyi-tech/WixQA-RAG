"""The switch `--allow-new-depth-record` of `.github/scripts/check-worktree.sh` (spec 006,
contracts/workflow.md, "Making and recording a depth check": the files committed are the three
files of one new `evals/diagnostics/<id>/`; tasks.md, T003).

Covers, as the header of the script states it:

- with `--allow-new-depth-record`, the files `depth.json`, `places.jsonl` and `summary.json` of
  one new directory `evals/diagnostics/<id>/` may appear, `<id>` of the form of a run
  identifier: exit code 0;
- still reported, exit code 1: another file in that directory, files of two such directories,
  a directory whose name is not a run identifier, a new file in a directory that Git already
  tracks, and the three files when only `--allow-new-run-record` is given;
- a switch that the script does not know: exit code 2.

The script runs as the workflow runs it, `bash` from the root of a checkout. Each test makes a
temporary Git checkout with one tracked file; no file of the repository is read but the
script. It needs `bash` and `git`; no network, no key.
"""

import os
import shutil
import subprocess
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / ".github" / "scripts" / "check-worktree.sh"
DEPTH_ID = "20261205T094000Z-depth"
FILES = ("depth.json", "places.jsonl", "summary.json")

pytestmark = pytest.mark.skipif(shutil.which("bash") is None, reason="the script needs bash")

GIT_ENVIRONMENT = {
    "GIT_CONFIG_GLOBAL": os.devnull,
    "GIT_CONFIG_SYSTEM": os.devnull,
    "GIT_AUTHOR_NAME": "Unit tests",
    "GIT_AUTHOR_EMAIL": "unit-tests@example.invalid",
    "GIT_COMMITTER_NAME": "Unit tests",
    "GIT_COMMITTER_EMAIL": "unit-tests@example.invalid",
}


class Checkout:
    def __init__(self, root: Path) -> None:
        self.root = root
        self.git("init", "--quiet")
        self.write("README.md", "A checkout of the test.\n")
        self.git("add", "README.md")
        self.git("commit", "--quiet", "--no-gpg-sign", "--message", "start")

    def git(self, *arguments: str) -> None:
        environment = {
            key: value for key, value in os.environ.items() if not key.startswith("GIT_")
        } | GIT_ENVIRONMENT
        subprocess.run(
            ["git", *arguments], cwd=self.root, env=environment, check=True, capture_output=True
        )

    def write(self, path: str, text: str = "{}\n") -> None:
        file = self.root / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(text, encoding="utf-8")

    def depth_record(self, identifier: str = DEPTH_ID, files=FILES) -> None:
        for name in files:
            self.write(f"evals/diagnostics/{identifier}/{name}")

    def run(self, *switches: str):
        environment = {
            key: value for key, value in os.environ.items() if not key.startswith("GIT_")
        } | GIT_ENVIRONMENT
        return subprocess.run(
            ["bash", str(SCRIPT), *switches],
            cwd=self.root,
            env=environment,
            capture_output=True,
            text=True,
            check=False,
        )


@pytest.fixture
def checkout(tmp_path) -> Checkout:
    root = tmp_path / "checkout"
    root.mkdir()
    return Checkout(root)


def test_the_three_files_of_one_new_depth_record_are_allowed(checkout):
    checkout.depth_record()
    done = checkout.run("--allow-new-depth-record")
    assert done.returncode == 0, done.stdout + done.stderr
    assert f"evals/diagnostics/{DEPTH_ID}/" in done.stdout


def test_nothing_new_passes_with_the_switch(checkout):
    done = checkout.run("--allow-new-depth-record")
    assert done.returncode == 0, done.stdout + done.stderr


def test_an_extra_file_in_the_directory_is_reported(checkout):
    checkout.depth_record()
    checkout.write(f"evals/diagnostics/{DEPTH_ID}/notes.txt", "x\n")
    done = checkout.run("--allow-new-depth-record")
    assert done.returncode == 1, done.stdout
    assert f"evals/diagnostics/{DEPTH_ID}/notes.txt" in done.stdout


def test_two_new_directories_are_reported(checkout):
    checkout.depth_record()
    checkout.depth_record("20261205T094500Z-depth-again")
    done = checkout.run("--allow-new-depth-record")
    assert done.returncode == 1, done.stdout
    assert DEPTH_ID in done.stdout and "20261205T094500Z-depth-again" in done.stdout


@pytest.mark.parametrize(
    "identifier",
    ["depth", "20261205T094000Z-Depth", "20261205T0940Z-depth", "20261205T094000Z-" + "d" * 41],
    ids=["no-time", "capital", "short-time", "name-of-41-characters"],
)
def test_a_directory_that_is_not_named_by_a_run_identifier_is_reported(checkout, identifier):
    checkout.depth_record(identifier)
    done = checkout.run("--allow-new-depth-record")
    assert done.returncode == 1, done.stdout


def test_a_new_file_in_a_tracked_directory_is_reported(checkout):
    checkout.depth_record(files=("depth.json",))
    checkout.git("add", "evals")
    checkout.git("commit", "--quiet", "--no-gpg-sign", "--message", "a record")
    checkout.depth_record(files=("places.jsonl", "summary.json"))
    done = checkout.run("--allow-new-depth-record")
    assert done.returncode == 1, done.stdout


def test_a_changed_file_of_a_tracked_depth_record_is_reported(checkout):
    checkout.depth_record()
    checkout.git("add", "evals")
    checkout.git("commit", "--quiet", "--no-gpg-sign", "--message", "a record")
    checkout.write(f"evals/diagnostics/{DEPTH_ID}/summary.json", '{"changed": true}\n')
    done = checkout.run("--allow-new-depth-record")
    assert done.returncode == 1, done.stdout


def test_the_switch_of_a_run_record_alone_does_not_allow_a_depth_record(checkout):
    checkout.depth_record()
    done = checkout.run("--allow-new-run-record")
    assert done.returncode == 1, done.stdout


def test_the_three_files_are_reported_without_a_switch(checkout):
    checkout.depth_record()
    done = checkout.run()
    assert done.returncode == 1, done.stdout


def test_depth_files_under_evals_runs_are_not_a_depth_record(checkout):
    for name in FILES:
        checkout.write(f"evals/runs/{DEPTH_ID}/{name}")
    done = checkout.run("--allow-new-depth-record")
    assert done.returncode == 1, done.stdout


def test_a_wrong_switch_exits_with_2(checkout):
    done = checkout.run("--allow-new-depth-records")
    assert done.returncode == 2
    assert "usage" in done.stderr
