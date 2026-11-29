"""The budget of a run (task T081 of spec 3): `command` of `src/wixqa_rag/making.py`, with a
double in place of the pipeline.

Covers:

- spec.md, FR-018 (every run has a budget; a request above 1.00 is refused, and so is a
  budget that does not cover the bound of one question; "the order of the two refusals is
  that of FR-012"), FR-019 ("Before the pipeline receives a question, the run MUST compare:
  when what the run has spent plus the bound of a question is above the budget, the pipeline
  does not receive the question, and the run stops"), FR-020 (the record of a run that
  stopped; `not_asked` "for this cause and for no other"), FR-021 (what a run has spent; "what
  was spent is never below" the cost in the record) and FR-029 (the outcome "stopped", with
  the reason and an exit code of its own);
- data-model.md, "The budget of a run", rule 1, with rules 2 and 3 for what `spent` holds
  when the comparison is made; "The steps before a run", steps 2 and 11;
- contracts/cli.md, "`run make`": the output of a run that stopped, the reason line of the
  stop, exit code 3; "Numbers in the output";
- contracts/records.md, "`results.jsonl`": the entry of a question that was not asked.

**The pipeline double.** `pipeline.answer` is replaced by a function that records the
question it received and returns, without a model, a search or a wait, the `Outcome` that the
spec's example prescribes for the question: its status, its lists and the `Call` values of its
model calls (spec.md, "The example data"; data-model.md, "What the run on the example
gives"). contracts/pipeline.md, "How `making.command` records a run", step 5, names the seam:
"`Budget.covers_a_question()`; if not, this and every later question get a `not_asked` entry.
Otherwise `pipeline.answer` in a thread". The double is put in place as the attribute
`answer` of the module `wixqa_rag.pipeline`. So these tests show the budget alone: whatever a
question costs is what the double says, and "the pipeline is not called" is read from the
double itself. The stand-ins of the temporary root still count every model call, and the
store double every search; both stay at none.

**The numbers of the spec's example**, with `harness-budget.json`: an input token costs
nothing, an output token of `stand-in-generation` 10.00 US dollars per million. The bound of a
generation call is 300 × 10.00 ÷ 1,000,000 = 0.003, the bound of an embedding call is 0, and
the bound of a question is 3 × 0.003 = 0.009. What each question adds to `spent`:

| Question | Calls | Cost of the reported tokens | Calls without token counts | Spent after it |
|---|---|---|---|---|
| `hxa-001` | embedding 10 / 0; generation 1000 / 100 | 0.001 | | 0.001 |
| `hxa-002` | embedding 10 / 0; generation 1000 / 100 | 0.001 | | 0.002 |
| `hxa-003` | embedding 10 / 0; generation 2000 / 200 | 0.002 | | 0.004 |
| `hxa-004` | embedding 10 / 0; generation 2000 / 5 | 0.00005 | | 0.00405 |
| `hxa-005` | embedding, failed | 0 | 1, at the bound 0 | 0.00405 |
| `hxb-001` | embedding 10 / 0; generation, abandoned | 0 | 1, at 0.003 | 0.00705 |
| `hxb-002` | embedding 10 / 0; generation, failed three times | 0 | 3, at 0.003 each | 0.01605 |
| `hxb-003` | embedding 10 / 0; generation 1500 / 150 | 0.0015 | | 0.01755 |

A question is asked when what was spent before it plus 0.009 is not above the budget. With
0.012: 0.009, 0.010 and 0.011 are not above it, and 0.004 + 0.009 = 0.013 is: three asked,
five not asked, 0.004 spent. With 0.05 the run is complete: 0.01755 spent, of which 0.00555 is
the cost of the record, and five calls at their bound.

The command is typed in a temporary repository root that is a Git checkout, with the doubles
of `World` in tests/unit/_skeleton_helpers.py for the audit and the store. The documents named
are in specs/003-end-to-end-skeleton/.
"""

import hashlib
import importlib
import math
from fractions import Fraction

import pytest
from _skeleton_helpers import (
    STAND_IN,
    World,
    articles,
    example_config,
    make_checkout,
    passages_of_the_harness,
    questions,
    read_json,
    read_rows,
)

EMBEDDING = "stand-in-embedding"
GENERATION = "stand-in-generation"

HARNESS = ["hxa-001", "hxa-002", "hxa-003", "hxa-004", "hxa-005", "hxb-001", "hxb-002", "hxb-003"]

# spec.md, "The example data", and data-model.md, "What the run on the example gives": the
# status of each question, both of its lists, and its model calls as model, input tokens and
# output tokens; `None` twice for a call that ended without token counts.
EXAMPLE = {
    "hxa-001": (
        "answered",
        ["hx-001", "hx-002", "hx-003"],
        [(EMBEDDING, 10, 0), (GENERATION, 1000, 100)],
    ),
    "hxa-002": (
        "answered",
        ["hx-003", "hx-001", "hx-004"],
        [(EMBEDDING, 10, 0), (GENERATION, 1000, 100)],
    ),
    "hxa-003": (
        "answered",
        ["hx-001", "hx-004", "hx-003"],
        [(EMBEDDING, 10, 0), (GENERATION, 2000, 200)],
    ),
    "hxa-004": (
        "no_answer",
        ["hx-002", "hx-003", "hx-005"],
        [(EMBEDDING, 10, 0), (GENERATION, 2000, 5)],
    ),
    "hxa-005": ("error", None, [(EMBEDDING, None, None)]),
    "hxb-001": (
        "timeout",
        ["hx-004", "hx-005", "hx-001"],
        [(EMBEDDING, 10, 0), (GENERATION, None, None)],
    ),
    "hxb-002": (
        "call_limit",
        ["hx-003", "hx-002", "hx-001"],
        [(EMBEDDING, 10, 0), *[(GENERATION, None, None)] * 3],
    ),
    "hxb-003": (
        "answered",
        ["hx-006", "hx-001", "hx-002"],
        [(EMBEDDING, 10, 0), (GENERATION, 1500, 150)],
    ),
}

# The table of the module text, as exact numbers: what the run has spent, and how many calls
# it has counted at their bound, after the first n questions of the set.
SPENT_AFTER = [
    Fraction(number)
    for number in (
        "0",
        "0.001",
        "0.002",
        "0.004",
        "0.00405",
        "0.00405",
        "0.00705",
        "0.01605",
        "0.01755",
    )
]
AT_BOUND_AFTER = [0, 0, 0, 0, 0, 1, 2, 5, 5]
COST_AFTER = [
    Fraction(number)
    for number in (
        "0",
        "0.001",
        "0.002",
        "0.004",
        "0.00405",
        "0.00405",
        "0.00405",
        "0.00405",
        "0.00555",
    )
]
BOUND_OF_A_QUESTION = Fraction("0.009")

# contracts/records.md, "`results.jsonl`": "The entry of a question that was not asked",
# without its `question_id`, in the order of its fields.
ENTRY_NOT_ASKED = {
    "status": "not_asked",
    "retrieved_list": None,
    "generation_list": None,
    "context": None,
    "answer": None,
    "answer_sha256": None,
    "tokens": [],
    "cost_usd": 0.0,
    "latency_seconds": None,
    "retrieved": None,
    "sources": None,
    "model_reported": None,
    "answer_cut_off": None,
    "model_calls": 0,
    "reason": None,
    "generation_usage": None,
}

STATUSES = ("answered", "no_answer", "error", "timeout", "call_limit")


def usd(number) -> str:
    """contracts/cli.md, "Numbers in the output": eight digits after the decimal point."""
    return f"{float(number):.8f}"


# --- The pipeline double ------------------------------------------------------------------------


def context_of(article_ids: list[str]) -> str:
    """data-model.md, "The layout `passages-question-v1`", written by hand."""
    urls = {article["id"]: article["url"] for article in articles()}
    texts = {article_id: text for article_id, _, text, _ in passages_of_the_harness()}
    passages = [
        f"[{number}] {urls[article_id]}\n{texts[article_id]}"
        for number, article_id in enumerate(article_ids, 1)
    ]
    return "\n\n".join(["Passages:", *passages])


def prescribed_answers() -> dict[str, str]:
    """The published question -> the text that the generation stand-in prescribes for it."""
    listed = read_json(STAND_IN / "generation.json")["questions"]
    return {entry["question"]: entry["text"] for entry in listed if "text" in entry}


def entry_of(question_id: str, question: str, status: str, article_ids, calls) -> dict:
    """The sixteen fields of an entry other than `cost_usd` (contracts/pipeline.md, rule 5),
    by data-model.md, "An entry of `results.jsonl`", for the status and the calls given."""
    replied = status in ("answered", "no_answer")
    answer = prescribed_answers()[question] if replied else None
    tokens = []
    for model in (EMBEDDING, GENERATION):
        reported = [call for call in calls if call[0] == model and call[1] is not None]
        if reported:
            tokens.append(
                {
                    "model": model,
                    "input_tokens": sum(call[1] for call in reported),
                    "output_tokens": sum(call[2] for call in reported),
                }
            )
    urls = {article["id"]: article["url"] for article in articles()}
    return {
        "question_id": question_id,
        "status": status,
        "retrieved_list": article_ids,
        "generation_list": article_ids,
        "context": context_of(article_ids) if article_ids else None,
        "answer": answer,
        "answer_sha256": hashlib.sha256(answer.encode("utf-8")).hexdigest() if replied else None,
        "tokens": tokens,
        "latency_seconds": 0.25,
        "retrieved": [
            {"article_id": article_id, "passage_no": 0, "similarity": (3 - place) / math.sqrt(14)}
            for place, article_id in enumerate(article_ids)
        ]
        if article_ids
        else None,
        "sources": [
            {"article_id": article_id, "url": urls[article_id]} for article_id in article_ids
        ]
        if status == "answered"
        else None,
        "model_reported": GENERATION if replied else None,
        "answer_cut_off": False if replied else None,
        "model_calls": len(calls),
        "reason": None if replied else "prescribed by the pipeline double",
        "generation_usage": {
            "service_tier": "default",
            "cached_tokens": 0,
            "cache_write_tokens": 0,
            "reasoning_tokens": 0,
        }
        if replied
        else None,
    }


class PipelineDouble:
    """Stands for `pipeline.answer(question_id, question, settings)`. It records every
    question it receives and returns what `prescribed` holds for it: a status, both lists and
    the model calls. It calls no model, searches nothing and does not wait."""

    def __init__(self, pipeline, prescribed: dict) -> None:
        self._pipeline = pipeline
        self.prescribed = dict(prescribed)
        self.received: list[tuple[str, str]] = []

    def __call__(self, question_id, question, settings):
        self.received.append((question_id, question))
        status, article_ids, calls = self.prescribed[question_id]
        return self._pipeline.Outcome(
            entry=entry_of(question_id, question, status, article_ids, calls),
            calls=[
                self._pipeline.Call(model=model, input_tokens=given, output_tokens=returned)
                for model, given, returned in calls
            ],
        )

    @property
    def asked(self) -> list[str]:
        return [question_id for question_id, _ in self.received]


@pytest.fixture
def world(temporary_root, monkeypatch):
    """The temporary root as a Git checkout, with its doubles; see `World`."""
    found = World(temporary_root)
    make_checkout(temporary_root, ignore=("data/",))
    try:
        found.settle(monkeypatch)
    except ImportError as error:
        found.missing = error
    return found


@pytest.fixture
def double(world, monkeypatch):
    """The pipeline double, in place of `wixqa_rag.pipeline.answer`."""
    if getattr(world, "missing", None) is not None:
        pytest.fail(f"a module of the pipeline does not exist yet: {world.missing}")
    pipeline = importlib.import_module("wixqa_rag.pipeline")
    made = PipelineDouble(pipeline, EXAMPLE)
    monkeypatch.setattr(pipeline, "answer", made)
    return made


def typed(world, capsys, **changes):
    """Type the command on the example with `harness-budget.json`."""
    arguments = {"config_file": world.config("harness-budget"), "name": "budget"} | changes
    result = world.command(capsys, **arguments)
    result.record = None
    held = sorted(found for found in world.runs_dir.iterdir()) if world.runs_dir.exists() else []
    if len(held) == 1:
        result.record = held[0]
        result.run = read_json(held[0] / "run.json")
        result.entries = read_rows(held[0] / "results.jsonl")
        result.summary = read_json(held[0] / "summary.json")
    return result


def status_line(asked: int) -> str:
    """The `status,` line of the run that asked the first `asked` questions of the example:
    five counts for a complete run, and `not_asked` as the sixth for an incomplete one."""
    statuses = [EXAMPLE[question][0] for question in HARNESS[:asked]]
    counts = ", ".join(f"{status} {statuses.count(status)}" for status in STATUSES)
    line = f"status, all questions: 8 questions, {counts}"
    return line if asked == 8 else f"{line}, not_asked {8 - asked}"


def assert_the_pipeline_alone_was_replaced(world, double, asked: int) -> None:
    """The double received the first `asked` questions of the set, once each and in the
    order of the set, as published; no model was called and nothing was searched."""
    published = questions()
    assert double.received == [
        (question, published[question]["question"]) for question in HARNESS[:asked]
    ], "the pipeline receives the questions that are asked, and no other"
    assert world.model_calls == [], "the double stands for the pipeline: no model is called"
    assert world.searches == [], "the double stands for the pipeline: nothing is retrieved"


# --- The spec's example: a budget of 0.012 ------------------------------------------------------


def test_with_a_budget_of_0_012_three_questions_are_asked_and_0_004_is_spent(world, double, capsys):
    """tasks.md, T081: "0.012: three asked, five not asked, 0.004 spent"; data-model.md, "The
    budget of a run", rule 1; SC-003: "the run stops before the fourth, having spent exactly
    what the three cost"."""
    result = typed(world, capsys, budget_usd="0.012")

    assert result.exit_code == 3, result.stdout
    assert_the_pipeline_alone_was_replaced(world, double, asked=3)
    assert "questions asked: 3" in result.lines
    assert "questions not asked: 5" in result.lines
    assert "spent_usd: 0.00400000" in result.lines
    assert "budget_usd: 0.01200000" in result.lines
    assert "calls counted at their bound: 0" in result.lines
    assert status_line(3) in result.lines
    assert status_line(3) == (
        "status, all questions: 8 questions, answered 3, no_answer 0, error 0, timeout 0,"
        " call_limit 0, not_asked 5"
    ), "AC-017 gives the line"

    assert result.record is not None, "FR-020: a run that stopped still writes its record"
    assert (result.run["budget_usd"], result.run["spent_usd"]) == (0.012, 0.004)
    assert result.run["bound_of_a_question_usd"] == 0.009
    assert result.run["calls_at_bound"] == 0
    assert [entry["status"] for entry in result.entries] == ["answered"] * 3 + ["not_asked"] * 5
    assert [entry["question_id"] for entry in result.entries] == HARNESS
    assert [entry["cost_usd"] for entry in result.entries] == [0.001, 0.001, 0.002, 0, 0, 0, 0, 0]


def test_a_run_that_stopped_ends_with_the_verdict_stopped_its_reason_and_exit_code_3(
    world, double, capsys
):
    """FR-029: "stopped, with the reason, when the run stopped at its budget and the record
    of an incomplete run was written ... A run that stopped is never reported as done";
    contracts/cli.md, "`run make`": exit code 3, the verdict line `run make: stopped`, and
    before it the reason line of the contract's example, after `record check:`."""
    result = typed(world, capsys, budget_usd="0.012")

    assert result.exit_code == 3, result.stdout
    assert result.last_line == "run make: stopped"
    assert "run make: done" not in result.lines
    assert result.reasons == [
        "the run stopped at its budget of 0.01200000 before hxa-004: 0.00400000 spent, and "
        "one question can cost 0.00900000"
    ]
    assert result.lines[-3:] == [
        "record check: passed",
        f"reason: {result.reasons[0]}",
        "run make: stopped",
    ], "the reason line stands between `record check:` and the verdict line"
    assert result.value("record") == f"data/runs/{result.record.name}"
    assert sorted(found.name for found in result.record.iterdir()) == [
        "results.jsonl",
        "run.json",
        "summary.json",
    ], "contracts/cli.md: after exit code 3 the runs directory holds one more directory"
    assert not (world.root / "data" / "rejected-runs").exists()


def test_the_entries_of_the_questions_not_asked_are_those_of_the_contract(world, double, capsys):
    """tasks.md, T081: "the `not_asked` entries as contracts/records.md gives them"; FR-020:
    "the lists, the context, the answer, its hash and the latency are recorded as absent,
    there are no token counts, and the cost is zero"; FR-010: "0 model calls and every other
    additional field absent". The question at which the run stopped and every question after
    it, in the order of the set."""
    result = typed(world, capsys, budget_usd="0.012")

    assert result.exit_code == 3, result.stdout
    not_asked = result.entries[3:]
    assert [entry["question_id"] for entry in not_asked] == HARNESS[3:]
    for question, entry in zip(HARNESS[3:], not_asked, strict=True):
        assert entry == {"question_id": question} | ENTRY_NOT_ASKED
        assert list(entry) == ["question_id", *ENTRY_NOT_ASKED], "the fields in their order"
        assert entry["cost_usd"] == 0 and isinstance(entry["cost_usd"], float)


def test_the_pipeline_is_not_called_for_a_question_that_is_not_asked(world, double, capsys):
    """tasks.md, T081: "the pipeline is not called for them"; FR-019: "the pipeline does not
    receive the question"; FR-020: `not_asked` "is given for this cause and for no other".
    The double prescribes an error for `hxa-005`, a timeout for `hxb-001` and a call limit
    for `hxb-002`; none of them occurs, because none of the three was received."""
    result = typed(world, capsys, budget_usd="0.012")

    assert result.exit_code == 3, result.stdout
    assert double.asked == ["hxa-001", "hxa-002", "hxa-003"]
    assert_the_pipeline_alone_was_replaced(world, double, asked=3)
    summary = result.summary["breakdowns"]["all"]["status"]
    assert summary == {
        "answered": 3,
        "no_answer": 0,
        "error": 0,
        "timeout": 0,
        "call_limit": 0,
        "not_asked": 5,
    }


# --- The spec's example: a budget of 0.05 -------------------------------------------------------


def test_with_a_budget_of_0_05_the_run_is_complete_and_0_01755_is_spent(world, double, capsys):
    """tasks.md, T081: "0.05: complete, 0.01755 spent, five calls at their bound"; spec.md,
    "The example data": "the record gives a cost of 0.00555 ..., and the run has spent
    0.01755, which is that cost plus the bound of the four generation calls that ended
    without token counts (4 × 0.003)"; data-model.md, "The budget of a run", rules 2 and 3."""
    result = typed(world, capsys, budget_usd="0.05", name="enough")

    assert result.exit_code == 0, result.stdout
    assert result.last_line == "run make: done"
    assert result.reasons == []
    assert_the_pipeline_alone_was_replaced(world, double, asked=8)
    for line in (
        "questions asked: 8",
        "questions not asked: 0",
        "spent_usd: 0.01755000",
        "budget_usd: 0.05000000",
        "calls counted at their bound: 5",
        "calls above their bound: 0",
        status_line(8),
    ):
        assert line in result.lines, f"the output lacks the line `{line}`: {result.lines}"

    assert (result.run["budget_usd"], result.run["spent_usd"]) == (0.05, 0.01755)
    assert result.run["calls_at_bound"] == 5
    assert result.run["calls_above_bound"] == 0
    assert [entry["status"] for entry in result.entries] == [
        EXAMPLE[question][0] for question in HARNESS
    ]
    total = result.summary["breakdowns"]["all"]["cost_usd"]["total"]
    assert total == 0.00555
    assert total <= result.run["spent_usd"] <= result.run["budget_usd"]
    assert "not_asked" not in result.summary["breakdowns"]["all"]["status"], (
        "FR-034: for a complete run every file is as spec 2 defines it"
    )


# --- Rule 1, budget by budget -------------------------------------------------------------------

# A question is asked when what was spent before it plus 0.009 is not above the budget. What
# was spent before each question of the example: 0, 0.001, 0.002, 0.004, 0.00405, 0.00405,
# 0.00705 and 0.01605. So the least budget that lets the n-th question be asked is 0.009,
# 0.010, 0.011, 0.013, 0.01305, 0.01305, 0.01605 and 0.02505: with 0.01305 both `hxa-005` and
# `hxb-001` are asked, because the failed embedding call of `hxa-005` counts at its bound 0.
BUDGETS = {
    "0.009": 1,
    "0.0099": 1,
    "0.01": 2,
    "0.010999": 2,
    "0.011": 3,
    "0.012": 3,
    "0.012999": 3,
    "0.013": 4,
    "0.01304": 4,
    "0.01305": 6,
    "0.016": 6,
    "0.01605": 7,
    "0.025": 7,
    "0.02505": 8,
    "0.05": 8,
    "1": 8,
    "1.00": 8,
    None: 8,
}


@pytest.mark.parametrize("budget", BUDGETS, ids=[str(budget) for budget in BUDGETS])
def test_the_run_stops_before_the_first_question_whose_bound_does_not_fit(
    world, double, capsys, budget
):
    """tasks.md, T081: "the run stops before the first question whose bound does not fit";
    data-model.md, "The budget of a run", rule 1: "when `spent` + the bound of a question is
    above the budget, the run stops. This question and every later one of the set get the
    status `not_asked`"; `spent` is "an exact number", so a sum that equals the budget is not
    above it. FR-018: without a request the budget is 1.00. tasks.md, T081: "`spent_usd` is
    never below the total cost of the summary"; FR-019: what a run spends is never above its
    budget, provided the bounds hold, and here they hold."""
    asked = BUDGETS[budget]
    exact = Fraction(budget) if budget is not None else Fraction(1)

    # The rule, applied by hand to the table: the first question whose bound does not fit.
    fits = [SPENT_AFTER[before] + BOUND_OF_A_QUESTION <= exact for before in range(8)]
    assert (fits.index(False) if False in fits else 8) == asked, "the table of this test"

    result = typed(world, capsys, budget_usd=budget)

    complete = asked == 8
    assert result.exit_code == (0 if complete else 3), result.stdout
    assert result.last_line == ("run make: done" if complete else "run make: stopped")
    assert_the_pipeline_alone_was_replaced(world, double, asked=asked)
    statuses = [entry["status"] for entry in result.entries]
    assert statuses == [EXAMPLE[question][0] for question in HARNESS[:asked]] + ["not_asked"] * (
        8 - asked
    )
    assert f"questions asked: {asked}" in result.lines
    assert f"questions not asked: {8 - asked}" in result.lines
    assert status_line(asked) in result.lines
    assert f"budget_usd: {usd(exact)}" in result.lines
    assert f"spent_usd: {usd(SPENT_AFTER[asked])}" in result.lines
    assert f"calls counted at their bound: {AT_BOUND_AFTER[asked]}" in result.lines
    assert "record check: passed" in result.lines

    assert result.run["budget_usd"] == float(exact)
    assert result.run["spent_usd"] == float(SPENT_AFTER[asked])
    assert result.run["calls_at_bound"] == AT_BOUND_AFTER[asked]
    assert result.run["bound_of_a_question_usd"] == 0.009
    total = result.summary["breakdowns"]["all"]["cost_usd"]["total"]
    assert total == float(COST_AFTER[asked])
    assert total <= result.run["spent_usd"], "spent_usd is never below the cost of the summary"
    assert result.run["spent_usd"] <= result.run["budget_usd"], "never above the budget"

    if complete:
        assert result.reasons == []
    else:
        assert result.reasons == [
            f"the run stopped at its budget of {usd(exact)} before {HARNESS[asked]}: "
            f"{usd(SPENT_AFTER[asked])} spent, and one question can cost 0.00900000"
        ]


def test_what_a_question_really_cost_is_compared_and_not_its_bound(world, double, capsys):
    """data-model.md, "The budget of a run", rule 2: after a call that returned token counts
    "`spent` grows by the cost of those tokens", also "when that cost is above the bound of
    the call"; rule 1 then compares that `spent`. The double reports 40,000 output tokens for
    the first question, which cost 0.4 where the bound of the call is 0.003. With a budget of
    0.4 the second question does not fit: 0.4 + 0.009 is above 0.4."""
    double.prescribed["hxa-001"] = (
        "answered",
        ["hx-001", "hx-002", "hx-003"],
        [(EMBEDDING, 10, 0), (GENERATION, 1000, 40_000)],
    )

    result = typed(world, capsys, budget_usd="0.4")

    assert result.exit_code == 3, result.stdout
    assert double.asked == ["hxa-001"]
    assert result.run["spent_usd"] == 0.4
    assert result.run["calls_above_bound"] == 1
    assert "calls above their bound: 1" in result.lines
    assert result.reasons == [
        "the run stopped at its budget of 0.40000000 before hxa-002: 0.40000000 spent, and "
        "one question can cost 0.00900000"
    ]
    assert result.summary["breakdowns"]["all"]["cost_usd"]["total"] == 0.4
    assert result.summary["breakdowns"]["all"]["cost_usd"]["total"] <= result.run["spent_usd"]


def test_a_call_without_token_counts_is_compared_at_its_bound(world, double, capsys):
    """data-model.md, "The budget of a run", rule 3: after a call that ended without token
    counts "`spent` grows by the bound of the call"; rule 1 compares that `spent`, so what
    was spent is never below what the provider may charge for an abandoned call (FR-021). The
    double lets the first question fail at its limit of calls: three generation calls
    without token counts, 3 × 0.003. With a budget of 0.0179 the second question does not
    fit, 0.009 + 0.009 is above it, although the record gives a cost of 0."""
    double.prescribed["hxa-001"] = (
        "call_limit",
        ["hx-001", "hx-002", "hx-003"],
        [(EMBEDDING, 10, 0), *[(GENERATION, None, None)] * 3],
    )

    result = typed(world, capsys, budget_usd="0.0179")

    assert result.exit_code == 3, result.stdout
    assert double.asked == ["hxa-001"]
    assert [entry["status"] for entry in result.entries] == ["call_limit"] + ["not_asked"] * 7
    assert result.run["spent_usd"] == 0.009
    assert result.run["calls_at_bound"] == 3
    total = result.summary["breakdowns"]["all"]["cost_usd"]["total"]
    assert total == 0
    assert total <= result.run["spent_usd"] <= result.run["budget_usd"]


# --- The two refusals, in the order of FR-012 ---------------------------------------------------


def assert_refused_with_nothing_done(world, double, result) -> None:
    assert result.exit_code == 2, result.stdout
    assert result.last_line == "run make: refused"
    assert double.received == [], "the pipeline is not called"
    assert world.model_calls == [] and world.searches == []
    assert result.record is None and world.held() == {}, "no record is written"
    assert not (world.root / "data" / "rejected-runs").exists()


@pytest.mark.parametrize("budget", ["0.005", "0.008", "0.0089999"])
def test_step_11_refuses_a_budget_below_the_bound_of_one_question(world, double, capsys, budget):
    """FR-018: "A budget that does not cover the bound of one question (FR-019) MUST be
    refused"; FR-012, step 11, "after the audit"; data-model.md, "The steps before a run":
    `the budget <X> does not cover one question, whose bound is <Y>`, with both numbers as
    contracts/cli.md, "Numbers in the output", writes a budget and a bound: eight digits
    after the decimal point (the budget stands as it was typed in steps 1 and 2 only).
    AC-020 names `0.005` and `0.009`."""
    result = typed(world, capsys, budget_usd=budget)

    assert_refused_with_nothing_done(world, double, result)
    assert result.reasons == [
        f"the budget {usd(Fraction(budget))} does not cover one question, whose bound is 0.00900000"
    ]
    assert len(world.audit_calls) == 1, "step 11 comes after the audit of step 9"
    assert "audit outcome: passed" in result.lines


@pytest.mark.parametrize("budget", ["1.5", "1.000001", "50"])
def test_step_2_refuses_a_budget_above_1_00_before_anything_is_looked_at(
    world, double, capsys, budget
):
    """FR-018: "A request above 1.00 MUST be refused: the limit is raised only by a new
    decision of the owner"; FR-012, step 2; data-model.md: `the budget <X> is above the limit
    1.00`, with the budget as it was typed. Steps 1 to 7 need neither the dataset nor the
    store."""
    result = typed(world, capsys, budget_usd=budget)

    assert_refused_with_nothing_done(world, double, result)
    assert result.lines == [
        f"reason: the budget {budget} is above the limit 1.00",
        result.last_line,
    ]
    assert world.audit_calls == [] and world.connections == [], "step 2 comes before the store"


def dear_config(world):
    """A config that is sound and whose bound of a question is above every budget that the
    owner allows: `harness-budget.json` with an output price of 2,000 US dollars per million
    tokens. The bound of a generation call is 300 × 2,000 ÷ 1,000,000 = 0.6, and the bound of
    a question 3 × 0.6 = 1.8."""
    document = example_config("harness-budget")
    document["name"] = "harness-dear"
    document["prices"][1]["usd_per_million_output_tokens"] = 2000.0
    return world.write_config(document)


def test_the_two_refusals_come_in_the_order_of_fr_012(world, double, capsys):
    """FR-018: "the order of the two refusals is that of FR-012": step 2 before step 11. A
    budget of 1.5 with a config whose bound of a question is 1.8 is above the limit and does
    not cover one question; the reason is that of step 2, and the audit is never made."""
    result = typed(world, capsys, config_file=dear_config(world), budget_usd="1.5", name="dear")

    assert_refused_with_nothing_done(world, double, result)
    assert result.reasons == ["the budget 1.5 is above the limit 1.00"]
    assert world.audit_calls == [], "the command ends at step 2, before the audit of step 9"


@pytest.mark.parametrize("budget", ["1", None], ids=["a budget of 1", "no --budget-usd"])
def test_the_largest_budget_is_refused_at_step_11_when_one_question_can_cost_more(
    world, double, capsys, budget
):
    """The other half of the order: with the same config a budget of 1.00, typed or taken
    without a request (FR-018), passes step 2 and is refused at step 11, after the audit."""
    result = typed(world, capsys, config_file=dear_config(world), budget_usd=budget, name="dear")

    assert_refused_with_nothing_done(world, double, result)
    assert result.reasons == [
        "the budget 1.00000000 does not cover one question, whose bound is 1.80000000"
    ]
    assert len(world.audit_calls) == 1, "step 11 comes after the audit of step 9"
