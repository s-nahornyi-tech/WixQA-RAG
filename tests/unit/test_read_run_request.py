"""The gate of a paid run: `.github/scripts/read-run-request.sh` (finding S3 of the code
review of the pull request of specs/004-exp-more-passages).

Covers specs/004-exp-more-passages/contracts/workflow.md and data-model.md, "The request file
`runs.json`", as the header of the script states them:

- `run:baseline` gives the fixed request of spec 3 (`evals/configs/baseline-001.json`, the
  name `baseline`, no baseline, the artifact `baseline-run`) and reads no file;
- `run:<name>` gives the entry `<name>` of `specs/<branch>/runs.json`: its config
  `evals/configs/<config>.json` and, with `"baseline": true`, the run that the line
  `- Baseline run:` of `PROJECT.md` names; the artifact `run-<name>`;
- anything else is refused: exit code 1, an `::error` line that names the label, and no
  output written.

The script runs as the workflow runs it: `bash`, from the root of a checkout, with `LABEL`,
`BRANCH` and `GITHUB_OUTPUT` in its environment. Each test makes a temporary Git checkout with
stand-in files written here (a `PROJECT.md` with one baseline line, a request file and two
configs whose content does not matter to the script), so no file of the repository is read
but the script itself. It needs `bash`, `jq`, `grep` and `sed`, as the runner has them; no
network, no key.
"""

import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / ".github" / "scripts" / "read-run-request.sh"
BRANCH = "004-exp-more-passages"
BASELINE = "20261129T223523Z-baseline"
BASELINE_LINE = f"- Baseline run: `{BASELINE}`, accepted by the owner on 2026-11-30."
REQUESTS = {
    "runs": [
        {"name": "baseline-repeat", "config": "baseline-001", "baseline": False},
        {"name": "exp-k10", "config": "exp-k10", "baseline": True},
    ]
}
FIXED = {
    "config": "evals/configs/baseline-001.json",
    "name": "baseline",
    "baseline": "",
    "artifact": "baseline-run",
}

pytestmark = pytest.mark.skipif(
    shutil.which("bash") is None or shutil.which("jq") is None,
    reason="the script needs bash and jq",
)


class Checkout:
    """A temporary Git checkout in which the script is typed."""

    def __init__(self, root: Path) -> None:
        self.root = root
        self.output = root.parent / "github-output"
        environment = {"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_SYSTEM": os.devnull}
        subprocess.run(
            ["git", "init", "--quiet"],
            cwd=root,
            env={**os.environ, **environment},
            check=True,
            capture_output=True,
        )

    def write(self, path: str, text: str) -> None:
        file = self.root / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(text, encoding="utf-8")

    def stand_ins(self, requests: object = REQUESTS, project: str | None = None) -> None:
        """`PROJECT.md`, `specs/<branch>/runs.json` and the two configs."""
        self.write("PROJECT.md", project if project is not None else f"# P\n\n{BASELINE_LINE}\n")
        text = requests if isinstance(requests, str) else json.dumps(requests, indent=2) + "\n"
        self.write(f"specs/{BRANCH}/runs.json", text)
        for name in ("baseline-001", "exp-k10"):
            self.write(f"evals/configs/{name}.json", '{"name": "' + name + '"}\n')

    def run(self, label: str, branch: str = BRANCH):
        self.output.write_text("", encoding="utf-8")
        environment = {
            key: value
            for key, value in os.environ.items()
            if key not in ("DATABASE_URL", "OPENAI_API_KEY")
        } | {"LABEL": label, "BRANCH": branch, "GITHUB_OUTPUT": str(self.output)}
        done = subprocess.run(
            ["bash", str(SCRIPT)],
            cwd=self.root,
            env=environment,
            capture_output=True,
            text=True,
            check=False,
        )
        done.outputs = self.outputs()
        return done

    def outputs(self) -> dict[str, str]:
        lines = self.output.read_text(encoding="utf-8").splitlines()
        return dict(line.split("=", 1) for line in lines)


@pytest.fixture
def checkout(tmp_path) -> Checkout:
    root = tmp_path / "checkout"
    root.mkdir()
    return Checkout(root)


def assert_refused(done, label: str) -> None:
    assert done.returncode == 1, f"refused with exit code 1; got {done.returncode}: {done.stdout}"
    assert done.outputs == {}, f"a refusal writes no output; got {done.outputs}"
    errors = [line for line in done.stdout.splitlines() if line.startswith("::error")]
    assert errors and all(f"The label {label} " in line for line in errors), (
        f"an `::error` line names the label {label!r}; got {done.stdout!r}"
    )


# --- Accepted ------------------------------------------------------------------------------------


def test_run_baseline_gives_the_fixed_request_and_reads_no_file(checkout):
    """`run:baseline` in a checkout that holds no `PROJECT.md`, no request file and no config,
    on a branch of any name: the fixed request of spec 3."""
    done = checkout.run("run:baseline", branch="main")
    assert done.returncode == 0, done.stdout + done.stderr
    assert done.outputs == FIXED


def test_run_baseline_ignores_a_request_file(checkout):
    """The fixed request is the same when a request file and a `PROJECT.md` exist."""
    checkout.stand_ins()
    done = checkout.run("run:baseline")
    assert done.returncode == 0, done.stdout + done.stderr
    assert done.outputs == FIXED


def test_a_listed_name_that_names_the_baseline_gives_its_config_and_the_baseline(checkout):
    checkout.stand_ins()
    done = checkout.run("run:exp-k10")
    assert done.returncode == 0, done.stdout + done.stderr
    assert done.outputs == {
        "config": "evals/configs/exp-k10.json",
        "name": "exp-k10",
        "baseline": BASELINE,
        "artifact": "run-exp-k10",
    }


def test_a_listed_name_that_names_no_baseline_gives_its_config_alone(checkout):
    checkout.stand_ins()
    done = checkout.run("run:baseline-repeat")
    assert done.returncode == 0, done.stdout + done.stderr
    assert done.outputs == {
        "config": "evals/configs/baseline-001.json",
        "name": "baseline-repeat",
        "baseline": "",
        "artifact": "run-baseline-repeat",
    }


def test_a_name_of_40_characters_is_a_name(checkout):
    """Spec 2's data-model.md: a name of a run has at most 40 characters."""
    name = "a" * 40
    checkout.stand_ins({"runs": [{"name": name, "config": "exp-k10", "baseline": False}]})
    done = checkout.run(f"run:{name}")
    assert done.returncode == 0, done.stdout + done.stderr
    assert done.outputs["name"] == name


# --- Refused -------------------------------------------------------------------------------------


def test_a_name_that_is_not_listed_is_refused(checkout):
    checkout.stand_ins()
    assert_refused(checkout.run("run:other"), "run:other")


@pytest.mark.parametrize(
    "label",
    [
        "run:Exp-k10",
        "run:exp-k10 ",
        "run:..",
        "run:../exp-k10",
        "run:" + "a" * 41,
        "run:",
        "exp-k10",
    ],
    ids=["capitals", "trailing-space", "dots", "path", "41-characters", "empty", "no-prefix"],
)
def test_a_label_whose_name_is_not_of_the_form_of_a_name_is_refused(checkout, label):
    checkout.stand_ins()
    assert_refused(checkout.run(label), label)


def test_the_branch_main_is_refused(checkout):
    checkout.stand_ins()
    assert_refused(checkout.run("run:exp-k10", branch="main"), "run:exp-k10")


def test_a_branch_without_a_request_file_is_refused(checkout):
    checkout.stand_ins()
    assert_refused(checkout.run("run:exp-k10", branch="005-other"), "run:exp-k10")


@pytest.mark.parametrize(
    "requests",
    [
        {"runs": [{"name": "exp-k10", "config": "exp-k10", "baseline": True, "budget": 2}]},
        {"runs": REQUESTS["runs"], "set": "held-out-001"},
        {"runs": [REQUESTS["runs"][1], REQUESTS["runs"][1]]},
        {"runs": [{"name": "exp-k10", "config": "exp-k10", "baseline": "true"}]},
        {"runs": [{"name": "exp-k10", "config": "exp-k10"}]},
        "not json {",
        [],
    ],
    ids=[
        "extra-field",
        "extra-top-field",
        "duplicate",
        "baseline-not-boolean",
        "missing-field",
        "not-json",
        "not-an-object",
    ],
)
def test_a_request_file_not_of_its_form_is_refused(checkout, requests):
    checkout.stand_ins(requests)
    assert_refused(checkout.run("run:exp-k10"), "run:exp-k10")


@pytest.mark.parametrize("config", ["../../x", "exp-k10.json", "Exp-k10", ""])
def test_a_config_that_is_not_a_name_of_a_config_is_refused(checkout, config):
    checkout.stand_ins({"runs": [{"name": "exp-k10", "config": config, "baseline": False}]})
    checkout.write("x.json", "{}\n")
    assert_refused(checkout.run("run:exp-k10"), "run:exp-k10")


def test_a_config_file_that_does_not_exist_is_refused(checkout):
    checkout.stand_ins({"runs": [{"name": "exp-k20", "config": "exp-k20", "baseline": False}]})
    assert_refused(checkout.run("run:exp-k20"), "run:exp-k20")


@pytest.mark.parametrize(
    "project",
    [
        f"# P\n\n{BASELINE_LINE}\n{BASELINE_LINE}\n",
        "# P\n\nno line\n",
        f"# P\n\n- Baseline run: `{BASELINE}`, accepted by the owner.\n",
        "# P\n\n- Baseline run: `not a run`, accepted by the owner on 2026-11-30.\n",
    ],
    ids=["two-lines", "no-line", "no-day", "not-a-run-identifier"],
)
def test_a_baseline_line_not_of_its_form_is_refused(checkout, project):
    checkout.stand_ins(project=project)
    assert_refused(checkout.run("run:exp-k10"), "run:exp-k10")


def test_a_bad_baseline_line_does_not_matter_to_an_entry_without_a_baseline(checkout):
    """`PROJECT.md` is read only for an entry with `"baseline": true`."""
    checkout.stand_ins(project="# P\n\nno line\n")
    done = checkout.run("run:baseline-repeat")
    assert done.returncode == 0, done.stdout + done.stderr
