"""Acceptance test of check AC-009 (specs/009-judge-and-calibration/spec.md, "Acceptance
Checks").

Six commands, each `judge make` with the stand-in judge and the calibration set of AC-001 unless
named otherwise:

1. with the run `20261105T100000Z-example-e` on a copy of `tests/data/runs-invalid-003/` (an
   incomplete run);
2. with the run `20261103T100000Z-example-c` on the copy of AC-004 (a run on the held-out set
   `harness-hxc`);
3. on `20261101T100000Z-example-a` in the copy of AC-004 with
   `tests/data/judges/harness-same-model.json`, whose judge model is the run's generation model;
4. on `20261101T100000Z-example-a` with `--calibration-dir tests/data/calibration-sets-invalid`,
   a calibration set that fails its check;
5. on `20261101T100000Z-example-a` with a calibration set built as in AC-001 but from the golden
   question set `harness-one-more`, into another directory;
6. without `--runs-dir`, so that the registry is `evals/runs/`, with `--stand-in`

→ each ends with exit code 2 and `judge make: refused`, with a reason that names the incomplete
run, the held-out set, the model, the failed calibration check, the question set, and the
stand-ins with `evals/runs` respectively; nothing is written.

Covers US1, FR-003, FR-014 and FR-027. Task T025: the copy of case 1 is `data/runs-invalid-003`;
the calibration set of case 5 is built into `data/calibration-other/` (tasks.md, T025); nothing
is written under any runs directory, `data/stand-in-requests/` or `data/rejected-judgings/`.
Each case types the build of AC-001 and its copies first, then the `judge make` of the case.
The second test compares each reason with contracts/cli.md, "`judge make`".

Workspace tier. The registry `evals/runs/` is only read: case 6 is refused at step 2, before
the run is looked for (data-model.md, "The steps of `judge make`").
"""

import pytest
from _judge_checks import BUILD, COPY, DATA, REPOSITORY, failure_text, files_under

STAND_IN_MAKE = (
    "env -u OPENAI_API_KEY python -m wixqa_rag judge make --run {run} --calibration-set example"
    " --calibration-dir {calibration_dir} --judge-config {config} --name harness"
    " --stand-in tests/data/stand-in --data-dir tests/data/harness --sets-dir tests/data/sets"
    "{runs_dir}"
)
HARNESS = "tests/data/judges/harness.json"
OTHER_BUILD = BUILD.replace("--question-set harness ", "--question-set harness-one-more ").replace(
    "--out-dir data/calibration ", "--out-dir data/calibration-other "
)


def make(run, calibration_dir="data/calibration", config=HARNESS, runs_dir="data/runs-judge"):
    return STAND_IN_MAKE.format(
        run=run,
        calibration_dir=calibration_dir,
        config=config,
        runs_dir=f" --runs-dir {runs_dir}" if runs_dir else "",
    )


# Case -> (what is typed before, the command of the case, words the reason names, the reason
# of contracts/cli.md).
CASES = {
    "incomplete-run": (
        f"{BUILD} && cp -r tests/data/runs-invalid-003 data/runs-invalid-003",
        make("20261105T100000Z-example-e", runs_dir="data/runs-invalid-003"),
        ("20261105T100000Z-example-e", "incomplete"),
        "the run 20261105T100000Z-example-e is incomplete: 3 of 8 questions asked; only a"
        " complete run is judged",
    ),
    "held-out-set": (
        f"{BUILD} && {COPY}",
        make("20261103T100000Z-example-c"),
        ("harness-hxc", "held-out"),
        "the run 20261103T100000Z-example-c is on the held-out set harness-hxc; no held-out set"
        " is judged in this feature",
    ),
    "same-model": (
        f"{BUILD} && {COPY}",
        make("20261101T100000Z-example-a", config="tests/data/judges/harness-same-model.json"),
        ("example-model",),
        "the judge model example-model is the generation model of the run"
        " 20261101T100000Z-example-a",
    ),
    "failed-calibration-check": (
        f"{BUILD} && {COPY}",
        make("20261101T100000Z-example-a", calibration_dir="tests/data/calibration-sets-invalid"),
        ("calibration", "check"),
        "the calibration set example in tests/data/calibration-sets-invalid did not pass its"
        " check (calibration check: 2 differences)",
    ),
    "other-question-set": (
        f"{BUILD} && {COPY} && {OTHER_BUILD}",
        make("20261101T100000Z-example-a", calibration_dir="data/calibration-other"),
        ("harness-one-more",),
        "the calibration set example was made from the question set harness-one-more, and the"
        " run is on harness",
    ),
    "stand-ins-with-the-registry": (
        f"{BUILD} && {COPY}",
        make("20261101T100000Z-example-a", runs_dir=None),
        ("stand-in", "evals/runs"),
        "stand-ins are not used with the registry evals/runs",
    ),
}


def written() -> dict[str, object]:
    """Every file of the places where a judging could leave something: the bytes of the files
    under `data/`, and the path, size and time of change of every file of the registry
    `evals/runs/`, which is only listed, since it is large."""
    found: dict[str, object] = dict(
        files_under(
            DATA / "runs-judge",
            DATA / "runs-invalid-003",
            DATA / "stand-in-requests",
            DATA / "rejected-judgings",
        )
    )
    registry = REPOSITORY / "evals" / "runs"
    for file in sorted(registry.rglob("*")):
        status = file.stat()
        found[file.relative_to(REPOSITORY).as_posix()] = (status.st_size, status.st_mtime_ns)
    return found


def refused(run_command, case: str):
    before_line, command, _, _ = CASES[case]
    prepared = run_command(before_line)
    assert prepared.exit_code == 0, f"the build and the copies of {case}. {failure_text(prepared)}"
    before = written()
    result = run_command(command)
    assert result.exit_code == 2, (
        f"AC-009, {case}: exit code 2 expected, got {result.exit_code}. {failure_text(result)}"
    )
    assert result.last_line == "judge make: refused", failure_text(result)
    assert written() == before, f"AC-009, {case}: nothing is written"
    assert result.settings_printed == ()
    return result


@pytest.mark.parametrize("case", list(CASES))
def test_ac_009_a_judging_that_breaks_a_rule_is_refused_before_any_call(
    run_command, judge_check_data, case
):
    """AC-009: each case ends with exit code 2 and `judge make: refused`, with a reason that
    names what the spec says; nothing is written."""
    result = refused(run_command, case)
    reasons = result.reasons
    assert len(reasons) == 1, f"AC-009, {case}: one `reason:` line; got {reasons}"
    for word in CASES[case][2]:
        assert word in reasons[0], f"AC-009, {case}: the reason names {word!r}: {reasons[0]!r}"
    assert result.lines[-2] == f"reason: {reasons[0]}"


@pytest.mark.parametrize("case", list(CASES))
def test_ac_009_the_reasons_are_those_of_the_contract(run_command, judge_check_data, case):
    """contracts/cli.md, "`judge make`", the reasons of the refusals of AC-009."""
    result = refused(run_command, case)
    assert result.reasons == [CASES[case][3]]
