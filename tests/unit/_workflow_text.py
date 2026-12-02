"""`.github/workflows/acceptance.yml` read as text, for the tests of the workflow of spec 009
(tasks T080 and T081 of specs/009-judge-and-calibration/tasks.md), in the manner of
tests/unit/test_acceptance_real_data_after_failed_tests.py: the project has no YAML library.

What is read: the jobs (a line of two spaces, a name and a colon), the outputs and the `env:` of
a job, and of each step its name, `id:`, `if:` (one `${{ }}` line, or a folded `>-` block of
deeper lines), `env:` (one `NAME: value` per line) and `run:` (one line, or the literal block
after `run: |`).

How a condition or a value is evaluated: as GitHub Actions does it, for the forms that this
workflow uses: the functions `success()`, `failure()`, `cancelled()` and `always()`, the
operators `&&`, `||`, `!`, `==`, `!=` and parentheses, strings in single quotes, and contexts
(`steps.<id>.outcome`, `steps.<id>.outputs.<name>`, `needs.<job>.outputs.<name>`, `github.*`,
`secrets.*`, `runner.*`, `job.*`), whose values a test gives. `&&` and `||` give one of their
operands, as in GitHub Actions; a comparison gives `true` or `false`. A condition that calls none
of the four functions is read as `success() && (<condition>)`, and a step without `if:` has the
condition `success()`. Anything else makes the reading fail, so that a test never guesses.
"""

import os
import re
import subprocess
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WORKFLOW = ROOT / ".github" / "workflows" / "acceptance.yml"


def job_lines(name: str) -> list[str]:
    """The lines of one job, from its line `  <name>:` to the next job."""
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


def _mapping(lines: list[str], at: int, indent: int) -> dict[str, str]:
    """The `NAME: value` lines of a block whose lines have this indent, from line `at`."""
    found: dict[str, str] = {}
    for line in lines[at:]:
        if line.strip() == "" or line.lstrip().startswith("#"):
            continue
        if len(line) - len(line.lstrip(" ")) != indent:
            if len(line) - len(line.lstrip(" ")) < indent:
                break
            continue
        key, _, value = line.strip().partition(":")
        found[key] = value.strip()
    return found


def job_env(name: str) -> dict[str, str]:
    """The `env:` of a job (four spaces), as written."""
    lines = job_lines(name)
    at = [number for number, line in enumerate(lines) if line == "    env:"]
    return _mapping(lines, at[0] + 1, 6) if at else {}


def job_outputs(name: str) -> dict[str, str]:
    """The `outputs:` of a job (four spaces), as written."""
    lines = job_lines(name)
    at = [number for number, line in enumerate(lines) if line == "    outputs:"]
    return _mapping(lines, at[0] + 1, 6) if at else {}


@dataclass
class Step:
    name: str
    id: str = ""
    condition: str = ""
    env: dict[str, str] = field(default_factory=dict)
    script: str = ""
    text: list[str] = field(default_factory=list)


def _expression(text: str) -> str:
    match = re.fullmatch(r"\$\{\{(.*)\}\}", text.strip(), flags=re.DOTALL)
    assert match, f"{text!r} is one ${{{{ }}}} expression"
    return " ".join(match.group(1).split())


def steps(job: str) -> list[Step]:
    """The steps of a job, in their order."""
    lines = job_lines(job)
    starts = [number for number, line in enumerate(lines) if line.startswith("      - name: ")]
    found = []
    for position, start in enumerate(starts):
        end = starts[position + 1] if position + 1 < len(starts) else len(lines)
        body = lines[start:end]
        step = Step(name=body[0].removeprefix("      - name: ").strip(), text=body)
        number = 1
        while number < len(body):
            line = body[number]
            if line.startswith("        id: "):
                step.id = line.removeprefix("        id: ").strip()
            elif line.startswith("        if: "):
                value = line.removeprefix("        if: ").strip()
                if value == ">-":
                    folded = []
                    while number + 1 < len(body) and body[number + 1].startswith("          "):
                        number += 1
                        folded.append(body[number].strip())
                    value = " ".join(folded)
                step.condition = _expression(value)
            elif line == "        env:":
                step.env = _mapping(body, number + 1, 10)
            elif line == "        run: |":
                script = []
                for later in body[number + 1 :]:
                    if later.strip() and not later.startswith("          "):
                        break
                    script.append(later[10:])
                step.script = "\n".join(script).rstrip() + "\n"
            elif line.startswith("        run: "):
                step.script = line.removeprefix("        run: ").strip() + "\n"
            number += 1
        found.append(step)
    return found


def step_named(job: str, name: str) -> Step:
    found = [step for step in steps(job) if step.name == name]
    assert len(found) == 1, f"one step {name!r} in the job {job}; found {len(found)}"
    return found[0]


TOKEN = re.compile(
    r"\s+|(?P<op>&&|\|\||==|!=|!|\(|\))|(?P<string>'[^']*')"
    r"|(?P<call>(?:success|failure|cancelled|always)\(\))"
    r"|(?P<name>[A-Za-z_][A-Za-z0-9_-]*(?:\.[A-Za-z_][A-Za-z0-9_-]*)*)"
)
OPERATORS = {"&&": " and ", "||": " or ", "!": " not ", "==": "==", "!=": "!=", "(": "(", ")": ")"}


def evaluate(expression: str, value: Callable[[str], str], failed: bool = False):
    """The value of an expression: a string, or True or False."""
    python = []
    at = 0
    while at < len(expression):
        token = TOKEN.match(expression, at)
        assert token and token.end() > at, f"cannot read {expression[at:]!r} in {expression!r}"
        at = token.end()
        if token.group("op"):
            python.append(OPERATORS[token.group("op")])
        elif token.group("string"):
            python.append(repr(token.group("string")[1:-1]))
        elif token.group("call"):
            python.append(token.group("call").replace("()", "_()"))
        elif token.group("name"):
            python.append(f"value({token.group('name')!r})")
    functions = {
        "success_": lambda: not failed,
        "failure_": lambda: failed,
        "cancelled_": lambda: False,
        "always_": lambda: True,
        "value": value,
    }
    return eval("".join(python), {"__builtins__": {}}, functions)  # noqa: S307


def holds(condition: str, value: Callable[[str], str], failed: bool = False) -> bool:
    """Whether a step with this condition runs."""
    condition = condition or "success()"
    if not re.search(r"\b(success|failure|cancelled|always)\(\)", condition):
        condition = f"success() && ({condition})"
    return bool(evaluate(condition, value, failed))


def rendered(value: object) -> str:
    """A value as GitHub Actions puts it into an environment variable."""
    if value is True:
        return "true"
    if value is False:
        return "false"
    return str(value)


def environment_of(written: Mapping[str, str], contexts: Mapping[str, str]) -> dict[str, str]:
    """The environment variables of an `env:` block, each `${{ }}` evaluated with these
    contexts; a context that the test does not give makes the reading fail."""

    def value(name: str) -> str:
        assert name in contexts, f"the test gives no value for the context {name!r}"
        return contexts[name]

    found = {}
    for key, text in written.items():
        text = text.strip()
        if text.startswith("${{"):
            found[key] = rendered(evaluate(_expression(text), value))
        else:
            found[key] = text.strip('"')
    return found


def type_script(
    script: str, environment: Mapping[str, str], cwd: Path, runner_temp: Path
) -> tuple[subprocess.CompletedProcess, list[str]]:
    """The script typed as a step of GitHub Actions types it (`bash --noprofile --norc -eo
    pipefail`), with this environment, `RUNNER_TEMP` and `GITHUB_OUTPUT`; no `GIT_*`, no key and
    no address of a store reaches it. Returns the completed process and the lines written to
    `GITHUB_OUTPUT`."""
    output = runner_temp / "github-output"
    output.write_text("", encoding="utf-8")
    file = runner_temp / "step.sh"
    file.write_text(script, encoding="utf-8")
    base = {
        key: value
        for key, value in os.environ.items()
        if not key.startswith("GIT_") and key not in ("OPENAI_API_KEY", "DATABASE_URL")
    }
    done = subprocess.run(
        ["bash", "--noprofile", "--norc", "-eo", "pipefail", str(file)],
        cwd=cwd,
        env=base
        | {"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
        | dict(environment)
        | {"RUNNER_TEMP": str(runner_temp), "GITHUB_OUTPUT": str(output)},
        capture_output=True,
        text=True,
        check=False,
        timeout=60,
    )
    return done, output.read_text(encoding="utf-8").splitlines()


def git(folder: Path, *arguments: str) -> str:
    """Git in a temporary checkout, with no configuration of the machine."""
    environment = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    environment |= {"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
    return subprocess.run(
        [
            "git",
            "-c",
            "user.name=test",
            "-c",
            "user.email=test@example.invalid",
            "-c",
            "commit.gpgsign=false",
            *arguments,
        ],
        cwd=folder,
        env=environment,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()
