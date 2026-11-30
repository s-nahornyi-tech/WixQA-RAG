"""Acceptance test of check AC-001 (specs/006-exp-hybrid-search/spec.md, "Acceptance Checks").

    env -u OPENAI_API_KEY python -m wixqa_rag index build --data-dir tests/data/harness
      --index harness --stand-in tests/data/stand-in
    && env -u OPENAI_API_KEY python -m wixqa_rag run make --config
      tests/data/configs/harness.json --data-dir tests/data/harness --sets-dir tests/data/sets
      --set harness --stand-in tests/data/stand-in --runs-dir data/runs --name dense
    && env -u OPENAI_API_KEY python -m wixqa_rag run make --config
      tests/data/configs/harness-hybrid.json --data-dir tests/data/harness --sets-dir
      tests/data/sets --set harness --stand-in tests/data/stand-in --runs-dir data/runs
      --name hybrid --baseline "$(ls data/runs | grep -- '-dense$')"
    && python -m wixqa_rag run check --runs-dir data/runs --sets-dir tests/data/sets
      --run "$(ls data/runs | grep -- '-hybrid$')"
    && python -m wixqa_rag run compare --runs-dir data/runs --sets-dir tests/data/sets
      --first "$(ls data/runs | grep -- '-dense$')"
      --second "$(ls data/runs | grep -- '-hybrid$')"

(one line)

→ exit code 0; the output of the second run contains `keyword side: hybrid-rrf-v1, 6
passages, configuration english`, `changed parameter: retrieval.method, null ->
"hybrid-rrf-v1"`, `status, all questions: 8 questions, answered 4, no_answer 1, error 1,
timeout 1, call_limit 1` and `run make: done`; the output of the first run contains no line
that starts with `keyword side:`; the check prints `run check: passed`; the comparison prints
`compared: 7`, `left out: 1` followed by `  hxa-005`, a line `gained:` under which `  hxa-004`
and `  hxb-002` both appear, and `run compare: done`; in `run.json` of the second run,
`config.retrieval.method` is `hybrid-rrf-v1`, `config.experiment` names the parameter
`retrieval.method` with `baseline_value` `null` and `value` `hybrid-rrf-v1`, and
`keyword_side` has `index` `harness`, `text_search_configuration` `english` and `passages` 6;
in its `results.jsonl` the generation list of `hxb-002` is `hx-002`, `hx-006`, `hx-003`, the
generation list of `hxa-004` holds `hx-002`, `hx-003` and `hx-004`, the keyword list of
`hxb-002` holds exactly `hx-006` and `hx-002`, that of `hxa-004` exactly `hx-002`, `hx-003`
and `hx-004`, the dense list of every entry with lists holds six passages, and the entry of
`hxa-005` has `candidates` `null`; the cost of every entry equals that of the first run, and
the first run's `run.json` has no field `keyword_side` and its entries no field `candidates`.

Covers US1, FR-001, FR-002, FR-003, FR-005, FR-007, FR-008, FR-010 and SC-001.

The second test reads the output and the record against contracts/cli.md, "`run make` with
the method `hybrid-rrf-v1`" (the line `keyword side:` right after `audit outcome:`, before
spec 004's `baseline:` and `changed parameter:`) and data-model.md, "`run.json`" (the seven
fields of `keyword_side` in their order, `postgresql` the server's `server_version`) and "An
entry of `results.jsonl`" (`candidates` `null` exactly when `retrieved` is `null`).

**Red until the owner's *N*.** A config of `hybrid-rrf-v1` is refused while
`hybrid.CANDIDATES_PER_LIST` is not set (research.md, section 5; data-model.md, "The setting
`retrieval.method`"), so this test fails, first because the method does not exist and then
only because the recipe has no number of candidates yet, until task T048 sets the value that
the owner chose (tasks.md, T026 and T048). The lists of the example do not depend on that
value: six passages are fewer than any value the depth check reports.

The test needs the store, carries the marker `store` and runs in the tier `checks`; the
records go to `data/runs/` of the checkout, which Git ignores and which the fixture
`made_runs` removes before and after the test.
"""

import os
import re

import pytest

pytestmark = pytest.mark.store

BUILD = (
    "env -u OPENAI_API_KEY python -m wixqa_rag index build --data-dir tests/data/harness"
    " --index harness --stand-in tests/data/stand-in"
)
MAKE_DENSE = (
    "env -u OPENAI_API_KEY python -m wixqa_rag run make --config"
    " tests/data/configs/harness.json --data-dir tests/data/harness --sets-dir tests/data/sets"
    " --set harness --stand-in tests/data/stand-in --runs-dir data/runs --name dense"
)
MAKE_HYBRID = (
    "env -u OPENAI_API_KEY python -m wixqa_rag run make --config"
    " tests/data/configs/harness-hybrid.json --data-dir tests/data/harness --sets-dir"
    " tests/data/sets --set harness --stand-in tests/data/stand-in --runs-dir data/runs"
    " --name hybrid --baseline \"$(ls data/runs | grep -- '-dense$')\""
)
CHECK = (
    "python -m wixqa_rag run check --runs-dir data/runs --sets-dir tests/data/sets"
    " --run \"$(ls data/runs | grep -- '-hybrid$')\""
)
COMPARE = (
    "python -m wixqa_rag run compare --runs-dir data/runs --sets-dir tests/data/sets"
    " --first \"$(ls data/runs | grep -- '-dense$')\""
    " --second \"$(ls data/runs | grep -- '-hybrid$')\""
)
COMMAND = f"{BUILD} && {MAKE_DENSE} && {MAKE_HYBRID} && {CHECK} && {COMPARE}"

RUN_LINE = re.compile(r"run: (\d{8}T\d{6}Z-(?:dense|hybrid))")
KEYWORD_SIDE_LINE = "keyword side: hybrid-rrf-v1, 6 passages, configuration english"
CHANGED_LINE = 'changed parameter: retrieval.method, null -> "hybrid-rrf-v1"'
STATUS_LINE = (
    "status, all questions: 8 questions, answered 4, no_answer 1, error 1, timeout 1, call_limit 1"
)

# Spec 3's contracts/cli.md, "`run make`", the result lines of a complete run made with
# stand-ins, by the text before the value; spec 004 adds `baseline` and `changed parameter`
# after `audit outcome`; contracts/cli.md of this spec puts `keyword side` right after
# `audit outcome`, before them.
LINES_OF_A_RUN = [
    "run",
    "config",
    "stand-ins",
    "question set",
    "questions",
    "index",
    "audit outcome",
    "bound of an embedding call",
    "bound of a generation call",
    "bound of a question",
    "status, all questions",
    "questions asked",
    "questions not asked",
    "answers cut off",
    "calls counted at their bound",
    "calls above their bound",
    "replies off price",
    "budget_usd",
    "spent_usd",
    "record",
    "record check",
    "run make",
]
LINES_OF_THE_HYBRID_RUN = [
    *LINES_OF_A_RUN[:7],
    "keyword side",
    "baseline",
    "changed parameter",
    *LINES_OF_A_RUN[7:],
]

KEYWORD_SIDE_FIELDS = [
    "method",
    "index",
    "text_search_configuration",
    "passages",
    "passages_without_stems",
    "candidates_per_list",
    "postgresql",
]


def the_blocks(result) -> list[list[str]]:
    blocks = result.blocks()
    assert len(blocks) == 5, (
        "AC-001: a build, two runs, a check and a comparison, each with its verdict line; got "
        f"{blocks}. Standard error:\n{result.stderr}"
    )
    return blocks


def run_of(lines: list[str]) -> str:
    found = [RUN_LINE.fullmatch(line) for line in lines if line.startswith("run:")]
    assert len(found) == 1 and found[0], f"one line `run:` with a run identifier; got {lines}"
    return found[0].group(1)


def listed_under(lines: list[str], heading: str) -> list[str]:
    """The lines that start with two spaces right after the line that starts with
    `heading`."""
    at = [number for number, line in enumerate(lines) if line.startswith(heading)]
    assert len(at) == 1, f"one line `{heading}`; got {lines}"
    found = []
    for line in lines[at[0] + 1 :]:
        if not line.startswith("  "):
            break
        found.append(line)
    return found


def articles_of(items) -> list[str]:
    return [item["article_id"] for item in items]


def server_version() -> str:
    import psycopg

    with psycopg.connect(os.environ["DATABASE_URL"], connect_timeout=15) as connection:
        return connection.execute("SELECT current_setting('server_version')").fetchone()[0]


def test_ac_001_a_hybrid_run_on_a_dense_run_is_recorded_as_its_experiment(run_command, made_runs):
    """AC-001, every result that the check names."""
    result = run_command(COMMAND)

    assert result.exit_code == 0, (
        f"AC-001: exit code 0 expected, got {result.exit_code}. Standard output:\n"
        f"{result.stdout}\nStandard error:\n{result.stderr}"
    )
    _, first_lines, second_lines, check_lines, compare_lines = the_blocks(result)
    first, second = run_of(first_lines), run_of(second_lines)
    assert first.endswith("-dense") and second.endswith("-hybrid")

    for line in (KEYWORD_SIDE_LINE, CHANGED_LINE, STATUS_LINE, "run make: done"):
        assert line in second_lines, (
            f"AC-001: the output of the second run contains `{line}`; got {second_lines}"
        )
    assert second_lines[-1] == "run make: done"
    assert not [line for line in first_lines if line.startswith("keyword side:")], (
        "AC-001: the output of the first run contains no line that starts with `keyword side:`"
    )
    assert check_lines[-1] == "run check: passed", f"AC-001: the check; got {check_lines}"
    assert "compared: 7" in compare_lines
    assert "left out: 1" in compare_lines
    assert listed_under(compare_lines, "left out:") == ["  hxa-005"]
    gained = listed_under(compare_lines, "gained:")
    assert "  hxa-004" in gained and "  hxb-002" in gained, (
        f"AC-001: `hxa-004` and `hxb-002` appear under `gained:`; got {compare_lines}"
    )
    assert compare_lines[-1] == "run compare: done"
    assert result.settings_printed == (), "no value of a setting is printed"

    document = made_runs.run_document(second)
    assert document["config"]["retrieval"]["method"] == "hybrid-rrf-v1"
    experiment = document["config"]["experiment"]
    assert experiment["parameter"] == "retrieval.method"
    assert experiment["baseline_value"] is None and experiment["value"] == "hybrid-rrf-v1"
    side = document["keyword_side"]
    assert (side["index"], side["text_search_configuration"], side["passages"]) == (
        "harness",
        "english",
        6,
    )

    hxb_002 = made_runs.entry(second, "hxb-002")
    hxa_004 = made_runs.entry(second, "hxa-004")
    assert hxb_002["generation_list"] == ["hx-002", "hx-006", "hx-003"]
    assert sorted(hxa_004["generation_list"]) == ["hx-002", "hx-003", "hx-004"]
    assert len(hxa_004["generation_list"]) == 3
    assert sorted(articles_of(hxb_002["candidates"]["keyword"])) == ["hx-002", "hx-006"]
    assert sorted(articles_of(hxa_004["candidates"]["keyword"])) == [
        "hx-002",
        "hx-003",
        "hx-004",
    ]
    for entry in made_runs.entries(second):
        if entry["retrieved"] is not None:
            assert len(entry["candidates"]["dense"]) == 6, (
                f"AC-001: the dense list of {entry['question_id']} holds six passages"
            )
    assert made_runs.entry(second, "hxa-005")["candidates"] is None

    costs_first = {entry["question_id"]: entry["cost_usd"] for entry in made_runs.entries(first)}
    costs_second = {entry["question_id"]: entry["cost_usd"] for entry in made_runs.entries(second)}
    assert costs_second == costs_first, "AC-001: the cost of every entry equals that of the first"
    assert "keyword_side" not in made_runs.run_document(first)
    assert not [entry for entry in made_runs.entries(first) if "candidates" in entry], (
        "AC-001: the entries of the first run have no field `candidates`"
    )


def test_ac_001_the_output_and_the_record_are_those_of_the_contracts(run_command, made_runs):
    """contracts/cli.md: the lines of the hybrid run in their order; spec 004's lines of the
    dense run unchanged (FR-011). data-model.md: `keyword_side` with its seven fields in their
    order; `candidates` `null` exactly when `retrieved` is `null`; the experiment block of
    spec 004 with its four fields; the statuses of the two runs the same."""
    result = run_command(COMMAND)
    assert result.exit_code == 0, result.stdout + result.stderr
    _, first_lines, second_lines, _, _ = the_blocks(result)
    first, second = run_of(first_lines), run_of(second_lines)

    assert [line.split(": ", 1)[0] for line in first_lines] == LINES_OF_A_RUN, (
        f"FR-011: the result lines of a dense run stay as they are; got {first_lines}"
    )
    assert [line.split(": ", 1)[0] for line in second_lines] == LINES_OF_THE_HYBRID_RUN, (
        "contracts/cli.md: `keyword side:` right after `audit outcome:`, before `baseline:` "
        f"and `changed parameter:`; got {second_lines}"
    )
    assert f"baseline: {first}" in second_lines

    document = made_runs.run_document(second)
    assert document["pipeline_config"] == "harness-hybrid"
    assert document["config"]["experiment"] == {
        "baseline": first,
        "parameter": "retrieval.method",
        "baseline_value": None,
        "value": "hybrid-rrf-v1",
    }
    assert list(document["config"]["retrieval"]) == ["similarity", "search", "top_k", "method"]
    side = document["keyword_side"]
    assert list(side) == KEYWORD_SIDE_FIELDS
    assert side["method"] == "hybrid-rrf-v1"
    assert side["passages_without_stems"] == 0, "every passage of the example holds a stem"
    assert type(side["candidates_per_list"]) is int and side["candidates_per_list"] >= 6, (
        "FR-007: the number of candidates per list N; the example's lists hold all six "
        f"passages only for N of 6 or more; got {side['candidates_per_list']!r}"
    )
    assert side["postgresql"] == server_version()
    assert "keyword_side" not in document["config"], "FR-007: outside the config"

    statuses_first = {entry["question_id"]: entry["status"] for entry in made_runs.entries(first)}
    for entry in made_runs.entries(second):
        assert entry["status"] == statuses_first[entry["question_id"]], entry["question_id"]
        assert "candidates" in entry, f"{entry['question_id']}: a hybrid entry has `candidates`"
        assert (entry["candidates"] is None) == (entry["retrieved"] is None), (
            f"{entry['question_id']}: `candidates` is null exactly when `retrieved` is null"
        )
        if entry["candidates"] is not None:
            assert list(entry["candidates"]) == ["dense", "keyword"]
            for item in entry["candidates"]["dense"]:
                assert list(item) == ["article_id", "passage_no", "similarity"]
            for item in entry["candidates"]["keyword"]:
                assert list(item) == ["article_id", "passage_no", "keyword_rank_value"]
            for item in entry["retrieved"]:
                assert list(item) == [
                    "article_id",
                    "passage_no",
                    "similarity",
                    "dense_place",
                    "keyword_place",
                    "fused_score",
                ]
            assert (
                entry["retrieved_list"]
                == entry["generation_list"]
                == [item["article_id"] for item in entry["retrieved"]]
            )
            assert len(entry["retrieved"]) == 3, "k = 3"
