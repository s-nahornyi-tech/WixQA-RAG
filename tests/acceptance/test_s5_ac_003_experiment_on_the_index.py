"""Acceptance test of check AC-003 (specs/005-exp-title-in-passage/spec.md, "Acceptance Checks").

    the first two commands of AC-001,
    && env -u OPENAI_API_KEY python -m wixqa_rag run make --config
      tests/data/configs/titled-a.json --data-dir tests/data/titled --sets-dir tests/data/sets
      --set titled --stand-in tests/data/stand-in --runs-dir data/runs --name ta
    && env -u OPENAI_API_KEY python -m wixqa_rag run make --config
      tests/data/configs/titled-b.json --data-dir tests/data/titled --sets-dir tests/data/sets
      --set titled --stand-in tests/data/stand-in --runs-dir data/runs --name tb
      --baseline "$(ls data/runs | grep -- '-ta$')"
    && python -m wixqa_rag run check --runs-dir data/runs --sets-dir tests/data/sets
      --run "$(ls data/runs | grep -- '-tb$')"
    && python -m wixqa_rag run compare --runs-dir data/runs --sets-dir tests/data/sets
      --first "$(ls data/runs | grep -- '-ta$')" --second "$(ls data/runs | grep -- '-tb$')"

(one line)

→ exit code 0; the output of the second run contains `index: titled-b`, `changed parameter:
index, "titled-a" -> "titled-b"` and `run make: done`; in its `run.json`, `config.experiment`
has `parameter` `index`, `baseline_value` `titled-a` and `value` `titled-b`; in its
`results.jsonl` the entry of `ttq-001` has the retrieved item `tt-001` with `passage_no` 1,
and its context holds, after the line with the url of `tt-001`, the line `Move a site to
another account`, a line feed, and the second passage of `tt-001` under `line-pack-v1`,
unchanged; the check prints `run check: passed`; the comparison prints `compared: 2`, `left
out: 0`, `gained: 1` followed by `  ttq-001`, `lost: 0` and `run compare: done`.

Covers US1, FR-001, FR-002, FR-012, SC-001 and SC-002.

The second passage of `tt-001` under `line-pack-v1` is computed in the test with
`splitting.split` (tasks.md, T010), which exists before spec 5. The second test reads the
lists of both runs against data-model.md, the table of similarities at k = 1, which
tests/unit/test_titled_example_data.py computes from the stand-in vectors, and the whole
context against spec 3's layout `passages-question-v1` (the line `Passages:`, an empty line,
`[1] <url>` and the text of the passage).

The test needs the store, carries the marker `store` and runs in the tier `checks`. The
records go to `data/runs/` of the checkout, which Git ignores and which the fixture
`made_runs` removes before and after the test; the fixture `titled_indexes_absent` removes the
example indexes and their build records under `data/indexes/`.

What fails before spec 5 is implemented: the second build ends as a wrong argument, because
`index build` has no option `--splitting`, so the command ends with exit code 2 and no run is
made.
"""

import json

import pytest

from wixqa_rag import splitting

pytestmark = pytest.mark.store

BUILD_A = (
    "env -u OPENAI_API_KEY python -m wixqa_rag index build --data-dir tests/data/titled"
    " --index titled-a --stand-in tests/data/stand-in"
)
BUILD_B = (
    "env -u OPENAI_API_KEY python -m wixqa_rag index build --data-dir tests/data/titled"
    " --index titled-b --splitting title-line-pack-v1 --stand-in tests/data/stand-in"
)
MAKE_A = (
    "env -u OPENAI_API_KEY python -m wixqa_rag run make --config"
    " tests/data/configs/titled-a.json --data-dir tests/data/titled --sets-dir tests/data/sets"
    " --set titled --stand-in tests/data/stand-in --runs-dir data/runs --name ta"
)
MAKE_B = (
    "env -u OPENAI_API_KEY python -m wixqa_rag run make --config"
    " tests/data/configs/titled-b.json --data-dir tests/data/titled --sets-dir tests/data/sets"
    " --set titled --stand-in tests/data/stand-in --runs-dir data/runs --name tb"
    " --baseline \"$(ls data/runs | grep -- '-ta$')\""
)
CHECK = (
    "python -m wixqa_rag run check --runs-dir data/runs --sets-dir tests/data/sets"
    " --run \"$(ls data/runs | grep -- '-tb$')\""
)
COMPARE = (
    "python -m wixqa_rag run compare --runs-dir data/runs --sets-dir tests/data/sets"
    " --first \"$(ls data/runs | grep -- '-ta$')\" --second \"$(ls data/runs | grep -- '-tb$')\""
)
COMMAND = f"{BUILD_A} && {BUILD_B} && {MAKE_A} && {MAKE_B} && {CHECK} && {COMPARE}"

TITLE = "Move a site to another account"
URL = "https://help.example.com/articles/tt-001"


def second_passage_of_tt_001(repository_root) -> str:
    """The second passage of `tt-001` under `line-pack-v1`, from `splitting.split`."""
    rows = (repository_root / "tests/data/titled/tt.jsonl").read_text("utf-8").splitlines()
    (contents,) = [json.loads(row)["contents"] for row in rows if '"tt-001"' in row]
    passages = splitting.split(contents)
    assert len(passages) == 2, "tt-001 gives two passages under line-pack-v1"
    return passages[1]


def the_blocks(result) -> list[list[str]]:
    blocks = result.blocks()
    assert len(blocks) == 6, (
        "AC-003: two builds, two runs, a check and a comparison, each with its verdict line; "
        f"got {blocks}. Standard error:\n{result.stderr}"
    )
    return blocks


def test_ac_003_a_run_on_the_titled_index_is_an_experiment_on_index_and_gains_ttq_001(
    run_command, titled_indexes_absent, made_runs, repository_root
):
    """AC-003: the run with `titled-b` names the run with `titled-a` as its baseline, is
    recorded with the changed parameter `index`, passes its check, its context shows the
    passage with its title, and the comparison gains `ttq-001`."""
    result = run_command(COMMAND)

    assert result.exit_code == 0, (
        f"AC-003: exit code 0 expected, got {result.exit_code}. Standard output:\n"
        f"{result.stdout}\nStandard error:\n{result.stderr}"
    )
    _, _, _, second, check, comparison = the_blocks(result)

    for line in (
        "index: titled-b",
        'changed parameter: index, "titled-a" -> "titled-b"',
        "run make: done",
    ):
        assert line in second, f"AC-003: the output of the second run contains `{line}`"
    assert second[-1] == "run make: done"

    first_run, second_run = made_runs.run_named("ta"), made_runs.run_named("tb")
    experiment = made_runs.run_document(second_run)["config"]["experiment"]
    assert experiment["parameter"] == "index"
    assert experiment["baseline_value"] == "titled-a"
    assert experiment["value"] == "titled-b"
    assert experiment == {
        "baseline": first_run,
        "parameter": "index",
        "baseline_value": "titled-a",
        "value": "titled-b",
    }, "spec 004's experiment block, with the first run as the baseline"

    entry = made_runs.entry(second_run, "ttq-001")
    assert [(item["article_id"], item["passage_no"]) for item in entry["retrieved"]] == [
        ("tt-001", 1)
    ], "AC-003: the retrieved item of ttq-001 is tt-001 with passage_no 1"
    passage = second_passage_of_tt_001(repository_root)
    assert f"{URL}\n{TITLE}\n{passage}" in entry["context"], (
        "AC-003: after the line with the url of tt-001, the title, a line feed and the second "
        f"passage of tt-001 under line-pack-v1, unchanged; the context is {entry['context']!r}"
    )

    assert check[-1] == "run check: passed", f"AC-003: the check passes; it printed {check}"

    assert "compared: 2" in comparison
    assert "left out: 0" in comparison
    at = comparison.index("gained: 1")
    assert comparison[at + 1] == "  ttq-001", "AC-003: `gained: 1` followed by `  ttq-001`"
    assert "lost: 0" in comparison
    assert comparison[-1] == "run compare: done"
    assert result.settings_printed == (), "no value of a setting is printed"


def test_ac_003_the_lists_and_the_context_are_those_of_the_example(
    run_command, titled_indexes_absent, made_runs, repository_root
):
    """data-model.md, the table of similarities at k = 1: with `titled-a` both questions get
    `tt-002`; with `titled-b` `ttq-001` gets `tt-001` and `ttq-002` `tt-002`. FR-002: the
    generator receives the stored text, title included, laid out as spec 3's
    `passages-question-v1` lays out one passage. The first run names no baseline."""
    result = run_command(COMMAND)
    assert result.exit_code == 0, result.stdout + result.stderr
    first_run, second_run = made_runs.run_named("ta"), made_runs.run_named("tb")

    lists = {
        run: {question: made_runs.entry(run, question)["generation_list"] for question in q}
        for run, q in ((first_run, ("ttq-001", "ttq-002")), (second_run, ("ttq-001", "ttq-002")))
    }
    assert lists[first_run] == {"ttq-001": ["tt-002"], "ttq-002": ["tt-002"]}
    assert lists[second_run] == {"ttq-001": ["tt-001"], "ttq-002": ["tt-002"]}

    passage = second_passage_of_tt_001(repository_root)
    assert made_runs.entry(second_run, "ttq-001")["context"] == (
        f"Passages:\n\n[1] {URL}\n{TITLE}\n{passage}"
    )
    assert made_runs.run_document(first_run)["config"]["experiment"] is None
    assert made_runs.run_document(second_run)["config"]["index"] == "titled-b"
    assert made_runs.run_document(first_run)["config"]["index"] == "titled-a"
