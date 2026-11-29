"""The numbers of an incomplete run (task T025 of spec 3): `src/wixqa_rag/metrics.py`.

Covers:

- spec 3's spec.md, FR-034: `not_asked` is counted as a status of its own in every
  breakdown, and the counts still add up; a question that was not asked has no list, so it
  is left out of the retrieval metrics and is never a retrieval miss; the cost per question
  is the total divided by the number of questions asked, and the median and the 95th
  percentile of the latency are taken over the questions asked; "For a complete run every
  number ... is as spec 2 defines it today";
- spec 2's contracts/harness.md, "`wixqa_rag.metrics`", as edited by spec 3: `STATUSES`
  with `not_asked` last, `NOT_ASKED`, `asked(entries)`, and the changes of `summarize` and
  `per_question`;
- spec 2's data-model.md, "Summary" and "The numbers, defined", as edited: the sixth key of
  a status object for an incomplete run only; "the questions asked"; a number whose
  denominator is 0 is `null`;
- spec 3's data-model.md, "`tests/data/runs-invalid-003/`", "The numbers of `example-e`".

    STATUSES, NOT_ASKED
    asked(entries) -> the entries whose status is not `not_asked`
    summarize(questions, entries, prices) -> dict
    per_question(questions, entries) -> list[dict]

The tests read the example records themselves and call the functions on their entries. The
numbers of `example-e` are copied by hand from spec 3's data-model.md. Documents named
without a spec are those of specs/002-evaluation-harness/ as edited on 2026-11-29.
"""

import copy
import importlib
import json
from fractions import Fraction
from pathlib import Path

import pytest

DATA = Path(__file__).resolve().parents[1] / "data"
SETS = DATA / "sets"
RUNS = DATA / "runs"
RUNS_003 = DATA / "runs-invalid-003"

RUN_A = "20261101T100000Z-example-a"
RUN_B = "20261102T100000Z-example-b"
RUN_C = "20261103T100000Z-example-c"
RUN_D = "20261104T100000Z-example-d"
RUN_E = "20261105T100000Z-example-e"
SET_OF_RUN = {RUN_A: "harness", RUN_B: "harness", RUN_C: "harness-hxc", RUN_D: "harness-hxc"}

FIVE = ("answered", "no_answer", "error", "timeout", "call_limit")
SIX = (*FIVE, "not_asked")
PRICES = [
    {
        "model": "example-model",
        "usd_per_million_input_tokens": 1.0,
        "usd_per_million_output_tokens": 2.0,
    }
]
LIST_NAMES = ("questions", "mean_share_found", "all_found", "share_all_found")
NO_LIST_NUMBERS = dict(zip(LIST_NAMES, (0, None, 0, None), strict=True))


def load_metrics():
    return importlib.import_module("wixqa_rag.metrics")


def pairs_of(version: str) -> list[tuple[str, list[str]]]:
    """The questions of an example set as pairs, read from its record."""
    record = json.loads((SETS / f"{version}.json").read_text(encoding="utf-8"))
    return [(question["id"], question["article_ids"]) for question in record["questions"]]


def entries_of(registry: Path, run: str) -> list[dict]:
    text = (registry / run / "results.jsonl").read_text(encoding="utf-8")
    return [json.loads(line) for line in text.split("\n") if line]


def summary_of(registry: Path, run: str) -> dict:
    return json.loads((registry / run / "summary.json").read_text(encoding="utf-8"))


def not_asked(question: str) -> dict:
    """Spec 2's contracts/records.md, as edited: the entry of a question that was not asked."""
    return {
        "question_id": question,
        "status": "not_asked",
        "retrieved_list": None,
        "generation_list": None,
        "context": None,
        "answer": None,
        "answer_sha256": None,
        "tokens": [],
        "cost_usd": 0.0,
        "latency_seconds": None,
    }


def with_the_first_asked(count: int) -> list[dict]:
    """The entries of `example-a` for the first `count` questions of `harness`, and a
    `not_asked` entry for every later one: a run that stopped at its budget there."""
    entries = entries_of(RUNS, RUN_A)
    return entries[:count] + [not_asked(entry["question_id"]) for entry in entries[count:]]


def breakdown(count, statuses, generation, retrieved, cost, latency) -> dict:
    """One breakdown of a summary of an incomplete run, from the numbers of a table."""
    return {
        "questions": count,
        "status": dict(zip(SIX, statuses, strict=True)),
        "generation_list": dict(zip(LIST_NAMES, generation, strict=True)),
        "retrieved_list": dict(zip(LIST_NAMES, retrieved, strict=True)),
        "cost_usd": {"total": cost[0], "per_question": cost[1]},
        "latency_seconds": {"median": latency[0], "p95": latency[1]},
    }


# Spec 3's data-model.md, "The numbers of `example-e`", the table, copied by hand.
BREAKDOWNS_OF_E = {
    "all": breakdown(
        8,
        (3, 0, 0, 0, 0, 5),
        (3, 0.5, 1, 1 / 3),
        (3, 5 / 6, 2, 2 / 3),
        (0.0048, 0.0016),
        (2.0, 3.0),
    ),
    "single_article": breakdown(
        4, (2, 0, 0, 0, 0, 2), (2, 0.5, 1, 0.5), (2, 1.0, 2, 1.0), (0.0024, 0.0012), (1.5, 2.0)
    ),
    "multi_article": breakdown(
        4, (1, 0, 0, 0, 0, 3), (1, 0.5, 0, 0.0), (1, 0.5, 0, 0.0), (0.0024, 0.0024), (3.0, 3.0)
    ),
}


# --- The statuses -------------------------------------------------------------------------------


def test_statuses_has_not_asked_last():
    """tasks.md of spec 3, T025: "`STATUSES` has `not_asked` last"; contracts/harness.md:
    `("answered", "no_answer", "error", "timeout", "call_limit", "not_asked")`."""
    assert load_metrics().STATUSES == SIX


def test_not_asked_is_named():
    """contracts/harness.md, as edited: `NOT_ASKED` is the text `"not_asked"`."""
    metrics = load_metrics()
    assert getattr(metrics, "NOT_ASKED", None) == "not_asked", (
        "`metrics.NOT_ASKED` does not exist yet"
    )
    assert metrics.NOT_ASKED == metrics.STATUSES[-1]


def test_asked_gives_the_entries_that_were_asked_in_their_order():
    """contracts/harness.md, as edited: "`asked(entries)`: The entries whose status is not
    `not_asked`" (FR-034). For `example-e` these are the first three; for a complete run,
    every entry; the argument is not changed."""
    metrics = load_metrics()
    assert hasattr(metrics, "asked"), "`metrics.asked` does not exist yet"
    entries = entries_of(RUNS_003, RUN_E)
    before = copy.deepcopy(entries)

    assert list(metrics.asked(entries)) == entries[:3]
    assert entries == before
    complete = entries_of(RUNS, RUN_A)
    assert list(metrics.asked(complete)) == complete
    assert list(metrics.asked([])) == []
    assert list(metrics.asked([not_asked("hxa-001")])) == []


# --- `summarize` of an incomplete run -----------------------------------------------------------


def summarize(entries: list[dict], version: str = "harness") -> dict:
    return load_metrics().summarize(pairs_of(version), entries, PRICES)


@pytest.mark.parametrize("name", BREAKDOWNS_OF_E)
def test_summarize_gives_the_numbers_of_example_e(name):
    """tasks.md, T025: "`summarize` of the entries of `example-e` gives the numbers of
    data-model.md, with six status keys in each breakdown, the cost per question and the
    latency over the questions asked"."""
    numbers = summarize(entries_of(RUNS_003, RUN_E))

    assert numbers["breakdowns"][name] == BREAKDOWNS_OF_E[name]


def test_summarize_gives_the_summary_of_example_e():
    """spec 3's spec.md: the summary of `example-e` "is the one that follows from" its
    entries: the three keys of `summarize` are those of its `summary.json`, written as the
    contract says. The retrieval misses are `hxa-002` and `hxa-003`: no question that was not
    asked is a retrieval miss (FR-034)."""
    numbers = summarize(entries_of(RUNS_003, RUN_E))
    recorded = summary_of(RUNS_003, RUN_E)

    assert numbers == {
        "breakdowns": recorded["breakdowns"],
        "retrieval_misses": ["hxa-002", "hxa-003"],
        "questions_without_gold_articles": 0,
    }
    assert json.dumps(numbers["breakdowns"]) == json.dumps(recorded["breakdowns"]), (
        "the keys in the order of the record"
    )


@pytest.mark.parametrize("name", BREAKDOWNS_OF_E)
def test_every_status_object_of_an_incomplete_run_has_six_keys_with_not_asked_last(name):
    """data-model.md, "Summary", `status`: "for an incomplete run a sixth key, `not_asked`,
    stands last in each of the three breakdowns"; the counts add up to `questions`
    (FR-034)."""
    of_breakdown = summarize(entries_of(RUNS_003, RUN_E))["breakdowns"][name]

    assert list(of_breakdown["status"]) == list(SIX)
    assert sum(of_breakdown["status"].values()) == of_breakdown["questions"]


def test_the_sixth_key_stands_in_a_breakdown_in_which_every_question_was_asked():
    """contracts/harness.md, as edited: `summarize` counts `not_asked` "only when the run has
    such an entry (then in all three breakdowns, as the last key)". When only `hxb-003`, a
    multi-article question, was not asked, every single-article question was asked, and the
    status object of that breakdown still has the key, with the count 0."""
    breakdowns = summarize(with_the_first_asked(7))["breakdowns"]

    assert breakdowns["single_article"]["status"] == dict(zip(SIX, (2, 0, 1, 0, 1, 0), strict=True))
    assert list(breakdowns["single_article"]["status"]) == list(SIX)
    assert breakdowns["multi_article"]["status"] == dict(zip(SIX, (1, 1, 0, 1, 0, 1), strict=True))
    assert breakdowns["all"]["status"] == dict(zip(SIX, (3, 1, 1, 1, 1, 1), strict=True))


def test_the_cost_per_question_is_the_total_divided_by_the_questions_asked():
    """FR-034 and data-model.md, `cost_usd.per_question`: "total ÷ the number of questions of
    the breakdown that were asked". With seven of eight asked the total is 0.011 (the 0.0128
    of `example-a` without the 0.0018 of `hxb-003`), and 0.011 ÷ 7 is not 0.011 ÷ 8."""
    cost = summarize(with_the_first_asked(7))["breakdowns"]["all"]["cost_usd"]

    assert cost == {"total": 0.011, "per_question": float(Fraction(11, 7000))}
    assert cost["per_question"] != float(Fraction(11, 8000))


def test_the_latency_is_taken_over_the_questions_asked():
    """FR-034 and data-model.md, "The numbers, defined": the median and the 95th percentile
    over the questions asked. The seven latencies 1, 2, 3, 4, 5, 30 and 7 have the median 4
    and, at position ⌈0.95 × 7⌉ = 7 of the sorted values, the 95th percentile 30. With four
    asked (1, 2, 3, 4) the median is 2.5 and the percentile, at position 4, is 4."""
    assert summarize(with_the_first_asked(7))["breakdowns"]["all"]["latency_seconds"] == {
        "median": 4.0,
        "p95": 30.0,
    }
    assert summarize(with_the_first_asked(4))["breakdowns"]["all"]["latency_seconds"] == {
        "median": 2.5,
        "p95": 4.0,
    }


def test_a_question_that_was_not_asked_is_left_out_of_the_retrieval_numbers():
    """FR-034: "A question that was not asked has no list, so it is left out of the retrieval
    metrics and is never a retrieval miss." With four asked, the lists of `hxa-001` to
    `hxa-004` are counted, and the misses are among those four."""
    numbers = summarize(with_the_first_asked(4))

    assert numbers["breakdowns"]["all"]["generation_list"]["questions"] == 4
    assert numbers["breakdowns"]["all"]["retrieved_list"]["questions"] == 4
    assert numbers["retrieval_misses"] == ["hxa-002", "hxa-003", "hxa-004"]


def test_a_breakdown_in_which_no_question_was_asked_has_null_for_cost_and_latency():
    """tasks.md, T025: "a breakdown in which no question was asked has `null` for the cost
    per question and the latency"; data-model.md: "A number whose denominator is 0 is
    `null`". With the first two questions asked, both single-article, none of the four
    multi-article questions was asked: the total cost is 0.0, and the breakdown still has its
    four questions, counted as `not_asked`."""
    breakdowns = summarize(with_the_first_asked(2))["breakdowns"]

    assert breakdowns["multi_article"] == {
        "questions": 4,
        "status": dict(zip(SIX, (0, 0, 0, 0, 0, 4), strict=True)),
        "generation_list": NO_LIST_NUMBERS,
        "retrieved_list": NO_LIST_NUMBERS,
        "cost_usd": {"total": 0.0, "per_question": None},
        "latency_seconds": {"median": None, "p95": None},
    }
    assert breakdowns["single_article"]["cost_usd"] == {"total": 0.0024, "per_question": 0.0012}
    assert breakdowns["single_article"]["latency_seconds"] == {"median": 1.5, "p95": 2.0}
    assert breakdowns["all"]["cost_usd"] == {"total": 0.0024, "per_question": 0.0012}


def test_summarize_does_not_change_the_entries_of_an_incomplete_run():
    """contracts/harness.md: every function is pure and does not change its arguments."""
    entries = entries_of(RUNS_003, RUN_E)
    before = copy.deepcopy(entries)

    summarize(entries)

    assert entries == before


# --- A complete run: nothing changes ------------------------------------------------------------


@pytest.mark.parametrize("run", SET_OF_RUN)
def test_summarize_of_a_complete_run_gives_its_summary_unchanged_with_five_status_keys(run):
    """tasks.md, T025: "`summarize` of the entries of spec 2's `example-a` gives its summary
    unchanged, with five status keys"; FR-034: "For a complete run every number, every line
    of output and every file is as spec 2 defines it today"; data-model.md: "A status object
    without that key is that of a complete run". Here for all four sound records of spec 2,
    in the bytes of their summaries."""
    numbers = summarize(entries_of(RUNS, run), SET_OF_RUN[run])
    recorded = summary_of(RUNS, run)

    assert numbers["breakdowns"] == recorded["breakdowns"]
    assert json.dumps(numbers["breakdowns"]) == json.dumps(recorded["breakdowns"])
    assert numbers["retrieval_misses"] == recorded["retrieval_misses"]
    for of_breakdown in numbers["breakdowns"].values():
        assert list(of_breakdown["status"]) == list(FIVE)


def test_a_complete_run_has_five_status_keys_although_statuses_has_six():
    """The same rule, stated with the change: `STATUSES` holds six statuses, and the status
    object of a complete run still has the five keys of spec 2 and no `not_asked: 0`."""
    metrics = load_metrics()
    assert metrics.STATUSES == SIX

    numbers = metrics.summarize(pairs_of("harness"), entries_of(RUNS, RUN_A), PRICES)

    for of_breakdown in numbers["breakdowns"].values():
        assert list(of_breakdown["status"]) == list(FIVE)


# --- `per_question` -----------------------------------------------------------------------------


def test_per_question_gives_none_for_both_lists_of_a_question_that_was_not_asked():
    """tasks.md, T025, and contracts/harness.md, as edited: "`per_question` gives `None` for
    both lists of a `not_asked` entry"; its status is the one of the entry. The three asked
    questions of `example-e` have the numbers that `example-a` gives them."""
    metrics = load_metrics()
    rows = metrics.per_question(pairs_of("harness"), entries_of(RUNS_003, RUN_E))
    of_a = metrics.per_question(pairs_of("harness"), entries_of(RUNS, RUN_A))

    assert [row["question_id"] for row in rows] == [question for question, _ in pairs_of("harness")]
    assert rows[:3] == of_a[:3]
    for row in rows[3:]:
        assert row == {
            "question_id": row["question_id"],
            "status": "not_asked",
            "generation_list": None,
            "retrieved_list": None,
        }
