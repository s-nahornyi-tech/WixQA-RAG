"""Acceptance test of check AC-021 (specs/003-end-to-end-skeleton/spec.md, "Acceptance
Checks").

    env -u OPENAI_API_KEY python -m wixqa_rag index build --data-dir tests/data/harness
      --index harness --stand-in tests/data/stand-in
    && { env -u OPENAI_API_KEY python -m wixqa_rag run make --config
      tests/data/configs/harness-budget.json --data-dir tests/data/harness --sets-dir
      tests/data/sets --set harness --stand-in tests/data/stand-in --runs-dir data/runs-budget
      --budget-usd 0.012 --name budget; test $? -eq 3; }
    && python -m wixqa_rag run report --runs-dir data/runs-budget --sets-dir tests/data/sets
      --run "$(ls data/runs-budget)"

(one line: the commands of AC-017 up to and including `test $? -eq 3; }`, followed by the
report)

→ exit code 0; the report contains `incomplete run: 3 of 8 questions asked`,
`status, all questions: 8 questions, answered 3, no_answer 0, error 0, timeout 0,
call_limit 0, not_asked 5`,
`status, single-article: 4 questions, answered 2, no_answer 0, error 0, timeout 0,
call_limit 0, not_asked 2`,
`status, multi-article: 4 questions, answered 1, no_answer 0, error 0, timeout 0,
call_limit 0, not_asked 3`,
`generation list, all questions: 3 questions, mean share_found 0.6667, all_found 2 of 3
(0.6667)`, `retrieval misses: 1`, followed by `  hxa-002`,
`cost_usd answering, all questions: 3 questions asked, total 0.00400000, per question
0.00133333`, a line that starts with `latency_seconds, all questions: 3 questions asked,
median`, and `run report: done`.

Covers US3, FR-034 and SC-009.

The numbers, by hand (spec.md, "The example data"). The run of AC-017 asks `hxa-001`,
`hxa-002` and `hxa-003` and stops before `hxa-004`. Of the eight questions of the set, four
are single-article questions (`hxa-001`, `hxa-002`, `hxa-005`, `hxb-002`) and four are
multi-article questions; of the three asked, two are single-article and one, `hxa-003`, is
multi-article.

- A question that was not asked has no list: it is left out of the retrieval metrics and is
  never a retrieval miss (FR-034). The generation lists of the three asked: `hxa-001` holds
  its gold article `hx-001` (share 1); `hxa-002` holds `hx-003`, `hx-001`, `hx-004` and lacks
  its gold article `hx-002` (share 0); `hxa-003` holds both of its gold articles `hx-001` and
  `hx-003` (share 1). Mean 2 ÷ 3 = 0.6667, all found for 2 of 3, and one retrieval miss,
  `hxa-002`. In this pipeline the retrieved list is the same list (FR-004).
- The cost of the record is 0.001 + 0.001 + 0.002 = 0.004, and per question asked
  0.004 ÷ 3 = 0.00133333. The median and the 95th percentile of the latency are taken over
  the three questions asked.

The second test reads the lines that follow from the same numbers and from contracts/cli.md,
"`run report`, `run check`, `run compare`: what an incomplete run adds".

The test needs the store, carries the marker `store` and runs in the tier `checks`;
`data/runs-budget/` is removed before and after the test by the fixture `budget_runs`.
"""

import pytest

pytestmark = pytest.mark.store

COMMAND = (
    "env -u OPENAI_API_KEY python -m wixqa_rag index build --data-dir tests/data/harness"
    " --index harness --stand-in tests/data/stand-in"
    " && { env -u OPENAI_API_KEY python -m wixqa_rag run make --config"
    " tests/data/configs/harness-budget.json --data-dir tests/data/harness --sets-dir"
    " tests/data/sets --set harness --stand-in tests/data/stand-in --runs-dir data/runs-budget"
    " --budget-usd 0.012 --name budget; test $? -eq 3; }"
    " && python -m wixqa_rag run report --runs-dir data/runs-budget --sets-dir tests/data/sets"
    ' --run "$(ls data/runs-budget)"'
)

INCOMPLETE = "incomplete run: 3 of 8 questions asked"
STATUS_LINES = (
    "status, all questions: 8 questions, answered 3, no_answer 0, error 0, timeout 0,"
    " call_limit 0, not_asked 5",
    "status, single-article: 4 questions, answered 2, no_answer 0, error 0, timeout 0,"
    " call_limit 0, not_asked 2",
    "status, multi-article: 4 questions, answered 1, no_answer 0, error 0, timeout 0,"
    " call_limit 0, not_asked 3",
)
GENERATION_LINE = (
    "generation list, all questions: 3 questions, mean share_found 0.6667, all_found 2 of 3"
    " (0.6667)"
)
COST_LINE = (
    "cost_usd answering, all questions: 3 questions asked, total 0.00400000, per question"
    " 0.00133333"
)
LATENCY_START = "latency_seconds, all questions: 3 questions asked, median"

# What follows from the same numbers for the lines that the check does not quote. The
# retrieved list of this pipeline is its generation list (FR-004). Of the two single-article
# questions asked, `hxa-001` found its gold article and `hxa-002` did not; they cost 0.001
# each.
FURTHER_LINES = (
    "retrieved list, all questions: 3 questions, mean share_found 0.6667, all_found 2 of 3"
    " (0.6667)",
    "generation list, single-article: 2 questions, mean share_found 0.5000, all_found 1 of 2"
    " (0.5000)",
    "retrieved list, single-article: 2 questions, mean share_found 0.5000, all_found 1 of 2"
    " (0.5000)",
    "cost_usd answering, single-article: 2 questions asked, total 0.00200000, per question"
    " 0.00100000",
)


def report_of(result) -> list[str]:
    """The lines of the report: the third block of the output."""
    blocks = result.blocks()
    assert len(blocks) == 3, (
        "AC-021: a build, a run and a report, each with its verdict line: the report runs "
        f"only when the run ended with exit code 3; got {blocks}. "
        f"Standard error:\n{result.stderr}"
    )
    assert blocks[1][-1] == "run make: stopped", f"the run stopped at its budget; got {blocks[1]}"
    return blocks[2]


def test_ac_021_the_report_of_an_incomplete_run_says_so_and_counts_the_questions_asked(
    run_command, budget_runs
):
    """AC-021: the report of the run that stopped at its budget states that the run is
    incomplete and how many questions were asked, counts `not_asked` apart in the three
    breakdowns, computes the retrieval numbers, the cost per question and the latency over
    the three questions asked, and counts no question that was not asked as a retrieval
    miss."""
    result = run_command(COMMAND)

    assert result.exit_code == 0, (
        f"AC-021: exit code 0 expected, got {result.exit_code}: the build ends with exit code "
        f"0, the run with 3 and the report with 0. Standard output:\n{result.stdout}\n"
        f"Standard error:\n{result.stderr}"
    )
    report = report_of(result)

    for line in (INCOMPLETE, *STATUS_LINES, GENERATION_LINE, "retrieval misses: 1", COST_LINE):
        assert line in report, f"AC-021: the report contains `{line}`; got {report}"
    assert report[report.index("retrieval misses: 1") + 1] == "  hxa-002", (
        "AC-021: `retrieval misses: 1` is followed by `  hxa-002`; got "
        f"{report[report.index('retrieval misses: 1') :][:3]}"
    )
    assert [line for line in report if line.startswith(LATENCY_START)], (
        f"AC-021: the report contains a line that starts with `{LATENCY_START}`; got {report}"
    )
    assert report[-1] == "run report: done", "AC-021: the report ends with `run report: done`"
    assert result.settings_printed == (), "FR-030: no value of a setting is printed"


def test_ac_021_the_other_lines_of_the_report_follow_the_same_rules(run_command, budget_runs):
    """FR-034 and contracts/cli.md, "what an incomplete run adds": the line `incomplete run:`
    stands after `questions:`; `<m> questions asked` takes the place of `<n> questions` in
    the cost and latency lines; the retrieved list is counted like the generation list; no
    question that was not asked is listed as a retrieval miss."""
    result = run_command(COMMAND)
    assert result.exit_code == 0, result.stdout + result.stderr
    report = report_of(result)

    assert "questions: 8" in report, f"the report names the size of the set; got {report}"
    assert report[report.index("questions: 8") + 1] == INCOMPLETE, (
        'contracts/cli.md: "The line `incomplete run: <m> of <n> questions asked` after '
        f'`questions:`"; got {report[: report.index("questions: 8") + 3]}'
    )
    for line in FURTHER_LINES:
        assert line in report, f"FR-034: the report contains `{line}`; got {report}"

    misses_at = report.index("retrieval misses: 1")
    listed = [line for line in report[misses_at + 1 :] if line.startswith("  hx")]
    assert listed[:1] == ["  hxa-002"]
    for question in ("hxa-004", "hxa-005", "hxb-001", "hxb-002", "hxb-003"):
        assert f"  {question}" not in report, (
            f"FR-034: {question} was not asked, has no list and is never a retrieval miss"
        )
    cost_and_latency = [
        line for line in report if line.startswith(("cost_usd answering,", "latency_seconds,"))
    ]
    assert cost_and_latency and all("questions asked" in line for line in cost_and_latency), (
        "contracts/cli.md: `<m> questions asked` in place of `<n> questions` in the cost and "
        f"latency lines; got {cost_and_latency}"
    )

    run_id = budget_runs.only_run()
    assert report[0] == f"run: {run_id}", (
        "the report is that of the one run in `data/runs-budget/` (spec 2's contracts/cli.md, "
        f'"`run report`"); got {report[0]!r}'
    )
