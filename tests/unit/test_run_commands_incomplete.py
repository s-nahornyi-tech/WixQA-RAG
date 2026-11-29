"""What the three `run` commands print for an incomplete run (task T027 of spec 3): `report`,
`check` and `compare` of `src/wixqa_rag/runs.py`, on the command line.

Covers:

- spec 3's spec.md, FR-032 (a comparison with an incomplete run is refused, with a reason
  that names the run) and FR-034 (the report of an incomplete run, the check of its record
  and the check of the registry state that the run is incomplete and how many of its
  questions were asked; "For a complete run every number, every line of output and every
  file is as spec 2 defines it today"), and SC-009;
- spec 2's contracts/cli.md, "`run report`", "`run check`" and "`run compare`", as edited by
  spec 3, and spec 3's contracts/cli.md, "`run report`, `run check`, `run compare`: what an
  incomplete run adds": the line `incomplete run: <m> of <n> questions asked` after
  `questions:`; `, not_asked <k>` at the end of each `status,` line; `<m> questions asked`
  in the cost and latency lines; the line `incomplete runs: <n>` of the registry check after
  `runs on held-out sets:`, when the registry holds one; the reason `<ID> is an incomplete
  run: <m> of <n> questions asked` and `run compare: refused`.

Every command is typed in a temporary repository root with a copy of
`tests/data/runs-invalid-003` and of `tests/data/sets`, the fixture `skeleton_registry` of
tests/conftest.py. The numbers of the report of `example-e` are those of spec 3's
data-model.md, "The numbers of `example-e`", in the forms of spec 2's contracts/cli.md: four
digits for a mean and a share, eight for a cost, three for a latency, and `undefined` for a
number that is `null`. No command reaches the store or a provider. Documents named without a
spec are those of specs/002-evaluation-harness/ as edited on 2026-11-29.
"""

import shutil
from pathlib import Path

import pytest

EXAMPLE_RUNS = Path(__file__).resolve().parents[1] / "data" / "runs"

RUN_A = "20261101T100000Z-example-a"
RUN_C = "20261103T100000Z-example-c"
RUN_E = "20261105T100000Z-example-e"
OTHER_ORDER = "20261101T100700Z-other-order"
NO_CONTEXT = "20261101T100800Z-no-context"
ASKED_AFTER = "20261105T100100Z-asked-after-not-asked"
WITH_LATENCY = "20261105T100200Z-not-asked-with-latency"
INCOMPLETE_BASELINE = "20261105T100300Z-incomplete-baseline"
DEFECTIVE = (OTHER_ORDER, NO_CONTEXT, ASKED_AFTER, WITH_LATENCY, INCOMPLETE_BASELINE)
BUILT = "20261106T100000Z-built"

DIRECTORIES = "--runs-dir data/runs-invalid-003 --sets-dir data/sets"
NO_SETTINGS = {"DATABASE_URL": None, "OPENAI_API_KEY": None}

FIVE_COUNTS = "no_answer 0, error 0, timeout 0, call_limit 0"

# The report of `example-e`: spec 3's contracts/cli.md gives the lines that AC-021 reads for
# the run of that check; these are the same lines with the numbers of `example-e`.
REPORT_E = [
    f"run: {RUN_E}",
    "question set: harness (golden)",
    "questions: 8",
    "incomplete run: 3 of 8 questions asked",
    f"status, all questions: 8 questions, answered 3, {FIVE_COUNTS}, not_asked 5",
    f"status, single-article: 4 questions, answered 2, {FIVE_COUNTS}, not_asked 2",
    f"status, multi-article: 4 questions, answered 1, {FIVE_COUNTS}, not_asked 3",
    "generation list, all questions: 3 questions, mean share_found 0.5000,"
    " all_found 1 of 3 (0.3333)",
    "generation list, single-article: 2 questions, mean share_found 0.5000,"
    " all_found 1 of 2 (0.5000)",
    "generation list, multi-article: 1 questions, mean share_found 0.5000,"
    " all_found 0 of 1 (0.0000)",
    "retrieved list, all questions: 3 questions, mean share_found 0.8333,"
    " all_found 2 of 3 (0.6667)",
    "retrieved list, single-article: 2 questions, mean share_found 1.0000,"
    " all_found 2 of 2 (1.0000)",
    "retrieved list, multi-article: 1 questions, mean share_found 0.5000,"
    " all_found 0 of 1 (0.0000)",
    "retrieval misses: 2",
    "  hxa-002",
    "  hxa-003",
    "questions without gold articles: 0",
    "cost_usd answering, all questions: 3 questions asked, total 0.00480000,"
    " per question 0.00160000",
    "cost_usd answering, single-article: 2 questions asked, total 0.00240000,"
    " per question 0.00120000",
    "cost_usd answering, multi-article: 1 questions asked, total 0.00240000,"
    " per question 0.00240000",
    "latency_seconds, all questions: 3 questions asked, median 2.000, p95 3.000",
    "latency_seconds, single-article: 2 questions asked, median 1.500, p95 2.000",
    "latency_seconds, multi-article: 1 questions asked, median 3.000, p95 3.000",
]
PER_QUESTION_E = [
    "per question: 8",
    "  hxa-001: answered; generation list 1 of 1, all_found 1; retrieved list 1 of 1, all_found 1",
    "  hxa-002: answered; generation list 0 of 1, all_found 0; retrieved list 1 of 1, all_found 1",
    "  hxa-003: answered; generation list 1 of 2, all_found 0; retrieved list 1 of 2, all_found 0",
    "  hxa-004: not_asked; generation list absent; retrieved list absent",
    "  hxa-005: not_asked; generation list absent; retrieved list absent",
    "  hxb-001: not_asked; generation list absent; retrieved list absent",
    "  hxb-002: not_asked; generation list absent; retrieved list absent",
    "  hxb-003: not_asked; generation list absent; retrieved list absent",
]
# Spec 2's contracts/cli.md, "`run report`": the report of `example-a`, a complete run.
REPORT_A = [
    f"run: {RUN_A}",
    "question set: harness (golden)",
    "questions: 8",
    "status, all questions: 8 questions, answered 4, no_answer 1, error 1, timeout 1, call_limit 1",
    "status, single-article: 4 questions, answered 2, no_answer 0, error 1, timeout 0,"
    " call_limit 1",
    "status, multi-article: 4 questions, answered 2, no_answer 1, error 0, timeout 1, call_limit 0",
    "generation list, all questions: 6 questions, mean share_found 0.5278,"
    " all_found 2 of 6 (0.3333)",
    "generation list, single-article: 3 questions, mean share_found 0.3333,"
    " all_found 1 of 3 (0.3333)",
    "generation list, multi-article: 3 questions, mean share_found 0.7222,"
    " all_found 1 of 3 (0.3333)",
    "retrieved list, all questions: 7 questions, mean share_found 0.7857,"
    " all_found 5 of 7 (0.7143)",
    "retrieved list, single-article: 3 questions, mean share_found 0.6667,"
    " all_found 2 of 3 (0.6667)",
    "retrieved list, multi-article: 4 questions, mean share_found 0.8750,"
    " all_found 3 of 4 (0.7500)",
    "retrieval misses: 4",
    "  hxa-002",
    "  hxa-003",
    "  hxa-004",
    "  hxb-002",
    "questions without gold articles: 0",
    "cost_usd answering, all questions: 8 questions, total 0.01280000, per question 0.00160000",
    "cost_usd answering, single-article: 4 questions, total 0.00600000, per question 0.00150000",
    "cost_usd answering, multi-article: 4 questions, total 0.00680000, per question 0.00170000",
    "latency_seconds, all questions: 8 questions, median 4.500, p95 30.000",
    "latency_seconds, single-article: 4 questions, median 3.500, p95 7.000",
    "latency_seconds, multi-article: 4 questions, median 6.000, p95 30.000",
]
# Spec 3's data-model.md, "`tests/data/runs-invalid-003/`": the one difference of each record.
THE_ONE_DIFFERENCE = {
    OTHER_ORDER: "hxa-002 stands before hxa-001; the question set has them in the other order",
    NO_CONTEXT: "hxa-001 has the status answered and no context",
    ASKED_AFTER: "hxb-003 has the status answered after hxa-004, which was not asked",
    WITH_LATENCY: "hxa-004 has the status not_asked and a latency_seconds",
    INCOMPLETE_BASELINE: f"the baseline {RUN_E} is an incomplete run: 3 of 8 questions asked",
}
INCOMPLETE_E = f"{RUN_E} is an incomplete run: 3 of 8 questions asked"


@pytest.fixture
def typed(skeleton_registry, run_command):
    """Type a command of the program in the temporary repository root, without settings."""

    def command(arguments: str):
        return run_command(
            f"python -m wixqa_rag {arguments}", cwd=skeleton_registry.root, env=NO_SETTINGS
        )

    return command


def two_asked(skeleton_registry) -> str:
    """Build the record of a run on `harness` that stopped before `hxa-003`: the entries of
    `hxa-001` and `hxa-002` of `example-e` and six `not_asked` entries. The summary is
    written by hand: both asked questions are single-article; the generation list of
    `hxa-001` holds its gold article and that of `hxa-002` does not; both retrieved lists
    hold theirs; each cost 0.0012; the latencies are 1.0 and 2.0. No multi-article question
    was asked."""
    skeleton_registry.copy_run(RUN_E, BUILT)
    skeleton_registry.change_entries(
        BUILT, lambda entries: entries.__setitem__(2, {**entries[3], "question_id": "hxa-003"})
    )
    statuses = ("answered", "no_answer", "error", "timeout", "call_limit", "not_asked")
    asked = {
        "generation_list": {
            "questions": 2,
            "mean_share_found": 0.5,
            "all_found": 1,
            "share_all_found": 0.5,
        },
        "retrieved_list": {
            "questions": 2,
            "mean_share_found": 1.0,
            "all_found": 2,
            "share_all_found": 1.0,
        },
        "cost_usd": {"total": 0.0024, "per_question": 0.0012},
        "latency_seconds": {"median": 1.5, "p95": 2.0},
    }
    no_list = {"questions": 0, "mean_share_found": None, "all_found": 0, "share_all_found": None}

    def change(summary: dict) -> None:
        summary["breakdowns"] = {
            "all": {
                "questions": 8,
                "status": dict(zip(statuses, (2, 0, 0, 0, 0, 6), strict=True)),
                **asked,
            },
            "single_article": {
                "questions": 4,
                "status": dict(zip(statuses, (2, 0, 0, 0, 0, 2), strict=True)),
                **asked,
            },
            "multi_article": {
                "questions": 4,
                "status": dict(zip(statuses, (0, 0, 0, 0, 0, 4), strict=True)),
                "generation_list": no_list,
                "retrieved_list": no_list,
                "cost_usd": {"total": 0.0, "per_question": None},
                "latency_seconds": {"median": None, "p95": None},
            },
        }
        summary["retrieval_misses"] = ["hxa-002"]

    skeleton_registry.change_summary(BUILT, change)
    return BUILT


# --- `run report` -------------------------------------------------------------------------------


def test_the_report_of_an_incomplete_run_is_the_one_of_the_contract(typed):
    """contracts/cli.md, "`run report`", as edited: for an incomplete run "the line
    `incomplete run: <m> of <n> questions asked` follows `questions:`; each of the three
    `status,` lines ends with `, not_asked <k>`; and the cost and latency lines state `<m>
    questions asked` in place of `<n> questions`, with the number of questions of the
    breakdown that were asked". Every line of the report of `example-e`, in order (FR-034)."""
    result = typed(f"run report --run {RUN_E} {DIRECTORIES}")

    assert result.exit_code == 0, result.stdout
    assert result.lines == [*REPORT_E, "run report: done"]
    assert result.settings_printed == ()


def test_the_report_of_an_incomplete_run_lists_a_question_that_was_not_asked(typed):
    """contracts/cli.md, "`run report`": with `--per-question`, one line per question in the
    order of the set, with its status; "A list that was not produced is `absent`". A
    question that was not asked has the status `not_asked` and both lists absent (FR-034;
    contracts/harness.md: `per_question` gives `None` for both lists)."""
    result = typed(f"run report --run {RUN_E} --per-question {DIRECTORIES}")

    assert result.exit_code == 0, result.stdout
    assert result.lines == [*REPORT_E, *PER_QUESTION_E, "run report: done"]


def test_the_report_counts_no_question_that_was_not_asked_as_a_retrieval_miss(typed):
    """FR-034 and User Story 3, scenario 3: the report "counts `not_asked` apart from the
    other statuses, and counts no such question as a retrieval miss". The two misses of
    `example-e` are asked questions; `hxa-004` and `hxb-002`, misses of `example-a`, were not
    asked here."""
    result = typed(f"run report --run {RUN_E} {DIRECTORIES}")

    assert "incomplete run: 3 of 8 questions asked" in result.lines
    start = result.lines.index("retrieval misses: 2")
    assert result.lines[start + 1 : start + 3] == ["  hxa-002", "  hxa-003"]
    assert "  hxa-004" not in result.lines and "  hxb-002" not in result.lines


def test_the_report_of_a_breakdown_in_which_no_question_was_asked(typed, skeleton_registry):
    """FR-034 and data-model.md, "Summary": "A number whose denominator is 0 is `null`", and
    contracts/cli.md prints `undefined` for it. In a run that stopped before `hxa-003` no
    multi-article question was asked: the breakdown still has its 4 questions, all counted as
    `not_asked`, and its cost and latency lines state `0 questions asked`."""
    run = two_asked(skeleton_registry)

    result = typed(f"run report --run {run} {DIRECTORIES}")

    assert result.exit_code == 0, result.stdout
    assert result.last_line == "run report: done"
    for line in (
        "incomplete run: 2 of 8 questions asked",
        f"status, all questions: 8 questions, answered 2, {FIVE_COUNTS}, not_asked 6",
        f"status, single-article: 4 questions, answered 2, {FIVE_COUNTS}, not_asked 2",
        f"status, multi-article: 4 questions, answered 0, {FIVE_COUNTS}, not_asked 4",
        "generation list, multi-article: 0 questions, mean share_found undefined,"
        " all_found 0 of 0 (undefined)",
        "retrieval misses: 1",
        "cost_usd answering, all questions: 2 questions asked, total 0.00240000,"
        " per question 0.00120000",
        "cost_usd answering, multi-article: 0 questions asked, total 0.00000000,"
        " per question undefined",
        "latency_seconds, all questions: 2 questions asked, median 1.500, p95 2.000",
        "latency_seconds, multi-article: 0 questions asked, median undefined, p95 undefined",
    ):
        assert line in result.lines, f"the report lacks the line `{line}`:\n{result.stdout}"


def test_the_report_of_a_complete_run_is_unchanged(typed):
    """tasks.md of spec 3, T027: "that they do not print them for a complete one"; FR-034:
    "For a complete run every number, every line of output and every file is as spec 2
    defines it today". The report of `example-a` is the one of spec 2's contract: no line
    `incomplete run:`, five counts in each `status,` line, `<n> questions` in the cost and
    latency lines."""
    result = typed(f"run report --run {RUN_A} {DIRECTORIES}")

    assert result.exit_code == 0, result.stdout
    assert result.lines == [*REPORT_A, "run report: done"]
    assert not [line for line in result.lines if "not_asked" in line or "asked" in line]


@pytest.mark.parametrize("run", [ASKED_AFTER, WITH_LATENCY])
def test_no_report_is_made_from_an_incomplete_record_that_fails_its_check(typed, run):
    """contracts/cli.md, "`run report`": "The record does not pass its check": `reason: the
    run check failed for <ID>` and `run report: refused`. That holds for a record whose
    defect is one of the rules of `not_asked` (FR-033)."""
    result = typed(f"run report --run {run} {DIRECTORIES}")

    assert result.exit_code == 2
    assert result.lines == [f"reason: the run check failed for {run}", "run report: refused"]


def test_a_report_is_made_from_example_e_although_it_is_incomplete(typed):
    """FR-033: "being incomplete is not a defect of a record": the report of an incomplete
    run that passes its check is made, and it is not refused."""
    result = typed(f"run report --run {RUN_E} {DIRECTORIES}")

    assert result.exit_code == 0, result.stdout
    assert result.last_line == "run report: done"
    assert result.reasons == []


# --- `run check --run` --------------------------------------------------------------------------


def test_the_check_of_an_incomplete_run_states_how_many_questions_were_asked(typed):
    """contracts/cli.md, "`run check`", as edited: "for an incomplete run the line
    `incomplete run: <m> of <n> questions asked` follows `questions:`, also when the check
    passes"."""
    result = typed(f"run check --run {RUN_E} {DIRECTORIES}")

    assert result.exit_code == 0, result.stdout
    assert result.lines == [
        f"run: {RUN_E}",
        "question set: harness (golden)",
        "questions: 8",
        "incomplete run: 3 of 8 questions asked",
        "run check: passed",
    ]


@pytest.mark.parametrize(
    ("run", "asked"), [(ASKED_AFTER, 4), (WITH_LATENCY, 3)], ids=["asked-after", "with-latency"]
)
def test_the_check_of_an_incomplete_run_that_fails_states_it_too(typed, run, asked):
    """contracts/cli.md, as edited: the line is printed for an incomplete run, "also when
    the check passes": so when it fails as well. The number asked is the number of entries
    with another status than `not_asked`. The difference follows, then the verdict."""
    result = typed(f"run check --run {run} {DIRECTORIES}")

    assert result.exit_code == 1, result.stdout
    assert result.lines == [
        f"run: {run}",
        "question set: harness (golden)",
        "questions: 8",
        f"incomplete run: {asked} of 8 questions asked",
        f"difference: {THE_ONE_DIFFERENCE[run]}",
        "run check: failed",
    ]


def test_the_check_of_an_experiment_whose_baseline_is_incomplete(typed):
    """contracts/cli.md, "`run check`": "For an experiment run the line `baseline: <run id>`
    follows `questions:`"; the run of `incomplete-baseline` is itself incomplete, so both
    lines stand between `questions:` and the difference: `baseline:` first, then `incomplete
    run:` (coordinator's reading of 2026-11-29, written into the contract)."""
    result = typed(f"run check --run {INCOMPLETE_BASELINE} {DIRECTORIES}")

    assert result.exit_code == 1, result.stdout
    assert result.lines == [
        f"run: {INCOMPLETE_BASELINE}",
        "question set: harness (golden)",
        "questions: 8",
        f"baseline: {RUN_E}",
        "incomplete run: 3 of 8 questions asked",
        f"difference: {THE_ONE_DIFFERENCE[INCOMPLETE_BASELINE]}",
        "run check: failed",
    ]


def test_the_check_of_a_complete_run_is_unchanged(typed):
    """T027: "that they do not print them for a complete one". The check of `example-a`
    prints the four lines of spec 2's contract and no line `incomplete run:`."""
    result = typed(f"run check --run {RUN_A} {DIRECTORIES}")

    assert result.exit_code == 0, result.stdout
    assert result.lines == [
        f"run: {RUN_A}",
        "question set: harness (golden)",
        "questions: 8",
        "run check: passed",
    ]


@pytest.mark.parametrize("run", [OTHER_ORDER, NO_CONTEXT])
def test_the_check_of_a_complete_run_that_fails_has_no_line_on_an_incomplete_run(typed, run):
    """FR-034: the line belongs to an incomplete run only. The two defective records built
    from `example-a` are complete runs: their check prints the identity, the one difference
    and the verdict."""
    result = typed(f"run check --run {run} {DIRECTORIES}")

    assert result.exit_code == 1, result.stdout
    assert result.lines == [
        f"run: {run}",
        "question set: harness (golden)",
        "questions: 8",
        f"difference: {THE_ONE_DIFFERENCE[run]}",
        "run check: failed",
    ]


# --- `run check` of a registry ------------------------------------------------------------------


def test_the_check_of_the_registry_reports_its_incomplete_runs(typed):
    """contracts/cli.md, "`run check`", as edited: "when the registry holds at least one
    incomplete run, the line `incomplete runs: <n>` follows `runs on held-out sets:`. ... A
    run is counted as incomplete when its results can be read and hold at least one
    `not_asked` entry, whether or not the record passes its check". Four of the seven records
    hold one; five fail, each with its one difference, printed with the run in front."""
    result = typed(f"run check {DIRECTORIES}")

    assert result.exit_code == 1, result.stdout
    assert result.lines[:5] == [
        "runs: 7",
        "failed runs: 5",
        "runs on golden sets: 7",
        "runs on held-out sets: 0",
        "incomplete runs: 4",
    ]
    assert sorted(result.lines[5:-1]) == sorted(
        f"difference: {run}: {THE_ONE_DIFFERENCE[run]}" for run in DEFECTIVE
    )
    assert result.last_line == "run check: failed"


def test_a_registry_with_an_incomplete_run_that_passes_passes(typed, skeleton_registry):
    """FR-033 and FR-034: "being incomplete is not a defect of a record", and "the check of
    the registry MUST report the number of incomplete runs it holds". A registry of
    `example-a` and `example-e` passes and reports one incomplete run."""
    for run in DEFECTIVE:
        skeleton_registry.remove_run(run)

    result = typed(f"run check {DIRECTORIES}")

    assert result.exit_code == 0, result.stdout
    assert result.lines == [
        "runs: 2",
        "failed runs: 0",
        "runs on golden sets: 2",
        "runs on held-out sets: 0",
        "incomplete runs: 1",
        "run check: passed",
    ]


def test_a_registry_without_an_incomplete_run_prints_no_fifth_line(typed, skeleton_registry):
    """contracts/cli.md, as edited: "A registry without an incomplete run prints the four
    lines above and no fifth." Here the three complete records of the registry: one passes
    and two fail."""
    for run in (RUN_E, ASKED_AFTER, WITH_LATENCY, INCOMPLETE_BASELINE):
        skeleton_registry.remove_run(run)

    result = typed(f"run check {DIRECTORIES}")

    assert result.exit_code == 1, result.stdout
    assert result.lines[:4] == [
        "runs: 3",
        "failed runs: 2",
        "runs on golden sets: 3",
        "runs on held-out sets: 0",
    ]
    assert not [line for line in result.lines if line.startswith("incomplete runs:")]
    assert sorted(result.lines[4:-1]) == sorted(
        f"difference: {run}: {THE_ONE_DIFFERENCE[run]}" for run in (OTHER_ORDER, NO_CONTEXT)
    )


def test_a_registry_of_complete_runs_that_pass_is_checked_as_before(typed, skeleton_registry):
    """T027 and FR-034: for a registry of complete runs the output is that of spec 2: four
    lines and the verdict."""
    for run in (RUN_E, *DEFECTIVE):
        skeleton_registry.remove_run(run)

    result = typed(f"run check {DIRECTORIES}")

    assert result.exit_code == 0, result.stdout
    assert result.lines == [
        "runs: 1",
        "failed runs: 0",
        "runs on golden sets: 1",
        "runs on held-out sets: 0",
        "run check: passed",
    ]


# --- `run compare` ------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("first", "second"), [(RUN_A, RUN_E), (RUN_E, RUN_A)], ids=["second", "first"]
)
def test_a_comparison_with_an_incomplete_run_is_refused_in_either_position(typed, first, second):
    """tasks.md of spec 3, T027: "the refusal of `run compare` with its reason, in either
    position of the incomplete run"; contracts/cli.md, "`run compare`", as edited: `reason:
    <ID> is an incomplete run: <m> of <n> questions asked` and `run compare: refused`, exit
    code 2 (FR-032). Nothing of a comparison is printed."""
    result = typed(f"run compare --first {first} --second {second} {DIRECTORIES}")

    assert result.exit_code == 2, result.stdout
    assert result.lines == [f"reason: {INCOMPLETE_E}", "run compare: refused"]
    assert result.settings_printed == ()


def test_a_comparison_of_two_incomplete_runs_is_refused(typed, skeleton_registry):
    """FR-032: "A comparison of two runs MUST be refused when one of them is incomplete,
    with a reason that names the run." With two incomplete runs that pass their check, the
    comparison is refused, and a reason names an incomplete run with the number of its
    questions that were asked."""
    other = two_asked(skeleton_registry)

    result = typed(f"run compare --first {RUN_E} --second {other} {DIRECTORIES}")

    assert result.exit_code == 2, result.stdout
    assert result.last_line == "run compare: refused"
    assert set(result.reasons) & {
        INCOMPLETE_E,
        f"{other} is an incomplete run: 2 of 8 questions asked",
    }, result.reasons
    assert not [line for line in result.lines if line.startswith(("compared:", "gained:"))]


@pytest.mark.parametrize(
    ("first", "second"), [(RUN_A, WITH_LATENCY), (WITH_LATENCY, RUN_E)], ids=["second", "first"]
)
def test_an_incomplete_record_that_fails_its_check_is_refused_for_its_check(typed, first, second):
    """contracts/cli.md, "`run compare`": step 2, both records pass their check, comes before
    the refusal of an incomplete run (coordinator's reading of 2026-11-29, written into the
    contract). `not-asked-with-latency` is incomplete and fails its check: the reason is the
    failed check."""
    result = typed(f"run compare --first {first} --second {second} {DIRECTORIES}")

    assert result.exit_code == 2, result.stdout
    assert result.lines == [
        f"reason: the run check failed for {WITH_LATENCY}",
        "run compare: refused",
    ]


@pytest.mark.parametrize("incomplete_first", [True, False], ids=["first", "second"])
def test_an_incomplete_run_on_another_question_set_is_refused_for_the_set(
    typed, skeleton_registry, incomplete_first
):
    """contracts/cli.md, "`run compare`": step 3, both runs are on the same question set,
    comes before the refusal of an incomplete run (the same reading). `example-c` of spec 2
    is a complete run on `harness-hxc`; compared with `example-e`, on `harness`, the reason
    is the two question sets, in the order of the two runs."""
    shutil.copytree(EXAMPLE_RUNS / RUN_C, skeleton_registry.runs_dir / RUN_C)
    first, second = (RUN_E, RUN_C) if incomplete_first else (RUN_C, RUN_E)
    sets = "harness and harness-hxc" if incomplete_first else "harness-hxc and harness"

    result = typed(f"run compare --first {first} --second {second} {DIRECTORIES}")

    assert result.exit_code == 2, result.stdout
    assert result.lines == [
        f"reason: the runs are on different question sets: {sets}",
        "run compare: refused",
    ]


def test_two_complete_runs_are_compared_as_before(typed, skeleton_registry):
    """FR-034: nothing changes for complete runs. A copy of `example-a` under another
    identifier is compared with `example-a`: six questions have a generation list in both
    runs, nothing is gained and nothing is lost."""
    other = skeleton_registry.copy_run(RUN_A, BUILT)

    result = typed(f"run compare --first {RUN_A} --second {other} {DIRECTORIES}")

    assert result.exit_code == 0, result.stdout
    assert result.lines == [
        f"first run: {RUN_A}",
        f"second run: {other}",
        "question set: harness (golden)",
        "outcome: all_found on the generation list",
        "compared: 6",
        "left out: 2",
        "  hxa-005",
        "  hxb-001",
        "gained: 0",
        "lost: 0",
        "run compare: done",
    ]
