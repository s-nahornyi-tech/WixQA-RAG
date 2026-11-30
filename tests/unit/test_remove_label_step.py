"""The step that removes the label of a run: the job `remove-label` of
`.github/workflows/acceptance.yml` (finding S5 of the code review of the pull request of
specs/004-exp-more-passages).

The step puts the label into the address of an API call, so a label of the group `run:` must
have the form `run:<name>`, with a name of a run (spec 2's data-model.md: lower-case letters,
digits and single hyphens, at most 40 characters, as `.github/scripts/read-run-request.sh`
checks it), before it reaches the address. The other labels of the job, `acceptance:example`,
`acceptance:full` and `acceptance:paid`, are fixed texts.

How the step is tested: its `run:` script is read from the workflow file as text (the project
has no YAML library, and the script is a literal block) and typed with the shell that GitHub
Actions uses for `run:` on Linux, `bash --noprofile --norc -eo pipefail`, with the environment
that the step's `env:` gives it and a stand-in `gh` on the `PATH` that records its arguments.
The script receives the label through the environment only, so it holds no `${{`.

The reading of "refuses": for a label of the group `run:` that is not `run:<name>`, the
script does not call `gh` and ends with an exit code other than 0, printing an `::error`
line. For a label of the right form it calls `gh api --method DELETE` with the address of the
label, the colon written as `%3A`.

Before the DevOps agent restricts the step, the tests of a wrong label fail: the stand-in `gh`
is called with the raw label in the address.
"""

import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

WORKFLOW = Path(__file__).resolve().parents[2] / ".github" / "workflows" / "acceptance.yml"
STEP_NAME = "Remove the label that started this run"

pytestmark = pytest.mark.skipif(shutil.which("bash") is None, reason="the step needs bash")


def the_job() -> list[str]:
    lines = WORKFLOW.read_text(encoding="utf-8").split("\n")
    (start,) = [number for number, line in enumerate(lines) if line == "  remove-label:"]
    end = next(
        (
            number
            for number in range(start + 1, len(lines))
            if re.match(r"  [A-Za-z0-9_-]+:\s*$", lines[number])
        ),
        len(lines),
    )
    return lines[start:end]


def the_script() -> str:
    """The literal block after `run: |` of the step, without its indentation."""
    job = the_job()
    (at,) = [number for number, line in enumerate(job) if line.strip() == f"- name: {STEP_NAME}"]
    step_indent = len(job[at]) - len(job[at].lstrip())
    run_at = next(
        number for number in range(at + 1, len(job)) if job[number].strip() in ("run: |", "run: |-")
    )
    block_indent = len(job[run_at]) - len(job[run_at].lstrip()) + 2
    script = []
    for line in job[run_at + 1 :]:
        if line.strip() and len(line) - len(line.lstrip()) <= step_indent:
            break
        if line.strip() and len(line) - len(line.lstrip()) < block_indent:
            break
        script.append(line[block_indent:])
    return "\n".join(script).rstrip() + "\n"


@pytest.fixture
def typed(tmp_path):
    """Type the script with a label; return the exit code, the output and the calls of `gh`."""
    folder = tmp_path / "bin"
    folder.mkdir()
    calls = tmp_path / "gh-calls"
    gh = folder / "gh"
    gh.write_text(f'#!/bin/sh\nprintf "%s\\n" "$*" >> "{calls}"\nexit 0\n', encoding="utf-8")
    gh.chmod(0o755)
    script = tmp_path / "step.sh"
    script.write_text(the_script(), encoding="utf-8")

    def type_with(label: str):
        calls.unlink(missing_ok=True)
        environment = {
            "PATH": f"{folder}{os.pathsep}{os.environ.get('PATH', '')}",
            "HOME": str(tmp_path),
            "GH_TOKEN": "invented-token-never-sent",
            "PULL_REQUEST": "17",
            "LABEL": label,
            "GITHUB_REPOSITORY": "owner/repository",
        }
        done = subprocess.run(
            ["bash", "--noprofile", "--norc", "-eo", "pipefail", str(script)],
            env=environment,
            capture_output=True,
            text=True,
            check=False,
        )
        made = calls.read_text(encoding="utf-8").splitlines() if calls.exists() else []
        return done, made

    return type_with


def test_the_script_receives_the_label_through_the_environment_only():
    """No expression of GitHub Actions is written into the script: the label reaches it as
    the variable `LABEL` of the step's `env:`."""
    assert "${{" not in the_script()
    job = "\n".join(the_job())
    assert "LABEL: ${{ github.event.label.name }}" in job


@pytest.mark.parametrize(
    "label",
    ["run:baseline", "run:exp-k10", "run:baseline-repeat", "run:" + "a" * 40],
)
def test_a_label_of_the_form_run_name_is_removed(typed, label):
    done, calls = typed(label)
    assert done.returncode == 0, done.stdout + done.stderr
    name = label.removeprefix("run:")
    assert calls == [f"api --method DELETE repos/owner/repository/issues/17/labels/run%3A{name}"], (
        calls
    )


@pytest.mark.parametrize("label", ["acceptance:example", "acceptance:full", "acceptance:paid"])
def test_an_acceptance_label_is_removed(typed, label):
    done, calls = typed(label)
    assert done.returncode == 0, done.stdout + done.stderr
    group, word = label.split(":")
    assert calls == [
        f"api --method DELETE repos/owner/repository/issues/17/labels/{group}%3A{word}"
    ]


@pytest.mark.parametrize(
    "label",
    [
        "run:../../../pulls/17",
        "run:exp-k10/../x",
        "run:a?b=c",
        "run:Exp-k10",
        "run:exp-k10 ",
        "run:exp--k10",
        "run:-exp",
        "run:",
        "run:" + "a" * 41,
        "run:a%2Fb",
    ],
    ids=[
        "path",
        "dots",
        "query",
        "capitals",
        "trailing-space",
        "double-hyphen",
        "leading-hyphen",
        "empty",
        "41-characters",
        "encoded-slash",
    ],
)
def test_a_run_label_not_of_the_form_run_name_is_refused(typed, label):
    done, calls = typed(label)
    assert calls == [], f"the label {label!r} reaches no API call; gh was called with {calls}"
    assert done.returncode != 0, "the step fails for a label it refuses"
    assert [line for line in done.stdout.splitlines() if line.startswith("::error")], (
        f"an `::error` line is printed; got {done.stdout!r}"
    )


# --- The two free labels of spec 7 (specs/007-exp-reranker/contracts/workflow.md, "Labels":
# "Each label is removed when its job has ended, as the existing labels are") ----------------


@pytest.mark.parametrize("label", ["rerank:digests", "rerank:check"])
def test_a_rerank_label_is_removed_with_one_call(typed, label):
    done, calls = typed(label)
    assert done.returncode == 0, done.stdout + done.stderr
    word = label.removeprefix("rerank:")
    assert calls == [f"api --method DELETE repos/owner/repository/issues/17/labels/rerank%3A{word}"]


@pytest.mark.parametrize(
    "label",
    [
        "rerank:other",
        "rerank:",
        "rerank:digests/../x",
        "rerank:check ",
        "rerank:Check",
        "rerank:digests?x=1",
        "rerank:check%2F",
    ],
    ids=["other", "empty", "dots", "trailing-space", "capital", "query", "encoded-slash"],
)
def test_a_rerank_label_that_is_not_one_of_the_two_is_refused(typed, label):
    """The two labels `rerank:*` are fixed texts: any other label of the group reaches no API
    call, and the step fails with an `::error` line."""
    done, calls = typed(label)
    assert calls == [], f"the label {label!r} reaches no API call; gh was called with {calls}"
    assert done.returncode != 0, "the step fails for a label it refuses"
    assert [line for line in done.stdout.splitlines() if line.startswith("::error")], (
        f"an `::error` line is printed; got {done.stdout!r}"
    )


def test_the_job_waits_for_the_two_rerank_jobs_and_runs_for_their_labels():
    """The job removes a label after the job that the label started: `needs` names
    `rerank-digests` and `rerank-check`, and its `if` names both labels."""
    job = the_job()
    (needs,) = [line for line in job if line.strip().startswith("needs:")]
    named = [name.strip() for name in needs.split(":", 1)[1].strip().strip("[]").split(",")]
    assert "rerank-digests" in named and "rerank-check" in named, needs
    text = "\n".join(job)
    condition = text[text.index("if:") : text.index("runs-on:")]
    assert "'rerank:digests'" in condition and "'rerank:check'" in condition, condition
