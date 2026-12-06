"""The judging step of the workflow follows the request, not the baseline file (issue #38, "In
the workflow"; the contract is the body of the issue).

Covers:

- "The judging step of `acceptance.yml` takes the run from the request's `run`, not from
  `evals/baseline.json`": the argument `--run` of `judge make` is the `run` of the entry of
  `specs/<branch>/runs.json`, also when `evals/baseline.json` names another run as current; no
  script of the job `make a run` reads the current baseline from `evals/baseline.json`
  (`.baselines`).
- "and passes `--other-than-baseline` when the request says `true`": the argument is there for an
  entry that says `"other_than_baseline": true`, and is not there for an entry that does not.
- "The replay of 2026-12-03": `evals/baseline.json` names the former baseline as current and the
  request names the run of `baseline-k10`: the workflow ends at the step "Read the request",
  before any step that receives the key; `judge make` is never typed.

How: the workflow is read as text (tests/unit/_workflow_text.py) and its steps are typed in a
temporary Git checkout, in the order of the job `make a run`, from the step `request` to the step
`judging`: the steps with an `id` whose condition holds for the kind `judging` (`request`, `judged`
and `judging` today; `install` too). The step `request` is the real `read-run-request.sh`, copied
into the checkout; `uv` is a stand-in that records its arguments and succeeds, so no command of
the package runs. A context that the test does not name has the value that GitHub Actions gives a
context that is not set: the empty text. The secret has a value that is not a key. No network, no
key, nothing paid.

What fails before the implementation: the script refuses a judging entry with the field `run`,
and the step `judged` takes the run from `evals/baseline.json`, whatever the request says.
"""

import json
import os
import shutil
from dataclasses import dataclass, field
from pathlib import Path

import pytest
from _workflow_text import ROOT, environment_of, git, holds, steps, type_script

pytestmark = pytest.mark.skipif(
    any(shutil.which(tool) is None for tool in ("bash", "jq", "git")),
    reason="the steps need bash, jq and git",
)

MAKE_RUN = "make-run"
BRANCH = "009-judge-and-calibration"
LABEL = "run:judge-001"
FORMER = "20261129T223523Z-baseline"
K10 = "20261203T154719Z-baseline-k10"
CALIBRATION_LINE = (
    "- Calibration set: `calibration-001`, built on 2026-12-01 from `golden-001`, 100 questions,"
    " seed 20261130."
)
JUDGING = {"kind": "judging", "name": "judge-001", "judge_config": "judge-001", "run": K10}
NOT_A_KEY = "not-a-key-0123456789"


def baselines(current: str, former: str | None = None) -> str:
    """The text of an `evals/baseline.json` whose current baseline is `current`."""
    entries = []
    if former is not None:
        entries.append({"run": former, "accepted": "2026-11-30", "replaced": "2026-12-03"})
    accepted = "2026-12-03" if former is not None else "2026-11-30"
    entries.append({"run": current, "accepted": accepted, "replaced": None})
    return json.dumps({"baselines": entries}, indent=2) + "\n"


@dataclass
class Typed:
    """What typing the steps of the judging gave."""

    outputs: dict[str, dict[str, str]] = field(default_factory=dict)
    outcomes: dict[str, str] = field(default_factory=dict)
    failed: str = ""
    message: str = ""
    calls: list[list[str]] = field(default_factory=list)

    def judge_make(self) -> list[str] | None:
        """The arguments after `judge make` of the one call of the stand-in `uv`, or None."""
        found = [
            call[call.index("make") + 1 :]
            for call in self.calls
            if "judge" in call and "make" in call and call.index("make") > call.index("judge")
        ]
        assert len(found) <= 1, f"one `judge make` at most; got {found}"
        return found[0] if found else None


class Contexts(dict):
    """The contexts of the job: every name has a value, the empty text for one that is not set."""

    def __init__(self, typed: Typed, label: str, branch: str) -> None:
        super().__init__()
        self.typed, self.label, self.branch = typed, label, branch

    def __contains__(self, name: object) -> bool:
        return True

    def __getitem__(self, name: str) -> str:
        parts = name.split(".")
        if name == "github.head_ref":
            return self.branch
        if name == "github.event.label.name":
            return self.label
        if name == "secrets.OPENAI_API_KEY":
            return NOT_A_KEY
        if parts[0] == "steps" and len(parts) == 4 and parts[2] == "outputs":
            return self.typed.outputs.get(parts[1], {}).get(parts[3], "")
        if parts[0] == "steps" and len(parts) == 3 and parts[2] == "outcome":
            return self.typed.outcomes.get(parts[1], "")
        return ""


STAND_IN_UV = """#!/usr/bin/env bash
{ printf '%s\\n' "$@"; echo '--end-of-call--'; } >> "${UV_LOG}"
"""


def build_checkout(tmp_path: Path, entry: dict, current: str, former: str | None = None) -> Path:
    """A temporary Git checkout with the real script, the request file of one judging entry,
    `evals/baseline.json` naming `current`, and the files that the steps ask for."""
    root = tmp_path / "checkout"
    for name in (".github/scripts/read-run-request.sh",):
        target = root / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / name, target)
    files = {
        "PROJECT.md": f"# P\n\n### Decided\n\n{CALIBRATION_LINE}\n\n### Open\n",
        "evals/baseline.json": baselines(current, former),
        f"specs/{BRANCH}/runs.json": json.dumps({"runs": [entry]}, indent=2) + "\n",
        "evals/judges/judge-001.json": '{"name": "judge-001"}\n',
        "evals/calibration/calibration-001.json": '{"name": "calibration-001"}\n',
    }
    for run in {FORMER, K10, entry.get("run"), current, former} - {None}:
        if isinstance(run, str):
            files[f"evals/runs/{run}/run.json"] = "{}\n"
    for name, text in files.items():
        target = root / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
    git(root, "init", "--quiet")
    git(root, "add", "--all")
    git(root, "commit", "--quiet", "-m", "the stand-in checkout")
    return root


def type_the_judging(tmp_path: Path, root: Path) -> Typed:
    """Type, in order, the steps of the job `make a run` with an `id`, from `request` to
    `judging`, whose condition holds; stop at the first that fails."""
    bin_folder = tmp_path / "bin"
    bin_folder.mkdir()
    uv = bin_folder / "uv"
    uv.write_text(STAND_IN_UV, encoding="utf-8")
    uv.chmod(0o755)
    log = tmp_path / "uv.log"
    runner_temp = tmp_path / "runner-temp"
    runner_temp.mkdir()
    job = steps(MAKE_RUN)
    ids = [step.id for step in job]
    typed = Typed()
    contexts = Contexts(typed, LABEL, BRANCH)
    for step in job[ids.index("request") : ids.index("judging") + 1]:
        if not step.id or not step.script:
            continue
        if not holds(step.condition, contexts.__getitem__):
            typed.outcomes[step.id] = "skipped"
            continue
        environment = environment_of(step.env, contexts) | {
            "PATH": f"{bin_folder}{os.pathsep}{os.environ['PATH']}",
            "UV_LOG": str(log),
        }
        done, lines = type_script(step.script, environment, root, runner_temp)
        typed.outputs[step.id] = dict(line.split("=", 1) for line in lines if "=" in line)
        typed.outcomes[step.id] = "success" if done.returncode == 0 else "failure"
        if done.returncode != 0:
            typed.failed, typed.message = step.name, done.stdout + done.stderr
            break
    if log.exists():
        text = log.read_text(encoding="utf-8")
        typed.calls = [
            [argument for argument in call.split("\n") if argument]
            for call in text.split("--end-of-call--\n")
            if call.strip()
        ]
    return typed


def judged(tmp_path: Path, entry: dict, current: str, former: str | None = None) -> Typed:
    return type_the_judging(tmp_path, build_checkout(tmp_path, entry, current, former))


def run_argument(arguments: list[str]) -> str:
    assert arguments.count("--run") == 1, f"one --run; got {arguments}"
    return arguments[arguments.index("--run") + 1]


# --- The run comes from the request ------------------------------------------------------------


def test_no_script_of_the_job_reads_the_current_baseline_from_the_baseline_file():
    """ "The judging step ... takes the run from the request's `run`, not from
    `evals/baseline.json`": no script of the job `make a run` reads the current baseline of the
    file with `jq` (`.baselines`); the run of the request is the only source of the run."""
    found = [step.name for step in steps(MAKE_RUN) if ".baselines" in step.script]
    assert found == [], f"steps of {MAKE_RUN} that read the baseline file: {found}"


def test_the_judging_step_knows_the_flag():
    """ "... and passes `--other-than-baseline` when the request says `true`": the step that
    types `judge make` names the option."""
    (step,) = [step for step in steps(MAKE_RUN) if step.id == "judging"]
    assert "--other-than-baseline" in step.script, "the step passes --other-than-baseline"


def test_the_run_of_the_request_is_the_run_that_is_judged(tmp_path):
    """The request names the current baseline, the file names it too: `judge make --run` gets
    it, and no flag."""
    typed = judged(tmp_path, JUDGING, current=K10, former=FORMER)
    assert typed.failed == "", f"{typed.failed}: {typed.message}"
    arguments = typed.judge_make()
    assert arguments is not None, "the step typed `judge make`"
    assert run_argument(arguments) == K10
    assert "--other-than-baseline" not in arguments


def test_the_run_of_the_request_wins_over_the_baseline_file_when_the_owner_says_so(tmp_path):
    """The request names a run that is not the current baseline and says `true`: `--run` is
    the run of the request, not the current baseline of the file, and `--other-than-baseline`
    is passed."""
    entry = JUDGING | {"run": FORMER, "other_than_baseline": True}
    typed = judged(tmp_path, entry, current=K10, former=FORMER)
    assert typed.failed == "", f"{typed.failed}: {typed.message}"
    arguments = typed.judge_make()
    assert arguments is not None, "the step typed `judge make`"
    assert run_argument(arguments) == FORMER
    assert "--other-than-baseline" in arguments
    assert K10 not in arguments


def test_the_flag_is_passed_when_the_request_says_true_for_the_current_baseline_too(tmp_path):
    """The request says `true`: the flag is passed, whatever the run is."""
    entry = JUDGING | {"other_than_baseline": True}
    typed = judged(tmp_path, entry, current=K10, former=FORMER)
    assert typed.failed == "", f"{typed.failed}: {typed.message}"
    arguments = typed.judge_make()
    assert arguments is not None, "the step typed `judge make`"
    assert run_argument(arguments) == K10
    assert arguments.count("--other-than-baseline") == 1


def test_the_other_options_of_judge_make_are_as_they_were(tmp_path):
    """The judging step keeps its other arguments: the calibration set of `PROJECT.md`, the
    judge config of the request and the name of the request."""
    typed = judged(tmp_path, JUDGING, current=K10, former=FORMER)
    assert typed.failed == "", f"{typed.failed}: {typed.message}"
    arguments = typed.judge_make()
    assert arguments is not None
    pairs = {
        arguments[i]: arguments[i + 1]
        for i in range(len(arguments) - 1)
        if arguments[i].startswith("--")
    }
    assert pairs["--calibration-set"] == "calibration-001"
    assert pairs["--judge-config"] == "evals/judges/judge-001.json"
    assert pairs["--name"] == "judge-001"


# --- The replay of 2026-12-03 ---------------------------------------------------------------------


def test_the_replay_of_2026_12_03_stops_at_the_request_before_any_step_with_the_key(tmp_path):
    """`evals/baseline.json` names the former baseline as current, the request of `run:judge-001`
    names the run of `baseline-k10` and does not say `true`: the step "Read the request" refuses
    it (R3); no later step is typed, and `judge make` is never typed, so nothing is spent."""
    typed = judged(tmp_path, JUDGING, current=FORMER)
    assert typed.failed == "Read the request", (
        f"the step that fails is 'Read the request'; got {typed.failed!r}: {typed.message}"
    )
    assert "::error title=run label: not made::" in typed.message
    assert K10 in typed.message and FORMER in typed.message
    assert list(typed.outcomes) == ["request"], "no step after the request was typed"
    assert typed.calls == [] and typed.judge_make() is None


def test_the_replay_of_2026_12_03_without_run_stops_at_the_request(tmp_path):
    """The entry of that day had no `run`: the step "Read the request" refuses it (R1)."""
    entry = {key: value for key, value in JUDGING.items() if key != "run"}
    typed = judged(tmp_path, entry, current=FORMER)
    assert typed.failed == "Read the request", f"got {typed.failed!r}: {typed.message}"
    assert list(typed.outcomes) == ["request"]
    assert typed.judge_make() is None


def test_the_steps_that_the_simulation_types_are_found():
    """A guard of the test itself: the job has the steps `request`, `judged` and `judging`, in
    this order (the later steps of the judging read `steps.judged.outputs.run`)."""
    ids = [step.id for step in steps(MAKE_RUN)]
    assert all(name in ids for name in ("request", "judged", "judging")), ids
    assert ids.index("request") < ids.index("judged") < ids.index("judging")
