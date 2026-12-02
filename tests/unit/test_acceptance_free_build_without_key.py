"""The free build of a calibration set needs no provider key (task T081 of
specs/009-judge-and-calibration/tasks.md; finding S3 of the code review of commit d3c8c21).

Covers specs/009-judge-and-calibration/contracts/workflow.md, "The free build needs no key":

- "Read the label" keeps its checks that hold for every kind (never for `main`; a name of the
  form of a run name), titled `run label: not made`, and neither reads whether the key is set
  nor names the secret;
- a step "Confirm that the provider key is set" stands right after "Read the request"; its
  condition is false for the kind `calibration` and true for the kind of a `run` entry (for which
  the script writes no `kind`, so the output is empty), for `depth` and for `judging`; it
  receives only whether the secret is set, never the key; typed with `PROVIDER_KEY_IS_SET=false`
  it fails with the title `paid run: not made` for `run` and `depth` and `judging: not made` for
  `judging`, naming the secret; typed with `true` it passes;
- no step whose condition holds for the kind `calibration`, in the job `make a run` or in the job
  `record the calibration set`, prints an annotation titled `paid run`.

The workflow is read as text (tests/unit/_workflow_text.py). Which steps run for the kind
`calibration` is found by evaluating the conditions of the job in order, as GitHub Actions does,
with the output `kind` of "Read the request" set to `calibration`, every step that runs
succeeding and setting its outputs, and a skipped step setting none; once with no step failed
and once with a step failed, so that the steps that run only after a failure count too.

Reading that this test rests on: "prints an annotation titled `paid run`" is read from the text
of the step's script: it holds no `title=paid run`. A step that runs for every kind and titles
its annotation by the kind therefore takes the title from a variable or from the expression of
its `env:`, not from a literal `title=paid run` in a branch of its script.

What fails before the DevOps agent's task T086: "Read the label" reads `PROVIDER_KEY_IS_SET` and
titles its errors `paid run: not made`; there is no step "Confirm that the provider key is set";
"Read the label" and "Publish the commit" print `paid run` for the kind `calibration`.
"""

import re
import shutil
from pathlib import Path

import pytest
from _workflow_text import environment_of, holds, step_named, steps, type_script

pytestmark = pytest.mark.skipif(shutil.which("bash") is None, reason="the steps need bash")

MAKE_RUN = "make-run"
RECORD_CALIBRATION = "record-calibration"
READ_LABEL = "Read the label"
READ_REQUEST = "Read the request"
CONFIRM_KEY = "Confirm that the provider key is set"
BRANCH = "009-judge-and-calibration"


def kind_value(kind: str):
    def value(name: str) -> str:
        assert name == "steps.request.outputs.kind", f"the condition reads {name!r}"
        return kind

    return value


def runs_for(kind: str) -> set[str]:
    """The names of the steps of `make a run` whose condition holds for a request of this kind,
    with no step failed or after a failed step."""
    found: set[str] = set()
    for failed in (False, True):
        outcomes: dict[str, str] = {}

        def value(name: str, outcomes: dict[str, str] = outcomes) -> str:
            parts = name.split(".")
            if name == "steps.request.outputs.kind":
                return kind
            assert parts[0] == "steps", f"a condition of the job reads {name!r}"
            if parts[2] == "outcome":
                return outcomes.get(parts[1], "")
            assert parts[2] == "outputs", name
            return "set" if outcomes.get(parts[1]) == "success" else ""

        for step in steps(MAKE_RUN):
            ran = holds(step.condition, value, failed=failed)
            if ran:
                found.add(step.name)
            if step.id:
                outcomes[step.id] = "success" if ran else "skipped"
    return found


# --- Read the label ------------------------------------------------------------------------------


def test_read_the_label_neither_reads_the_key_nor_names_the_secret():
    """ "Read the label" "no longer reads whether the key is set"."""
    step = step_named(MAKE_RUN, READ_LABEL)
    text = "\n".join(step.text)
    for word in ("PROVIDER_KEY_IS_SET", "secrets.", "OPENAI_API_KEY"):
        assert word not in text, f"the step {READ_LABEL!r} holds {word!r}"


@pytest.mark.parametrize(
    ("branch", "label", "fails"),
    [
        ("main", "run:calibration-001", True),
        ("", "run:calibration-001", True),
        (BRANCH, "run:Not_A_Name", True),
        (BRANCH, "run:" + "a" * 41, True),
        (BRANCH, "run:calibration-001", False),
    ],
    ids=["main", "no-branch", "not-a-name", "too-long", "sound"],
)
def test_read_the_label_keeps_its_two_checks_titled_run_label(tmp_path, branch, label, fails):
    """It "keeps its two checks that hold for every kind (never for `main`; a name of the form
    of a run name)"; "Their annotations are titled `run label: not made`". Typed with no key
    in its environment, a sound label passes."""
    step = step_named(MAKE_RUN, READ_LABEL)
    assert not any("secrets." in value for value in step.env.values()), (
        f"the step {READ_LABEL!r} receives nothing of the secret: {step.env}"
    )
    contexts = {"github.head_ref": branch, "github.event.label.name": label}
    environment = environment_of(step.env, contexts)
    done, outputs = type_script(step.script, environment, tmp_path, tmp_path)
    errors = [line for line in done.stdout.splitlines() if line.startswith("::error")]
    if fails:
        assert done.returncode != 0, done.stdout
        assert errors and all(e.startswith("::error title=run label: not made::") for e in errors)
    else:
        assert done.returncode == 0, done.stdout + done.stderr
        assert errors == []


# --- Confirm that the provider key is set ------------------------------------------------------


def test_the_key_is_confirmed_right_after_the_request_is_read():
    names = [step.name for step in steps(MAKE_RUN)]
    assert CONFIRM_KEY in names, f"the job has a step {CONFIRM_KEY!r}"
    assert names.index(CONFIRM_KEY) == names.index(READ_REQUEST) + 1, names


@pytest.mark.parametrize(
    ("kind", "runs"),
    [("calibration", False), ("", True), ("depth", True), ("judging", True)],
    ids=["calibration", "run", "depth", "judging"],
)
def test_the_key_is_confirmed_for_every_kind_but_calibration(kind, runs):
    """ "runs for every request whose kind is not `calibration`: the kind `run`, for which the
    script writes no `kind` output (...), `run:baseline`, `depth` and `judging`"."""
    step = step_named(MAKE_RUN, CONFIRM_KEY)
    assert holds(step.condition, kind_value(kind)) is runs, step.condition


def test_the_confirming_step_receives_whether_the_key_is_set_never_the_key():
    """ "It receives only whether the secret is set (`true` or `false`), never the key"."""
    step = step_named(MAKE_RUN, CONFIRM_KEY)
    assert "PROVIDER_KEY_IS_SET" in step.env, step.env
    text = "\n".join(step.text)
    for found in re.finditer(r"secrets\.OPENAI_API_KEY(.{0,6})", text):
        assert found.group(1).strip().startswith("!= ''"), (
            f"the secret appears only in a comparison with the empty text; got {found.group(0)!r}"
        )


def confirm(tmp_path: Path, kind: str, key_is_set: bool):
    step = step_named(MAKE_RUN, CONFIRM_KEY)
    contexts = {
        "secrets.OPENAI_API_KEY": "a-key-that-is-not-a-key" if key_is_set else "",
        "steps.request.outputs.kind": kind,
        "steps.request.outputs.name": "judge-001" if kind == "judging" else "exp-k10",
        "github.event.label.name": "run:judge-001" if kind == "judging" else "run:exp-k10",
        "github.head_ref": BRANCH,
    }
    environment = environment_of(step.env, contexts)
    assert environment["PROVIDER_KEY_IS_SET"] == ("true" if key_is_set else "false")
    return type_script(step.script, environment, tmp_path, tmp_path)


@pytest.mark.parametrize(
    ("kind", "title"),
    [("", "paid run: not made"), ("depth", "paid run: not made"), ("judging", "judging: not made")],
    ids=["run", "depth", "judging"],
)
def test_without_the_key_the_confirming_step_fails_with_its_title(tmp_path, kind, title):
    """Typed with `PROVIDER_KEY_IS_SET=false`, it "fails, before anything is installed, with the
    words of today's check, titled `paid run: not made` for `run` and `depth` and `judging: not
    made` for `judging`"; the words name the secret."""
    done, outputs = confirm(tmp_path, kind, key_is_set=False)
    assert done.returncode != 0, done.stdout
    errors = [line for line in done.stdout.splitlines() if line.startswith("::error")]
    assert len(errors) == 1, done.stdout
    assert errors[0].startswith(f"::error title={title}::"), errors[0]
    assert "OPENAI_API_KEY" in errors[0] and "not set" in errors[0], errors[0]
    assert outputs == []


@pytest.mark.parametrize("kind", ["", "depth", "judging"], ids=["run", "depth", "judging"])
def test_with_the_key_the_confirming_step_passes(tmp_path, kind):
    done, _ = confirm(tmp_path, kind, key_is_set=True)
    assert done.returncode == 0, done.stdout + done.stderr
    assert "::error" not in done.stdout


# --- No annotation titled paid run for the kind calibration -------------------------------------


def test_the_steps_that_run_for_calibration_are_found():
    """The simulation finds the steps of the free build, and not those of the other kinds."""
    found = runs_for("calibration")
    assert "Build and check the calibration set (the command of the request)" in found
    assert "Hand the calibration set over to be recorded" in found
    assert "Make the judging (judge make, the one paid command of the request)" not in found
    assert "Make the run (the one command of the request)" not in found


def test_no_step_that_runs_for_calibration_prints_an_annotation_titled_paid_run():
    """ "Every annotation of a step that runs for the kind `calibration` is titled with
    `calibration set` (...); none says `paid run`", in the job `make a run` and in the job
    `record the calibration set`."""
    found = runs_for("calibration")
    titled = [
        step.name
        for step in steps(MAKE_RUN)
        if step.name in found and "title=paid run" in step.script
    ]
    titled += [step.name for step in steps(RECORD_CALIBRATION) if "title=paid run" in step.script]
    assert titled == [], f"steps that run for the kind calibration and print `paid run`: {titled}"
