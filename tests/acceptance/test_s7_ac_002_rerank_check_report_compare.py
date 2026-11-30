"""Acceptance test of check AC-002 (specs/007-exp-reranker/spec.md, "Acceptance Checks").

    the commands of AC-001,
    && python -m wixqa_rag run check --runs-dir data/runs --sets-dir tests/data/sets
      --run "$(ls data/runs | grep -- '-rerank$')"
    && python -m wixqa_rag run report --runs-dir data/runs --sets-dir tests/data/sets
      --run "$(ls data/runs | grep -- '-rerank$')"
    && python -m wixqa_rag run compare --runs-dir data/runs --sets-dir tests/data/sets
      --first "$(ls data/runs | grep -- '-base$')"
      --second "$(ls data/runs | grep -- '-rerank$')"

(one line)

→ exit code 0; the check prints `run check: passed`; the report gives, over all questions,
`all_found` 7 of 7 on the retrieved list and 4 of 7 on the generation list; the comparison
prints `compared: 7`, `left out: 1` followed by `  hxa-005`, `gained: 1` followed by
`  hxa-002`, `lost: 1` followed by `  hxa-001`, and `run compare: done`.

Covers US1, FR-009, FR-020 and SC-001.

The numbers, by hand (spec.md, the table of the eight questions; computed from the stand-in
vectors and scores in tests/unit/test_rerank_example_data.py): `hxa-005` has no list in
either run and is left out; of the seven others `hxa-002` goes from 0 to 1, as the reranker
brings its gold article `hx-002` from the fourth place into the three, and `hxa-001` goes
from 1 to 0, as the reranker moves its gold article `hx-001` to the fourth place. The report
reads the lines of spec 2's contracts/cli.md, "`run report`": `retrieved list, all questions:
7 questions, mean share_found …, all_found 7 of 7 (…)` and `generation list, all questions:
…, all_found 4 of 7 (…)`. A second test reads the three breakdowns of both lists and
acceptance scenario 3 of User Story 1: the two lists are given separately, and they differ.

The test needs the store, carries the marker `store` and runs in the tier `checks`; the
records go to `data/runs/` of the checkout, which the fixture `made_runs` removes before and
after the test.
"""

import re

import pytest

pytestmark = pytest.mark.store

BUILD = (
    "env -u OPENAI_API_KEY python -m wixqa_rag index build --data-dir tests/data/harness"
    " --index harness --stand-in tests/data/stand-in"
)
MAKE_BASE = (
    "env -u OPENAI_API_KEY python -m wixqa_rag run make --config"
    " tests/data/configs/harness.json --data-dir tests/data/harness --sets-dir tests/data/sets"
    " --set harness --stand-in tests/data/stand-in --runs-dir data/runs --name base"
)
MAKE_RERANK = (
    "env -u OPENAI_API_KEY python -m wixqa_rag run make --config"
    " tests/data/configs/harness-rerank.json --data-dir tests/data/harness --sets-dir"
    " tests/data/sets --set harness --stand-in tests/data/stand-in --runs-dir data/runs"
    " --name rerank --baseline \"$(ls data/runs | grep -- '-base$')\""
)
CHECK = (
    "python -m wixqa_rag run check --runs-dir data/runs --sets-dir tests/data/sets"
    " --run \"$(ls data/runs | grep -- '-rerank$')\""
)
REPORT = (
    "python -m wixqa_rag run report --runs-dir data/runs --sets-dir tests/data/sets"
    " --run \"$(ls data/runs | grep -- '-rerank$')\""
)
COMPARE = (
    "python -m wixqa_rag run compare --runs-dir data/runs --sets-dir tests/data/sets"
    " --first \"$(ls data/runs | grep -- '-base$')\""
    " --second \"$(ls data/runs | grep -- '-rerank$')\""
)
COMMAND = f"{BUILD} && {MAKE_BASE} && {MAKE_RERANK} && {CHECK} && {REPORT} && {COMPARE}"

LIST_LINE = re.compile(
    r"(?P<list>generation list|retrieved list), (?P<breakdown>all questions|single-article"
    r"|multi-article): (?P<questions>\d+) questions, mean share_found (?P<mean>\S+),"
    r" all_found (?P<found>\d+) of (?P<of>\d+) \((?P<share>\S+)\)"
)


def listed_after(lines: list[str], line: str) -> list[str]:
    """The identifiers listed under a line, each on a line of its own that starts with two
    spaces (spec 2's contracts/cli.md, "`run compare`")."""
    start = lines.index(line) + 1
    listed = []
    for found in lines[start:]:
        if not found.startswith("  "):
            break
        listed.append(found[2:])
    return listed


def the_blocks(result) -> tuple[list[str], list[str], list[str]]:
    blocks = result.blocks()
    assert len(blocks) == 6, (
        "AC-002: a build, two runs, a check, a report and a comparison, each with its verdict "
        f"line; got {blocks}. Standard error:\n{result.stderr}"
    )
    return blocks[3], blocks[4], blocks[5]


def list_numbers(report: list[str]) -> dict[tuple[str, str], dict[str, str]]:
    found = {}
    for line in report:
        match = LIST_LINE.fullmatch(line)
        if match:
            found[(match.group("list"), match.group("breakdown"))] = match.groupdict()
    return found


def test_ac_002_the_rerank_run_passes_its_check_its_report_and_its_comparison(
    run_command, made_runs
):
    """AC-002: the record of the run with the stand-in recipe passes its check; its report
    gives 7 of 7 on the retrieved list and 4 of 7 on the generation list; the comparison with
    the first run gives 7 compared, `hxa-005` left out, `hxa-002` gained, `hxa-001` lost."""
    result = run_command(COMMAND)

    assert result.exit_code == 0, (
        f"AC-002: exit code 0 expected, got {result.exit_code}. Standard output:\n"
        f"{result.stdout}\nStandard error:\n{result.stderr}"
    )
    check, report, comparison = the_blocks(result)

    assert check[-1] == "run check: passed", f"AC-002: the check passes; it printed {check}"

    numbers = list_numbers(report)
    retrieved = numbers.get(("retrieved list", "all questions"))
    generation = numbers.get(("generation list", "all questions"))
    assert retrieved and (retrieved["found"], retrieved["of"]) == ("7", "7"), (
        f"AC-002: all_found 7 of 7 on the retrieved list over all questions; got {report}"
    )
    assert generation and (generation["found"], generation["of"]) == ("4", "7"), (
        f"AC-002: all_found 4 of 7 on the generation list over all questions; got {report}"
    )
    assert report[-1] == "run report: done"

    for line in ("compared: 7", "left out: 1", "gained: 1", "lost: 1", "run compare: done"):
        assert line in comparison, (
            f"AC-002: the comparison prints `{line}`; it printed {comparison}"
        )
    assert comparison[-1] == "run compare: done"
    assert listed_after(comparison, "left out: 1") == ["hxa-005"], (
        "AC-002: `left out: 1` is followed by `  hxa-005` and no other question"
    )
    assert listed_after(comparison, "gained: 1") == ["hxa-002"], (
        "AC-002: `gained: 1` is followed by `  hxa-002` and no other question"
    )
    assert listed_after(comparison, "lost: 1") == ["hxa-001"], (
        "AC-002: `lost: 1` is followed by `  hxa-001` and no other question"
    )


def test_ac_002_both_lists_are_reported_in_the_three_breakdowns_and_they_differ(
    run_command, made_runs
):
    """User Story 1, acceptance scenario 3, and FR-009: the retrieval numbers of the retrieved
    list and of the generation list are given separately, in the three breakdowns, and they
    differ. By hand from the table: the single-article questions with a list are `hxa-001`,
    `hxa-002` and `hxb-002` (`hxa-005` has none); on the retrieved list all three are found,
    on the generation list `hxa-002` alone. The multi-article questions `hxa-003`, `hxa-004`,
    `hxb-001` and `hxb-003` are found on the retrieved list, and on the generation list all
    but `hxa-004`. The summary states the same numbers as the report."""
    result = run_command(COMMAND)
    assert result.exit_code == 0, result.stdout + result.stderr
    _, report, _ = the_blocks(result)
    numbers = list_numbers(report)

    expected = {
        ("retrieved list", "all questions"): ("7", "7"),
        ("generation list", "all questions"): ("4", "7"),
        ("retrieved list", "single-article"): ("3", "3"),
        ("generation list", "single-article"): ("1", "3"),
        ("retrieved list", "multi-article"): ("4", "4"),
        ("generation list", "multi-article"): ("3", "4"),
    }
    for key, (found, of) in expected.items():
        assert key in numbers, f"FR-009: the report gives {key[0]}, {key[1]}; got {report}"
        assert (numbers[key]["found"], numbers[key]["of"]) == (found, of), (
            f"FR-009: {key[0]}, {key[1]}: all_found {found} of {of}; got {numbers[key]}"
        )
    for breakdown in ("all questions", "single-article", "multi-article"):
        assert numbers[("retrieved list", breakdown)] != numbers[("generation list", breakdown)]

    summary = made_runs.summary(made_runs.run_named("rerank"))
    of_all = summary["breakdowns"]["all"]
    assert of_all["retrieved_list"]["all_found"] == 7
    assert of_all["generation_list"]["all_found"] == 4
