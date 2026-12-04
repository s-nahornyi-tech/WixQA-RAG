"""The command lines of the acceptance checks of specs/009-judge-and-calibration/spec.md,
exactly as the spec writes them, and what the tests of those checks share.

A check that the spec writes as "the build of AC-001, followed by X" is the first command of
AC-001, `calibration build`, then `&&` and X; "the copy of AC-004" is `cp -r tests/data/runs
data/runs-judge`. Each test types the whole line once, at the repository root, with the fixture
`judge_check_data` of tests/conftest.py, which removes the paths under `data/` that the checks
name before and after the test.
"""

import json
import re
from pathlib import Path

REPOSITORY = Path(__file__).resolve().parents[2]
DATA = REPOSITORY / "data"
RUN = "20261101T100000Z-example-a"

BUILD = (
    "env -u OPENAI_API_KEY python -m wixqa_rag calibration build --question-set harness"
    " --size 4 --seed 7 --name example --out-dir data/calibration --data-dir tests/data/harness"
    " --sets-dir tests/data/sets"
)
AC_001 = (
    f"{BUILD} && cp data/calibration/example.json data/first.json && rm -r data/calibration"
    f" && {BUILD} && cmp data/first.json data/calibration/example.json"
)
CHECK = (
    "python -m wixqa_rag calibration check --name example --calibration-dir data/calibration"
    " --data-dir tests/data/harness --sets-dir tests/data/sets"
)
CHECK_INVALID = (
    "python -m wixqa_rag calibration check --name example --calibration-dir"
    " tests/data/calibration-sets-invalid --data-dir tests/data/harness --sets-dir tests/data/sets"
)
AC_002 = f"{BUILD} && {CHECK} && {CHECK_INVALID}; test $? -eq 1"

COPY = "cp -r tests/data/runs data/runs-judge"
BEFORE = f"sha256sum data/runs-judge/{RUN}/* data/calibration/* > data/before.txt"
MAKE = (
    f"env -u OPENAI_API_KEY python -m wixqa_rag judge make --run {RUN} --calibration-set example"
    " --calibration-dir data/calibration --judge-config tests/data/judges/harness.json"
    " --name harness --stand-in tests/data/stand-in --data-dir tests/data/harness"
    " --sets-dir tests/data/sets --runs-dir data/runs-judge"
)
AC_004 = f"{BUILD} && {COPY} && {BEFORE} && {MAKE} && sha256sum -c data/before.txt"

JUDGE_CHECK = (
    f"python -m wixqa_rag judge check --run {RUN} --calibration-dir data/calibration"
    " --runs-dir data/runs-judge --sets-dir tests/data/sets --data-dir tests/data/harness"
)
RUN_CHECK = "python -m wixqa_rag run check --runs-dir data/runs-judge --sets-dir tests/data/sets"
RUN_REPORT = (
    f"python -m wixqa_rag run report --run {RUN} --runs-dir data/runs-judge"
    " --sets-dir tests/data/sets"
)
AC_006 = f"{AC_004} && {JUDGE_CHECK} && {RUN_CHECK} && {RUN_REPORT}"

AC_007 = (
    f"{BUILD} && python -m wixqa_rag judge check --run {RUN} --calibration-dir data/calibration"
    " --runs-dir tests/data/judgings-invalid --sets-dir tests/data/sets"
    " --data-dir tests/data/harness"
)

# data-model.md, "The budget B of AC-008 is 0.015".
BUDGET_B = "0.015"
MAKE_BUDGET = (
    f"env -u OPENAI_API_KEY python -m wixqa_rag judge make --run {RUN} --calibration-set example"
    " --calibration-dir data/calibration --judge-config tests/data/judges/harness.json"
    f" --name budget --budget-usd {BUDGET_B} --stand-in tests/data/stand-in"
    " --data-dir tests/data/harness --sets-dir tests/data/sets --runs-dir data/runs-judge"
)
AC_008 = f"{BUILD} && {COPY} && {MAKE_BUDGET}; test $? -eq 3"

REPORT = (
    f"python -m wixqa_rag judge report --run {RUN} --judging"
    f' "$(ls data/runs-judge/{RUN}/judgings)" --calibration-dir data/calibration'
    " --runs-dir data/runs-judge --sets-dir tests/data/sets --data-dir tests/data/harness"
    " --threshold none"
)
AC_010 = f"{AC_004} && {REPORT}"
AC_011 = AC_010.replace("--threshold none", "--threshold tests/data/calibration/threshold-050.json")
AC_012 = AC_010.replace("--threshold none", "--threshold tests/data/calibration/threshold-080.json")
AC_013 = f"{AC_010} --per-item"

# FR-012: the line every report prints.
NOTE = (
    "calibration note: the errors in the calibration set are made on purpose and are easier to"
    " find than the errors of real answers, so TPR and TNR are likely higher than on real"
    " answers"
)

JUDGING_ID = re.compile(r"\d{8}T\d{6}Z-[a-z0-9]+(?:-[a-z0-9]+)*")


def value_of(lines: list[str], name: str) -> str:
    """The value of the one line `name: <value>`."""
    values = [line[len(name) + 2 :] for line in lines if line.startswith(f"{name}: ")]
    assert len(values) == 1, f"one line `{name}: ...` expected; got {values} in {lines}"
    return values[0]


def judgings_of(runs_dir: Path, run: str = RUN) -> list[str]:
    folder = runs_dir / run / "judgings"
    return sorted(p.name for p in folder.iterdir()) if folder.is_dir() else []


def read_lines(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").split("\n") if line]


def files_under(*folders: Path) -> dict[str, bytes]:
    """Every file below the folders that exist: its path from the repository root -> bytes."""
    found: dict[str, bytes] = {}
    for folder in folders:
        if folder.is_dir():
            for file in sorted(folder.rglob("*")):
                if file.is_file():
                    found[file.relative_to(REPOSITORY).as_posix()] = file.read_bytes()
        elif folder.is_file():
            found[folder.relative_to(REPOSITORY).as_posix()] = folder.read_bytes()
    return found


def failure_text(result) -> str:
    return f"Standard output:\n{result.stdout}\nStandard error:\n{result.stderr}"


def example():
    """The module `tests/unit/_judge_helpers.py`: the example data of spec 009 written out by
    hand (the item texts, the layout `judge-v1`, the stand-in's verdicts). It is loaded by its
    path, so that an acceptance test run alone finds it too."""
    import importlib.util
    import sys

    name = "_judge_helpers"
    if name not in sys.modules:
        path = REPOSITORY / "tests" / "unit" / f"{name}.py"
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


def block_ending_with(result, verdict_start: str) -> list[str]:
    """The one block of the output whose verdict line starts with `verdict_start`."""
    found = [block for block in result.blocks() if block and block[-1].startswith(verdict_start)]
    assert len(found) == 1, (
        f"one block that ends with `{verdict_start}...` expected; got {result.blocks()}. "
        f"{failure_text(result)}"
    )
    return found[0]


# --- The checks of User Story 4 on the study's records (AC-016 to AC-018) -----------------------

# The two shell assignments of AC-016 to AC-018: the run that PROJECT.md names in its line
# "- Former baseline run:" (since spec 010, FR-009, with the shell expression of its AC-005; the
# line "- Baseline run:" names the new baseline after the replacement), and the calibration set
# of its line "- Calibration set:".
BASELINE_RUN = (
    r"r=$(sed -n 's/^- Former baseline run: `\([^`]*\)`, accepted by the owner on 2026-11-30,"
    r" replaced on [0-9]\{4\}-[0-9]\{2\}-[0-9]\{2\}\.$/\1/p' PROJECT.md)"
)
# The judging of AC-016 to AC-018, named since amendment E of spec 010 (approved by the owner on
# 2026-12-03): the former baseline has two judgings since the second judging
# 20261203T165018Z-judge-001 of 2026-12-03, and the checks name the first.
BASELINE_JUDGING = "20261201T161935Z-judge-001"
CALIBRATION_SET_OF_PROJECT = r"c=$(sed -n 's/^- Calibration set: `\([^`]*\)`.*$/\1/p' PROJECT.md)"
# The judge check of AC-016 on the recorded judging, without the paid `judge make` before it.
AC_016_CHECK = f'{BASELINE_RUN} && python -m wixqa_rag judge check --run "$r"'
AC_017 = (
    f'{BASELINE_RUN} && python -m wixqa_rag judge report --run "$r" --judging'
    f" {BASELINE_JUDGING} --threshold none"
)
AC_018 = (
    f"{BASELINE_RUN} && ! grep -q 'TODO(CALIBRATION_THRESHOLD)' .specify/memory/constitution.md"
    f' && python -m wixqa_rag judge report --run "$r" --judging {BASELINE_JUDGING}'
)

PROJECT = REPOSITORY / "PROJECT.md"


def baseline_run_of_project() -> str:
    """The run of the judging of spec 009, the former baseline since spec 010 (FR-009), read
    with the expression of `BASELINE_RUN`: the one line `- Former baseline run: \\`<id>\\`,
    accepted by the owner on 2026-11-30, replaced on <day>.`"""
    found = [
        match.group(1)
        for line in PROJECT.read_text(encoding="utf-8").split("\n")
        if (
            match := re.fullmatch(
                r"- Former baseline run: `([^`]*)`, accepted by the owner on 2026-11-30,"
                r" replaced on [0-9]{4}-[0-9]{2}-[0-9]{2}\.",
                line,
            )
        )
    ]
    assert len(found) == 1, f"PROJECT.md names one former baseline run; got {found}"
    return found[0]


def calibration_set_of_project() -> str | None:
    """The calibration set of the line `- Calibration set:` of PROJECT.md, or None."""
    found = [
        match.group(1)
        for line in PROJECT.read_text(encoding="utf-8").split("\n")
        if (match := re.fullmatch(r"- Calibration set: `([^`]*)`.*", line))
    ]
    assert len(found) <= 1, f"PROJECT.md has at most one line `- Calibration set:`; got {found}"
    return found[0] if found else None


def recorded_judgings(run: str) -> list[str]:
    """The judgings recorded beside a run of the study's registry `evals/runs/`."""
    return judgings_of(REPOSITORY / "evals" / "runs", run)
