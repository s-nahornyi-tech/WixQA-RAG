"""The command `rerank check` with `--stand-in` on the example index, and
`store.longest_passages` (task T020 of specs/007-exp-reranker/tasks.md).

Covers:

- contracts/cli.md, "`rerank check`": the lines in their order (`config:`, `recipe:`,
  `question set:`, `index:`, `pairs:`, `longest question:`, `passages:`, `round 1:`, `round
  2:`, `scores equal: yes`, `rerank check: done`), exit code 0; `above half the time limit:
  yes` after the second round "when a round took more than half of
  `limits.timeout_seconds`"; exit code 1 with `scores equal: no`, `difference: <n> of <N>
  scores differ, the largest by <value>` and `rerank check: failed` when the rounds differ;
  steps 4 and 4b refuse with `rerank check: refused`; "With `--stand-in` the command works on
  the stand-in reranker and the example index";
- research.md, section 8: the longest question of the set and the N passages of the index
  with the most bytes; no provider is called and `OPENAI_API_KEY` is not read;
- contracts/records.md, "Python names": `store.longest_passages(connection, index, n)`, "The
  `n` passage texts of the index with the most bytes, ties by article id then passage
  number".

**Readings that these tests rest on.** The line `model files: matched` of the contract is
written for a recipe with files; a stand-in recipe has none, so the tests accept the output
with or without that line (a gap reported to the spec agent). The numbers of `longest
question:` and `passages:` are UTF-8 bytes, computed here from the example data: the
harness questions and its six passages, all of which are the six longest at N = 6.
`longest_passages` returns the texts most bytes first. To make the stand-in slow, or to make
its second round differ, the in-process tests type the command with `cli.main` and wrap the
reranker that `reranking.ready` returns (`Through` of tests/unit/_rerank_helpers.py); they
rest on the command reaching `ready` as the attribute of the module `reranking`, as every
command of the project reaches the functions of another module.

The tests need the store (the example index `harness`, built with the stand-in by the first
command), carry the marker `store` and run in the tier `checks`. The index of the ties test
is `s7-longest-ties`, created and dropped by the test in the store that `DATABASE_URL`
names; no index of the study has this name.
"""

import importlib
import json
import re
import time
from pathlib import Path

import pytest
from _rerank_helpers import Through
from _skeleton_helpers import passages_of_the_harness, questions

pytestmark = pytest.mark.store

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
BUILD = (
    "env -u OPENAI_API_KEY python -m wixqa_rag index build --data-dir tests/data/harness"
    " --index harness --stand-in tests/data/stand-in"
)
CHECK = (
    "env -u OPENAI_API_KEY python -m wixqa_rag rerank check --config"
    " tests/data/configs/harness-rerank.json --set harness --stand-in tests/data/stand-in"
    " --data-dir tests/data/harness --sets-dir tests/data/sets"
)
ARGUMENTS = [
    "rerank",
    "check",
    "--config",
    str(REPOSITORY_ROOT / "tests/data/configs/harness-rerank.json"),
    "--set",
    "harness",
    "--stand-in",
    str(REPOSITORY_ROOT / "tests/data/stand-in"),
    "--data-dir",
    str(REPOSITORY_ROOT / "tests/data/harness"),
    "--sets-dir",
    str(REPOSITORY_ROOT / "tests/data/sets"),
]
LINES = [
    "config",
    "recipe",
    "question set",
    "index",
    "pairs",
    "longest question",
    "passages",
    "round 1",
    "round 2",
    "scores equal",
    "rerank check",
]
SECONDS = re.compile(r"\d+(\.\d+)? seconds")


def longest_question_bytes() -> int:
    record = json.loads((REPOSITORY_ROOT / "tests/data/sets/harness.json").read_text())
    rows = questions()
    return max(
        len(rows[question["id"]]["question"].encode("utf-8")) for question in record["questions"]
    )


def passage_bytes() -> list[int]:
    return sorted(len(text.encode("utf-8")) for _, _, text, _ in passages_of_the_harness())


def names_of(lines: list[str]) -> list[str]:
    return [line.split(": ", 1)[0] for line in lines if line.split(": ", 1)[0] != "model files"]


def check_lines(result) -> list[str]:
    blocks = result.blocks()
    assert len(blocks) == 2, (
        f"a build and the check, each with its verdict line; got {blocks}. Standard error:\n"
        f"{result.stderr}"
    )
    return blocks[1]


def test_rerank_check_with_the_stand_in_prints_the_lines_of_the_contract(run_command):
    """contracts/cli.md, "`rerank check`": the lines in their order, exit code 0, the six
    pairs of the recipe, the longest question, the passages, two rounds and equal scores."""
    result = run_command(f"{BUILD} && {CHECK}")
    assert result.exit_code == 0, result.stdout + result.stderr
    lines = check_lines(result)

    assert names_of(lines) == LINES, lines
    values = dict(line.split(": ", 1) for line in lines)
    assert values["config"] == "harness-rerank"
    assert values["recipe"] == "stand-in-rerank-n6"
    assert values["question set"] == "harness (golden)"
    assert values["index"] == "harness"
    assert values["pairs"] == "6"
    assert values["longest question"] == f"{longest_question_bytes()} bytes"
    shortest, longest = passage_bytes()[0], passage_bytes()[-1]
    assert values["passages"] == f"{shortest} to {longest} bytes"
    assert SECONDS.fullmatch(values["round 1"]) and SECONDS.fullmatch(values["round 2"])
    assert values["scores equal"] == "yes"
    assert lines[-1] == "rerank check: done"
    assert not [line for line in lines if line.startswith("above half the time limit")]
    assert result.settings_printed == ()


def test_rerank_check_refuses_an_unknown_recipe(run_command):
    """contracts/cli.md: "Steps 4, 4b refuse": their reasons, `rerank check: refused`, exit
    code 2."""
    result = run_command(
        "env -u OPENAI_API_KEY python -m wixqa_rag rerank check --config"
        " tests/data/configs/harness-rerank-unknown.json --set harness"
        " --stand-in tests/data/stand-in --data-dir tests/data/harness --sets-dir tests/data/sets"
    )
    assert result.exit_code == 2, result.stdout + result.stderr
    assert [reason for reason in result.reasons if "no-such-recipe" in reason], result.lines
    assert result.last_line == "rerank check: refused"


def typed_in_process(monkeypatch, capsys, on_score) -> tuple[int, list[str]]:
    """Type the command with `cli.main`, the reranker of `ready` wrapped by `on_score`."""
    cli = importlib.import_module("wixqa_rag.cli")
    reranking = importlib.import_module("wixqa_rag.reranking")
    real_ready = reranking.ready
    monkeypatch.setattr(
        reranking,
        "ready",
        lambda *arguments, **options: Through(real_ready(*arguments, **options), on_score),
    )
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    capsys.readouterr()
    exit_code = cli.main(ARGUMENTS)
    return exit_code, capsys.readouterr().out.splitlines()


def test_a_round_above_half_the_time_limit_is_named(run_command, monkeypatch, capsys):
    """contracts/cli.md: "when a round took more than half of `limits.timeout_seconds`, the
    line `above half the time limit: yes` follows the second round". The time limit of
    `harness-rerank.json` is 2 seconds; each pair takes 0.2 seconds here, so a round of six
    takes 1.2 seconds."""
    built = run_command(BUILD)
    assert built.exit_code == 0, built.stdout

    def slow(number, call):
        time.sleep(0.2)
        return call()

    exit_code, lines = typed_in_process(monkeypatch, capsys, slow)
    assert exit_code == 0, lines
    at = [number for number, line in enumerate(lines) if line.startswith("round 2: ")]
    assert at and lines[at[0] + 1] == "above half the time limit: yes", lines
    assert "scores equal: yes" in lines
    assert lines[-1] == "rerank check: done"


def test_a_second_round_that_differs_fails_the_check(run_command, monkeypatch, capsys):
    """contracts/cli.md: "The scores of the two rounds differ": exit code 1, `scores equal:
    no`, then `difference: <n> of <N> scores differ, the largest by <value>`, `rerank check:
    failed`. Here the first pair of the second round scores 0.5 more."""
    built = run_command(BUILD)
    assert built.exit_code == 0, built.stdout

    def differs(number, call):
        return call() + 0.5 if number == 7 else call()

    exit_code, lines = typed_in_process(monkeypatch, capsys, differs)
    assert exit_code == 1, lines
    assert "scores equal: no" in lines
    found = [line for line in lines if line.startswith("difference: ")]
    assert len(found) == 1 and found[0].startswith(
        "difference: 1 of 6 scores differ, the largest by "
    ), lines
    assert re.search(r"0\.5", found[0]), found
    assert lines[-1] == "rerank check: failed"


def test_each_pair_is_scored_once_in_each_round(run_command, monkeypatch, capsys):
    """research.md, section 8: "scores the N pairs one by one twice"."""
    built = run_command(BUILD)
    assert built.exit_code == 0, built.stdout
    counted = []

    def count(number, call):
        counted.append(number)
        return call()

    exit_code, lines = typed_in_process(monkeypatch, capsys, count)
    assert exit_code == 0, lines
    assert len(counted) == 12


# --- store.longest_passages --------------------------------------------------------------------


def test_longest_passages_of_the_example_index_most_bytes_first(run_command):
    built = run_command(BUILD)
    assert built.exit_code == 0, built.stdout
    store = importlib.import_module("wixqa_rag.store")
    texts = [text for _, _, text, _ in passages_of_the_harness()]
    expected = sorted(texts, key=lambda text: -len(text.encode("utf-8")))
    with store.connect() as connection:
        assert store.longest_passages(connection, "harness", 3) == expected[:3]
        assert store.longest_passages(connection, "harness", 6) == expected
        assert store.longest_passages(connection, "harness", 50) == expected


def test_longest_passages_counts_bytes_and_orders_ties_by_article_and_passage():
    """contracts/records.md: "The `n` passage texts of the index with the most bytes, ties by
    article id then passage number". `ééé` has 6 bytes and 3 characters, so it comes before
    `abcde` (5 bytes)."""
    store = importlib.import_module("wixqa_rag.store")
    index = "s7-longest-ties"
    rows = [
        ("b-002", 0, "xxxx", [1.0, 0.0]),
        ("a-001", 1, "yyyy", [1.0, 0.0]),
        ("a-001", 0, "zzzz", [1.0, 0.0]),
        ("c-003", 0, "abcde", [1.0, 0.0]),
        ("c-003", 1, "ééé", [1.0, 0.0]),
        ("d-004", 0, "zz", [1.0, 0.0]),
    ]
    with store.connect() as connection:
        connection.execute(f"DROP SCHEMA IF EXISTS {store.schema_name(index)} CASCADE")
        store.create_index(connection, index, 2)
        store.insert_passages(connection, index, rows)
        connection.commit()
        try:
            assert store.longest_passages(connection, index, 4) == [
                "ééé",
                "abcde",
                "zzzz",
                "yyyy",
            ]
            assert store.longest_passages(connection, index, 6)[2:5] == ["zzzz", "yyyy", "xxxx"]
        finally:
            connection.rollback()
            connection.execute(f"DROP SCHEMA IF EXISTS {store.schema_name(index)} CASCADE")
            connection.commit()
