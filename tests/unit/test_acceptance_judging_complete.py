"""What the workflow reads after `judge make` (task T080 of specs/009-judge-and-calibration/
tasks.md; finding S2 of the code review of commit d3c8c21).

Covers specs/009-judge-and-calibration/contracts/workflow.md, "What the workflow reads", and
contracts/cli.md, "What exit code 0 says": `judge make` ends with `done` and exit code 0 also for
a judging in which an item or an answered question ended as `error`, `timeout` or `call_limit`,
so the workflow reads whether the judging is complete from `summary.json` of its record.

- The job `make a run` has the output `judging_complete`, the output `complete` of the step
  "Hand the judging over to be recorded".
- That step, typed with bash on a record written in the test, hands over `complete` `true` or
  `false` as `summary.json` says; it stops, with nothing handed over, when the line
  `judging complete:` of the output of `judge make` does not agree with it (`yes` with `true`,
  `no` with `false`), or when exit code 3 comes with `true`.
- The condition of the last step of `record the judging`, "An incomplete judging fails the
  workflow", holds for (code `3`, complete `false`) and (code `0`, complete `false`), and not for
  (code `0`, complete `true`); typed with bash, it fails, and its message names the judging, says
  that it is incomplete and, in the second case, gives the counts of `error`, `timeout` and
  `call_limit` of the items and of the questions from `summary.json`; the two messages differ.

The workflow is read as text (tests/unit/_workflow_text.py). The scripts are typed in a temporary
Git checkout with `RUNNER_TEMP` in a temporary folder; no network, no key.

Readings that these tests rest on. The output of `judge make` is the file that the step "Make
the judging" writes today, `${RUNNER_TEMP}/judging-record/output/judge-make.txt`; the record is
the copy `${RUNNER_TEMP}/judging-record/record/` that the step "Check the judging and report it"
makes and the folder `evals/runs/<run id>/judgings/<judging id>/` of the checkout (the hand-over
step compares the two today). In the job `record the judging`, `summary.json` is read from the
artifact, `${RUNNER_TEMP}/judging-record/record/summary.json`, or from the committed folder of
the judging; the test writes both.

What fails before the DevOps agent's task T086: the job has no output `judging_complete`, the
step hands over no `complete` and does not compare it with the line `judging complete:`, and the
condition of the last step reads the exit code only.
"""

import json
import re
import shutil
from pathlib import Path

import pytest
from _workflow_text import (
    environment_of,
    git,
    holds,
    job_env,
    job_outputs,
    step_named,
    type_script,
)

pytestmark = pytest.mark.skipif(
    any(shutil.which(tool) is None for tool in ("bash", "jq", "git", "sha256sum")),
    reason="the steps need bash, jq, git and sha256sum",
)

MAKE_RUN = "make-run"
RECORD_JUDGING = "record-judging"
HAND_OVER = "Hand the judging over to be recorded"
FAILS = "An incomplete judging fails the workflow"

RUN_ID = "20261129T223523Z-baseline"
NAME = "judge-001"
JUDGING_ID = f"20261201T120000Z-{NAME}"
ARTIFACT = f"judging-{NAME}"
BRANCH = "009-judge-and-calibration"

# Counts of the judging statuses that the message of the second case gives, each a number that
# no other part of the message holds.
ITEMS = {"total": 400, "judged": 385, "error": 7, "timeout": 5, "call_limit": 3, "not_judged": 0}
QUESTIONS = {
    "total": 200,
    "judged": 126,
    "not_answered": 33,
    "error": 11,
    "timeout": 13,
    "call_limit": 17,
    "not_judged": 0,
}


def summary(complete: bool) -> dict:
    if complete:
        items = {"total": 400, "judged": 400, "error": 0, "timeout": 0, "call_limit": 0}
        items["not_judged"] = 0
        questions = {"total": 200, "judged": 167, "not_answered": 33, "error": 0, "timeout": 0}
        questions |= {"call_limit": 0, "not_judged": 0}
    else:
        items, questions = dict(ITEMS), dict(QUESTIONS)
    return {
        "items": items,
        "questions": questions,
        "complete": complete,
        "cost": {
            "answers_total_usd": 0.5,
            "answers_per_question_usd": 0.0025,
            "calibration_total_usd": 0.4,
            "calibration_per_item_usd": 0.001,
        },
    }


class Workspace:
    """A temporary Git checkout that holds the record of a judging, and `RUNNER_TEMP` with the
    output of `judge make` and the copy of the record."""

    def __init__(self, tmp_path: Path, complete: bool, line: str) -> None:
        self.checkout = tmp_path / "checkout"
        self.checkout.mkdir(parents=True)
        self.runner_temp = tmp_path / "runner-temp"
        self.runner_temp.mkdir(parents=True)
        git(self.checkout, "init", "-q", ".")
        (self.checkout / "README.md").write_text("checkout\n", encoding="utf-8")
        git(self.checkout, "add", "README.md")
        git(self.checkout, "commit", "-q", "-m", "the code")
        self.commit = git(self.checkout, "rev-parse", "HEAD")
        files = {
            "judging.json": json.dumps(
                {
                    "judging_id": JUDGING_ID,
                    "run_id": RUN_ID,
                    "commit": self.commit,
                    "uncommitted_changes": False,
                    "stand_ins": False,
                },
                indent=2,
            )
            + "\n",
            "items.jsonl": '{"item_id": "q/correct/known-good"}\n',
            "questions.jsonl": '{"question_id": "q"}\n',
            "summary.json": json.dumps(summary(complete), indent=2) + "\n",
        }
        # The record in the checkout (ignored by Git here, as a new record is untracked) and its
        # copy outside the checkout.
        (self.checkout / ".git" / "info" / "exclude").write_text("evals/\n", encoding="utf-8")
        for folder in (
            self.checkout / "evals" / "runs" / RUN_ID / "judgings" / JUDGING_ID,
            self.runner_temp / "judging-record" / "record",
        ):
            folder.mkdir(parents=True)
            for name, text in files.items():
                (folder / name).write_text(text, encoding="utf-8")
        output = self.runner_temp / "judging-record" / "output"
        output.mkdir(parents=True)
        (output / "judge-make.txt").write_text(
            "\n".join(
                [
                    f"judging: {JUDGING_ID}",
                    f"run: {RUN_ID}",
                    "items judged: 385",
                    line,
                    f"record: evals/runs/{RUN_ID}/judgings/{JUDGING_ID}",
                    "record check: passed",
                    "judge make: done",
                ]
            )
            + "\n",
            encoding="utf-8",
        )


def hand_over(tmp_path: Path, code: str, complete: bool, line: str):
    """The step "Hand the judging over to be recorded", typed with bash."""
    workspace = Workspace(tmp_path, complete, line)
    step = step_named(MAKE_RUN, HAND_OVER)
    contexts = {
        "steps.judged.outputs.run": RUN_ID,
        "steps.judged.outputs.calibration_set": "calibration-001",
        "steps.judging_outcome.outputs.judging_id": JUDGING_ID,
        "steps.judging.outputs.code": code,
        "steps.request.outputs.name": NAME,
        "steps.request.outputs.artifact": ARTIFACT,
        "steps.request.outputs.kind": "judging",
        "github.head_ref": BRANCH,
    }
    environment = environment_of(step.env, contexts)
    done, outputs = type_script(step.script, environment, workspace.checkout, workspace.runner_temp)
    return done, dict(line.split("=", 1) for line in outputs)


def test_the_job_make_a_run_hands_over_judging_complete():
    """contracts/workflow.md: the step hands `complete` over "as the output `complete` (`true`
    or `false`) of the job `make a run`, next to `code`"."""
    step = step_named(MAKE_RUN, HAND_OVER)
    assert step.id, "the hand-over step has an id"
    outputs = job_outputs(MAKE_RUN)
    assert "judging_complete" in outputs, f"the job has the output judging_complete: {outputs}"
    assert outputs["judging_complete"] == f"${{{{ steps.{step.id}.outputs.complete }}}}"
    assert outputs["judging_code"] == f"${{{{ steps.{step.id}.outputs.code }}}}"


@pytest.mark.parametrize(
    ("code", "complete", "line"),
    [
        ("0", True, "judging complete: yes"),
        ("0", False, "judging complete: no"),
        ("3", False, "judging complete: no"),
    ],
    ids=["code-0-complete", "code-0-incomplete", "code-3-stopped"],
)
def test_the_hand_over_step_hands_over_complete_from_summary_json(tmp_path, code, complete, line):
    """ "reads `complete` from `summary.json` of the record with `jq` and hands it over as the
    output `complete` (`true` or `false`)", next to the code."""
    done, outputs = hand_over(tmp_path, code, complete, line)
    assert done.returncode == 0, done.stdout + done.stderr
    assert outputs.get("complete") == ("true" if complete else "false"), outputs
    assert outputs.get("code") == code, outputs
    assert outputs.get("judging_id") == JUDGING_ID, outputs


@pytest.mark.parametrize(
    ("code", "complete", "line"),
    [
        ("0", True, "judging complete: no"),
        ("0", False, "judging complete: yes"),
        ("3", False, "judging complete: yes"),
        ("3", True, "judging complete: yes"),
    ],
    ids=["true-with-no", "false-with-yes", "code-3-false-with-yes", "code-3-with-true"],
)
def test_the_hand_over_step_stops_when_the_output_and_the_record_disagree(
    tmp_path, code, complete, line
):
    """ "it stops, and nothing is recorded, when the line `judging complete:` of the output of
    `judge make` does not agree with it (`yes` with `true`, `no` with `false`), or when exit code
    3 comes with `true`": the step fails and hands nothing over."""
    done, outputs = hand_over(tmp_path, code, complete, line)
    assert done.returncode != 0, f"the step stops; it ended with 0: {done.stdout}"
    assert outputs == {}, f"nothing is handed over; got {outputs}"
    assert re.search(r"^::error title=[^:]+::", done.stdout, flags=re.MULTILINE), done.stdout


def needs_value(code: str, complete: str):
    def value(name: str) -> str:
        known = {
            "needs.make-run.outputs.judging_code": code,
            "needs.make-run.outputs.judging_complete": complete,
        }
        assert name in known, f"the condition reads {name!r}, which this test does not give"
        return known[name]

    return value


@pytest.mark.parametrize(
    ("code", "complete", "runs"),
    [("3", "false", True), ("0", "false", True), ("0", "true", False)],
)
def test_the_last_step_runs_for_an_incomplete_judging_only(code, complete, runs):
    """ "The last step of `record the judging`, "An incomplete judging fails the workflow",
    runs when the code is `3` or `complete` is not `true`"."""
    step = step_named(RECORD_JUDGING, FAILS)
    assert holds(step.condition, needs_value(code, complete)) is runs, step.condition


def failing_message(tmp_path: Path, code: str) -> str:
    """The last step of `record the judging`, typed with bash for an incomplete judging."""
    workspace = Workspace(tmp_path, False, "judging complete: no")
    step = step_named(RECORD_JUDGING, FAILS)
    contexts = {
        "needs.make-run.outputs.judging_id": JUDGING_ID,
        "needs.make-run.outputs.judging_run_id": RUN_ID,
        "needs.make-run.outputs.judging_sums": " ".join(["0" * 64] * 4),
        "needs.make-run.outputs.judging_commit": workspace.commit,
        "needs.make-run.outputs.judging_code": code,
        "needs.make-run.outputs.judging_complete": "false",
        "needs.make-run.outputs.judging_name": NAME,
        "needs.make-run.outputs.judging_artifact": ARTIFACT,
        "github.head_ref": BRANCH,
    }
    environment = environment_of(job_env(RECORD_JUDGING), contexts)
    environment |= environment_of(step.env, contexts)
    done, outputs = type_script(step.script, environment, workspace.checkout, workspace.runner_temp)
    assert done.returncode != 0, f"the step fails the workflow: {done.stdout}"
    errors = [line for line in done.stdout.splitlines() if line.startswith("::error ")]
    assert len(errors) == 1, f"one error annotation; got {done.stdout!r}"
    return errors[0]


def test_an_incomplete_judging_with_exit_code_0_names_its_failed_counts(tmp_path):
    """contracts/workflow.md, the row (0, `false`): "an error annotation titled `judging
    <name>` that names the judging, says that it is incomplete, and gives the counts of
    `error`, `timeout` and `call_limit` of the items and of the questions from
    `summary.json`"."""
    message = failing_message(tmp_path, "0")
    assert message.startswith(f"::error title=judging {NAME}::"), message
    assert JUDGING_ID in message and "incomplete" in message, message
    for word in ("error", "timeout", "call_limit"):
        assert word in message, f"the message names {word}: {message}"
    for count in (7, 5, 3, 11, 13, 17):
        assert re.search(rf"(?<!\d){count}(?!\d)", message), f"the count {count}: {message}"


def test_the_messages_of_the_two_cases_differ(tmp_path):
    """ "its message distinguishes the two cases": after exit code 3 it says that the judging
    stopped at its budget."""
    stopped = failing_message(tmp_path / "three", "3")
    incomplete = failing_message(tmp_path / "zero", "0")
    assert stopped.startswith(f"::error title=judging {NAME}::"), stopped
    assert JUDGING_ID in stopped and "budget" in stopped, stopped
    assert stopped != incomplete
