"""Acceptance test of check AC-001 (specs/008-exp-combination/spec.md, "Acceptance Checks").

    BUILD && MAKE --config tests/data/configs/harness.json --name base
    && MAKE --config tests/data/configs/harness-k4.json --name k4 --baseline ID(base)
    && MAKE --config tests/data/configs/harness-titled.json --name titled --baseline ID(base)
    && MAKE --config tests/data/configs/harness-hybrid.json --name hybrid --baseline ID(base)
    && MAKE --config tests/data/configs/harness-rerank.json --name rerank --baseline ID(base)
    && MAKE --config tests/data/configs/harness-combination.json --name comb
       --baseline ID(base)

(one line; the shorthands `BUILD`, `MAKE` and `ID(x)` written out word for word in
tests/acceptance/_combination.py)

→ exit code 0; the output of the last run contains `index: harness-titled`, `keyword side:
hybrid-rrf-v1, 6 passages, configuration english`, `baseline: ` followed by the identifier of
the run `base`, `combination: 4 parameters`, the four lines `changed parameter: index,
"harness" -> "harness-titled", measured by <titled>`, `changed parameter: reranking.enabled,
false -> "stand-in-rerank-n6", measured by <rerank>`, `changed parameter: retrieval.method,
null -> "hybrid-rrf-v1", measured by <hybrid>` and `changed parameter: retrieval.top_k, 3 ->
4, measured by <k4>` in this order, each `<...>` being the identifier of that run,
`reranking: stand-in-rerank-n6, 6 candidates, first 4 to generation`, `status, all
questions: 8 questions, answered 4, no_answer 1, error 1, timeout 1, call_limit 1`, `record
check: passed` and `run make: done`; no output of the first five runs contains a line that
starts with `combination:`; `data/runs/` holds exactly six directories; in `run.json` of the
last run, `config.experiment` is `null` and `config.combination` names the run `base` and
the four changes with the values and runs of the four lines above; the `config` of no other
`run.json` has a field `combination`; in its `results.jsonl`, the retrieved list of every
question that has one holds six passages, and the generation lists of `hxa-001` and
`hxa-002` are those of the table above.

Covers US1, US2, FR-003, FR-005, FR-006, FR-008, FR-009, FR-011, FR-012 and SC-001.

The table of the spec gives the generation lists of `hxa-001` (`hx-002`, `hx-003`, `hx-004`,
`hx-001`) and `hxa-002` (`hx-002`, `hx-001`, `hx-003`, `hx-004`); they are computed from the
stand-in scores in tests/unit/test_combination_example_data.py. The second test reads the
output and the record against the contracts: contracts/cli.md, the lines of the combination
run in the place of those of an experiment run, after `keyword side:` and before
`reranking:`; contracts/records.md, `config.experiment` `null` and `config.combination` the
last two keys of `config`, in this order, with the keys of `combination` and of each change in
their order.

**Red until User Story 2.** The config `harness-combination.json` names both the method and a
recipe, which the guard of spec 006 refuses at step 4 until T027 removes it; the test is
written and shown red in User Story 1 and goes green in T029 (tasks.md, "Organization").

The test needs the store, carries the marker `store` and runs in the tier `checks`; the
records go to `data/runs/` of the checkout, which Git ignores and which the fixture
`made_runs` removes before and after the test; the fixture `combination_indexes_absent`
removes the indexes `harness` and `harness-titled` from the store first.
"""

import pytest
from _combination import AC_001, AC_001_BLOCKS, AC_001_RUNS, run_of

pytestmark = pytest.mark.store

STATUS_LINE = (
    "status, all questions: 8 questions, answered 4, no_answer 1, error 1, timeout 1, call_limit 1"
)
KEYWORD_SIDE_LINE = "keyword side: hybrid-rrf-v1, 6 passages, configuration english"
RERANKING_LINE = "reranking: stand-in-rerank-n6, 6 candidates, first 4 to generation"

# spec.md, the table of the questions fixed by hand.
GENERATION_LISTS = {
    "hxa-001": ["hx-002", "hx-003", "hx-004", "hx-001"],
    "hxa-002": ["hx-002", "hx-001", "hx-003", "hx-004"],
}
QUESTIONS = ("hxa-001", "hxa-002", "hxa-003", "hxa-004", "hxa-005", "hxb-001", "hxb-002", "hxb-003")


def changed_lines(runs: dict[str, str]) -> list[str]:
    """The four `changed parameter:` lines of AC-001, in this order."""
    return [
        f'changed parameter: index, "harness" -> "harness-titled", measured by {runs["titled"]}',
        'changed parameter: reranking.enabled, false -> "stand-in-rerank-n6", measured by '
        f"{runs['rerank']}",
        'changed parameter: retrieval.method, null -> "hybrid-rrf-v1", measured by '
        f"{runs['hybrid']}",
        f"changed parameter: retrieval.top_k, 3 -> 4, measured by {runs['k4']}",
    ]


def combination_of(runs: dict[str, str]) -> dict:
    """`config.combination` of the run `comb` (contracts/records.md, "`run.json` of the
    combination run", with the values of the example)."""
    return {
        "baseline": runs["base"],
        "changes": [
            {
                "parameter": "index",
                "baseline_value": "harness",
                "value": "harness-titled",
                "experiment_run": runs["titled"],
            },
            {
                "parameter": "reranking.enabled",
                "baseline_value": False,
                "value": "stand-in-rerank-n6",
                "experiment_run": runs["rerank"],
            },
            {
                "parameter": "retrieval.method",
                "baseline_value": None,
                "value": "hybrid-rrf-v1",
                "experiment_run": runs["hybrid"],
            },
            {
                "parameter": "retrieval.top_k",
                "baseline_value": 3,
                "value": 4,
                "experiment_run": runs["k4"],
            },
        ],
    }


def the_runs(result) -> tuple[dict[str, str], dict[str, list[str]]]:
    """The identifier and the output lines of each of the six runs, by its name."""
    blocks = result.blocks()
    assert len(blocks) == AC_001_BLOCKS, (
        f"AC-001: two index builds and six runs, each with its verdict line; got "
        f"{len(blocks)} blocks: {blocks}. Standard error:\n{result.stderr}"
    )
    lines = dict(zip((name for _, name in AC_001_RUNS), blocks[2:], strict=True))
    runs = {name: run_of(of_run) for name, of_run in lines.items()}
    for name, run in runs.items():
        assert run.endswith(f"Z-{name}"), f"the run {name} has the identifier {run}"
    return runs, lines


def test_ac_001_the_combination_run_is_made_and_recorded_on_the_baseline(
    run_command, made_runs, combination_indexes_absent
):
    """AC-001: the six runs are made; the last prints its index, its keyword side, the
    baseline, the four parameters with their measuring runs, its reranking and its statuses,
    and is recorded with `config.experiment` `null` and `config.combination`; no other run
    names a combination; every retrieved list holds six passages; the generation lists of
    `hxa-001` and `hxa-002` are those of the table."""
    result = run_command(AC_001)

    assert result.exit_code == 0, (
        f"AC-001: exit code 0 expected, got {result.exit_code}. Standard output:\n"
        f"{result.stdout}\nStandard error:\n{result.stderr}"
    )
    runs, lines = the_runs(result)
    last = lines["comb"]

    for line in (
        "index: harness-titled",
        KEYWORD_SIDE_LINE,
        f"baseline: {runs['base']}",
        "combination: 4 parameters",
        RERANKING_LINE,
        STATUS_LINE,
        "record check: passed",
        "run make: done",
    ):
        assert line in last, f"AC-001: the output of the last run contains `{line}`; got {last}"
    expected_changes = changed_lines(runs)
    found_changes = [line for line in last if line.startswith("changed parameter:")]
    assert found_changes == expected_changes, (
        f"AC-001: the four `changed parameter:` lines in this order; got {found_changes}"
    )
    assert last[-1] == "run make: done"
    for name in ("base", "k4", "titled", "hybrid", "rerank"):
        assert not [line for line in lines[name] if line.startswith("combination:")], (
            f"AC-001: no output of the first five runs has a line `combination:`; the run "
            f"{name} printed {lines[name]}"
        )
    assert result.settings_printed == (), "no value of a setting is printed"

    assert made_runs.run_ids() == sorted(runs.values()), (
        f"AC-001: `data/runs/` holds exactly six directories; it holds {made_runs.run_ids()}"
    )

    document = made_runs.run_document(runs["comb"])
    assert "experiment" in document["config"] and document["config"]["experiment"] is None, (
        "AC-001: `config.experiment` of the combination run is `null`"
    )
    assert document["config"].get("combination") == combination_of(runs), (
        f"AC-001: `config.combination` names the run base and the four changes; got "
        f"{document['config'].get('combination')}"
    )
    for name in ("base", "k4", "titled", "hybrid", "rerank"):
        assert "combination" not in made_runs.run_document(runs[name])["config"], (
            f"AC-001: the `config` of the run {name} has no field `combination`"
        )

    for question in QUESTIONS:
        entry = made_runs.entry(runs["comb"], question)
        if entry["retrieved_list"] is None:
            continue
        assert len(entry["retrieved_list"]) == 6, (
            f"AC-001: the retrieved list of {question} holds six passages; got "
            f"{entry['retrieved_list']}"
        )
    for question, expected in GENERATION_LISTS.items():
        entry = made_runs.entry(runs["comb"], question)
        assert entry["generation_list"] == expected, (
            f"AC-001, the table: the generation list of {question}; got {entry['generation_list']}"
        )


def test_ac_001_the_output_and_the_record_are_those_of_the_contracts(
    run_command, made_runs, combination_indexes_absent
):
    """contracts/cli.md, the output of the combination run of AC-001: `baseline:`,
    `combination:` and the four `changed parameter:` lines stand after `keyword side:` and
    before `reranking:`; contracts/records.md: `experiment` and `combination` are the last two
    keys of `config`, in this order, `combination` with `baseline` then `changes`, each change
    with `parameter`, `baseline_value`, `value`, `experiment_run`; an entry has `candidates`
    after `retrieved` and `reranked` last, and each item of `retrieved` the keys
    `article_id`, `passage_no`, `similarity`, `dense_place`, `keyword_place`, `fused_score`,
    `score` in this order (FR-012)."""
    result = run_command(AC_001)
    assert result.exit_code == 0, result.stdout + result.stderr
    runs, lines = the_runs(result)
    names = [line.split(": ", 1)[0] for line in lines["comb"]]

    at = names.index("keyword side")
    assert names[at : at + 8] == [
        "keyword side",
        "baseline",
        "combination",
        "changed parameter",
        "changed parameter",
        "changed parameter",
        "changed parameter",
        "reranking",
    ], f"contracts/cli.md: the lines of the combination run in their place; got {lines['comb']}"
    assert names[:at] == [
        "run",
        "config",
        "stand-ins",
        "question set",
        "questions",
        "index",
        "audit outcome",
    ]
    assert names[at + 8] == "bound of an embedding call"

    config = made_runs.run_document(runs["comb"])["config"]
    assert list(config)[-2:] == ["experiment", "combination"], (
        f"contracts/records.md: `experiment` then `combination` last in `config`; got "
        f"{list(config)}"
    )
    assert list(config["combination"]) == ["baseline", "changes"]
    for change in config["combination"]["changes"]:
        assert list(change) == ["parameter", "baseline_value", "value", "experiment_run"]

    for question in QUESTIONS:
        entry = made_runs.entry(runs["comb"], question)
        keys = list(entry)
        assert "candidates" in keys and keys.index("candidates") == keys.index("retrieved") + 1
        assert keys[-1] == "reranked", f"{question}: `reranked` is the last key; got {keys}"
        for item in entry["retrieved"] or []:
            assert list(item) == [
                "article_id",
                "passage_no",
                "similarity",
                "dense_place",
                "keyword_place",
                "fused_score",
                "score",
            ], f"contracts/records.md: the keys of an item of `retrieved`; got {item}"
