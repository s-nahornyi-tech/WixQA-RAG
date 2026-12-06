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

Changed for issue #38 (the order of steps of a judging; the contract is the body of the issue,
"The request" and "Before anything is installed"): an entry of kind `judging` has exactly the
fields `kind`, `name`, `judge_config` and `run`, and may have `other_than_baseline`; the tests
of the new refusals R1, R2 and R3 are at the end of this file, and every stand-in checkout gets
the stand-in `evals/runs/<run>/run.json` that R1 asks for.
"""

import json
import os
import re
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
JUDGING = {"kind": "judging", "name": "judge-001", "judge_config": "judge-001", "run": BASELINE}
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
        self,
        entries: list,
        project: str = PROJECT,
        baselines: str | None = BASELINE_FILE,
        runs: tuple[str, ...] = (BASELINE,),
    ) -> None:
        """`PROJECT.md`, `evals/baseline.json` (none when `baselines` is None),
        `specs/<branch>/runs.json`, a judge config, a run config and, for each of `runs`, the
        stand-in `evals/runs/<run>/run.json` (issue #38, R1: the run of a judging has one)."""
        for run in runs:
            self.write(f"evals/runs/{run}/run.json", "{}\n")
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
    branch: both entries are read. Changed for issue #38: its judging entry names the run it
    judged, and that run is the current baseline of the stand-in `evals/baseline.json`."""
    checkout.write("PROJECT.md", PROJECT)
    checkout.write("evals/baseline.json", BASELINE_FILE)
    checkout.write(f"evals/runs/{BASELINE}/run.json", "{}\n")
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


# --- The order of steps of a judging (issue #38: R1, R2 and R3) ----------------------------------

K10 = "20261203T154719Z-baseline-k10"
REPLACED_BASELINES = (
    json.dumps(
        {
            "baselines": [
                {"run": BASELINE, "accepted": "2026-11-30", "replaced": "2026-12-03"},
                {"run": K10, "accepted": "2026-12-03", "replaced": None},
            ]
        }
    )
    + "\n"
)
FEATURE_010_REQUESTS = ROOT / "specs" / "010-baseline-k10-judged" / "runs.json"
BRANCH_010 = "010-baseline-k10-judged"


def error_lines(done) -> list[str]:
    return [line for line in done.stdout.splitlines() if line.startswith("::error")]


def refusal(done, label: str = "run:judge-001") -> str:
    """The refusal of the script in its usual way: exit code 1, no output written, one or more
    `::error title=run label: not made::` lines naming the label. Returns the error text."""
    assert_refused(done, label)
    errors = error_lines(done)
    assert all(line.startswith("::error title=run label: not made::") for line in errors), errors
    return "\n".join(errors)


def reason_of(text: str) -> str:
    """What the script says after its fixed opening and before its fixed closing."""
    body = re.sub(r"^.*starts no run: ", "", text, flags=re.DOTALL)
    return body.replace(" Nothing was installed or spent.", "")


def judging(**changes) -> dict:
    """The judging entry of the contract with the changes; a value `...` removes the field."""
    entry = JUDGING | changes
    return {key: value for key, value in entry.items() if value is not ...}


def test_a_judging_entry_of_the_contract_gives_today_s_outputs_and_notice(checkout):
    """Issue #38, "The request": the fields `kind`, `name`, `judge_config` and `run` are the
    entry; "the outputs stay as they are": `kind`, `name`, `judge_config` and `artifact`; the
    notice is still titled `judging`."""
    checkout.stand_ins([CALIBRATION, JUDGING])
    done = checkout.run("run:judge-001")
    assert done.returncode == 0, done.stdout + done.stderr
    assert done.outputs == JUDGING_OUTPUTS
    assert "run" not in done.outputs, "no new output: the workflow reads the run from the request"
    assert [n for n in notices(done) if n.startswith("::notice title=judging::")]


# R1 -----------------------------------------------------------------------------------------------


def test_r1_a_judging_without_run_is_refused(checkout):
    """R1: "`run` is missing". The reason names the field and the entry."""
    checkout.stand_ins([CALIBRATION, judging(run=...)])
    reason = reason_of(refusal(checkout.run("run:judge-001")))
    assert "judge-001" in reason and re.search(r"\brun\b", reason), (
        f"R1: the reason names the entry and its field run; got {reason!r}"
    )


@pytest.mark.parametrize(
    "value",
    [
        "baseline",
        "20261129T223523Z",
        "20261129T223523Z-Baseline",
        "20261129T223523-baseline",
        "evals/runs/20261129T223523Z-baseline",
        "../20261129T223523Z-baseline",
        "20261129T223523Z-baseline/",
        "20261129T223523Z-baseline ",
        "",
        20261129,
        None,
        True,
        ["20261129T223523Z-baseline"],
    ],
    ids=[
        "name-only",
        "no-name-after-time",
        "upper-case",
        "time-without-z",
        "a-path",
        "path-up",
        "trailing-slash",
        "trailing-space",
        "empty",
        "number",
        "null",
        "boolean",
        "list",
    ],
)
def test_r1_a_run_that_is_not_a_run_identifier_is_refused(checkout, value):
    """R1: "`run` ... is not a run identifier" (the form of spec 2: `<UTC time>-<name>`). The
    sound entry gives its outputs; the same file with this value is refused, and the reason
    names the entry."""
    accepted(checkout, [CALIBRATION, JUDGING], "run:judge-001")
    checkout.stand_ins([CALIBRATION, judging(run=value)])
    text = refusal(checkout.run("run:judge-001"))
    assert "judge-001" in text, f"the reason names the entry judge-001; got {text!r}"


def test_r1_a_run_without_its_run_json_is_refused(checkout):
    """R1: "has no `evals/runs/<run>/run.json`". The run is the current baseline, so R3 does
    not hold the reason; the reason names the file."""
    checkout.stand_ins([CALIBRATION, JUDGING], runs=())
    text = refusal(checkout.run("run:judge-001"))
    assert f"evals/runs/{BASELINE}/run.json" in text, (
        f"R1: the reason names the file that is missing; got {text!r}"
    )


def test_r1_a_run_folder_without_run_json_is_refused(checkout):
    """R1: the folder `evals/runs/<run>/` is not enough; the file `run.json` is needed."""
    checkout.stand_ins([CALIBRATION, JUDGING], runs=())
    (checkout.root / "evals" / "runs" / BASELINE).mkdir(parents=True)
    (checkout.root / "evals" / "runs" / BASELINE / "results.jsonl").write_text("", "utf-8")
    text = refusal(checkout.run("run:judge-001"))
    assert f"evals/runs/{BASELINE}/run.json" in text, text


# R2 -----------------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    "value",
    [False, "true", "false", 1, 0, None, [], {}],
    ids=["false", "text-true", "text-false", "one", "zero", "null", "list", "object"],
)
def test_r2_other_than_baseline_takes_only_the_value_true(checkout, value):
    """R2: "`other_than_baseline` has another value than `true`" is refused; the reason names
    the field. The run is the current baseline, so R3 holds nothing against it."""
    accepted(checkout, [CALIBRATION, judging(other_than_baseline=True)], "run:judge-001")
    checkout.stand_ins([CALIBRATION, judging(other_than_baseline=value)])
    text = refusal(checkout.run("run:judge-001"))
    assert "other_than_baseline" in text, f"R2: the reason names the field; got {text!r}"


@pytest.mark.parametrize(
    "entry",
    [
        JUDGING | {"budget": 2.0},
        JUDGING | {"config": "judge-001"},
        JUDGING | {"baseline": False},
        JUDGING | {"question_set": "golden-001"},
        JUDGING | {"other_than_baseline": True, "budget": 2.0},
        JUDGING | {"Run": BASELINE},
    ],
    ids=[
        "budget",
        "config",
        "baseline",
        "question-set",
        "flag-and-budget",
        "other-spelling",
    ],
)
def test_r2_a_judging_entry_with_another_field_is_refused(checkout, entry):
    """R2: "the entry has another field" than `kind`, `name`, `judge_config`, `run` and
    `other_than_baseline`."""
    accepted(checkout, [CALIBRATION, JUDGING], "run:judge-001")
    checkout.stand_ins([CALIBRATION, entry])
    refusal(checkout.run("run:judge-001"))


@pytest.mark.parametrize(
    "entry",
    [
        RUN | {"other_than_baseline": True},
        RUN | {"kind": "run", "other_than_baseline": True},
        DEPTH | {"other_than_baseline": True},
        CALIBRATION | {"other_than_baseline": True},
    ],
    ids=["run", "run-with-kind", "depth", "calibration"],
)
def test_r2_other_than_baseline_belongs_to_the_judging_only(checkout, entry):
    """The contract gives `other_than_baseline` to the kind `judging` only: an entry of another
    kind keeps its exact field set, so with the field it is refused."""
    checkout.stand_ins([entry, JUDGING])
    refusal(checkout.run(f"run:{entry['name']}"), f"run:{entry['name']}")


# R3 -----------------------------------------------------------------------------------------------


def test_r3_a_run_that_is_not_the_current_baseline_is_refused(checkout):
    """R3: "`run` is not the current baseline of `evals/baseline.json` and
    `other_than_baseline` is not `true`": the reason names both runs, says that nothing was
    spent, and says that the owner adds `"other_than_baseline": true` to judge another run."""
    checkout.stand_ins(
        [CALIBRATION, judging(run=BASELINE)], baselines=REPLACED_BASELINES, runs=(BASELINE, K10)
    )
    text = refusal(checkout.run("run:judge-001"))
    assert BASELINE in text and K10 in text, f"R3: both runs are named; got {text!r}"
    assert "spent" in text, f"R3: the reason says that nothing was spent; got {text!r}"
    assert '"other_than_baseline": true' in text and "owner" in text, (
        f'R3: the owner adds "other_than_baseline": true to judge another run; got {text!r}'
    )


def test_r3_other_than_baseline_true_lets_another_run_through(checkout):
    """R3: "`other_than_baseline: true` lets a run that is not the current baseline through";
    the outputs are those of today."""
    checkout.stand_ins(
        [CALIBRATION, judging(run=BASELINE, other_than_baseline=True)],
        baselines=REPLACED_BASELINES,
        runs=(BASELINE, K10),
    )
    done = checkout.run("run:judge-001")
    assert done.returncode == 0, done.stdout + done.stderr
    assert done.outputs == JUDGING_OUTPUTS
    assert error_lines(done) == []


def test_r3_other_than_baseline_true_on_the_current_baseline_is_not_refused(checkout):
    """R2 and R3: the field takes the value `true`, and R3 refuses only a run that is not the
    current baseline without it; the current baseline with the field passes."""
    checkout.stand_ins([CALIBRATION, judging(other_than_baseline=True)])
    done = checkout.run("run:judge-001")
    assert done.returncode == 0, done.stdout + done.stderr
    assert done.outputs == JUDGING_OUTPUTS


def test_r3_the_run_that_is_the_current_baseline_passes_without_the_field(checkout):
    """R3: the run is the current baseline: passes, with the file that has replaced one."""
    checkout.stand_ins(
        [CALIBRATION, judging(run=K10)], baselines=REPLACED_BASELINES, runs=(BASELINE, K10)
    )
    done = checkout.run("run:judge-001")
    assert done.returncode == 0, done.stdout + done.stderr
    assert done.outputs == JUDGING_OUTPUTS


def test_the_replay_of_2026_12_03_is_refused_by_r3_before_anything_is_installed(checkout):
    """Issue #38, "The replay of 2026-12-03": `evals/baseline.json` names
    `20261129T223523Z-baseline` as current, as before the replacement, and the request of
    `run:judge-001` names `20261203T154719Z-baseline-k10`. R3 refuses it, naming both runs."""
    checkout.stand_ins(
        [CALIBRATION, judging(run=K10)], baselines=BASELINE_FILE, runs=(BASELINE, K10)
    )
    text = refusal(checkout.run("run:judge-001"))
    assert K10 in text and BASELINE in text, f"both runs are named; got {text!r}"
    assert "spent" in text


def test_the_replay_of_2026_12_03_without_run_is_refused_by_r1(checkout):
    """Issue #38: "A request without `run`, as on that day, is refused by R1" (the request
    file of that day had the three fields `kind`, `name` and `judge_config`, and the file
    `evals/baseline.json` named the former baseline)."""
    checkout.stand_ins(
        [CALIBRATION, judging(run=...)], baselines=BASELINE_FILE, runs=(BASELINE, K10)
    )
    text = refusal(checkout.run("run:judge-001"))
    assert re.search(r"\brun\b.*\bmissing\b|\bmissing\b.*\brun\b", text), (
        f"R1 holds the refusal: the field run is missing; got {text!r}"
    )


@pytest.mark.parametrize(
    ("baselines", "why"),
    [
        (None, "no-file"),
        (TWO_CURRENT, "two-current"),
        ("{not json\n", "not-json"),
        ('{"baselines": []}\n', "empty"),
        (
            json.dumps(
                {
                    "baselines": [
                        {"run": BASELINE, "accepted": "2026-11-30", "replaced": "2026-12-03"}
                    ]
                }
            )
            + "\n",
            "none-current",
        ),
    ],
    ids=["no-file", "two-current", "not-json", "empty-list", "none-current"],
)
def test_the_existing_refusals_of_the_baseline_file_stay(checkout, baselines, why):
    """Issue #38: "The existing refusals stay: no single current baseline in
    `evals/baseline.json`"; also with the new field `run` and the flag, which does not make the
    script skip the file."""
    checkout.stand_ins([CALIBRATION, judging(other_than_baseline=True)], baselines=baselines)
    text = refusal(checkout.run("run:judge-001"))
    assert "evals/baseline.json" in text, text


def test_the_existing_refusal_of_the_calibration_line_stays(checkout):
    """Issue #38: "not exactly one line `- Calibration set:` in `PROJECT.md`" is still refused,
    for an entry of the new form."""
    checkout.stand_ins([CALIBRATION, JUDGING], project="# P\n")
    text = refusal(checkout.run("run:judge-001"))
    assert "Calibration set" in text, text


# The request files of the repository --------------------------------------------------------------


@pytest.mark.parametrize(
    ("requests", "run"),
    [
        (FEATURE_REQUESTS, BASELINE),
        (FEATURE_010_REQUESTS, K10),
    ],
    ids=["009", "010"],
)
def test_the_judging_entry_of_the_request_files_of_the_repository_names_its_run(requests, run):
    """Issue #38, "The request": "The judging entries of `specs/009-judge-and-calibration/
    runs.json` and `specs/010-baseline-k10-judged/runs.json` get the run each judged:
    `20261129T223523Z-baseline` and `20261203T154719Z-baseline-k10`." The entry has the
    fields of the contract (the flag `other_than_baseline` may also be there, with `true`)."""
    entries = [
        e for e in json.loads(requests.read_text("utf-8"))["runs"] if e.get("kind") == "judging"
    ]
    assert [e["name"] for e in entries] == ["judge-001"], entries
    entry = entries[0]
    assert set(entry) - {"other_than_baseline"} == {"kind", "name", "judge_config", "run"}, (
        f"{requests.relative_to(ROOT)}: the judging entry has the four fields; got {sorted(entry)}"
    )
    assert entry["run"] == run
    assert entry.get("other_than_baseline", True) is True
    assert (ROOT / "evals" / "runs" / run / "run.json").is_file(), (
        f"R1: evals/runs/{run}/run.json exists in the repository"
    )


def test_the_request_file_of_spec_010_gives_the_judging_of_the_new_baseline(checkout):
    """The request file of spec 010 as it is in the branch, with the stand-in baseline file of
    the replacement: `run:judge-001` names the current baseline and gives the outputs of
    AC-008 of spec 010 (the same outputs as before issue #38)."""
    checkout.write("PROJECT.md", PROJECT)
    checkout.write("evals/baseline.json", REPLACED_BASELINES)
    checkout.write(f"evals/runs/{K10}/run.json", "{}\n")
    checkout.write(
        "specs/010-baseline-k10-judged/runs.json", FEATURE_010_REQUESTS.read_text("utf-8")
    )
    checkout.write("evals/judges/judge-001.json", '{"name": "judge-001"}\n')
    checkout.write("evals/configs/baseline-002.json", '{"name": "baseline-002"}\n')
    environment = {
        key: value
        for key, value in os.environ.items()
        if key not in ("DATABASE_URL", "OPENAI_API_KEY")
    } | {"LABEL": "run:judge-001", "BRANCH": BRANCH_010, "GITHUB_OUTPUT": str(checkout.output)}
    checkout.output.write_text("", encoding="utf-8")
    done = subprocess.run(
        ["bash", str(SCRIPT)],
        cwd=checkout.root,
        env=environment,
        capture_output=True,
        text=True,
        check=False,
    )
    assert done.returncode == 0, done.stdout + done.stderr
    lines = checkout.output.read_text(encoding="utf-8").splitlines()
    assert dict(line.split("=", 1) for line in lines) == JUDGING_OUTPUTS
