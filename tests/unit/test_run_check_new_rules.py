"""The rules that the run check learns in spec 3 (task T026 of spec 3): `examine` of
`src/wixqa_rag/runs.py`.

Covers:

- spec 3's spec.md, FR-023 (the order of the entries), FR-024 (the context of an answered
  entry), FR-032 (an experiment whose baseline is incomplete) and FR-033 (`not_asked` as the
  sixth status and its rules), and SC-006;
- spec 2's data-model.md, "Results", rules 1, 5 and 6, and "Check of a run record", as
  edited by spec 3: the differences 17 to 20, "Order of the entries" and "An incomplete
  run"; a missing context of an `answered` or `no_answer` entry is reported as difference 18
  only;
- spec 2's contracts/cli.md, "`run check`", as edited: the wording of each of the new lines;
- spec 2's contracts/harness.md, "`wixqa_rag.runs`", as edited: `RunExamination.asked` and
  `RunExamination.incomplete`;
- tasks.md of spec 3, T026: "every one of the 13 example records of spec 2 gives the
  differences it gave before".

Every record with a defect is built in a temporary registry, the fixture `skeleton_registry`
of tests/conftest.py: a copy of `tests/data/runs-invalid-003` and of `tests/data/sets` in a
temporary repository root. A test changes the copies by hand, without code of the package,
and no file of the checkout. A record that is built from `example-a` keeps the summary of
`example-a`; one that is built from `example-e` keeps that of `example-e`. Where a change
also moves a number of the summary, the test reads only that the difference of the rule is
among those found. Documents named without a spec are those of
specs/002-evaluation-harness/ as edited on 2026-11-29.
"""

import importlib
import re

import pytest

RUN_A = "20261101T100000Z-example-a"
RUN_E = "20261105T100000Z-example-e"
OTHER_ORDER = "20261101T100700Z-other-order"
NO_CONTEXT = "20261101T100800Z-no-context"
ASKED_AFTER = "20261105T100100Z-asked-after-not-asked"
WITH_LATENCY = "20261105T100200Z-not-asked-with-latency"
INCOMPLETE_BASELINE = "20261105T100300Z-incomplete-baseline"
# A record that a test builds: an identifier of its own, after every example record.
BUILT = "20261106T100000Z-built"

HARNESS = ["hxa-001", "hxa-002", "hxa-003", "hxa-004", "hxa-005", "hxb-001", "hxb-002", "hxb-003"]

# Spec 3's data-model.md, "`tests/data/runs-invalid-003/`": the one difference of each of the
# five records, in the wording of contracts/cli.md, "`run check`".
THE_ONE_DIFFERENCE = {
    OTHER_ORDER: "hxa-002 stands before hxa-001; the question set has them in the other order",
    NO_CONTEXT: "hxa-001 has the status answered and no context",
    ASKED_AFTER: "hxb-003 has the status answered after hxa-004, which was not asked",
    WITH_LATENCY: "hxa-004 has the status not_asked and a latency_seconds",
    INCOMPLETE_BASELINE: f"the baseline {RUN_E} is an incomplete run: 3 of 8 questions asked",
}
OUT_OF_ORDER = re.compile(
    r"(\S+) stands before (\S+); the question set has them in the other order"
)


def load_runs():
    return importlib.import_module("wixqa_rag.runs")


@pytest.fixture
def examine(skeleton_registry, monkeypatch):
    """`examine` for a run of the temporary registry; the current directory is the temporary
    repository root."""
    monkeypatch.chdir(skeleton_registry.root)

    def of(run: str):
        return load_runs().examine(run, skeleton_registry.runs_dir, skeleton_registry.sets_dir)

    return of


@pytest.fixture
def differences(examine):
    def of(run: str) -> list[str]:
        return list(examine(run).differences)

    return of


@pytest.fixture
def built_from(skeleton_registry):
    """Build the record `BUILT` from a record of the registry, with a change of its entries."""

    def build(source: str, change) -> str:
        skeleton_registry.copy_run(source, BUILT)
        skeleton_registry.change_entries(BUILT, change)
        return BUILT

    return build


def entry_of(entries: list[dict], question: str) -> dict:
    (found,) = [entry for entry in entries if entry["question_id"] == question]
    return found


def names(text: str, word: str) -> bool:
    """Whether a text holds a word as a word of its own."""
    return re.search(rf"(?<![\w-]){re.escape(word)}(?![\w-])", text) is not None


# --- The two records that pass ------------------------------------------------------------------


@pytest.mark.parametrize("run", [RUN_A, RUN_E])
def test_the_two_sound_records_of_the_registry_have_no_difference(differences, run):
    """spec 3's spec.md: "Two pass the check": the copy of `example-a`, and `example-e`, an
    incomplete run that keeps rules 5 and 6: "being incomplete is not a defect of a record"
    (FR-033). `not_asked` is one of the six statuses, and its latency is `null`."""
    assert differences(run) == []


@pytest.mark.parametrize("run", THE_ONE_DIFFERENCE)
def test_a_defective_record_of_the_registry_has_exactly_its_one_difference(differences, run):
    """spec 3's data-model.md, the column "The one difference", and SC-006: "the check fails
    and names exactly that defect"."""
    assert differences(run) == [THE_ONE_DIFFERENCE[run]]


# --- Difference 17: the order of the entries (FR-023) -------------------------------------------


def swap(first: str, second: str):
    def change(entries: list[dict]) -> None:
        one = entries.index(entry_of(entries, first))
        other = entries.index(entry_of(entries, second))
        entries[one], entries[other] = entries[other], entries[one]

    return change


@pytest.mark.parametrize(
    ("early", "late"),
    [("hxa-001", "hxa-002"), ("hxa-005", "hxb-001"), ("hxb-002", "hxb-003")],
)
def test_two_neighbours_in_the_other_order_are_named(differences, built_from, early, late):
    """data-model.md, difference 17, and contracts/cli.md: `<question> stands before
    <question>; the question set has them in the other order`. Two entries that follow each
    other in the set stand in the other order in the file; the one that stands too early is
    named first. Nothing else differs: "every number is computed with the entries in the
    order of the set", so the summary still holds."""
    run = built_from(RUN_A, swap(early, late))

    assert differences(run) == [
        f"{late} stands before {early}; the question set has them in the other order"
    ]


@pytest.mark.parametrize(
    "order",
    [
        list(reversed(HARNESS)),
        ["hxa-001", "hxa-002", "hxa-003", "hxb-003", "hxa-004", "hxa-005", "hxb-001", "hxb-002"],
        ["hxa-002", "hxa-001", "hxa-004", "hxa-003", "hxa-005", "hxb-001", "hxb-003", "hxb-002"],
    ],
    ids=["reversed", "the last entry moved forward", "three pairs swapped"],
)
def test_only_the_first_entry_out_of_order_is_named(differences, skeleton_registry, order):
    """FR-023 and data-model.md, "Order of the entries": the check "reports the first entry
    that is out of order": one difference, however many entries stand in another place. The
    two questions it names stand in the file in the order of the line, and in the set in the
    other order; the first of them is the first entry of the file after which an entry of an
    earlier question stands."""
    skeleton_registry.copy_run(RUN_A, BUILT)
    skeleton_registry.change_entries(
        BUILT,
        lambda entries: entries.sort(key=lambda entry: order.index(entry["question_id"])),
    )

    found = differences(BUILT)

    assert len(found) == 1, found
    line = OUT_OF_ORDER.fullmatch(found[0])
    assert line, found
    first, second = line.groups()
    assert order.index(first) < order.index(second), "in the file the first stands before"
    assert HARNESS.index(first) > HARNESS.index(second), "in the set it stands after"
    first_too_early = next(
        question
        for place, question in enumerate(order)
        if any(HARNESS.index(later) < HARNESS.index(question) for later in order[place + 1 :])
    )
    assert first == first_too_early


def test_the_order_is_also_compared_in_an_incomplete_run(differences, built_from):
    """FR-023 holds for every record: in `example-e` the entries of `hxa-002` and `hxa-003`
    stand in the other order."""
    run = built_from(RUN_E, swap("hxa-002", "hxa-003"))

    assert differences(run) == [
        "hxa-003 stands before hxa-002; the question set has them in the other order"
    ]


def test_a_record_without_one_entry_is_not_out_of_order(differences, built_from):
    """data-model.md, "Order of the entries": "the entries that name a question of the set,
    taken in the order of the file, have to stand in the order of the set". A record that
    lacks the entry of `hxa-003` has its other entries in that order: the one difference is
    the missing entry, as before."""
    run = built_from(RUN_A, lambda entries: entries.remove(entry_of(entries, "hxa-003")))

    assert differences(run) == ["hxa-003 is a question of the question set and has no entry"]


# --- Difference 18: an answered entry has its context (FR-024) ----------------------------------


@pytest.mark.parametrize(
    ("question", "status"), [("hxa-002", "answered"), ("hxa-004", "no_answer")]
)
def test_an_answered_or_no_answer_entry_without_a_context_is_named(
    differences, built_from, skeleton_registry, question, status
):
    """data-model.md, difference 18, and contracts/cli.md: `<question> has the status
    <status> and no context`, for both statuses of FR-024. "A missing context of an
    `answered` or `no_answer` entry is reported as difference 18 only": it is the one
    difference."""
    assert entry_of(skeleton_registry.entries(RUN_A), question)["status"] == status
    run = built_from(RUN_A, lambda entries: entry_of(entries, question).update(context=None))

    assert differences(run) == [f"{question} has the status {status} and no context"]


def test_every_answered_entry_without_a_context_is_named(differences, built_from):
    """FR-024: the check fails "and name[s] the question": one line for each such entry."""

    def change(entries: list[dict]) -> None:
        for entry in entries:
            entry["context"] = None

    run = built_from(RUN_A, change)

    assert sorted(differences(run)) == [
        "hxa-001 has the status answered and no context",
        "hxa-002 has the status answered and no context",
        "hxa-003 has the status answered and no context",
        "hxa-004 has the status no_answer and no context",
        "hxb-003 has the status answered and no context",
    ]


def test_an_entry_that_failed_needs_no_context(skeleton_registry, differences):
    """FR-024 names `answered` and `no_answer` only. In `example-a` the entries of `hxa-005`
    (`error`), `hxb-001` (`timeout`) and `hxb-002` (`call_limit`) have no context, and the
    record passes; in `example-e` the five `not_asked` entries have none either."""
    without = {
        entry["question_id"]: entry["status"]
        for entry in skeleton_registry.entries(RUN_A)
        if entry["context"] is None
    }
    assert without == {"hxa-005": "error", "hxb-001": "timeout", "hxb-002": "call_limit"}
    assert differences(RUN_A) == []
    assert differences(RUN_E) == []


# --- Difference 19: the rules of `not_asked` and the latency (FR-033) ---------------------------

EXAMPLE_TOKENS = [{"model": "example-model", "input_tokens": 1000, "output_tokens": 0}]
ANSWER = "An answer."
# Any text of the form of a hash: the entry has no answer that it could be the hash of.
SOME_HASH = "0123456789abcdef" * 4


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("retrieved_list", ["hx-002"]),
        ("generation_list", ["hx-002"]),
        ("context", "A context."),
        ("answer", ANSWER),
        ("answer_sha256", SOME_HASH),
        ("tokens", EXAMPLE_TOKENS),
        ("latency_seconds", 0.0),
    ],
)
def test_a_not_asked_entry_that_holds_something_is_named_with_the_field(
    differences, built_from, field, value
):
    """tasks.md of spec 3, T026: "for difference 19 each field that a `not_asked` entry must
    not hold"; data-model.md, rule 5 of the results; contracts/cli.md: `<question> has the
    status not_asked and a <field>`. FR-033: "a list, a context, an answer, a hash, a token
    count, a latency". A latency of 0.0 is a latency. Some of these values break another
    rule of the same entry as well, or move a number of the summary; no difference is about
    another question."""
    run = built_from(RUN_E, lambda entries: entry_of(entries, "hxa-005").update({field: value}))

    found = differences(run)

    assert f"hxa-005 has the status not_asked and a {field}" in found, found
    for text in found:
        assert text.startswith(("hxa-005 ", "the summary states ")), found


def test_a_not_asked_entry_with_a_cost_other_than_zero_is_named(differences, built_from):
    """FR-033: "a cost other than zero"; data-model.md, rule 5: "a `cost_usd` of 0". It is
    reported by the line of a `not_asked` entry (difference 19) and not by the line of a cost
    that its tokens do not give (difference 9): coordinator's reading of 2026-11-29, written
    into contracts/cli.md, "`run check`"."""
    run = built_from(RUN_E, lambda entries: entry_of(entries, "hxb-001").update(cost_usd=0.5))

    found = differences(run)

    assert "hxb-001 has the status not_asked and a cost_usd" in found, found
    assert not [text for text in found if text.startswith("hxb-001 has cost_usd")], found
    for text in found:
        assert text.startswith(("hxb-001 ", "the summary states ")), found


@pytest.mark.parametrize(
    ("question", "status"),
    [("hxa-002", "answered"), ("hxa-004", "no_answer"), ("hxa-005", "error")],
)
def test_an_entry_with_another_status_and_no_latency_is_named(
    differences, built_from, skeleton_registry, question, status
):
    """tasks.md, T026: "an entry of another status without a latency"; data-model.md,
    `latency_seconds`: "`null` exactly when the status is `not_asked`"; contracts/cli.md:
    `<question> has the status <status> and no latency_seconds`. The numbers of the summary
    are then not compared (data-model.md, "Difference 12"), so it is the one difference."""
    assert entry_of(skeleton_registry.entries(RUN_A), question)["status"] == status
    run = built_from(
        RUN_A, lambda entries: entry_of(entries, question).update(latency_seconds=None)
    )

    assert differences(run) == [f"{question} has the status {status} and no latency_seconds"]


def test_an_asked_entry_of_an_incomplete_run_needs_its_latency_too(differences, built_from):
    """The same rule in `example-e`: `hxa-003` was asked and has no latency."""
    run = built_from(
        RUN_E, lambda entries: entry_of(entries, "hxa-003").update(latency_seconds=None)
    )

    assert differences(run) == ["hxa-003 has the status answered and no latency_seconds"]


@pytest.mark.parametrize(
    ("question", "status"),
    [("hxa-005", "error"), ("hxb-001", "timeout"), ("hxb-002", "call_limit")],
)
def test_an_entry_with_another_status_after_a_not_asked_entry_is_named(
    differences, skeleton_registry, question, status
):
    """tasks.md, T026: "an entry of another status after a `not_asked` entry"; data-model.md,
    rule 6 of the results; contracts/cli.md: `<question> has the status <status> after
    <question>, which was not asked`, where the second question is the first that was not
    asked (spec 3's data-model.md: `hxb-003 ... after hxa-004`). The entry is that of
    `example-a`, whatever its status. The numbers of the summary move with it."""
    of_a = entry_of(skeleton_registry.entries(RUN_A), question)
    assert of_a["status"] == status
    skeleton_registry.copy_run(RUN_E, BUILT)
    skeleton_registry.change_entries(
        BUILT, lambda entries: entries.__setitem__(HARNESS.index(question), of_a)
    )

    found = differences(BUILT)

    assert f"{question} has the status {status} after hxa-004, which was not asked" in found
    for text in found:
        assert text.startswith((f"{question} ", "the summary states ")), found


def test_every_asked_entry_after_a_not_asked_entry_is_named(differences, skeleton_registry):
    """FR-033: the check "name[s] the question": with `hxa-005` and `hxb-003` asked after
    `hxa-004`, each has its line."""
    of_a = skeleton_registry.entries(RUN_A)
    skeleton_registry.copy_run(RUN_E, BUILT)

    def change(entries: list[dict]) -> None:
        for question in ("hxa-005", "hxb-003"):
            entries[HARNESS.index(question)] = entry_of(of_a, question)

    skeleton_registry.change_entries(BUILT, change)

    found = differences(BUILT)

    assert "hxa-005 has the status error after hxa-004, which was not asked" in found
    assert "hxb-003 has the status answered after hxa-004, which was not asked" in found


def test_not_asked_is_not_an_unknown_status_and_another_word_still_is(differences, built_from):
    """data-model.md, difference 6, and contracts/cli.md, as edited: `<question> has the
    status <status>, which is not one of the six`. `not_asked` is the sixth; `skipped` is
    none of them."""
    run = built_from(RUN_E, lambda entries: entry_of(entries, "hxb-003").update(status="skipped"))

    found = differences(run)

    assert "hxb-003 has the status skipped, which is not one of the six" in found
    assert not [text for text in found if "not_asked, which is not one of" in text]


# --- `RunExamination.asked` and `.incomplete` ---------------------------------------------------


@pytest.mark.parametrize(
    ("run", "asked", "incomplete"),
    [
        (RUN_A, 8, False),
        (OTHER_ORDER, 8, False),
        (RUN_E, 3, True),
        (ASKED_AFTER, 4, True),
        (WITH_LATENCY, 3, True),
        (INCOMPLETE_BASELINE, 3, True),
    ],
)
def test_the_examination_states_how_many_questions_were_asked(examine, run, asked, incomplete):
    """contracts/harness.md, "`wixqa_rag.runs`", as edited: "`RunExamination` gains `asked`,
    the number of entries that were asked ..., and `incomplete`, `True` when at least one
    entry has the status `not_asked`": for a record that passes and for one that fails."""
    examination = examine(run)

    assert getattr(examination, "asked", "no such field") == asked
    assert getattr(examination, "incomplete", "no such field") is incomplete


def test_the_examination_of_a_record_without_readable_entries_has_no_number_asked(
    examine, skeleton_registry
):
    """contracts/harness.md, as edited: `asked` is "`None` when the entries could not be
    read". Such a record is not counted as incomplete: nothing shows a `not_asked` entry."""
    skeleton_registry.copy_run(RUN_E, BUILT)
    skeleton_registry.file(BUILT, "results.jsonl").unlink()

    examination = examine(BUILT)

    assert examination.differences
    assert getattr(examination, "asked", "no such field") is None
    assert not getattr(examination, "incomplete", "no such field")


# --- Difference 20: the baseline of an experiment is complete (FR-032) --------------------------


def test_an_experiment_whose_baseline_is_complete_has_no_difference_20(
    differences, skeleton_registry
):
    """FR-032: the check fails "for an experiment run whose baseline is incomplete". The
    same experiment run with `example-a` as its baseline, a complete run from whose config it
    differs in the one parameter it names, has no difference: the rule is about the baseline,
    and the run itself may be incomplete."""
    assert differences(INCOMPLETE_BASELINE) == [THE_ONE_DIFFERENCE[INCOMPLETE_BASELINE]]
    skeleton_registry.change_run(
        INCOMPLETE_BASELINE,
        lambda document: document["config"]["experiment"].update(baseline=RUN_A),
    )

    assert differences(INCOMPLETE_BASELINE) == []


def test_the_line_of_difference_20_states_how_many_questions_of_the_baseline_were_asked(
    differences, skeleton_registry
):
    """contracts/cli.md, as edited: `the baseline <run id> is an incomplete run: <m> of <n>
    questions asked`. With a baseline of which only `hxa-001` and `hxa-002` were asked, the
    line states 2 of 8. The summary of that baseline is written by hand here, from the
    numbers of its two entries."""
    baseline = skeleton_registry.copy_run(RUN_E, BUILT)
    skeleton_registry.change_entries(
        baseline,
        lambda entries: entries.__setitem__(2, {**entries[3], "question_id": "hxa-003"}),
    )
    skeleton_registry.change_summary(baseline, two_asked)
    assert differences(baseline) == [], "the baseline passes its own check"
    skeleton_registry.change_run(
        INCOMPLETE_BASELINE,
        lambda document: document["config"]["experiment"].update(baseline=BUILT),
    )

    assert differences(INCOMPLETE_BASELINE) == [
        f"the baseline {BUILT} is an incomplete run: 2 of 8 questions asked"
    ]


def two_asked(summary: dict) -> None:
    """The numbers of an incomplete run on `harness` of which `hxa-001` and `hxa-002` were
    asked, with their entries of `example-a`: both are single-article questions; the
    generation list of `hxa-001` holds its gold article and that of `hxa-002` does not; both
    retrieved lists hold theirs; each cost 0.0012; the latencies are 1.0 and 2.0. No
    multi-article question was asked (FR-034)."""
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


# --- The 13 example records of spec 2 give the differences they gave before ---------------------

# What `examine` gave for every record of `tests/data/runs` and `tests/data/runs-invalid`
# before this feature, read on the repository at the commit e79fe67. One wording changes with
# spec 3: an unknown status is "not one of the six" (spec 3's spec.md, "Changes to the
# constitution and to earlier specs": "One fixed wording of spec 2 changes").
DIFFERENCES_OF_SPEC_2 = {
    ("runs", "20261101T100000Z-example-a"): [],
    ("runs", "20261102T100000Z-example-b"): [],
    ("runs", "20261103T100000Z-example-c"): [],
    ("runs", "20261104T100000Z-example-d"): [],
    ("runs-invalid", "20261101T100000Z-example-a"): [],
    ("runs-invalid", "20261101T100100Z-no-latency"): ["hxa-003 lacks the field latency_seconds"],
    ("runs-invalid", "20261101T100200Z-missing-question"): [
        "hxb-003 is a question of the question set and has no entry"
    ],
    ("runs-invalid", "20261101T100300Z-unknown-status"): [
        "hxa-004 has the status skipped, which is not one of the six"
    ],
    ("runs-invalid", "20261101T100400Z-wrong-hash"): [
        "hxa-001 has an answer_sha256 that is not the hash of its answer"
    ],
    ("runs-invalid", "20261101T100500Z-stale-summary"): [
        "the summary states all_found 3 for the generation list, all questions; the results give 2"
    ],
    ("runs-invalid", "20261101T100600Z-two-changes"): [
        "the config differs from the baseline 20261101T100000Z-example-a in retrieval.top_k, "
        "which is not the parameter the experiment names"
    ],
    ("runs-invalid", "20261103T100000Z-example-c"): [],
    ("runs-invalid", "20261103T100100Z-experiment-on-held-out"): [
        "the run is an experiment on the held-out set harness-hxc; "
        "an experiment run is made on a golden set"
    ],
}


def examination_of_spec_2(registry_copy, registry: str, run: str):
    runs_dir = registry_copy.runs_dir if registry == "runs" else registry_copy.runs_invalid_dir
    return load_runs().examine(run, runs_dir, registry_copy.sets_dir)


@pytest.mark.parametrize(("registry", "run"), DIFFERENCES_OF_SPEC_2)
def test_an_example_record_of_spec_2_gives_the_differences_it_gave_before(
    registry_copy, monkeypatch, registry, run
):
    """tasks.md of spec 3, T026, and SC-006: "The example records of spec 2 still pass": none
    of the 13 records gets a difference from the new rules, and none loses the one it has."""
    monkeypatch.chdir(registry_copy.root)

    examination = examination_of_spec_2(registry_copy, registry, run)

    assert list(examination.differences) == DIFFERENCES_OF_SPEC_2[(registry, run)]


@pytest.mark.parametrize(("registry", "run"), DIFFERENCES_OF_SPEC_2)
def test_an_example_record_of_spec_2_is_that_of_a_complete_run(
    registry_copy, monkeypatch, registry, run
):
    """spec 3's spec.md, "Changes to the constitution and to earlier specs": none of the 79
    entries of the 13 example records has the status `not_asked`, so "every one of these runs
    is ... complete": `asked` is the number of its entries, and `incomplete` is `False`."""
    monkeypatch.chdir(registry_copy.root)

    examination = examination_of_spec_2(registry_copy, registry, run)

    assert getattr(examination, "incomplete", "no such field") is False
    assert getattr(examination, "asked", "no such field") == len(examination.entries)


def test_the_registry_of_spec_3_is_not_changed_by_an_examination(skeleton_registry, examine):
    """contracts/cli.md, "`run check`": "The command writes nothing." Examining every record
    leaves every file of the temporary root as it was."""
    before = skeleton_registry.files()

    for run in (RUN_A, RUN_E, *THE_ONE_DIFFERENCE):
        examine(run)

    assert skeleton_registry.files() == before
