"""The baseline of a run with two or more changed parameters (task T013 of
specs/008-exp-combination/tasks.md): `against_baseline` and `measuring_runs` of
`src/wixqa_rag/runs.py`.

Covers:

- contracts/records.md, "Python names": `runs.against_baseline(config, baseline, runs_dir,
  sets_dir)` returns `(experiment, combination, reasons)`, exactly one of the three not
  `None` or not empty: `experiment` is spec 004's block for one changed parameter,
  `combination` the combination entry for two or more, each with one measuring run,
  `reasons` every reason line of step 10a in the order of the data model;
  `runs.measuring_runs(baseline, of_baseline, config, parameters, runs_dir, sets_dir)` gives,
  for each dotted path of `parameters`, the sorted list of the identifiers of its measuring
  runs; both read files only, and `runs.py` imports neither the store nor a provider;
- data-model.md, "The measuring run of a changed parameter": a run of the runs directory is
  a measuring run when (1) it is not the baseline, (2) its `run.json` can be read and its
  `config.experiment` names the baseline, the parameter, the baseline's value and the value
  of the config being made, each the same JSON value (`false` is not `0`, `3` is not `3.0`,
  `4` is not `"4"`), and (3) its record passes its whole check as an experiment run and is
  complete; "A run that fails any step is neither counted nor named";
- data-model.md, "Step 10a, row g, for two or more parameters": spec 004's line of row g,
  then, when at least one changed parameter has a measuring run, one line for each changed
  parameter that does not have exactly one, in the order of the dotted paths, `no experiment
  run on the baseline <ID> measured <path> with these values: <v> -> <w>` or `more than one
  experiment run on the baseline <ID> measured <path> with these values: <run>, <run>`, the
  identifiers sorted; when no changed parameter has a measuring run, row g's line alone,
  word for word; the lines of rows a to f first, in their order (research.md, section 13,
  points 2 and 3: the measuring runs are looked for whenever row g is examined);
- data-model.md, "The combination entry": `baseline` and `changes`, one item per changed
  parameter in the order of the dotted paths, each with `parameter`, `baseline_value`,
  `value` and `experiment_run` in this order, the values as JSON values of their own type;
- contracts/records.md: `runs.experiment_against` is unchanged; for zero or one changed
  parameter, and for two or more with no measuring run, `against_baseline` gives what it
  gives. The tests of tests/unit/test_experiment_against.py are not changed and keep
  passing.

The registries are made by the test from the runs of `Pool` (tests/unit/_combination_helpers.py)
in a temporary directory; a record that has to fail a step of the lookup is a copy of a run of
the pool, edited by hand. Every reason line is written here from the words of the data model.

The two functions do not exist before spec 8 is implemented, so every test here fails on the
missing name, except the test that `runs.py` imports neither the store nor a provider, which
holds today and is kept because the contract requires that it stays so.
"""

import importlib
import json
import subprocess
import sys
from collections.abc import Mapping
from pathlib import Path

import pytest
from _combination_helpers import (
    Pool,
    as_made,
    change_run,
    change_summary,
    copy_with_a_combination_entry,
    read_run,
    with_leaf,
)


@pytest.fixture(scope="module")
def pool(tmp_path_factory):
    made = Pool(tmp_path_factory, "against-baseline")
    yield made
    made.close()


def runs():
    return importlib.import_module("wixqa_rag.runs")


def against(pool: Pool, config: dict, baseline: str, registry: Path):
    """`runs.against_baseline` as step 10a calls it."""
    result = runs().against_baseline(config, baseline, registry, pool.sets)
    assert isinstance(result, tuple) and len(result) == 3, (
        f"contracts/records.md: against_baseline returns (experiment, combination, reasons); "
        f"got {result!r}"
    )
    experiment, combination, reasons = result
    filled = [experiment is not None, combination is not None, bool(reasons)]
    assert filled.count(True) == 1, (
        "contracts/records.md: exactly one of experiment, combination and reasons is not None "
        f"or not empty; got {result!r}"
    )
    return experiment, combination, list(reasons)


def measuring(pool: Pool, baseline: str, registry: Path, config: dict, parameters: list[str]):
    """`runs.measuring_runs` for the parameters, as a mapping of each dotted path to its list.

    contracts/records.md says "for each dotted path of `parameters`, the sorted list of the
    identifiers of its measuring runs"; a mapping by dotted path and a sequence in the order of
    `parameters` are both read as that."""
    of_baseline = read_run(registry, baseline)["config"]
    found = runs().measuring_runs(baseline, of_baseline, config, parameters, registry, pool.sets)
    if isinstance(found, Mapping):
        return {path: list(found[path]) for path in parameters}
    found = list(found)
    assert len(found) == len(parameters), f"one list per parameter; got {found!r}"
    return {path: list(ids) for path, ids in zip(parameters, found, strict=True)}


def made_config(pool: Pool, changes: dict, of: str = "base") -> dict:
    """The `config` object that a run of `of`'s config with these changes would record before
    step 10a."""
    config = as_made(pool.config_of(of))
    for path, value in changes.items():
        config = with_leaf(config, path, value)
    return config


# The reason lines of data-model.md, "Step 10a".
def row_g(baseline: str, paths: list[str]) -> str:
    return (
        f"the config differs from the baseline {baseline} in {len(paths)} parameters: "
        f"{', '.join(paths)}; an experiment run differs in exactly one"
    )


def no_measuring_run(baseline: str, path: str, first, second) -> str:
    return (
        f"no experiment run on the baseline {baseline} measured {path} with these values: "
        f"{json.dumps(first)} -> {json.dumps(second)}"
    )


def more_than_one(baseline: str, path: str, first, second, ids: list[str]) -> str:
    return (
        f"more than one experiment run on the baseline {baseline} measured {path} with these "
        f"values: {json.dumps(first)} -> {json.dumps(second)}; the runs are "
        f"{', '.join(sorted(ids))}"
    )


TOP_K_4 = {"retrieval.top_k": 4}
RERANK = {"reranking.enabled": "stand-in-rerank-n6"}
TOKENS_200 = {"generation.max_output_tokens": 200}
TOKENS_250 = {"generation.max_output_tokens": 250}


def change(pool: Pool, name: str, parameter: str, baseline_value, value) -> dict:
    return {
        "parameter": parameter,
        "baseline_value": baseline_value,
        "value": value,
        "experiment_run": pool.id(name),
    }


# =============================================================================================
# One parameter, and two or more each with one measuring run
# =============================================================================================


def test_one_changed_parameter_gives_spec_4s_experiment_block_and_nothing_else(pool, tmp_path):
    """data-model.md: "With zero or one parameter, the step does what spec 004 says"; the
    measuring run `k4` in the registry changes nothing."""
    registry = pool.registry(tmp_path / "runs", "base", "k4")
    base = pool.id("base")
    experiment, combination, reasons = against(pool, made_config(pool, TOP_K_4), base, registry)
    assert experiment == {
        "baseline": base,
        "parameter": "retrieval.top_k",
        "baseline_value": 3,
        "value": 4,
    }
    assert list(experiment) == ["baseline", "parameter", "baseline_value", "value"]
    assert combination is None and reasons == []


def test_two_parameters_each_measured_once_give_the_combination_entry(pool, tmp_path):
    """FR-003 and FR-006; data-model.md, "The combination entry": the baseline, then one item
    per changed parameter in the order of the dotted paths, each naming its measuring run."""
    registry = pool.registry(tmp_path / "runs", "base", "k4", "rerank")
    base = pool.id("base")
    config = made_config(pool, {**TOP_K_4, **RERANK})

    experiment, combination, reasons = against(pool, config, base, registry)

    assert experiment is None and reasons == []
    assert combination == {
        "baseline": base,
        "changes": [
            change(pool, "rerank", "reranking.enabled", False, "stand-in-rerank-n6"),
            change(pool, "k4", "retrieval.top_k", 3, 4),
        ],
    }
    assert list(combination) == ["baseline", "changes"]
    for item in combination["changes"]:
        assert list(item) == ["parameter", "baseline_value", "value", "experiment_run"]
    first = combination["changes"][0]
    assert first["baseline_value"] is False, "a JSON value of its own type: false, not 0"
    assert type(combination["changes"][1]["value"]) is int


def test_three_parameters_stand_in_the_order_of_their_dotted_paths(pool, tmp_path):
    """data-model.md: "one item per changed parameter, in the order of the dotted paths"."""
    registry = pool.registry(tmp_path / "runs", "base", "k4", "rerank", "tokens")
    base = pool.id("base")
    config = made_config(pool, {**TOP_K_4, **RERANK, **TOKENS_200})
    _, combination, reasons = against(pool, config, base, registry)
    assert reasons == []
    assert [item["parameter"] for item in combination["changes"]] == [
        "generation.max_output_tokens",
        "reranking.enabled",
        "retrieval.top_k",
    ]
    assert combination["changes"][0] == change(
        pool, "tokens", "generation.max_output_tokens", 300, 200
    )


# =============================================================================================
# The lookup: each step excludes a run, which is neither counted nor named
# =============================================================================================


def excluded_records(pool: Pool, registry: Path, kind: str) -> list[str]:
    """Add to the registry the records of one case of data-model.md, "The measuring run",
    that look like a measuring run of `retrieval.top_k` from 3 to 4 on `base` and are not
    one; return their identifiers."""
    base, k4 = pool.id("base"), pool.id("k4")
    if kind == "the baseline itself":
        change_run(
            registry,
            base,
            lambda document: document["config"].update(
                experiment={
                    "baseline": base,
                    "parameter": "retrieval.top_k",
                    "baseline_value": 3,
                    "value": 4,
                }
            ),
        )
        return [base]
    if kind == "an unreadable run.json":
        pool.registry(registry, "k4")
        (registry / k4 / "run.json").write_text("{", encoding="utf-8")
        return [k4]
    if kind == "another baseline":
        pool.registry(registry, "base2", "k4on2")
        return [pool.id("k4on2")]
    if kind == "another parameter":
        pool.registry(registry, "rerank")
        return [pool.id("rerank")]
    if kind == "a record that fails its check":
        pool.registry(registry, "k4")
        change_summary(registry, k4, lambda document: document.update(questions=9))
        return [k4]
    if kind == "an incomplete record":
        pool.registry(registry, "k4small")
        return [pool.id("k4small")]
    edits = {
        "the value 4.0 for 4": ("value", 4.0),
        "the value text 4 for 4": ("value", "4"),
        "the baseline value 3.0 for 3": ("baseline_value", 3.0),
        "the baseline value true for 3": ("baseline_value", True),
    }
    field, value = edits[kind]
    pool.registry(registry, "k4")
    change_run(
        registry, k4, lambda document: document["config"]["experiment"].update({field: value})
    )
    return [k4]


EXCLUDED = [
    "the baseline itself",
    "an unreadable run.json",
    "another baseline",
    "another parameter",
    "the value 4.0 for 4",
    "the value text 4 for 4",
    "the baseline value 3.0 for 3",
    "the baseline value true for 3",
    "a record that fails its check",
    "an incomplete record",
]


@pytest.mark.parametrize("kind", EXCLUDED)
def test_a_run_that_fails_a_step_of_the_lookup_is_not_a_measuring_run(pool, tmp_path, kind):
    """data-model.md, "The measuring run", steps 1 to 3: the record is not counted, so
    `retrieval.top_k` has no measuring run while `generation.max_output_tokens` has one, and
    the refusal names neither the record nor any other run for `retrieval.top_k`."""
    registry = pool.registry(tmp_path / "runs", "base", "tokens")
    excluded = excluded_records(pool, registry, kind)
    base = pool.id("base")
    config = made_config(pool, {**TOP_K_4, **TOKENS_200})

    assert measuring(pool, base, registry, config, ["retrieval.top_k"]) == {
        "retrieval.top_k": []
    }, f"{kind}: not a measuring run of retrieval.top_k"
    experiment, combination, reasons = against(pool, config, base, registry)
    assert experiment is None and combination is None
    assert reasons == [
        row_g(base, ["generation.max_output_tokens", "retrieval.top_k"]),
        no_measuring_run(base, "retrieval.top_k", 3, 4),
    ]
    for run in excluded:
        if run != base:
            assert not [line for line in reasons if run in line], (
                f"{kind}: the run {run} is neither counted nor named"
            )


def test_another_value_in_the_config_being_made_has_no_measuring_run(pool, tmp_path):
    """Step 2: `k4` measured 3 -> 4; a config with k = 5 is not measured by it."""
    registry = pool.registry(tmp_path / "runs", "base", "k4", "tokens")
    base = pool.id("base")
    config = made_config(pool, {"retrieval.top_k": 5, **TOKENS_200})
    _, _, reasons = against(pool, config, base, registry)
    assert reasons == [
        row_g(base, ["generation.max_output_tokens", "retrieval.top_k"]),
        no_measuring_run(base, "retrieval.top_k", 3, 5),
    ]


def test_a_boolean_baseline_value_is_not_a_number(pool, tmp_path):
    """Step 2, "the same JSON value": a record that names `0` for the baseline's `false` of
    `reranking.enabled` does not measure it."""
    registry = pool.registry(tmp_path / "runs", "base", "rerank", "tokens")
    rerank = pool.id("rerank")
    change_run(
        registry,
        rerank,
        lambda document: document["config"]["experiment"].update(baseline_value=0),
    )
    base = pool.id("base")
    config = made_config(pool, {**RERANK, **TOKENS_200})
    _, _, reasons = against(pool, config, base, registry)
    assert reasons == [
        row_g(base, ["generation.max_output_tokens", "reranking.enabled"]),
        no_measuring_run(base, "reranking.enabled", False, "stand-in-rerank-n6"),
    ]


def test_measuring_runs_gives_the_sorted_identifiers_of_each_parameter(pool, tmp_path):
    """contracts/records.md: for each dotted path, the sorted list of its measuring runs;
    an experiment run of another parameter is not one."""
    registry = pool.registry(tmp_path / "runs", "base", "k4b", "k4", "rerank", "k4small")
    base = pool.id("base")
    config = made_config(pool, {**TOP_K_4, **RERANK, **TOKENS_200})
    found = measuring(
        pool,
        base,
        registry,
        config,
        ["generation.max_output_tokens", "reranking.enabled", "retrieval.top_k"],
    )
    assert found == {
        "generation.max_output_tokens": [],
        "reranking.enabled": [pool.id("rerank")],
        "retrieval.top_k": sorted([pool.id("k4"), pool.id("k4b")]),
    }


def test_a_copy_of_a_measuring_run_with_a_combination_entry_is_not_a_measuring_run(pool, tmp_path):
    """FR-003: a measuring run is "a run whose record passes its check"; FR-007: the check of a
    run record examines difference 22 for a record whose `config` has the key `combination`.
    A copy of `k4` with a combination entry beside its experiment entry passes steps 1 and 2
    of data-model.md, "The measuring run", but its own check fails ("a combination run has an
    experiment entry"), so step 3 excludes it: `retrieval.top_k` has the one measuring run
    `k4`, and the run is a combination run, not refused with "more than one"."""
    registry = pool.registry(tmp_path / "runs", "base", "k4", "tokens")
    base, k4 = pool.id("base"), pool.id("k4")
    copy = copy_with_a_combination_entry(
        registry,
        k4,
        {
            "baseline": base,
            "changes": [
                change(pool, "tokens", "generation.max_output_tokens", 300, 200),
                change(pool, "k4", "retrieval.top_k", 3, 4),
            ],
        },
    )
    examination = runs().examine(copy, registry, pool.sets)
    assert "a combination run has an experiment entry" in examination.differences, (
        f"the copy {copy} fails its own check by difference 22; the check reports "
        f"{list(examination.differences)}"
    )
    config = made_config(pool, {**TOP_K_4, **TOKENS_200})

    assert measuring(pool, base, registry, config, ["retrieval.top_k"]) == {
        "retrieval.top_k": [k4]
    }, f"{copy} does not pass its check and is not a measuring run; only {k4} is"
    experiment, combination, reasons = against(pool, config, base, registry)
    assert experiment is None and reasons == [], (
        f"one measuring run of each changed parameter: no refusal; got {reasons}"
    )
    assert combination == {
        "baseline": base,
        "changes": [
            change(pool, "tokens", "generation.max_output_tokens", 300, 200),
            change(pool, "k4", "retrieval.top_k", 3, 4),
        ],
    }


# =============================================================================================
# The reason lines and their order
# =============================================================================================


def test_no_measuring_run_for_any_parameter_gives_row_gs_line_alone(pool, tmp_path):
    """FR-004 and User Story 1, scenario 4: "refused exactly as before this feature, with the
    one reason line of spec 004 word for word"."""
    registry = pool.registry(tmp_path / "runs", "base")
    base = pool.id("base")
    config = made_config(pool, {"retrieval.top_k": 5, **TOKENS_250})
    experiment, combination, reasons = against(pool, config, base, registry)
    assert (experiment, combination) == (None, None)
    assert reasons == [row_g(base, ["generation.max_output_tokens", "retrieval.top_k"])]


def test_one_parameter_without_among_others_with_gives_row_g_and_its_line(pool, tmp_path):
    """FR-004; contracts/cli.md, the run `unmeasured`: row g's line, then the line of the
    parameter without a measuring run."""
    registry = pool.registry(tmp_path / "runs", "base", "k4")
    base = pool.id("base")
    config = made_config(pool, {**TOP_K_4, **TOKENS_250})
    _, _, reasons = against(pool, config, base, registry)
    assert reasons == [
        row_g(base, ["generation.max_output_tokens", "retrieval.top_k"]),
        no_measuring_run(base, "generation.max_output_tokens", 300, 250),
    ]


def test_two_measuring_runs_of_one_parameter_give_its_line_with_the_sorted_identifiers(
    pool, tmp_path
):
    """FR-004; contracts/cli.md, the run `twice`."""
    registry = pool.registry(tmp_path / "runs", "base", "k4b", "k4", "rerank")
    base = pool.id("base")
    config = made_config(pool, {**TOP_K_4, **RERANK})
    _, _, reasons = against(pool, config, base, registry)
    assert reasons == [
        row_g(base, ["reranking.enabled", "retrieval.top_k"]),
        more_than_one(base, "retrieval.top_k", 3, 4, [pool.id("k4"), pool.id("k4b")]),
    ]


def test_the_lines_of_the_parameters_stand_in_the_order_of_their_dotted_paths(pool, tmp_path):
    """data-model.md, row g: "one line of the table below for each changed parameter that does
    not have exactly one, in the order of the dotted paths"; research.md, section 13, point 2:
    a parameter without and one with two or more, each in its place in that order."""
    registry = pool.registry(tmp_path / "runs", "base", "k4", "k4b", "rerank")
    base = pool.id("base")
    config = made_config(pool, {**TOP_K_4, **RERANK, **TOKENS_250})
    _, _, reasons = against(pool, config, base, registry)
    assert reasons == [
        row_g(base, ["generation.max_output_tokens", "reranking.enabled", "retrieval.top_k"]),
        no_measuring_run(base, "generation.max_output_tokens", 300, 250),
        more_than_one(base, "retrieval.top_k", 3, 4, [pool.id("k4"), pool.id("k4b")]),
    ]


def test_the_lines_of_rows_a_to_f_come_first(pool, tmp_path):
    """data-model.md: "When rows a to f give lines too, they come first, in their order";
    research.md, section 13, point 3: the measuring runs are looked for whenever row g is
    examined. On the held-out set `harness-hxc`: row d, row e, row g (without the leaves under
    `question_set`), then the line of the parameter without a measuring run."""
    registry = pool.registry(tmp_path / "runs", "base", "k4")
    base = pool.id("base")
    held_out = pool.config_of("hxc")["question_set"]
    config = made_config(pool, {**TOP_K_4, **TOKENS_250})
    config["question_set"] = held_out
    _, _, reasons = against(pool, config, base, registry)
    assert reasons == [
        "the run is an experiment on the held-out set harness-hxc; "
        "an experiment run is made on a golden set",
        f"the baseline {base} is on the question set harness, the run is on harness-hxc",
        row_g(base, ["generation.max_output_tokens", "retrieval.top_k"]),
        no_measuring_run(base, "generation.max_output_tokens", 300, 250),
    ]


def test_an_incomplete_baseline_gives_row_c_before_row_g(pool, tmp_path):
    """Row c before row g; the runs `k4` and `tokens` are on another baseline, so no changed
    parameter has a measuring run on `small`, and row g's line is the only line about the
    parameters."""
    registry = pool.registry(tmp_path / "runs", "small", "k4", "tokens")
    small = pool.id("small")
    entries = (registry / small / "results.jsonl").read_text(encoding="utf-8").splitlines()
    asked = sum(1 for line in entries if json.loads(line)["status"] != "not_asked")
    config = made_config(pool, {**TOP_K_4, **TOKENS_200}, of="small")
    _, _, reasons = against(pool, config, small, registry)
    assert reasons == [
        f"the baseline {small} is an incomplete run: {asked} of {len(entries)} questions asked",
        row_g(small, ["generation.max_output_tokens", "retrieval.top_k"]),
    ]


# =============================================================================================
# experiment_against, unchanged
# =============================================================================================


NO_SUCH_RUN = "20261101T100000Z-no-such-run"
# case -> (baseline, the run whose config is changed, the changes, the runs of the registry)
PARITY = {
    "no parameter": ("base", "base", {}, ("base",)),
    "one parameter": ("base", "base", TOP_K_4, ("base", "k4")),
    "two parameters, none measured": (
        "base",
        "base",
        {"retrieval.top_k": 5, **TOKENS_250},
        ("base",),
    ),
    "no such baseline": (None, "base", TOP_K_4, ("base",)),
    "an incomplete baseline": ("small", "small", TOP_K_4, ("small",)),
}


@pytest.mark.parametrize("case", PARITY)
def test_with_at_most_one_parameter_or_no_measuring_run_it_gives_what_experiment_against_gives(
    pool, tmp_path, case
):
    """contracts/records.md: `experiment_against` is unchanged, and for zero or one changed
    parameter, or two or more none of which is measured, step 10a does what it did: the
    block or the reason lines of `experiment_against`, in the same order."""
    baseline_name, of, changes, names = PARITY[case]
    registry = pool.registry(tmp_path / "runs", *names)
    baseline = NO_SUCH_RUN if baseline_name is None else pool.id(baseline_name)
    config = made_config(pool, changes, of=of)

    block, before = runs().experiment_against(config, baseline, registry, pool.sets)
    experiment, combination, reasons = against(pool, config, baseline, registry)
    assert combination is None
    assert experiment == block
    assert reasons == list(before)


def test_runs_imports_neither_the_store_nor_a_provider():
    """contracts/records.md: `against_baseline` and `measuring_runs` read files only;
    tasks.md, T017: "`runs.py` imports neither the store nor a provider"."""
    code = (
        "import sys, wixqa_rag.runs; "
        "print(sorted(m for m in ('wixqa_rag.store', 'wixqa_rag.providers', 'psycopg', 'openai')"
        " if m in sys.modules))"
    )
    done = subprocess.run(
        [sys.executable, "-c", code], capture_output=True, text=True, check=True, timeout=60
    )
    assert done.stdout.strip() == "[]", done.stdout
