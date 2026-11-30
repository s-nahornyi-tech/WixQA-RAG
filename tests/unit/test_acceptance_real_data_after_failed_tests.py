"""When the job `acceptance` of `.github/workflows/acceptance.yml` runs the tests on the published
dataset (specs/005-exp-title-in-passage/tasks.md, T016).

In the scope `full`, the step "The checkout is exactly its commit before the real-data tests",
the step "Tests on the published dataset" and the step that publishes their results run when
every step before them succeeded, and also when the only step that failed is "Tests that need no
published dataset" and pytest ended there with exit code 1 (every test ran and some failed). The
job still fails then. Every step that hands a record over, and the step of the paid tests, keeps
its condition: none of them runs after a failed step.

How the conditions are tested: the steps of the job and their `if:` lines are read from the
workflow file as text (the project has no YAML library), and each condition is evaluated in
order, as GitHub Actions does it, with the outcome of each step that a case chooses. The
functions `success()`, `failure()`, `cancelled()` and `always()`, the operators `&&`, `||`, `!`,
`==` and `!=`, strings and the contexts `steps.<id>.outcome` and `steps.<id>.outputs.<name>` are
all that these conditions use; anything else makes the reading fail. A condition that calls
none of the four functions is read as `success() && (<condition>)`, and a step without `if:` has
the condition `success()`, as GitHub Actions reads them. The script of the example step is typed
with bash and a stand-in `uv` that ends with a chosen exit code.
"""

import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

WORKFLOW = Path(__file__).resolve().parents[2] / ".github" / "workflows" / "acceptance.yml"

EXAMPLE = "Tests that need no published dataset"
EXAMPLE_ANNOTATIONS = "Publish the results of these tests as annotations"
RESTORE = "Restore the recorded snapshots"
WORKTREE = "The checkout is exactly its commit before the real-data tests"
REAL_DATA = "Tests on the published dataset"
REAL_DATA_ANNOTATIONS = "Publish the results and the verdict lines as annotations"
PAID = "The tests marked paid, with the real providers"
ROUND_TRIP = "Round trip of a snapshot (dump, restore, audit)"
HAND_OVER_INDEX = "Hand the index over to be recorded"
CHECK_SETS = "Check the new question sets"
SAVE_SETS = "Save the question-set records as an artifact"
HAND_OVER_SETS = "Hand the question sets over to be recorded"
NOT_PUBLISHED = "Say where an index that is not published is kept"

# The steps that must never run after a failed step.
ONLY_AFTER_SUCCESS = (PAID, ROUND_TRIP, HAND_OVER_INDEX, CHECK_SETS, SAVE_SETS, HAND_OVER_SETS)


def the_job(name: str) -> list[str]:
    lines = WORKFLOW.read_text(encoding="utf-8").split("\n")
    (start,) = [number for number, line in enumerate(lines) if line == f"  {name}:"]
    end = next(
        (
            number
            for number in range(start + 1, len(lines))
            if re.match(r"  [A-Za-z0-9_-]+:\s*$", lines[number])
        ),
        len(lines),
    )
    return lines[start:end]


def the_steps() -> list[dict[str, str]]:
    """Each step of the job `acceptance`: its name, its id and its condition."""
    steps: list[dict[str, str]] = []
    for line in the_job("acceptance"):
        if line.startswith("      - name: "):
            steps.append({"name": line.removeprefix("      - name: "), "id": "", "if": ""})
        elif steps and line.startswith("        id: "):
            steps[-1]["id"] = line.removeprefix("        id: ").strip()
        elif steps and line.startswith("        if: "):
            condition = line.removeprefix("        if: ").strip()
            match = re.fullmatch(r"\$\{\{(.*)\}\}", condition)
            assert match, f"the condition of {steps[-1]['name']!r} is one ${{{{ }}}} line"
            steps[-1]["if"] = match.group(1).strip()
    return steps


TOKEN = re.compile(
    r"\s+|(?P<op>&&|\|\||==|!=|!|\(|\))|(?P<string>'[^']*')"
    r"|(?P<call>(?:success|failure|cancelled|always)\(\))|(?P<name>[A-Za-z_][A-Za-z0-9_.]*)"
)
OPERATORS = {"&&": " and ", "||": " or ", "!": " not ", "==": "==", "!=": "!=", "(": "(", ")": ")"}


def evaluate(condition: str, failed: bool, value) -> bool:
    """The condition evaluated as GitHub Actions does, for the steps of this job."""
    python = []
    at = 0
    while at < len(condition):
        token = TOKEN.match(condition, at)
        assert token and token.end() > at, f"cannot read {condition[at:]!r} in {condition!r}"
        at = token.end()
        if token.group("op"):
            python.append(OPERATORS[token.group("op")])
        elif token.group("string"):
            python.append(repr(token.group("string")[1:-1]))
        elif token.group("call"):
            python.append(token.group("call").replace("()", "_()"))
        elif token.group("name"):
            name = token.group("name")
            assert name.startswith("steps."), f"unknown context {name!r} in {condition!r}"
            python.append(f"value({name!r})")
    functions = {
        "success_": lambda: not failed,
        "failure_": lambda: failed,
        "cancelled_": lambda: False,
        "always_": lambda: True,
        "value": value,
    }
    return bool(eval("".join(python), {"__builtins__": {}}, functions))  # noqa: S307


def simulate(
    scope: str,
    example_exit_code: int = 0,
    failing: tuple[str, ...] = (),
    new_index: str = "",
    new_sets: str = "",
) -> tuple[dict[str, str], bool]:
    """The outcome of every step by its name, and whether the job failed.

    The example step ends with `example_exit_code`; a step named in `failing` fails; every other
    step that runs succeeds. `new_index` and `new_sets` are what the steps that look for a new
    index and for new question sets find."""
    outcomes: dict[str, str] = {}
    outputs: dict[str, dict[str, str]] = {}
    by_id: dict[str, str] = {}
    failed = False

    def value(name: str) -> str:
        parts = name.split(".")
        if len(parts) == 3 and parts[2] == "outcome":
            return by_id.get(parts[1], "")
        if len(parts) == 4 and parts[2] == "outputs":
            return outputs.get(parts[1], {}).get(parts[3], "")
        raise AssertionError(f"unknown context {name!r}")

    for step in the_steps():
        condition = step["if"] or "success()"
        if not re.search(r"\b(success|failure|cancelled|always)\(\)", condition):
            condition = f"success() && ({condition})"
        runs = evaluate(condition, failed, value)
        if not runs:
            outcome = "skipped"
        elif step["name"] == EXAMPLE:
            outcome = "success" if example_exit_code == 0 else "failure"
            outputs[step["id"]] = {"exit_code": str(example_exit_code)}
        else:
            outcome = "failure" if step["name"] in failing else "success"
            if step["id"] == "scope":
                outputs["scope"] = {"scope": scope}
            elif step["id"] == "new_index" and outcome == "success":
                outputs["new_index"] = {"index": new_index}
            elif step["id"] == "new_sets" and outcome == "success":
                outputs["new_sets"] = {"versions": new_sets}
            elif step["id"] == "checked_sets" and outcome == "success":
                outputs["checked_sets"] = {"sums": "0" * 64}
        outcomes[step["name"]] = outcome
        if step["id"]:
            by_id[step["id"]] = outcome
        failed = failed or outcome == "failure"
    return outcomes, failed


def test_every_step_named_here_is_a_step_of_the_job():
    names = {step["name"] for step in the_steps()}
    for name in (
        EXAMPLE,
        EXAMPLE_ANNOTATIONS,
        RESTORE,
        WORKTREE,
        REAL_DATA,
        REAL_DATA_ANNOTATIONS,
        NOT_PUBLISHED,
        *ONLY_AFTER_SUCCESS,
    ):
        assert name in names, name


def test_full_after_failed_example_tests_runs_the_real_data_tests_and_fails():
    outcomes, failed = simulate(
        "full", example_exit_code=1, new_index="wixqa-002", new_sets="golden-009"
    )
    assert outcomes[EXAMPLE] == "failure"
    assert outcomes[WORKTREE] == "success"
    assert outcomes[REAL_DATA] == "success"
    assert outcomes[REAL_DATA_ANNOTATIONS] == "success"
    assert failed, "the job fails"
    for name in ONLY_AFTER_SUCCESS:
        assert outcomes[name] == "skipped", name
    assert outcomes[NOT_PUBLISHED] == "success", "an index built then is kept and named as such"


def test_full_after_failed_example_tests_reports_failed_real_data_tests_too():
    outcomes, failed = simulate("full", example_exit_code=1, failing=(REAL_DATA,))
    assert outcomes[REAL_DATA] == "failure"
    assert outcomes[REAL_DATA_ANNOTATIONS] == "success"
    assert failed


@pytest.mark.parametrize("code", [2, 3, 4, 5, 124])
def test_full_after_any_other_exit_code_of_the_example_tests_stops(code):
    outcomes, failed = simulate("full", example_exit_code=code, new_index="wixqa-002")
    assert outcomes[WORKTREE] == "skipped"
    assert outcomes[REAL_DATA] == "skipped"
    assert outcomes[REAL_DATA_ANNOTATIONS] == "skipped"
    assert failed
    for name in ONLY_AFTER_SUCCESS:
        assert outcomes[name] == "skipped", name


def test_full_after_a_failed_restore_runs_no_test():
    outcomes, failed = simulate("full", failing=(RESTORE,))
    assert outcomes[EXAMPLE] == "skipped"
    assert outcomes[WORKTREE] == "skipped"
    assert outcomes[REAL_DATA] == "skipped"
    assert failed


def test_full_after_failed_annotations_of_the_example_tests_stops():
    outcomes, _ = simulate("full", example_exit_code=1, failing=(EXAMPLE_ANNOTATIONS,))
    assert outcomes[WORKTREE] == "skipped"
    assert outcomes[REAL_DATA] == "skipped"


@pytest.mark.parametrize("code", [0, 1])
def test_full_with_a_changed_checkout_runs_no_real_data_test(code):
    outcomes, failed = simulate("full", example_exit_code=code, failing=(WORKTREE,))
    assert outcomes[WORKTREE] == "failure"
    assert outcomes[REAL_DATA] == "skipped"
    assert outcomes[REAL_DATA_ANNOTATIONS] == "skipped"
    assert failed


def test_full_when_every_test_passed_hands_the_records_over():
    outcomes, failed = simulate("full", new_index="wixqa-002", new_sets="golden-009")
    assert not failed
    for name in (WORKTREE, REAL_DATA, HAND_OVER_INDEX, CHECK_SETS, SAVE_SETS, HAND_OVER_SETS):
        assert outcomes[name] == "success", name
    assert outcomes[PAID] == "skipped"
    assert outcomes[NOT_PUBLISHED] == "skipped"


@pytest.mark.parametrize("code", [0, 1])
def test_example_never_runs_the_real_data_tests(code):
    outcomes, _ = simulate("example", example_exit_code=code)
    assert outcomes[WORKTREE] == "skipped"
    assert outcomes[REAL_DATA] == "skipped"
    assert outcomes[ROUND_TRIP] == ("success" if code == 0 else "skipped")


def test_paid_runs_neither_the_example_nor_the_real_data_tests():
    outcomes, _ = simulate("paid")
    assert outcomes[EXAMPLE] == "skipped"
    assert outcomes[WORKTREE] == "skipped"
    assert outcomes[REAL_DATA] == "skipped"
    assert outcomes[PAID] == "success"


def the_script(name: str) -> str:
    """The literal block after `run: |` of a step of the job `acceptance`."""
    job = the_job("acceptance")
    (at,) = [number for number, line in enumerate(job) if line == f"      - name: {name}"]
    run_at = next(number for number in range(at + 1, len(job)) if job[number] == "        run: |")
    script = []
    for line in job[run_at + 1 :]:
        if line.strip() and not line.startswith("          "):
            break
        script.append(line[10:])
    return "\n".join(script).rstrip() + "\n"


@pytest.mark.skipif(shutil.which("bash") is None, reason="the step needs bash")
@pytest.mark.parametrize("code", [0, 1, 2, 5])
def test_the_example_step_publishes_the_exit_code_of_pytest(tmp_path, code):
    folder = tmp_path / "bin"
    folder.mkdir()
    uv = folder / "uv"
    uv.write_text(f"#!/bin/sh\nexit {code}\n", encoding="utf-8")
    uv.chmod(0o755)
    script = tmp_path / "step.sh"
    script.write_text(the_script(EXAMPLE), encoding="utf-8")
    output = tmp_path / "github-output"
    output.write_text("", encoding="utf-8")
    done = subprocess.run(
        ["bash", "--noprofile", "--norc", "-eo", "pipefail", str(script)],
        env={
            "PATH": f"{folder}{os.pathsep}{os.environ.get('PATH', '')}",
            "HOME": str(tmp_path),
            "RUNNER_TEMP": str(tmp_path),
            "GITHUB_OUTPUT": str(output),
        },
        capture_output=True,
        text=True,
        check=False,
    )
    assert done.returncode == code, done.stdout + done.stderr
    assert output.read_text(encoding="utf-8").splitlines() == [f"exit_code={code}"]
