"""Acceptance test of check AC-010 (specs/006-exp-hybrid-search/spec.md, "Acceptance Checks").

    env -u OPENAI_API_KEY python -m wixqa_rag index build --data-dir tests/data/harness
      --index harness --stand-in tests/data/stand-in
    && env -u OPENAI_API_KEY python -m wixqa_rag retrieval depth --data-dir tests/data/harness
      --sets-dir tests/data/sets --set harness --index harness --stand-in tests/data/stand-in
      --out-dir data/diagnostics --name depth

(one line)

→ exit code 0; the output contains `questions: 8`, `left out: 1` followed by `  hxa-005`,
`keyword side: hybrid-rrf-v1, 6 passages, configuration english`, `maximum place: 200`,
`candidates per list: 20, 50, 100` and `depth check: done`; `data/diagnostics/` holds exactly
one directory, and `data/runs/` does not exist or is empty; the result records only tokens of
`stand-in-embedding`, 70 in all (10 for each of the seven questions whose embedding
succeeded), and none of `stand-in-generation`; in the result, the gold article `hx-006` of
`hxb-002` has the dense place 6, the keyword place 1 or 2, and the fused place 2 for each of
20, 50 and 100; the gold articles `hx-002`, `hx-003` and `hx-004` of `hxa-004` have the dense
places 1, 2 and 5, keyword places that are 1, 2 and 3 in some order, and fused places that are
1, 2 and 3 in some order, for each of 20, 50 and 100; and the summary equals the one
recomputed from the entries.

Covers US2, FR-021, FR-022, FR-023, FR-024, FR-025 and SC-008.

**Readings.** The result is the three files of data-model.md, "The result of a depth check":
`depth.json`, `places.jsonl` and `summary.json`. "Records only tokens of `stand-in-embedding`,
70 in all" is read as: `depth.json` names the embedding model `stand-in-embedding` and
`tokens` 70; the entries of `places.jsonl` have `tokens` 10 for each listed question; and the
text `stand-in-generation` stands in no file of the result. "The summary equals the one
recomputed from the entries" is checked with `depth.summary_of` (contracts/records.md,
"Python names") on the entries of `places.jsonl`. The second test reads the output against
contracts/cli.md, "`retrieval depth`" (the lines in their order, no line that names a
generation model) and a few numbers of the summary that follow from the dense lists alone:
`dense, first 5, all found: 6 of 7` (only `hxb-002` has a gold article beyond the dense five)
and, since the dense list of the example holds all six passages, every listed question has all
its gold articles within the first *N* of the dense list and of either list.

The depth check passes each *N* itself and needs no owner's value (plan.md, "How the work is
delivered"), so this test turns green with task T033.

The test needs the store, carries the marker `store` and runs in the tier `checks`. The result
goes to `data/diagnostics/` of the checkout, which Git ignores and which the fixture of this
file removes before and after the test; `data/runs/` is removed before and after by the
fixture `made_runs`.
"""

import importlib
import json
import shutil

import pytest

pytestmark = pytest.mark.store

COMMAND = (
    "env -u OPENAI_API_KEY python -m wixqa_rag index build --data-dir tests/data/harness"
    " --index harness --stand-in tests/data/stand-in"
    " && env -u OPENAI_API_KEY python -m wixqa_rag retrieval depth --data-dir tests/data/harness"
    " --sets-dir tests/data/sets --set harness --index harness --stand-in tests/data/stand-in"
    " --out-dir data/diagnostics --name depth"
)
RESULT_FILES = ["depth.json", "places.jsonl", "summary.json"]

# contracts/cli.md, "`retrieval depth`", the output of AC-010, by the text before the value.
LINES_OF_THE_CHECK = [
    "depth",
    "stand-ins",
    "question set",
    "questions",
    "index",
    "audit outcome",
    "keyword side",
    "maximum place",
    "candidates per list",
    "bound of a question",
    "left out",
    "  hxa-005",
    "dense, first 5, all found",
    "by candidates, all questions",
    "by candidates, single-article",
    "by candidates, multi-article",
    "spent_usd",
    "result",
    "depth check",
]


@pytest.fixture
def diagnostics(repository_root):
    """`data/diagnostics` of the checkout, absent before the test and removed after it."""
    directory = repository_root / "data" / "diagnostics"
    shutil.rmtree(directory, ignore_errors=True)
    yield directory
    shutil.rmtree(directory, ignore_errors=True)


def the_check(result) -> list[str]:
    blocks = result.blocks()
    assert len(blocks) == 2, (
        f"AC-010: a build and a depth check, each with its verdict line; got {blocks}. "
        f"Standard error:\n{result.stderr}"
    )
    return blocks[1]


def read_result(diagnostics):
    names = sorted(path.name for path in diagnostics.iterdir())
    assert len(names) == 1, f"AC-010: data/diagnostics/ holds exactly one directory; {names}"
    folder = diagnostics / names[0]
    assert sorted(path.name for path in folder.iterdir()) == RESULT_FILES
    document = json.loads((folder / "depth.json").read_text(encoding="utf-8"))
    text = (folder / "places.jsonl").read_text(encoding="utf-8")
    entries = [json.loads(line) for line in text.split("\n") if line]
    summary = json.loads((folder / "summary.json").read_text(encoding="utf-8"))
    return folder, document, {entry["question_id"]: entry for entry in entries}, summary


def gold_of(entry: dict, article: str) -> dict:
    (found,) = [item for item in entry["gold"] if item["article_id"] == article]
    return found


def test_ac_010_the_depth_check_on_the_example_gives_the_places_fixed_by_hand(
    run_command, diagnostics, made_runs
):
    """AC-010, every result that the check names."""
    result = run_command(COMMAND)

    assert result.exit_code == 0, (
        f"AC-010: exit code 0 expected, got {result.exit_code}. Standard output:\n"
        f"{result.stdout}\nStandard error:\n{result.stderr}"
    )
    lines = the_check(result)
    for line in (
        "questions: 8",
        "left out: 1",
        "keyword side: hybrid-rrf-v1, 6 passages, configuration english",
        "maximum place: 200",
        "candidates per list: 20, 50, 100",
        "depth check: done",
    ):
        assert line in lines, f"AC-010: the output contains `{line}`; got {lines}"
    at = lines.index("left out: 1")
    assert lines[at + 1] == "  hxa-005", "AC-010: `left out: 1` followed by `  hxa-005`"
    assert lines[-1] == "depth check: done"
    assert made_runs.run_ids() == [], "AC-010: data/runs/ does not exist or is empty"

    folder, document, entries, summary = read_result(diagnostics)
    assert folder.name.endswith("-depth")
    assert document["embedding"]["model"] == "stand-in-embedding"
    assert document["tokens"] == 70
    assert [entries[q]["tokens"] for q in entries if entries[q]["status"] == "listed"] == [10] * 7
    for name in RESULT_FILES:
        assert "stand-in-generation" not in (folder / name).read_text(encoding="utf-8"), (
            f"AC-010: no token of `stand-in-generation` in {name}"
        )
    assert entries["hxa-005"]["status"] == "left_out"

    hx_006 = gold_of(entries["hxb-002"], "hx-006")
    assert hx_006["dense_place"] == 6
    assert hx_006["keyword_place"] in (1, 2)
    assert hx_006["fused_place"] == {"20": 2, "50": 2, "100": 2}

    golds = [gold_of(entries["hxa-004"], article) for article in ("hx-002", "hx-003", "hx-004")]
    assert [item["dense_place"] for item in golds] == [1, 2, 5]
    assert sorted(item["keyword_place"] for item in golds) == [1, 2, 3]
    for n in ("20", "50", "100"):
        assert sorted(item["fused_place"][n] for item in golds) == [1, 2, 3], n

    recomputed = importlib.import_module("wixqa_rag.depth").summary_of(list(entries.values()))
    assert summary == recomputed, "AC-010: the summary equals the one recomputed from the entries"


def test_ac_010_the_output_and_the_result_are_those_of_the_contracts(
    run_command, diagnostics, made_runs
):
    """contracts/cli.md, "`retrieval depth`": the lines in their order, no line that names a
    generation model; data-model.md, `depth.json` and `summary.json`: the facts of the check
    and the numbers that follow from the dense lists of the example."""
    result = run_command(COMMAND)
    assert result.exit_code == 0, result.stdout + result.stderr
    lines = the_check(result)

    assert [
        line if line.startswith("  ") else line.split(": ", 1)[0] for line in lines
    ] == LINES_OF_THE_CHECK, f"contracts/cli.md: the lines of the depth check; got {lines}"
    assert "dense, first 5, all found: 6 of 7" in lines
    assert not [line for line in lines if "generation" in line], (
        "contracts/cli.md: no line names a generation model"
    )

    folder, document, entries, summary = read_result(diagnostics)
    assert document["kind"] == "depth"
    assert document["index"] == "harness"
    assert document["maximum_place"] == 200
    assert document["candidates_per_list"] == [20, 50, 100]
    assert document["stand_ins"] is True
    assert document["question_set"]["version"] == "harness"
    side = document["keyword_side"]
    assert (side["method"], side["index"], side["text_search_configuration"]) == (
        "hybrid-rrf-v1",
        "harness",
        "english",
    )
    assert side["passages"] == 6
    assert "candidates_per_list" not in side, "data-model.md: without `candidates_per_list`"
    assert list(entries) == [
        "hxa-001",
        "hxa-002",
        "hxa-003",
        "hxa-004",
        "hxa-005",
        "hxb-001",
        "hxb-002",
        "hxb-003",
    ], "places.jsonl: one line per question of the set, in its order"

    assert (summary["all"]["questions"], summary["all"]["left_out"]) == (7, 1)
    assert (summary["single"]["questions"], summary["single"]["left_out"]) == (3, 1)
    assert (summary["multi"]["questions"], summary["multi"]["left_out"]) == (4, 0)
    assert summary["all"]["dense_first_5_all_found"] == 6
    for n in ("20", "50", "100"):
        counts = summary["all"]["by_candidates"][n]
        assert counts["all_in_dense"] == counts["all_in_either"] == 7, n
        assert counts["all_in_both"] == counts["all_in_keyword"], n
        assert counts["gold_articles"] == 12, "1 + 1 + 2 + 3 + 2 + 1 + 2 gold articles"
