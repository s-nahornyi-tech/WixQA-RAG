"""The two kinds of request that spec 009 adds to `.github/scripts/read-run-request.sh` (task
T052 of specs/009-judge-and-calibration/tasks.md), in the manner of
tests/unit/test_read_run_request.py.

Covers specs/009-judge-and-calibration/contracts/workflow.md, "The request file and
`read-run-request.sh`":

- kind `calibration`: exactly the fields `kind`, `name`, `question_set`, `size`, `seed`;
  `name` and `question_set` of the form of a name, `size` an even whole number from 2, `seed` a
  whole number from 0; the outputs `kind=calibration`, `name`, `question_set`, `size`, `seed`
  and `artifact=calibration-<name>`;
- kind `judging`: exactly the fields `kind`, `name`, `judge_config`; `judge_config` of the form
  of a name and `evals/judges/<judge_config>.json` exists; the outputs `kind=judging`, `name`,
  `judge_config=evals/judges/<judge_config>.json` and `artifact=judging-<name>`;
  `evals/baseline.json` names exactly one current baseline (until 2026-12-04: `PROJECT.md` has
  exactly one line `- Baseline run:` of spec 3's form; issue #37) and `PROJECT.md` has exactly
  one line `- Calibration set:` of the form of AC-016;
- "Any other field, or a value of the wrong form, fails the step before anything is installed,
  with an error that names the label, as for the existing kinds": exit code 1, an `::error`
  line naming the label, and no output written;
- the kinds `run` and `depth` and `run:baseline` give what they gave, also next to entries of
  the new kinds, and the request file of this feature (contracts/records.md,
  "`specs/009-judge-and-calibration/runs.json`") gives both of its entries.
- (task T081; contracts/workflow.md, "The free build needs no key") the notice of the kind
  `calibration` is titled `calibration set`, of the kind `judging` `judging`, and those of the
  kinds `run` and `depth` keep `paid run`; a refusal is titled `run label: not made`, since the
  kind is not known yet.

The script runs as the workflow runs it: `bash`, from the root of a temporary Git checkout,
with `LABEL`, `BRANCH` and `GITHUB_OUTPUT` in its environment; no network, no key.

What fails before the DevOps agent's task T054: the script does not know the kinds
`calibration` and `judging`, so their request files do not have its form.
"""

import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / ".github" / "scripts" / "read-run-request.sh"
FEATURE_REQUESTS = ROOT / "specs" / "009-judge-and-calibration" / "runs.json"
BRANCH = "009-judge-and-calibration"
BASELINE = "20261129T223523Z-baseline"
BASELINE_FILE = (
    json.dumps({"baselines": [{"run": BASELINE, "accepted": "2026-11-30", "replaced": None}]})
    + "\n"
)
CALIBRATION_LINE = (
    "- Calibration set: `calibration-001`, built on 2026-12-01 from `golden-001`, 100 questions,"
    " seed 20261130."
)
PROJECT = f"# P\n\n### Decided\n\n{CALIBRATION_LINE}\n\n### Open\n"

CALIBRATION = {
    "kind": "calibration",
    "name": "calibration-001",
    "question_set": "golden-001",
    "size": 100,
    "seed": 20261130,
}
JUDGING = {"kind": "judging", "name": "judge-001", "judge_config": "judge-001"}
RUN = {"name": "exp-k10", "config": "exp-k10", "baseline": True}
DEPTH = {"name": "depth", "kind": "depth"}

CALIBRATION_OUTPUTS = {
    "kind": "calibration",
    "name": "calibration-001",
    "question_set": "golden-001",
    "size": "100",
    "seed": "20261130",
    "artifact": "calibration-calibration-001",
}
JUDGING_OUTPUTS = {
    "kind": "judging",
    "name": "judge-001",
    "judge_config": "evals/judges/judge-001.json",
    "artifact": "judging-judge-001",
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
        self, entries: list, project: str = PROJECT, baselines: str | None = BASELINE_FILE
    ) -> None:
        """`PROJECT.md`, `evals/baseline.json` (none when `baselines` is None),
        `specs/<branch>/runs.json`, a judge config and a run config."""
        self.write("PROJECT.md", project)
        if baselines is not None:
            self.write("evals/baseline.json", baselines)
        else:
            (self.root / "evals" / "baseline.json").unlink(missing_ok=True)
        self.write(f"specs/{BRANCH}/runs.json", json.dumps({"runs": entries}, indent=2) + "\n")
        self.write("evals/judges/judge-001.json", '{"name": "judge-001"}\n')
        self.write("evals/configs/exp-k10.json", '{"name": "exp-k10"}\n')

    def run(self, label: str):
        self.output.write_text("", encoding="utf-8")
        environment = {
            key: value
            for key, value in os.environ.items()
            if key not in ("DATABASE_URL", "OPENAI_API_KEY")
        } | {"LABEL": label, "BRANCH": BRANCH, "GITHUB_OUTPUT": str(self.output)}
        done = subprocess.run(
            ["bash", str(SCRIPT)],
            cwd=self.root,
            env=environment,
            capture_output=True,
            text=True,
            check=False,
        )
        lines = self.output.read_text(encoding="utf-8").splitlines()
        done.outputs = dict(line.split("=", 1) for line in lines)
        return done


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


def accepted(checkout: Checkout, entries: list, label: str) -> None:
    """The sound request file gives the outputs of its entry: so that a refusal that follows
    is a refusal of the change, and not of a kind the script does not know."""
    checkout.stand_ins(entries)
    done = checkout.run(label)
    assert done.returncode == 0, f"the sound entry of {label} is read: {done.stdout}"


# --- The kind calibration ------------------------------------------------------------------------


def test_a_calibration_entry_gives_its_outputs(checkout):
    checkout.stand_ins([CALIBRATION, JUDGING])
    done = checkout.run("run:calibration-001")
    assert done.returncode == 0, done.stdout + done.stderr
    assert done.outputs == CALIBRATION_OUTPUTS


def test_a_calibration_entry_needs_no_project_line_and_no_judge_config(checkout):
    """The build is free and judges nothing: its entry is read without `- Calibration set:`,
    which T065 adds only after the build."""
    checkout.stand_ins([CALIBRATION], project="# P\n", baselines=None)
    (checkout.root / "evals" / "judges" / "judge-001.json").unlink()
    done = checkout.run("run:calibration-001")
    assert done.returncode == 0, done.stdout + done.stderr
    assert done.outputs == CALIBRATION_OUTPUTS


@pytest.mark.parametrize(
    "entry",
    [
        {k: v for k, v in CALIBRATION.items() if k != "seed"},
        {k: v for k, v in CALIBRATION.items() if k != "size"},
        {k: v for k, v in CALIBRATION.items() if k != "question_set"},
        CALIBRATION | {"config": "baseline-001"},
        CALIBRATION | {"baseline": False},
        CALIBRATION | {"size": 99},
        CALIBRATION | {"size": 0},
        CALIBRATION | {"size": "100"},
        CALIBRATION | {"size": 100.5},
        CALIBRATION | {"seed": -1},
        CALIBRATION | {"seed": "20261130"},
        CALIBRATION | {"question_set": "Golden_001"},
    ],
    ids=[
        "no-seed",
        "no-size",
        "no-question-set",
        "with-config",
        "with-baseline",
        "odd-size",
        "size-0",
        "size-text",
        "size-fraction",
        "negative-seed",
        "seed-text",
        "question-set-not-a-name",
    ],
)
def test_a_calibration_entry_not_of_its_form_is_refused(checkout, entry):
    """The sound entry gives its outputs; the same file with this entry is refused."""
    accepted(checkout, [CALIBRATION, JUDGING], "run:calibration-001")
    checkout.stand_ins([entry, JUDGING])
    assert_refused(checkout.run("run:calibration-001"), "run:calibration-001")


# --- The kind judging ----------------------------------------------------------------------------


def test_a_judging_entry_gives_its_outputs(checkout):
    checkout.stand_ins([CALIBRATION, JUDGING])
    done = checkout.run("run:judge-001")
    assert done.returncode == 0, done.stdout + done.stderr
    assert done.outputs == JUDGING_OUTPUTS


@pytest.mark.parametrize(
    "entry",
    [
        {k: v for k, v in JUDGING.items() if k != "judge_config"},
        JUDGING | {"config": "judge-001"},
        JUDGING | {"baseline": True},
        JUDGING | {"budget": 2.0},
        JUDGING | {"judge_config": "Judge_001"},
        JUDGING | {"judge_config": "evals/judges/judge-001.json"},
        JUDGING | {"judge_config": "judge-002"},
    ],
    ids=[
        "no-judge-config",
        "with-config",
        "with-baseline",
        "with-budget",
        "config-not-a-name",
        "config-a-path",
        "config-that-does-not-exist",
    ],
)
def test_a_judging_entry_not_of_its_form_is_refused(checkout, entry):
    """The sound entry gives its outputs; the same file with this entry is refused."""
    accepted(checkout, [CALIBRATION, JUDGING], "run:judge-001")
    checkout.stand_ins([CALIBRATION, entry])
    assert_refused(checkout.run("run:judge-001"), "run:judge-001")


TWO_CURRENT = (
    json.dumps(
        {
            "baselines": [
                {"run": BASELINE, "accepted": "2026-11-30", "replaced": None},
                {
                    "run": "20261203T154719Z-baseline-k10",
                    "accepted": "2026-12-03",
                    "replaced": None,
                },
            ]
        }
    )
    + "\n"
)


@pytest.mark.parametrize(
    ("project", "baselines"),
    [
        ("# P\n", BASELINE_FILE),
        (f"# P\n\n{CALIBRATION_LINE}\n{CALIBRATION_LINE}\n", BASELINE_FILE),
        ("# P\n\n- Calibration set: calibration-001, without backticks.\n", BASELINE_FILE),
        (PROJECT, None),
        (PROJECT, TWO_CURRENT),
    ],
    ids=[
        "no-calibration-line",
        "two-calibration-lines",
        "calibration-line-not-of-its-form",
        "no-baseline-file",
        "two-current-baselines",
    ],
)
def test_a_judging_needs_one_current_baseline_and_one_calibration_line(
    checkout, project, baselines
):
    """contracts/workflow.md: for the kind `judging`, one current baseline (since 2026-12-04 in
    `evals/baseline.json`, before in the line `- Baseline run:` of `PROJECT.md`) and exactly one
    line `- Calibration set:` of the form of AC-016; tasks.md, T052: "a `PROJECT.md` without
    exactly one line `- Calibration set:` for a judging fail[s] with an error naming the
    label"."""
    accepted(checkout, [CALIBRATION, JUDGING], "run:judge-001")
    checkout.stand_ins([CALIBRATION, JUDGING], project=project, baselines=baselines)
    assert_refused(checkout.run("run:judge-001"), "run:judge-001")


def test_names_stay_distinct(checkout):
    """contracts/workflow.md: "The names of all entries stay distinct and none is
    `baseline`"."""
    accepted(checkout, [CALIBRATION, JUDGING], "run:calibration-001")
    checkout.stand_ins([CALIBRATION, JUDGING | {"name": "calibration-001"}])
    assert_refused(checkout.run("run:calibration-001"), "run:calibration-001")


# --- The kinds of before -------------------------------------------------------------------------


def test_run_and_depth_entries_give_what_they_gave_next_to_the_new_kinds(checkout):
    """contracts/workflow.md, "What stays as it is": `run:<name>` of kind `run` or `depth`
    do byte for byte what they did."""
    checkout.stand_ins([RUN, DEPTH, CALIBRATION, JUDGING])
    done = checkout.run("run:exp-k10")
    assert done.returncode == 0, done.stdout + done.stderr
    assert done.outputs == {
        "config": "evals/configs/exp-k10.json",
        "name": "exp-k10",
        "baseline": BASELINE,
        "artifact": "run-exp-k10",
    }
    done = checkout.run("run:depth")
    assert done.returncode == 0, done.stdout + done.stderr
    assert done.outputs == {"kind": "depth", "name": "depth", "artifact": "depth-depth"}
    done = checkout.run("run:baseline")
    assert done.outputs == {
        "config": "evals/configs/baseline-001.json",
        "name": "baseline",
        "baseline": "",
        "artifact": "baseline-run",
    }


def test_the_request_file_of_this_feature_gives_both_entries(checkout):
    """contracts/records.md, "`specs/009-judge-and-calibration/runs.json`", as it is in the
    branch: both entries are read."""
    checkout.write("PROJECT.md", PROJECT)
    checkout.write("evals/baseline.json", BASELINE_FILE)
    checkout.write(f"specs/{BRANCH}/runs.json", FEATURE_REQUESTS.read_text(encoding="utf-8"))
    checkout.write("evals/judges/judge-001.json", '{"name": "judge-001"}\n')
    done = checkout.run("run:calibration-001")
    assert done.returncode == 0, done.stdout + done.stderr
    assert done.outputs == CALIBRATION_OUTPUTS
    done = checkout.run("run:judge-001")
    assert done.returncode == 0, done.stdout + done.stderr
    assert done.outputs == JUDGING_OUTPUTS


# --- The titles of the annotations (task T081) ----------------------------------------------------


def notices(done) -> list[str]:
    return [line for line in done.stdout.splitlines() if line.startswith("::notice")]


@pytest.mark.parametrize(
    ("label", "title"),
    [
        ("run:calibration-001", "calibration set"),
        ("run:judge-001", "judging"),
        ("run:exp-k10", "paid run"),
        ("run:depth", "paid run"),
    ],
)
def test_the_notice_of_each_kind_has_its_title(checkout, label, title):
    """contracts/workflow.md, "The free build needs no key": "`read-run-request.sh` titles (...)
    its notice for the kind `calibration` `calibration set` and for the kind `judging`
    `judging`; its other notices keep `paid run`"."""
    checkout.stand_ins([RUN, DEPTH, CALIBRATION, JUDGING])
    done = checkout.run(label)
    assert done.returncode == 0, done.stdout + done.stderr
    found = notices(done)
    assert len(found) == 1, done.stdout
    assert found[0].startswith(f"::notice title={title}::"), found[0]


@pytest.mark.parametrize(
    ("entries", "label"),
    [
        ([CALIBRATION | {"size": 99}, JUDGING], "run:calibration-001"),
        ([CALIBRATION, JUDGING | {"budget": 2.0}], "run:judge-001"),
        ([CALIBRATION, JUDGING], "run:absent"),
    ],
    ids=["calibration", "judging", "no-entry"],
)
def test_a_refusal_is_titled_run_label_not_made(checkout, entries, label):
    """ "`read-run-request.sh` titles its refusals `run label: not made`", because the kind is
    not known yet when a request is refused."""
    checkout.stand_ins(entries)
    done = checkout.run(label)
    assert_refused(done, label)
    errors = [line for line in done.stdout.splitlines() if line.startswith("::error")]
    assert all(line.startswith("::error title=run label: not made::") for line in errors), errors
