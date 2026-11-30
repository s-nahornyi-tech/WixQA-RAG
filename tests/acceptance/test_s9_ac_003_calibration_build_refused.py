"""Acceptance test of check AC-003 (specs/009-judge-and-calibration/spec.md, "Acceptance
Checks").

    the command of AC-001 with --question-set harness-hxc
      → exit code 2 and `calibration build: refused`, with a reason that names the held-out set;
    the build of AC-001 run a second time without removing data/calibration
      → exit code 2 and `calibration build: refused`, with a reason that names the existing set;
    in both cases nothing is written.

Covers US2 and FR-008. Task T012: both refusals, the reasons, and nothing written, read as the
files under `data/calibration/` (and `data/first.json`) before and after. "The command of
AC-001 with `--question-set harness-hxc`" is the whole line of AC-001 with the option changed
in both builds; the first build is refused, so `&&` ends the line there. The second test reads
the two `reason:` lines against contracts/cli.md, "`calibration build`".

Workspace tier. The fixture `judge_check_data` removes the paths before and after.
"""

from _judge_checks import AC_001, BUILD, DATA, failure_text, files_under

HELD_OUT = AC_001.replace("--question-set harness ", "--question-set harness-hxc ")

# contracts/cli.md, "`calibration build`", "Refused, AC-003".
REASON_HELD_OUT = (
    "the question set harness-hxc is a held-out set; a calibration set is made from the golden"
    " set only"
)
REASON_EXISTS = (
    "the calibration set example already exists in data/calibration; a calibration set is"
    " written once"
)


def written() -> dict[str, bytes]:
    return files_under(DATA / "calibration", DATA / "first.json")


def test_ac_003_a_held_out_set_is_refused_and_nothing_is_written(run_command, judge_check_data):
    """AC-003, first case: FR-008, "A held-out set MUST NOT be used to build one"."""
    assert HELD_OUT.count("--question-set harness-hxc ") == 2
    result = run_command(HELD_OUT)

    assert result.exit_code == 2, (
        f"AC-003: exit code 2 expected, got {result.exit_code}. {failure_text(result)}"
    )
    assert result.last_line == "calibration build: refused", failure_text(result)
    reasons = result.reasons
    assert len(reasons) == 1, f"AC-003: one `reason:` line; got {reasons}"
    assert "harness-hxc" in reasons[0] and "held-out" in reasons[0], (
        f"AC-003: the reason names the held-out set; got {reasons[0]!r}"
    )
    assert written() == {}, "AC-003: nothing is written"


def test_ac_003_a_second_build_of_the_same_name_is_refused_and_writes_nothing(
    run_command, judge_check_data
):
    """AC-003, second case: FR-008, "A calibration set is written once"; plan.md, "Points the
    spec leaves open", 11: a record of that name in the output directory."""
    first = run_command(BUILD)
    assert first.exit_code == 0, f"the first build is done. {failure_text(first)}"
    before = written()
    assert list(before) == ["data/calibration/example.json"]

    result = run_command(BUILD)
    assert result.exit_code == 2, (
        f"AC-003: exit code 2 expected, got {result.exit_code}. {failure_text(result)}"
    )
    assert result.last_line == "calibration build: refused", failure_text(result)
    reasons = result.reasons
    assert len(reasons) == 1 and "example" in reasons[0], (
        f"AC-003: the reason names the existing set; got {reasons}"
    )
    assert written() == before, "AC-003: nothing is written; the record stays as it was"


def test_ac_003_the_reasons_are_those_of_the_contract(run_command, judge_check_data):
    """contracts/cli.md, "`calibration build`": the two `reason:` lines, each followed by the
    verdict line."""
    result = run_command(HELD_OUT)
    assert result.lines[-2:] == [f"reason: {REASON_HELD_OUT}", "calibration build: refused"], (
        failure_text(result)
    )
    run_command(BUILD)
    result = run_command(BUILD)
    assert result.lines[-2:] == [f"reason: {REASON_EXISTS}", "calibration build: refused"], (
        failure_text(result)
    )
