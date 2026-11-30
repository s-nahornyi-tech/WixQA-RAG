"""Acceptance test of check AC-001 (specs/007-exp-reranker/spec.md, "Acceptance Checks").

    env -u OPENAI_API_KEY python -m wixqa_rag index build --data-dir tests/data/harness
      --index harness --stand-in tests/data/stand-in
    && env -u OPENAI_API_KEY python -m wixqa_rag run make --config
      tests/data/configs/harness.json --data-dir tests/data/harness --sets-dir tests/data/sets
      --set harness --stand-in tests/data/stand-in --runs-dir data/runs --name base
    && env -u OPENAI_API_KEY python -m wixqa_rag run make --config
      tests/data/configs/harness-rerank.json --data-dir tests/data/harness --sets-dir
      tests/data/sets --set harness --stand-in tests/data/stand-in --runs-dir data/runs
      --name rerank --baseline "$(ls data/runs | grep -- '-base$')"

(one line)

→ exit code 0; the output of the second run contains `reranking: stand-in-rerank-n6, 6
candidates, first 3 to generation`, `changed parameter: reranking.enabled, false ->
"stand-in-rerank-n6"`, `status, all questions: 8 questions, answered 4, no_answer 1, error 1,
timeout 1, call_limit 1`, `record check: passed` and `run make: done`; in its `run.json`,
`config.reranking.enabled` is `stand-in-rerank-n6`, `config.retrieval.top_k` is 3, and the
recipe is stated in full next to the config with N = 6; in its `results.jsonl` the retrieved
list and the generation list of each question are those of the table above, and the entry of
`hxa-001` records the scores 3, 6, 5, 4, 2, 1 for its candidates `hx-001` to `hx-006` and, for
its generation list, the positions 2, 3, 4 in the retrieved list, counted from 1; the output
of the first run contains no line that starts with `reranking:`.

Covers US1, FR-001, FR-002, FR-006, FR-008 and SC-001.

The second test reads the output and the record against the contracts of the feature:
contracts/cli.md, "`run make`": the line `reranking:` after `changed parameter:` and before
the bounds, every other line as for an experiment run of spec 4; data-model.md, "Additions to
the run record": `reranking_recipe` is the row of the stand-in file with `"stand_in": true`,
`reranking_runtime` is `null`, both after `stand_ins`; contracts/records.md, "An entry of
`results.jsonl` of a run with a recipe": `score` the fourth key of each item of `retrieved`,
`reranked` after `generation_usage`, a list where the generation list exists and `null`
otherwise; FR-007: the record of the first run holds none of these additions.

The table of the spec is computed from the stand-in vectors and scores in
tests/unit/test_rerank_example_data.py. The two runs take a little more than two seconds
each: the time limit of the question whose generation does not answer in time. The test needs
the store, carries the marker `store` and runs in the tier `checks`; the records go to
`data/runs/` of the checkout, which Git ignores and which the fixture `made_runs` removes
before and after the test.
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
COMMAND = f"{BUILD} && {MAKE_BASE} && {MAKE_RERANK}"

RUN_LINE = re.compile(r"run: (\d{8}T\d{6}Z-(?:base|rerank))")
RERANKING_LINE = "reranking: stand-in-rerank-n6, 6 candidates, first 3 to generation"
CHANGED_LINE = 'changed parameter: reranking.enabled, false -> "stand-in-rerank-n6"'
STATUS_LINE = (
    "status, all questions: 8 questions, answered 4, no_answer 1, error 1, timeout 1, call_limit 1"
)

# Spec 3's contracts/cli.md, "`run make`": the result lines of a complete run made with
# stand-ins, by the text before the value; spec 4's contracts/cli.md: `baseline` and `changed
# parameter` after `audit outcome`; contracts/cli.md of this feature: `reranking` after them
# and before the bounds.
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
LINES_OF_A_RERANKED_EXPERIMENT_RUN = [
    *LINES_OF_A_RUN[:7],
    "baseline",
    "changed parameter",
    "reranking",
    *LINES_OF_A_RUN[7:],
]

# spec.md, "Acceptance Checks", the table of the eight questions: the retrieved list of six
# and the generation list with `stand-in-rerank-n6`; None where the embedding fails.
TABLE = {
    "hxa-001": (
        ["hx-001", "hx-002", "hx-003", "hx-004", "hx-005", "hx-006"],
        ["hx-002", "hx-003", "hx-004"],
    ),
    "hxa-002": (
        ["hx-003", "hx-001", "hx-004", "hx-002", "hx-005", "hx-006"],
        ["hx-002", "hx-001", "hx-003"],
    ),
    "hxa-003": (
        ["hx-001", "hx-004", "hx-003", "hx-002", "hx-005", "hx-006"],
        ["hx-001", "hx-004", "hx-003"],
    ),
    "hxa-004": (
        ["hx-002", "hx-003", "hx-005", "hx-001", "hx-004", "hx-006"],
        ["hx-002", "hx-003", "hx-005"],
    ),
    "hxa-005": (None, None),
    "hxb-001": (
        ["hx-004", "hx-005", "hx-001", "hx-002", "hx-003", "hx-006"],
        ["hx-004", "hx-005", "hx-001"],
    ),
    "hxb-002": (
        ["hx-003", "hx-002", "hx-001", "hx-004", "hx-005", "hx-006"],
        ["hx-003", "hx-002", "hx-001"],
    ),
    "hxb-003": (
        ["hx-006", "hx-001", "hx-002", "hx-003", "hx-004", "hx-005"],
        ["hx-006", "hx-001", "hx-002"],
    ),
}
# The generation list of each question without a reranker: the first three of the search.
WITHOUT_RERANKER = {
    question: None if of_six is None else of_six[:3] for question, (of_six, _) in TABLE.items()
}


def the_runs(result) -> tuple[list[str], list[str]]:
    """The lines of the first and of the second run: the second and third block."""
    blocks = result.blocks()
    assert len(blocks) == 3, (
        f"AC-001: a build and two runs, each with its verdict line; got {blocks}. "
        f"Standard error:\n{result.stderr}"
    )
    return blocks[1], blocks[2]


def run_of(lines: list[str]) -> str:
    found = [RUN_LINE.fullmatch(line) for line in lines if line.startswith("run:")]
    assert len(found) == 1 and found[0], f"one line `run:` with a run identifier; got {lines}"
    return found[0].group(1)


def test_ac_001_a_run_with_the_stand_in_recipe_reranks_six_candidates(run_command, made_runs):
    """AC-001: the second run names the recipe, its six candidates and its three passages,
    is an experiment run on the first in `reranking.enabled`, and records both lists of the
    table and the scores of `hxa-001`; the first run prints no line `reranking:`."""
    result = run_command(COMMAND)

    assert result.exit_code == 0, (
        f"AC-001: exit code 0 expected, got {result.exit_code}. Standard output:\n"
        f"{result.stdout}\nStandard error:\n{result.stderr}"
    )
    first_lines, second_lines = the_runs(result)
    first, second = run_of(first_lines), run_of(second_lines)
    assert first.endswith("-base") and second.endswith("-rerank")

    for line in (
        RERANKING_LINE,
        CHANGED_LINE,
        STATUS_LINE,
        "record check: passed",
        "run make: done",
    ):
        assert line in second_lines, (
            f"AC-001: the output of the second run contains `{line}`; got {second_lines}"
        )
    assert second_lines[-1] == "run make: done"
    assert not [line for line in first_lines if line.startswith("reranking:")], (
        f"AC-001: the output of the first run has no line `reranking:`; got {first_lines}"
    )
    assert result.settings_printed == (), "no value of a setting is printed"

    document = made_runs.run_document(second)
    assert document["config"]["reranking"]["enabled"] == "stand-in-rerank-n6"
    assert document["config"]["retrieval"]["top_k"] == 3
    recipe = document.get("reranking_recipe")
    assert isinstance(recipe, dict), (
        f"AC-001 and FR-002: the recipe is stated in full next to the config; `run.json` has "
        f"the fields {list(document)}"
    )
    assert recipe.get("name") == "stand-in-rerank-n6" and recipe.get("candidates") == 6, (
        f"AC-001: the recipe stated with N = 6; got {recipe}"
    )

    for question, (of_six, with_reranker) in TABLE.items():
        entry = made_runs.entry(second, question)
        assert entry["retrieved_list"] == of_six, (
            f"AC-001, the table: the retrieved list of {question}; got {entry['retrieved_list']}"
        )
        assert entry["generation_list"] == with_reranker, (
            f"AC-001, the table: the generation list of {question} with stand-in-rerank-n6; "
            f"got {entry['generation_list']}"
        )

    hxa_001 = made_runs.entry(second, "hxa-001")
    assert [item["article_id"] for item in hxa_001["retrieved"]] == TABLE["hxa-001"][0]
    assert [item.get("score") for item in hxa_001["retrieved"]] == [3, 6, 5, 4, 2, 1], (
        f"AC-001: the scores 3, 6, 5, 4, 2, 1 of hx-001 to hx-006; got {hxa_001['retrieved']}"
    )
    assert [item["retrieved_position"] for item in hxa_001.get("reranked") or []] == [2, 3, 4], (
        f"AC-001: the positions 2, 3, 4 in the retrieved list; got {hxa_001.get('reranked')}"
    )


def test_ac_001_the_output_and_the_record_are_those_of_the_contracts(run_command, made_runs):
    """contracts/cli.md: the lines of the second run in their order, `reranking:` after
    `changed parameter:` and before the bounds; the lines of the first run as in spec 3.
    data-model.md and contracts/records.md: the recipe of a stand-in and its runtime in
    `run.json`, after `stand_ins`; `score` the fourth key of each item of `retrieved`;
    `reranked` after `generation_usage`, a list of the generation list with article id,
    passage number, score and retrieved position, or `null` where no generation list exists.
    FR-007: the first run's record holds none of these additions."""
    result = run_command(COMMAND)
    assert result.exit_code == 0, result.stdout + result.stderr
    first_lines, second_lines = the_runs(result)
    first, second = run_of(first_lines), run_of(second_lines)

    assert [line.split(": ", 1)[0] for line in first_lines] == LINES_OF_A_RUN, (
        f"FR-007: the result lines of a run without a recipe stay as they are; got {first_lines}"
    )
    assert [line.split(": ", 1)[0] for line in second_lines] == (
        LINES_OF_A_RERANKED_EXPERIMENT_RUN
    ), (
        "contracts/cli.md: `reranking:` follows `changed parameter:` and precedes the bounds; "
        f"got {second_lines}"
    )
    assert f"baseline: {first}" in second_lines

    document = made_runs.run_document(second)
    keys = list(document)
    assert "reranking_recipe" in keys and "reranking_runtime" in keys, keys
    at = keys.index("stand_ins")
    assert keys[at + 1 : at + 3] == ["reranking_recipe", "reranking_runtime"], (
        f"contracts/records.md: the two fields follow `stand_ins`; got {keys}"
    )
    assert document["reranking_recipe"] == {
        "name": "stand-in-rerank-n6",
        "candidates": 6,
        "stand_in": True,
    }, "data-model.md: the recipe record of a stand-in is the object of its row, stand_in true"
    assert document["reranking_runtime"] is None, "data-model.md: `null` for a stand-in recipe"
    assert document["config"]["experiment"] == {
        "baseline": first,
        "parameter": "reranking.enabled",
        "baseline_value": False,
        "value": "stand-in-rerank-n6",
    }

    for question, (_, with_reranker) in TABLE.items():
        entry = made_runs.entry(second, question)
        keys = list(entry)
        assert "reranked" in keys, f"{question}: a run with a recipe has `reranked`; got {keys}"
        assert keys.index("reranked") == keys.index("generation_usage") + 1, (
            f"contracts/records.md: `reranked` after `generation_usage`; got {keys}"
        )
        if with_reranker is None:
            assert entry["reranked"] is None, f"{question}: no generation list, no `reranked`"
            assert entry["retrieved"] is None
            continue
        for item in entry["retrieved"]:
            assert list(item) == ["article_id", "passage_no", "similarity", "score"], (
                f"contracts/records.md: `score` is the fourth key of an item; got {item}"
            )
        scores = [item["score"] for item in entry["retrieved"]]
        order = sorted(range(len(scores)), key=lambda position: (-scores[position], position))
        assert entry["reranked"] == [
            {
                "article_id": entry["retrieved"][position]["article_id"],
                "passage_no": entry["retrieved"][position]["passage_no"],
                "score": scores[position],
                "retrieved_position": position + 1,
            }
            for position in order[:3]
        ], f"data-model.md: `reranked` of {question}; got {entry['reranked']}"
        assert [item["article_id"] for item in entry["reranked"]] == with_reranker
        if question not in ("hxa-001", "hxa-002"):
            assert scores == [6, 5, 4, 3, 2, 1], (
                f"data-model.md: a pair that the stand-in file does not name gets 6 minus its "
                f"position; {question} got {scores}"
            )

    base = made_runs.run_document(first)
    assert "reranking_recipe" not in base and "reranking_runtime" not in base, (
        f"FR-007: a run without a recipe has neither field; got {list(base)}"
    )
    for question, without in WITHOUT_RERANKER.items():
        entry = made_runs.entry(first, question)
        assert "reranked" not in entry, f"FR-007: {question} of the first run has no `reranked`"
        assert entry["generation_list"] == without
        for item in entry["retrieved"] or []:
            assert list(item) == ["article_id", "passage_no", "similarity"], (
                f"FR-007: an item of a run without a recipe has no `score`; got {item}"
            )
