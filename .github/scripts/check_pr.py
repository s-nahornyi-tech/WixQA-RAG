"""Check that a pull request follows the project's convention for its title, branch and description.

Pull requests are squash-merged: the title becomes the first line of the commit on `main` and the
description becomes its body. A wrong title or a missing closing line would stay in the history,
so this check runs before the merge. The rules are those of the constitution,
`.specify/memory/constitution.md`, "Development Workflow" -> "Task tracking and commits":

- the title follows Conventional Commits 1.0.0, `type(scope): summary`, with a type of the
  project's list; the scope is optional, and `!` before the colon is allowed by Conventional
  Commits 1.0.0;
- the branch is a spec branch, named like the spec's directory (`NNN-short-name`), and that
  directory exists in the checkout; or a branch for a change outside any spec,
  `<type>/<short-name>`, with a type of the same list. The second form is the practice of the
  repository; the constitution does not name it yet;
- the description ends with these lines, in this order:
    Spec: specs/<NNN-short-name>   or   Spec: none
    Closes #<number>               one line per issue, none when no issue is completed
    Run: <run-id>                  or   Run: none
    Compared-With: <run-id>        with a run id only; never with Run: none
  On a spec branch, `Spec:` names the directory of that branch.

Commit messages inside a branch are free-form and are not checked.

Every problem is reported, not only the first. The script uses the Python standard library only
and is started at the repository root. The pull request comes from the environment, as the
workflow passes it:

    PR_TITLE=... PR_BRANCH=... PR_BODY=... python .github/scripts/check_pr.py

or from options, which take precedence over the environment:

    python .github/scripts/check_pr.py --title "ci(checks): ..." --branch ci/pr-convention-check \\
        --body-file description.md

or from the JSON of an existing pull request, as `gh pr view` or the REST API give it:

    gh pr view 26 --json title,headRefName,body > pr.json
    python .github/scripts/check_pr.py --json pr.json

Exit code 0 when the pull request follows the convention, 1 when it does not, 2 when the input
cannot be read. Each problem is printed as a GitHub Actions error annotation, and the list goes to
the job's summary page when GITHUB_STEP_SUMMARY is set.
"""

import argparse
import json
import os
import re
import sys
from pathlib import Path

# The pull-request types of the constitution, "Development Workflow" -> "Task tracking and
# commits" (.specify/memory/constitution.md). When the list changes there, change it here.
TYPES = ("feat", "fix", "docs", "test", "refactor", "ci", "chore", "exp")
TYPE_LIST = ", ".join(TYPES)

# A short name: lowercase Latin letters and digits, in groups joined by single hyphens.
_SHORT = r"[a-z0-9]+(?:-[a-z0-9]+)*"
_SPEC_BRANCH = re.compile(rf"[0-9]{{3}}-{_SHORT}")
_TYPE_BRANCH = re.compile(rf"([^/]+)/({_SHORT})")

# Conventional Commits 1.0.0: a type, an optional scope in parentheses, an optional "!", then a
# colon, a space and the summary.
_TITLE = re.compile(r"(?P<type>[^\s(:!]+)(?:\((?P<scope>[^()]*)\))?(?P<bang>!)?: (?P<summary>.*)")

# The form of a run id, as specs/002-evaluation-harness/data-model.md fixes it ("Run
# identifier") and src/wixqa_rag/runs.py checks it: the start time in UTC, a hyphen and a name of
# at most 40 characters. Copied here so that this script needs no installed package.
_RUN_ID = re.compile(r"[0-9]{8}T[0-9]{6}Z-([a-z0-9]+(?:-[a-z0-9]+)*)")
_LONGEST_RUN_NAME = 40

# A closing line: one of the four names, then a colon or, for Closes, a number sign.
_TRAILER = re.compile(r"(Spec|Closes|Run|Compared-With)(?=\s*[:#])(.*)")

TITLE_EXAMPLE = "ci(checks): validate PR title, branch name and trailers"
BRANCH_EXAMPLE = "004-exp-more-passages, or chore/agent-models"
END_EXAMPLE = (
    "Spec: none / Run: none, or Spec: specs/004-exp-more-passages / Closes #16 / "
    "Run: 20261130T004700Z-exp-k10 / Compared-With: 20261129T223523Z-baseline"
)
END_FORM = (
    "Spec: ..., then Closes #N for each completed issue, then Run: ..., "
    "then Compared-With: ... after a run id"
)


def is_run_id(text: str) -> bool:
    found = _RUN_ID.fullmatch(text)
    return found is not None and len(found.group(1)) <= _LONGEST_RUN_NAME


def check_title(title: str) -> list[str]:
    where = f'PR title "{title}"'
    expected = f"Expected: type(scope): summary, for example: {TITLE_EXAMPLE}"
    if not title.strip():
        return [f"PR title is empty. {expected}"]
    found = _TITLE.fullmatch(title)
    if found is None:
        return [
            f"{where}: does not have the form type(scope): summary (a type, an optional scope "
            f'in parentheses, an optional "!", a colon, one space, the summary). {expected}'
        ]
    errors = []
    kind = found.group("type")
    if kind not in TYPES:
        errors.append(f'{where}: type "{kind}" is not allowed. Allowed: {TYPE_LIST}. {expected}')
    scope = found.group("scope")
    if scope is not None and (not scope or scope != scope.strip() or " " in scope):
        errors.append(
            f'{where}: scope "({scope})" must be one word without spaces, or left out with '
            f"its parentheses. {expected}"
        )
    summary = found.group("summary")
    if not summary.strip():
        errors.append(f"{where}: the summary after the colon is empty. {expected}")
    elif summary != summary.strip():
        errors.append(
            f"{where}: the summary starts or ends with a space; one space follows the colon. "
            f"{expected}"
        )
    return errors


def check_branch(branch: str, root: Path) -> list[str]:
    where = f'Branch "{branch}"'
    expected = (
        f"Expected: NNN-short-name for a spec, with the directory specs/NNN-short-name/, or "
        f"<type>/<short-name> for a change outside any spec, type one of: {TYPE_LIST}. "
        f"For example: {BRANCH_EXAMPLE}"
    )
    if not branch:
        return [f"Branch name is empty. {expected}"]
    if _SPEC_BRANCH.fullmatch(branch):
        if not (root / "specs" / branch).is_dir():
            return [
                f"{where}: is named like a spec, but the directory specs/{branch}/ does not "
                f"exist on the branch. Add the spec there, or name the branch "
                f"<type>/<short-name> for a change outside any spec. {expected}"
            ]
        return []
    found = _TYPE_BRANCH.fullmatch(branch)
    if found is not None:
        if found.group(1) not in TYPES:
            return [f'{where}: prefix "{found.group(1)}/" is not a type. {expected}']
        return []
    if "/" in branch:
        return [
            f"{where}: the part after the type must be lowercase letters, digits and single "
            f"hyphens, with no further slash. {expected}"
        ]
    return [f"{where}: has neither form. {expected}"]


def _shorten(line: str, most: int = 80) -> str:
    return line if len(line) <= most else line[: most - 3] + "..."


def _closing_block(lines: list[str]) -> int:
    """The index of the first of the closing lines: the lines at the end of the description
    that each begin with Spec, Closes, Run or Compared-With."""
    start = len(lines)
    while start > 0 and _TRAILER.match(lines[start - 1]):
        start -= 1
    return start


def check_body(body: str, branch: str, root: Path) -> list[str]:
    lines = [line.rstrip() for line in body.replace("\r\n", "\n").replace("\r", "\n").split("\n")]
    while lines and not lines[-1]:
        lines.pop()
    if not lines:
        return [
            f"PR description is empty. It must end with the lines {END_FORM}. "
            f"For example: {END_EXAMPLE}"
        ]

    start = _closing_block(lines)
    block = lines[start:]
    errors = []

    # Each line must have exactly the form of its kind.
    kinds = []
    for offset, line in enumerate(block):
        number = start + offset + 1
        kind, rest = _TRAILER.match(line).groups()
        kinds.append(kind)
        if kind == "Closes":
            if not re.fullmatch(r" #[1-9][0-9]*", rest):
                errors.append(
                    f'PR description, line {number} "{line}": expected Closes #<number>, one '
                    f"issue per line, for example: Closes #12"
                )
        elif not rest.startswith(": ") or not rest[2:].strip():
            errors.append(
                f'PR description, line {number} "{line}": expected "{kind}: <value>", with a '
                f"colon, one space and a value"
            )

    # The lines must come in the order Spec, Closes..., Run, Compared-With, each but Closes once.
    rank = {"Spec": 0, "Closes": 1, "Run": 2, "Compared-With": 3}
    for kind in ("Spec", "Run", "Compared-With"):
        if kinds.count(kind) > 1:
            errors.append(f'PR description: the closing lines hold "{kind}:" more than once')
    if [rank[k] for k in kinds] != sorted(rank[k] for k in kinds):
        errors.append(
            f"PR description: the closing lines are in the order {', '.join(kinds)}. "
            f"Expected: {END_FORM}"
        )

    values = {}
    for line, kind in zip(block, kinds, strict=True):
        if kind != "Closes" and line.startswith(f"{kind}: "):
            values.setdefault(kind, line[len(kind) + 2 :].strip())

    for kind, form in (
        ("Spec", "Spec: specs/<NNN-short-name>, or Spec: none for a change outside any spec"),
        ("Run", "Run: <run-id> for the run that justifies the change, or Run: none"),
    ):
        if kind in kinds:
            continue
        last = _shorten(lines[-1])
        earlier = [n + 1 for n, line in enumerate(lines[:start]) if line.startswith(f"{kind}:")]
        if earlier:
            errors.append(
                f'PR description: the line "{kind}:" is on line {earlier[-1]}, but other text '
                f'follows it (the description ends with "{last}"). Nothing may follow the '
                f"closing lines: move any footer or Co-Authored-By line above them. "
                f"Expected: {form}"
            )
        else:
            errors.append(
                f'PR description: the line "{kind}:" is missing at the end (the description '
                f'ends with "{last}"). Expected: {form}'
            )

    spec = values.get("Spec")
    if spec is not None and spec != "none":
        found = re.fullmatch(r"specs/(.+)", spec)
        if found is None or not _SPEC_BRANCH.fullmatch(found.group(1)):
            errors.append(
                f'PR description, "Spec: {spec}": expected specs/<NNN-short-name> or none, '
                f"for example: Spec: specs/004-exp-more-passages"
            )
        elif not (root / spec).is_dir():
            errors.append(f'PR description, "Spec: {spec}": the directory {spec}/ does not exist')
    if spec is not None and _SPEC_BRANCH.fullmatch(branch) and spec != f"specs/{branch}":
        errors.append(
            f'PR description, "Spec: {spec}": the branch {branch} is the branch of a spec, so '
            f"the line must be: Spec: specs/{branch}"
        )

    run = values.get("Run")
    compared = values.get("Compared-With")
    if run is not None and run != "none" and not is_run_id(run):
        errors.append(
            f'PR description, "Run: {run}": expected one run id, the start time in UTC, a hyphen '
            f"and a name, for example 20261129T223523Z-baseline, or none"
        )
    if run == "none" and "Compared-With" in kinds:
        errors.append(
            'PR description: "Compared-With:" goes with a run id; with "Run: none" leave it out'
        )
    if run is not None and run != "none" and "Compared-With" not in kinds:
        errors.append(
            f'PR description, "Run: {run}": a run id needs the line "Compared-With: <run-id>" '
            f"after it, the run it is compared with"
        )
    if compared is not None and not is_run_id(compared):
        errors.append(
            f'PR description, "Compared-With: {compared}": expected one run id, for example '
            f"Compared-With: 20261129T223523Z-baseline"
        )
    return errors


def check(title: str, branch: str, body: str, root: Path) -> list[str]:
    return check_title(title) + check_branch(branch, root) + check_body(body, branch, root)


def _escape(text: str) -> str:
    # Workflow commands treat %, CR and LF as special.
    return text.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")


def report(errors: list[str]) -> None:
    in_actions = os.environ.get("GITHUB_ACTIONS") == "true"
    if errors:
        print(f"pr convention: failed, {len(errors)} problem(s)")
        for error in errors:
            print(f"::error title=PR convention::{_escape(error)}" if in_actions else f"- {error}")
    else:
        print("pr convention: passed")

    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as out:
            if errors:
                out.write(f"## PR convention: failed, {len(errors)} problem(s)\n\n")
                out.writelines(f"- {error}\n" for error in errors)
                out.write(
                    '\nThe rules: `.specify/memory/constitution.md`, "Development Workflow" '
                    '-> "Task tracking and commits". After the title or the description is '
                    "corrected, this check runs again by itself.\n"
                )
            else:
                out.write("## PR convention: passed\n")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--title", help="the PR title (default: $PR_TITLE)")
    parser.add_argument("--branch", help="the PR's head branch (default: $PR_BRANCH)")
    parser.add_argument("--body-file", type=Path, help="a file with the PR description")
    parser.add_argument("--json", type=Path, help="the JSON of a PR from gh pr view or the API")
    parser.add_argument("--root", type=Path, default=Path("."), help="the repository root")
    args = parser.parse_args(argv)

    title = os.environ.get("PR_TITLE", "")
    branch = os.environ.get("PR_BRANCH", "")
    body = os.environ.get("PR_BODY", "")
    try:
        if args.json is not None:
            data = json.loads(args.json.read_text(encoding="utf-8"))
            title = data.get("title") or ""
            branch = data.get("headRefName") or (data.get("head") or {}).get("ref") or ""
            body = data.get("body") or ""
        if args.body_file is not None:
            body = args.body_file.read_text(encoding="utf-8")
    except (OSError, ValueError) as problem:
        print(f"pr convention: cannot read the input: {problem}", file=sys.stderr)
        return 2
    if args.title is not None:
        title = args.title
    if args.branch is not None:
        branch = args.branch

    errors = check(title, branch, body, args.root)
    report(errors)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
