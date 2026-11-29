"""Acceptance test of check AC-018 (specs/003-end-to-end-skeleton/spec.md, "Acceptance
Checks").

    env -u OPENAI_API_KEY python -m wixqa_rag index build --data-dir tests/data/harness
      --index harness --stand-in tests/data/stand-in
    && env -u OPENAI_API_KEY python -m wixqa_rag run make --config
      tests/data/configs/harness-budget.json --data-dir tests/data/harness --sets-dir
      tests/data/sets --set harness --stand-in tests/data/stand-in --runs-dir data/runs-budget
      --budget-usd 0.05 --name enough
    && python -m wixqa_rag run report --runs-dir data/runs-budget --sets-dir tests/data/sets
      --run "$(ls data/runs-budget)"

(one line)

→ exit code 0; the output of the run contains `questions asked: 8`, `questions not asked: 0`,
`spent_usd: 0.01755000`, `budget_usd: 0.05000000`, `calls counted at their bound: 5` and
`run make: done`; the report contains `cost_usd answering, all questions: 8 questions, total
0.00555000, per question 0.00069375` and no line that starts with `incomplete run:`.

Covers US3, FR-019, FR-021 and SC-003.

The numbers, by hand (spec.md, "The example data"). With `harness-budget.json` only the
output tokens of `stand-in-generation` cost anything, 10.00 US dollars per million; the bound
of a generation call is 0.003, the bound of an embedding call 0, the bound of a question
0.009. The cost of the record is that of the reported tokens: 0.001 for `hxa-001` and for
`hxa-002` (100 output tokens each), 0.002 for `hxa-003` (200), 0.00005 for `hxa-004` (5) and
0.0015 for `hxb-003` (150); `hxa-005`, `hxb-001` and `hxb-002` report no output token.
Together 0.00555, and 0.00555 ÷ 8 = 0.00069375. Five calls end without token counts and
count at their bound: the embedding call of `hxa-005` (bound 0), the generation call of
`hxb-001` and the three generation calls of `hxb-002` (0.003 each). So the run has spent
0.00555 + 4 × 0.003 = 0.01755. The most it has spent before a question is 0.01605, before
`hxb-003`, and 0.01605 + 0.009 is below 0.05: no question is left out, and the run is
complete.

The run takes a little more than two seconds: the time limit of `hxb-001`. The test needs the
store, carries the marker `store` and runs in the tier `checks`; `data/runs-budget/` is
removed before and after the test by the fixture `budget_runs`.
"""

import pytest

pytestmark = pytest.mark.store

COMMAND = (
    "env -u OPENAI_API_KEY python -m wixqa_rag index build --data-dir tests/data/harness"
    " --index harness --stand-in tests/data/stand-in"
    " && env -u OPENAI_API_KEY python -m wixqa_rag run make --config"
    " tests/data/configs/harness-budget.json --data-dir tests/data/harness --sets-dir"
    " tests/data/sets --set harness --stand-in tests/data/stand-in --runs-dir data/runs-budget"
    " --budget-usd 0.05 --name enough"
    " && python -m wixqa_rag run report --runs-dir data/runs-budget --sets-dir tests/data/sets"
    ' --run "$(ls data/runs-budget)"'
)

LINES_OF_THE_RUN = (
    "questions asked: 8",
    "questions not asked: 0",
    "spent_usd: 0.01755000",
    "budget_usd: 0.05000000",
    "calls counted at their bound: 5",
    "run make: done",
)
COST_LINE = (
    "cost_usd answering, all questions: 8 questions, total 0.00555000, per question 0.00069375"
)
# FR-034: "For a complete run every number, every line of output and every file is as spec 2
# defines it today": the `status,` line has five counts.
STATUS_LINE = (
    "status, all questions: 8 questions, answered 4, no_answer 1, error 1, timeout 1, call_limit 1"
)

# The cost of each entry at the prices of `harness-budget.json`, in the order of the set.
COSTS = {
    "hxa-001": 0.001,
    "hxa-002": 0.001,
    "hxa-003": 0.002,
    "hxa-004": 0.00005,
    "hxa-005": 0.0,
    "hxb-001": 0.0,
    "hxb-002": 0.0,
    "hxb-003": 0.0015,
}


def parts(result) -> tuple[list[str], list[str]]:
    """The lines of the run and of the report: the second and the third block."""
    blocks = result.blocks()
    assert len(blocks) == 3, (
        f"AC-018: a build, a run and a report, each with its verdict line; got {blocks}. "
        f"Standard error:\n{result.stderr}"
    )
    return blocks[1], blocks[2]


def test_ac_018_with_a_budget_that_is_enough_the_run_is_complete(run_command, budget_runs):
    """AC-018: with a budget of 0.05 every question is asked; the run reports 0.01755 as
    spent, with five calls counted at their bound; the report gives the cost of the record,
    0.00555, and does not name the run incomplete."""
    result = run_command(COMMAND)

    assert result.exit_code == 0, (
        f"AC-018: exit code 0 expected, got {result.exit_code}. Standard output:\n"
        f"{result.stdout}\nStandard error:\n{result.stderr}"
    )
    run, report = parts(result)

    for line in LINES_OF_THE_RUN:
        assert line in run, f"AC-018: the output of the run contains `{line}`; got {run}"
    assert run[-1] == "run make: done"
    assert not [line for line in run if line.startswith("reason:")], (
        "a run that is done has no `reason:` line"
    )

    assert COST_LINE in report, f"AC-018: the report contains `{COST_LINE}`; got {report}"
    assert not [line for line in report if line.startswith("incomplete run:")], (
        "AC-018: the report has no line that starts with `incomplete run:`"
    )
    assert report[-1] == "run report: done"
    assert result.settings_printed == (), "FR-030: no value of a setting is printed"


def test_ac_018_what_was_spent_is_not_above_the_budget_and_not_below_the_cost(
    run_command, budget_runs
):
    """SC-003: "With a budget that is enough, what the run reports as spent is not above the
    budget and not below the cost of its record"; FR-021: the record states the budget, what
    was spent and the calls counted at their bound, and what was spent is the cost of the
    reported tokens plus the bound of every call that ended without token counts."""
    result = run_command(COMMAND)
    assert result.exit_code == 0, result.stdout + result.stderr
    run, report = parts(result)
    run_id = budget_runs.only_run()

    document = budget_runs.run_document(run_id)
    assert document["budget_usd"] == pytest.approx(0.05, abs=1e-12)
    assert document["spent_usd"] == pytest.approx(0.01755, abs=1e-12), (
        "spec.md: the cost of 0.00555 plus the bound of the four generation calls that ended "
        "without token counts, 4 × 0.003; the embedding call of hxa-005 counts at its bound 0"
    )
    assert document["calls_at_bound"] == 5
    assert document["calls_above_bound"] == 0
    assert document["bound_of_a_question_usd"] == pytest.approx(0.009, abs=1e-12)

    entries = budget_runs.entries(run_id)
    costs = {entry["question_id"]: entry["cost_usd"] for entry in entries}
    assert costs == pytest.approx(COSTS, abs=1e-12), (
        "FR-016: the cost of an entry is its reported token counts at the prices of the "
        "config; a call without token counts adds nothing to it"
    )
    assert "not_asked" not in {entry["status"] for entry in entries}, "the run is complete"
    summary = budget_runs.summary(run_id)
    total = summary["breakdowns"]["all"]["cost_usd"]["total"]
    assert total == pytest.approx(0.00555, abs=1e-12)
    assert total <= document["spent_usd"] <= document["budget_usd"], (
        "SC-003: what was spent is not above the budget and not below the cost of the record"
    )
    assert "not_asked" not in summary["breakdowns"]["all"]["status"], (
        "FR-034: for a complete run every file is as spec 2 defines it: five statuses"
    )

    assert STATUS_LINE in run, f"FR-034: the `status,` line of a complete run; got {run}"
    assert STATUS_LINE in report, f"FR-034: the report of a complete run; got {report}"
    assert "bound of an embedding call: 0.00000000" in run
    assert "bound of a generation call: 0.00300000" in run
    assert "bound of a question: 0.00900000" in run
    assert "calls above their bound: 0" in run
    assert f"record: data/runs-budget/{run_id}" in run
    assert "record check: passed" in run
