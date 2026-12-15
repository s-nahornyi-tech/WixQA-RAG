r"""The command lines of the acceptance checks of specs/010-baseline-k10-judged/spec.md,
exactly as the spec writes them, and what the tests of those checks share. Nothing here is a
test, and nothing here imports the package.

In the commands, `N=…` stands for the assignment that the first paragraph of "Acceptance
Checks" gives: the current baseline of `evals/baseline.json`,

    N=$(jq -r '.baselines[] | select(.replaced == null) | .run' evals/baseline.json)

Until 2026-12-04 it was the identifier read from the line `- Baseline run:` of `PROJECT.md`;
since then the checks read the file (issue #37), and `python -m wixqa_rag baseline check`
confirms that the file and the lines of `PROJECT.md` agree. Each test types the whole line
once, at the repository root, with the fixture `run_command` of tests/conftest.py.

Since spec 013 (specs/013-baseline-k20/spec.md, FR-009, approved by the owner on 2026-12-15)
`N` names the baseline accepted on 2026-12-03, the new run of this spec, and no longer the
current baseline, which spec 013 replaces:

    N=$(jq -r '.baselines[] | select(.accepted == "2026-12-03") | .run' evals/baseline.json)

so that every check of this spec keeps checking the run it checked. Until spec 013 it was the
assignment above.

Until the owner accepts the new run (tasks.md, T026 and T029), `N` names the former baseline
`20261129T223523Z-baseline`; the tests of AC-003, AC-004, AC-005, AC-010, AC-012 and the record
test of AC-009 are red for that reason (contracts/commands.md: "Before the owner's acceptance,
`N` names the former baseline, so AC-003, AC-004, AC-009 and AC-010 can only pass after T029").
"""

import json
import re
from fractions import Fraction
from pathlib import Path

REPOSITORY = Path(__file__).resolve().parents[2]
PROJECT = REPOSITORY / "PROJECT.md"
RUNS = REPOSITORY / "evals" / "runs"
EVALS_README = REPOSITORY / "evals" / "README.md"

FORMER_BASELINE = "20261129T223523Z-baseline"
FORMER_JUDGING = "20261201T161935Z-judge-001"
# The second judging of the former baseline, of 2026-12-03 (spec, "Recorded events"; amendment E).
SECOND_FORMER_JUDGING = "20261203T165018Z-judge-001"
EXP_K10 = "20261130T004700Z-exp-k10"

# The assignment of "Acceptance Checks", first paragraph, exactly as the spec writes it.
# Spec 013, FR-009: the baseline accepted on 2026-12-03 (it was: `select(.replaced == null)`).
N = "N=$(jq -r '.baselines[] | select(.accepted == \"2026-12-03\") | .run' evals/baseline.json)"

# AC-001.
AC_001 = (
    "python -c \"import json, sys; L = lambda n: json.load(open('evals/configs/' + n + '.json'));"
    " a, b = L('baseline-001'), L('baseline-002'); assert b['name'] == 'baseline-002' and"
    " b['retrieval']['top_k'] == 10; [d.pop('name') for d in (a, b)];"
    " [d['retrieval'].pop('top_k') for d in (a, b)]; sys.exit(0 if a == b else 1)\""
)

# AC-003.
AC_003 = (
    f'{N}; test "$N" != {FORMER_BASELINE} && python -m wixqa_rag run check'
    ' && python -m wixqa_rag run check --run "$N" && python -m wixqa_rag run report --run "$N"'
)

# AC-004.
AC_004 = f'{N}; python -m wixqa_rag run compare --first {EXP_K10} --second "$N"'

# AC-005.
FORMER_N = (
    "F=$(jq -r '.baselines[] | select(.accepted == \"2026-11-30\") | .run' evals/baseline.json)"
)
AC_005 = (
    f'{N}; {FORMER_N} && test "$F" = {FORMER_BASELINE} && test -n "$N"'
    ' && test "$N" != "$F" && python -m wixqa_rag baseline check'
)

# AC-006.
AC_006 = "test -z \"$(git diff --name-status 7fde34f HEAD -- evals/runs | grep -v '^A')\""

# AC-008: the three requests, each typed without GITHUB_OUTPUT (tasks.md, T005), so that the
# script prints its outputs.
REQUEST = "LABEL={label} BRANCH=010-baseline-k10-judged bash .github/scripts/read-run-request.sh"

# AC-009, without the paid `judge make` before it: the judging is made once (tasks.md, T010).
AC_009_CHECK = f'{N}; python -m wixqa_rag judge check --run "$N"'

# AC-010.
AC_010 = (
    f'{N}; python -m wixqa_rag judge report --run "$N" --judging "$(ls evals/runs/"$N"/judgings)"'
)

# AC-011, as amendment E of 2026-12-03 writes it.
AC_011 = (
    f"python -m wixqa_rag judge check --run {FORMER_BASELINE}"
    f" && test \"$(ls evals/runs/{FORMER_BASELINE}/judgings | tr '\\n' ' ')\""
    f' = "{FORMER_JUDGING} {SECOND_FORMER_JUDGING} "'
)

# AC-013.
AC_013 = (
    r"grep -q 'Replacing the baseline' .specify/memory/constitution.md"
    r" && grep -q 'the amendment to version 2.2.0, approved by the owner' PROJECT.md"
)

# spec 009, FR-012: the line every report of a judging prints.
NOTE = (
    "calibration note: the errors in the calibration set are made on purpose and are easier to"
    " find than the errors of real answers, so TPR and TNR are likely higher than on real"
    " answers"
)
# The words of the note without its name, as a text other than the report carries it.
NOTE_WORDS = NOTE.removeprefix("calibration note: ")

THRESHOLD = Fraction(9, 10)
RUN_ID = re.compile(r"[0-9]{8}T[0-9]{6}Z-[a-z0-9]+(?:-[a-z0-9]+)*")
JUDGING_ID = RUN_ID


def failure_text(result) -> str:
    return (
        f"exit code {result.exit_code}. Standard output:\n{result.stdout}\n"
        f"Standard error:\n{result.stderr}"
    )


def baseline_run_of_project() -> str | None:
    """The current baseline of `evals/baseline.json`, as `N` reads it: the run of the one entry
    whose `replaced` is null, or None."""
    document = json.loads((REPOSITORY / "evals" / "baseline.json").read_text(encoding="utf-8"))
    found = [entry["run"] for entry in document["baselines"] if entry["replaced"] is None]
    return found[0] if len(found) == 1 else None


def new_baseline_run() -> str:
    """The new baseline run of this spec: the run that `N` names, the baseline accepted on
    2026-12-03 (spec 013, FR-009; it was: the current baseline, which is not the former
    baseline). Fails the test, and says why, while `evals/baseline.json` names no such run."""
    document = json.loads((REPOSITORY / "evals" / "baseline.json").read_text(encoding="utf-8"))
    found = [entry["run"] for entry in document["baselines"] if entry["accepted"] == "2026-12-03"]
    assert len(found) == 1, (
        "evals/baseline.json names no baseline accepted on 2026-12-03: the owner has not "
        "accepted the new run yet (FR-007, FR-010; tasks.md, T026 and T029)"
    )
    assert found[0] != FORMER_BASELINE, f"the new run is not the former baseline {FORMER_BASELINE}"
    return found[0]


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def read_lines(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").split("\n") if line]


def judgings_of(run: str) -> list[str]:
    folder = RUNS / run / "judgings"
    return sorted(p.name for p in folder.iterdir()) if folder.is_dir() else []


def value_of(lines: list[str], name: str) -> str:
    """The value of the one line `name: <value>`."""
    values = [line[len(name) + 2 :] for line in lines if line.startswith(f"{name}: ")]
    assert len(values) == 1, f"one line `{name}: ...` expected; got {values} in {lines}"
    return values[0]


def section(text: str, heading: str) -> str:
    """The lines after the one heading `heading` (a line equal to it) and before the next
    heading of the same or a higher level."""
    lines = text.split("\n")
    level = len(heading) - len(heading.lstrip("#"))
    starts = [number for number, line in enumerate(lines) if line.rstrip() == heading]
    assert len(starts) == 1, f"one heading `{heading}` expected; found {len(starts)}"
    body: list[str] = []
    for line in lines[starts[0] + 1 :]:
        stripped = line.lstrip()
        if stripped.startswith("#"):
            hashes = len(stripped) - len(stripped.lstrip("#"))
            if hashes <= level and stripped[hashes : hashes + 1] == " ":
                break
        body.append(line)
    return "\n".join(body)


def decided_list(text: str) -> str:
    """The lines of PROJECT.md between `### Decided` and `### Open`."""
    return section(text, "### Decided")


def plain(text: str) -> str:
    """The text with Markdown emphasis and backticks removed and white space made single, for
    looking up a printed value or the note in a text written by hand."""
    return re.sub(r"\s+", " ", text.replace("`", "").replace("*", ""))


def holds(text: str, value: str) -> bool:
    """Whether the printed value stands in the text, not as a part of a longer number or word:
    `16 of 41` is not found in `116 of 41`."""
    pattern = r"(?<![\w.])" + re.escape(value) + r"(?![\w])"
    return re.search(pattern, plain(text)) is not None


def holds_note(text: str) -> bool:
    return NOTE_WORDS.lower() in plain(text).lower()
