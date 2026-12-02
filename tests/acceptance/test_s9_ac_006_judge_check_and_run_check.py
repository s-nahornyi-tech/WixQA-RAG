"""Acceptance test of check AC-006 (specs/009-judge-and-calibration/spec.md, "Acceptance
Checks").

    the command of AC-004
    && python -m wixqa_rag judge check --run 20261101T100000Z-example-a
       --calibration-dir data/calibration --runs-dir data/runs-judge --sets-dir tests/data/sets
       --data-dir tests/data/harness
    && python -m wixqa_rag run check --runs-dir data/runs-judge --sets-dir tests/data/sets
    && python -m wixqa_rag run report --run 20261101T100000Z-example-a --runs-dir data/runs-judge
       --sets-dir tests/data/sets

(one line)

→ exit code 0; the judging check prints `judge check: passed`; the run check prints
`runs: 4`, `failed runs: 0`; the report prints exactly what it printed before the judging, and
no line with `correct`, `grounded`, `TPR` or `TNR`.

Covers US1, FR-016 and FR-026. Task T022: the output of `run report` is compared line by line
with its output before the judging, which the test takes first, on a fresh copy of the example
runs in the same place, with the same command; the copy is then removed and the check typed as
written. The second test reads the output of `judge check` against contracts/cli.md.

Workspace tier.
"""

import shutil

from _judge_checks import AC_006, COPY, RUN_REPORT, block_ending_with, failure_text


def report_before(run_command, judge_check_data) -> list[str]:
    before = run_command(f"{COPY} && {RUN_REPORT}")
    assert before.exit_code == 0, failure_text(before)
    shutil.rmtree(judge_check_data / "runs-judge")
    return before.lines


def test_ac_006_the_judging_passes_its_check_and_the_run_is_as_before(
    run_command, judge_check_data
):
    """AC-006: `judge check` passes; spec 2's run check still passes on the runs directory
    with a judging; `run report` prints exactly what it printed before."""
    before = report_before(run_command, judge_check_data)
    result = run_command(AC_006)

    assert result.exit_code == 0, (
        f"AC-006: exit code 0 expected, got {result.exit_code}. {failure_text(result)}"
    )
    check = block_ending_with(result, "judge check:")
    assert check[-1] == "judge check: passed", check
    runs = block_ending_with(result, "run check:")
    assert "runs: 4" in runs and "failed runs: 0" in runs, runs
    assert runs[-1] == "run check: passed"
    report = block_ending_with(result, "run report:")
    assert report == before, "FR-026: `run report` prints exactly what it printed before"
    for line in report:
        for word in ("correct", "grounded", "TPR", "TNR"):
            assert word not in line, f"FR-026: no line of `run report` holds {word!r}: {line!r}"


def test_ac_006_judge_check_prints_the_lines_of_the_contract(run_command, judge_check_data):
    """contracts/cli.md, "`judge check`": `run:`, `judgings: 1`, one line per judging with
    `complete`, and the verdict."""
    result = run_command(AC_006)
    assert result.exit_code == 0, failure_text(result)
    check = block_ending_with(result, "judge check:")
    check = [line for line in check if not line.endswith(": OK")]  # `sha256sum -c` before it
    judging = [line for line in check if line.startswith("judging ")]
    assert len(judging) == 1 and judging[0].endswith("Z-harness: complete"), check
    assert check == [
        "run: 20261101T100000Z-example-a",
        "judgings: 1",
        judging[0],
        "judge check: passed",
    ]
