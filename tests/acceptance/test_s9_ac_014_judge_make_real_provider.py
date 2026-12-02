"""Acceptance test of check AC-014 (specs/009-judge-and-calibration/spec.md, "Acceptance
Checks"; task T047).

    <the build of AC-001>
    && cp -r tests/data/runs data/runs-judge
    && python -m wixqa_rag judge make --run 20261101T100000Z-example-a --calibration-set example
       --calibration-dir data/calibration --judge-config evals/judges/judge-001.json
       --name provider --budget-usd 0.10 --data-dir tests/data/harness
       --sets-dir tests/data/sets --runs-dir data/runs-judge

(one line)

→ exit code 0; the output contains `items judged: 16`, `questions judged: 4`,
`judging complete: yes`, `record check: passed` and `judge make: done`. It shows that the
provider accepts the requests of the judge before the baseline is judged.

Covers US1, FR-001 and FR-018. Task T047 adds `replies off price: 0`: every reply was billed at
the prices of `judge-001` (contracts/cli.md, "`judge make`"; research.md, section 8).

**This test spends money.** It calls the judge's provider, OpenAI `gpt-6.1-terra`, for the 16
items of the calibration set `example` and the 8 requests of the four answered questions of the
example run, with a budget of 0.10 US dollar. It carries the marker `paid`. Every selection of
tests in this repository leaves `paid` out, in a workspace, in `checks` and in the scopes
`example` and `full` of `acceptance`; it runs for the label `acceptance:paid` alone, which a
person sets after the owner's go-ahead (tasks.md, T063). An agent never runs it with a key.
Typed without the key, `judge make` ends at step 13 as `not carried out`, with a reason that
names `OPENAI_API_KEY`, and the test fails at its first assertion; nothing is sent to a
provider (tasks.md, T053 and T082).

What the test reads besides the lines of the check comes from the record and holds no result
that the documents fix: one judging in the run's directory, made without stand-ins with the
judge config `judge-001`, the budget of 0.10, and what was spent not above it and not below the
costs of the entries (J14). The verdicts, the reasons, the token counts and the reported model
are not judged here: an agent reads them from the log and the record and reports them as they
are (tasks.md, T063).

**What the test leaves in place.** The output of the command line stands in the report of the
test (`run_command` prints it), and what the command wrote under `data/` (the calibration set,
the judging in `data/runs-judge/`, a record that failed its check in `data/rejected-judgings/`)
is not removed after the test (the fixture `judge_check_data_kept`). `data/` is ignored by Git;
nothing is recorded in the repository.
"""

import json
from fractions import Fraction

import pytest
from _judge_checks import (
    BUILD,
    COPY,
    JUDGING_ID,
    REPOSITORY,
    RUN,
    block_ending_with,
    failure_text,
    judgings_of,
    read_lines,
    value_of,
)

pytestmark = pytest.mark.paid

MAKE_WITH_THE_PROVIDER = (
    f"python -m wixqa_rag judge make --run {RUN} --calibration-set example"
    " --calibration-dir data/calibration --judge-config evals/judges/judge-001.json"
    " --name provider --budget-usd 0.10 --data-dir tests/data/harness"
    " --sets-dir tests/data/sets --runs-dir data/runs-judge"
)
AC_014 = f"{BUILD} && {COPY} && {MAKE_WITH_THE_PROVIDER}"

LINES_OF_THE_SPEC = (
    "items judged: 16",
    "questions judged: 4",
    "judging complete: yes",
    "record check: passed",
    "judge make: done",
)


def test_ac_014_the_provider_judges_the_example_within_0_10(run_command, judge_check_data_kept):
    """AC-014: with the real provider and a budget of 0.10 US dollar, the 16 items and the four
    answered questions of the example are judged, the judging is complete and its record passes
    its check; every reply was billed at the recorded prices."""
    evals_before = sorted(
        p.relative_to(REPOSITORY).as_posix() for p in REPOSITORY.glob("evals/**/*")
    )

    result = run_command(AC_014)

    assert result.exit_code == 0, (
        f"AC-014: exit code 0 expected, got {result.exit_code}. {failure_text(result)}"
    )
    assert result.settings_printed == (), "FR-027: the key appears in no output"
    lines = block_ending_with(result, "judge make:")
    for line in LINES_OF_THE_SPEC:
        assert line in lines, f"AC-014: the output contains `{line}`; got {lines}"
    assert lines[-1] == "judge make: done"
    assert "replies off price: 0" in lines, (
        f"task T047: every reply was billed at the prices of judge-001; got {lines}"
    )
    assert not [line for line in lines if line.startswith("stand-ins:")], (
        'contracts/cli.md, "`judge make`": without `--stand-in` the output has no such line'
    )

    runs = judge_check_data_kept / "runs-judge"
    judgings = judgings_of(runs)
    assert len(judgings) == 1, f"one judging in the run's directory; got {judgings}"
    judging = judgings[0]
    assert JUDGING_ID.fullmatch(judging) and judging.endswith("Z-provider"), judging
    assert value_of(lines, "judging") == judging
    folder = runs / RUN / "judgings" / judging
    document = json.loads((folder / "judging.json").read_text(encoding="utf-8"))
    assert document["stand_ins"] is False, "AC-014: the judging is made with the real provider"
    assert document["judge_config_file"] == "evals/judges/judge-001.json"
    assert document["judge_config"] == json.loads(
        (REPOSITORY / "evals" / "judges" / "judge-001.json").read_text(encoding="utf-8")
    ), "FR-001: the judging copies the judge config as read"
    assert document["calibration_set"]["name"] == "example"
    assert document["budget_usd"] == pytest.approx(0.10, abs=1e-12)
    assert document["replies_off_price"] == 0
    summary = json.loads((folder / "summary.json").read_text(encoding="utf-8"))
    assert summary["complete"] is True
    assert summary["items"]["judged"] == 16 and summary["questions"]["judged"] == 4

    costs = sum(
        Fraction(str(entry["cost_usd"]))
        for name in ("items.jsonl", "questions.jsonl")
        for entry in read_lines(folder / name)
    )
    spent = Fraction(str(document["spent_usd"]))
    assert costs <= spent <= Fraction("0.10"), (
        f"FR-017 and J14: the costs of the entries {float(costs)} <= spent {float(spent)} <= 0.10"
    )

    evals_after = sorted(
        p.relative_to(REPOSITORY).as_posix() for p in REPOSITORY.glob("evals/**/*")
    )
    assert evals_after == evals_before, "nothing is recorded in the repository"
