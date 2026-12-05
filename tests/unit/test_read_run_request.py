"""The gate of a paid run: `.github/scripts/read-run-request.sh` (finding S3 of the code
review of the pull request of specs/004-exp-more-passages).

Covers specs/004-exp-more-passages/contracts/workflow.md and data-model.md, "The request file
`runs.json`", as the header of the script states them:

- `run:baseline` gives the fixed request of spec 3 (`evals/configs/baseline-001.json`, the
  name `baseline`, no baseline, the artifact `baseline-run`) and reads no file;
- `run:<name>` gives the entry `<name>` of `specs/<branch>/runs.json`: its config
  `evals/configs/<config>.json` and, with `"baseline": true`, the current baseline of
  `evals/baseline.json` (until 2026-12-04 the run that the line `- Baseline run:` of
  `PROJECT.md` named; issue #37); the artifact `run-<name>`;
- anything else is refused: exit code 1, an `::error` line that names the label, and no
  output written.

The script runs as the workflow runs it: `bash`, from the root of a checkout, with `LABEL`,
`BRANCH` and `GITHUB_OUTPUT` in its environment. Each test makes a temporary Git checkout with
stand-in files written here (a `PROJECT.md` with no baseline line, an `evals/baseline.json`
with one current baseline, a request file and two configs whose content does not matter to
the script), so no file of the repository is read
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


def baseline_file(*entries: tuple[str, str, str | None]) -> str:
    """The text of an `evals/baseline.json` with the entries (run, accepted, replaced)."""
    items = [{"run": run, "accepted": day, "replaced": end} for run, day, end in entries]
    return json.dumps({"baselines": items}, indent=2) + "\n"


BASELINE_FILE = baseline_file((BASELINE, "2026-11-30", None))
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

    def stand_ins(
        self,
        requests: object = REQUESTS,
        project: str | None = None,
        baselines: str | None = BASELINE_FILE,
    ) -> None:
        """`PROJECT.md`, `evals/baseline.json` (none when `baselines` is None),
        `specs/<branch>/runs.json` and the two configs."""
        self.write("PROJECT.md", project if project is not None else "# P\n")
        if baselines is not None:
            self.write("evals/baseline.json", baselines)
        else:
            (self.root / "evals" / "baseline.json").unlink(missing_ok=True)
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
    "baselines",
    [
        None,
        "not JSON\n",
        '{"baselines": []}\n',
        baseline_file((BASELINE, "2026-11-30", "2026-12-03")),
        baseline_file((BASELINE, "2026-11-30", None), ("20261203T154719Z-k10", "2026-12-03", None)),
        baseline_file((BASELINE, "2026-11-30", None), ("20261203T154719Z-k10", "2026-12-03", "x")),
        baseline_file(("not a run", "2026-11-30", None)),
    ],
    ids=[
        "no-file",
        "not-json",
        "no-entry",
        "no-current",
        "two-current",
        "current-not-last",
        "not-a-run-identifier",
    ],
)
def test_a_baseline_file_without_one_current_baseline_is_refused(checkout, baselines):
    checkout.stand_ins(baselines=baselines)
    done = checkout.run("run:exp-k10")
    assert_refused(done, "run:exp-k10")
    assert "evals/baseline.json" in done.stdout, done.stdout


def test_the_baseline_line_of_project_md_is_not_read(checkout):
    """The baseline comes from `evals/baseline.json`, whatever `PROJECT.md` says (issue #37)."""
    checkout.stand_ins(
        project="# P\n\n- Baseline run: `20261203T154719Z-other`, accepted by the owner on "
        "2026-12-03.\n"
    )
    done = checkout.run("run:exp-k10")
    assert done.returncode == 0, done.stdout + done.stderr
    assert done.outputs["baseline"] == BASELINE


def test_a_missing_baseline_file_does_not_matter_to_an_entry_without_a_baseline(checkout):
    """`evals/baseline.json` is read only for an entry with `"baseline": true`."""
    checkout.stand_ins(baselines=None)
    done = checkout.run("run:baseline-repeat")
    assert done.returncode == 0, done.stdout + done.stderr


# --- Spec 006: the kind `depth` (specs/006-exp-hybrid-search/contracts/workflow.md) -------------
#
# Covers spec 006's contracts/workflow.md, "Labels" and "The first step: reading the request",
# and data-model.md, "The request file `runs.json`, kind `depth`": an entry may say `kind`,
# `run` (the default, spec 004's entry) or `depth`; an entry of kind `depth` has a `name` and no
# `config` and no `baseline`, and its label gives the outputs `kind`, `name` and `artifact`
# `depth-<name>`; an entry of kind `depth` with a `config` or a `baseline`, or of an unknown
# kind, fails before anything is installed, with an error that names the label. The outputs of
# an entry of kind `run` are those of spec 004, without a `kind`.

DEPTH = {"name": "depth", "kind": "depth"}
DEPTH_OUTPUTS = {"kind": "depth", "name": "depth", "artifact": "depth-depth"}
EXP_K10_OUTPUTS = {
    "config": "evals/configs/exp-k10.json",
    "name": "exp-k10",
    "baseline": BASELINE,
    "artifact": "run-exp-k10",
}


def requests_only(checkout: Checkout, requests: object, project: str = "# P\n\nno line\n"):
    """A request file and a `PROJECT.md` without a baseline line of the form, and no config."""
    checkout.write("PROJECT.md", project)
    text = requests if isinstance(requests, str) else json.dumps(requests, indent=2) + "\n"
    checkout.write(f"specs/{BRANCH}/runs.json", text)


def test_a_depth_entry_gives_its_kind_its_name_and_its_artifact(checkout):
    """contracts/workflow.md: `run:<name>` of an entry of kind `depth` gives exactly `kind`,
    `name` and `artifact` `depth-<name>`; no config, no baseline. It needs no config file, and
    `evals/baseline.json` is not read for it."""
    requests_only(checkout, {"runs": [DEPTH]})
    done = checkout.run("run:depth")
    assert done.returncode == 0, done.stdout + done.stderr
    assert done.outputs == DEPTH_OUTPUTS


def test_a_depth_entry_next_to_run_entries_gives_its_outputs(checkout):
    """The request file of spec 006 (contracts/records.md, "`runs.json`"): a depth entry and
    a run entry."""
    checkout.stand_ins({"runs": [DEPTH, *REQUESTS["runs"]]})
    done = checkout.run("run:depth")
    assert done.returncode == 0, done.stdout + done.stderr
    assert done.outputs == DEPTH_OUTPUTS


def test_an_entry_of_kind_run_gives_the_outputs_of_the_same_entry_without_kind(checkout):
    """data-model.md: `"run"` is the default; an entry that says it gives exactly the four
    outputs of spec 004, and no `kind`."""
    checkout.stand_ins(
        {"runs": [{"name": "exp-k10", "kind": "run", "config": "exp-k10", "baseline": True}]}
    )
    with_kind = checkout.run("run:exp-k10")
    checkout.stand_ins({"runs": [{"name": "exp-k10", "config": "exp-k10", "baseline": True}]})
    without_kind = checkout.run("run:exp-k10")
    assert with_kind.returncode == without_kind.returncode == 0, with_kind.stdout
    assert with_kind.outputs == without_kind.outputs == EXP_K10_OUTPUTS
    assert "kind" not in with_kind.outputs


def test_a_depth_entry_with_a_name_of_40_characters(checkout):
    name = "d" * 40
    requests_only(checkout, {"runs": [{"name": name, "kind": "depth"}]})
    done = checkout.run(f"run:{name}")
    assert done.returncode == 0, done.stdout + done.stderr
    assert done.outputs == {"kind": "depth", "name": name, "artifact": f"depth-{name}"}


def test_run_baseline_gives_the_fixed_request_when_the_file_holds_depth_entries(checkout):
    checkout.stand_ins({"runs": [DEPTH, *REQUESTS["runs"]]})
    done = checkout.run("run:baseline")
    assert done.returncode == 0, done.stdout + done.stderr
    assert done.outputs == FIXED


@pytest.mark.parametrize(
    "entry",
    [
        {"name": "depth", "kind": "depth", "config": "exp-k10"},
        {"name": "depth", "kind": "depth", "baseline": False},
        {"name": "depth", "kind": "depth", "config": "exp-k10", "baseline": True},
        {"name": "depth", "kind": "other"},
        {"name": "depth", "kind": "Depth"},
        {"name": "depth", "kind": ""},
        {"name": "depth", "kind": None},
        {"name": "depth", "kind": 1},
        {"name": "depth", "kind": "run"},
        {"name": "depth", "kind": "other", "config": "exp-k10", "baseline": True},
    ],
    ids=[
        "depth-with-config",
        "depth-with-baseline",
        "depth-with-both",
        "kind-other",
        "kind-capital",
        "kind-empty",
        "kind-null",
        "kind-number",
        "run-without-config-and-baseline",
        "unknown-kind-with-config-and-baseline",
    ],
)
def test_an_entry_not_of_the_form_of_its_kind_is_refused(checkout, entry):
    """contracts/workflow.md: "An entry of kind `depth` with a `config` or a `baseline`
    field, or of an unknown kind, fails the step"."""
    checkout.stand_ins({"runs": [entry]})
    assert_refused(checkout.run("run:depth"), "run:depth")


def test_a_depth_entry_is_refused_when_another_entry_has_an_unknown_kind(checkout):
    """The form is that of the whole file: one entry of an unknown kind refuses every label
    but `run:baseline`."""
    checkout.stand_ins({"runs": [DEPTH, {"name": "other", "kind": "other"}]})
    assert_refused(checkout.run("run:depth"), "run:depth")


def test_a_depth_name_listed_twice_is_refused(checkout):
    checkout.stand_ins({"runs": [DEPTH, {"name": "depth", "kind": "depth"}]})
    assert_refused(checkout.run("run:depth"), "run:depth")


def test_a_depth_name_that_is_also_a_run_entry_is_refused(checkout):
    checkout.stand_ins({"runs": [DEPTH, {"name": "depth", "config": "exp-k10", "baseline": False}]})
    assert_refused(checkout.run("run:depth"), "run:depth")


def test_a_depth_entry_named_baseline_is_refused(checkout):
    """Spec 004's rule: no entry is named `baseline`; `run:baseline` stays the fixed request
    and the file is refused for every other label."""
    checkout.stand_ins({"runs": [{"name": "baseline", "kind": "depth"}, DEPTH]})
    assert_refused(checkout.run("run:depth"), "run:depth")
    done = checkout.run("run:baseline")
    assert done.returncode == 0 and done.outputs == FIXED
