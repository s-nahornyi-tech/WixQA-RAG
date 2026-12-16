"""A change of the embedding model counted as one parameter (task T012 of
specs/018-exp-embedding-large/tasks.md, option A of plan.md, "The owner's decision", chosen by
the owner on 2026-12-16): `against_baseline` (step 10a of `run make`) and the check of an
experiment run (difference 16) of `src/wixqa_rag/runs.py`.

Covers:

- the rule: when a config differs from the config of its baseline in exactly the three leaves
  `index`, `models.embedding` and `prices`, and
  1. the build record of the config's index names the config's embedding model as
     `model_requested`, and the build record of the baseline's index names the baseline's;
  2. the two build records have the same `dataset` (the same corpus) and the same `splitting`
     (the same rule);
  3. `prices` differs from the baseline's only in that the entry of the baseline's embedding
     model is replaced, at its place, by an entry of the config's embedding model;
  then the three count as one parameter, `models.embedding`, and the experiment block records
  the two indexes next to the two models: `baseline`, `parameter`, `baseline_value`, `value`,
  `baseline_index`, `index`, in this order;
- the build records are read from the indexes directory (`evals/indexes` by default,
  `<indexes>/<index>/build.json`); when a record is missing or cannot be read, or a condition
  does not hold, the rule does not apply: step 10a refuses with row g's line, as today, and
  with one reason line for each condition that does not hold;
- every other config is counted as today: a fourth changed leaf, or `index` and
  `models.embedding` without the change of the price, give row g; `index` alone is an
  experiment of `index`, with spec 004's block;
- difference 16: a recorded run whose `experiment.parameter` is `models.embedding` and whose
  config differs from its baseline's by the rule passes its check; when the rule does not hold
  the check reports `index` and `prices` as parameters that the experiment does not name, and
  the reason; `experiment.baseline_index` and `experiment.index`, when present, are the indexes
  of the two configs.

The baseline is the run `base` of `Pool` (tests/unit/_combination_helpers.py), on the index
`harness` with the embedding model `stand-in-embedding`. The build records are written by the
test in a temporary directory. A test on the recorded baseline `20261215T223438Z-baseline-fused`
uses copies of the build record of `wixqa-001` and a record of `wixqa-003` made from it, since
`wixqa-003` is not built yet (its build is task T009).
"""

import importlib
import json
import shutil
from pathlib import Path

import pytest
from _combination_helpers import Pool, as_made, change_run, copy_run, read_run, with_leaf

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
RECORDED_RUNS = REPOSITORY_ROOT / "evals" / "runs"
RECORDED_SETS = REPOSITORY_ROOT / "evals" / "golden"
RECORDED_INDEXES = REPOSITORY_ROOT / "evals" / "indexes"
RECORDED_BASELINE = "20261215T223438Z-baseline-fused"

SMALL, LARGE = "stand-in-embedding", "stand-in-embedding-large"
OLD_INDEX, NEW_INDEX = "harness", "harness-large"
THREE = ["index", "models.embedding", "prices"]


@pytest.fixture(scope="module")
def pool(tmp_path_factory):
    made = Pool(tmp_path_factory, "embedding-model")
    yield made
    made.close()


def runs():
    return importlib.import_module("wixqa_rag.runs")


def build_record(index: str, model: str, **changes) -> dict:
    record = {
        "index": index,
        "dataset": {"name": "example", "revision": "r1", "corpus_sha256": "a" * 64},
        "embedding": {
            "provider": "stand-in",
            "model_requested": model,
            "model_reported": model,
            "dimensions": 8,
        },
        "splitting": {"rule": "line-pack-v1", "max_chars": 2000},
        "articles": 6,
        "passages": 6,
    }
    record.update(changes)
    return record


def write_record(indexes: Path, index: str, record: dict | str) -> None:
    folder = indexes / index
    folder.mkdir(parents=True, exist_ok=True)
    text = record if isinstance(record, str) else json.dumps(record, indent=2) + "\n"
    (folder / "build.json").write_text(text, encoding="utf-8")


def indexes_of(tmp_path: Path, *, old: dict | str | None = None, new: dict | str | None = None):
    """An indexes directory with the build records of the two indexes; a record given as None
    is the default one, `"missing"` leaves it out."""
    indexes = tmp_path / "indexes"
    indexes.mkdir(parents=True, exist_ok=True)
    for index, model, record in ((OLD_INDEX, SMALL, old), (NEW_INDEX, LARGE, new)):
        if record == "missing":
            continue
        write_record(indexes, index, build_record(index, model) if record is None else record)
    return indexes


def large_prices(prices: list[dict]) -> list[dict]:
    """The prices of the baseline with the entry of the small model replaced by the large."""
    return [
        {**price, "model": LARGE, "usd_per_million_input_tokens": 6.5}
        if price["model"] == SMALL
        else dict(price)
        for price in prices
    ]


def large_config(pool: Pool, **extra) -> dict:
    config = as_made(pool.config_of("base"))
    config = with_leaf(config, "index", NEW_INDEX)
    config = with_leaf(config, "models.embedding", LARGE)
    config = with_leaf(config, "prices", large_prices(config["prices"]))
    for path, value in extra.items():
        config = with_leaf(config, path.replace("__", "."), value)
    return config


def against(pool: Pool, config: dict, baseline: str, registry: Path, indexes: Path):
    result = runs().against_baseline(config, baseline, registry, pool.sets, indexes)
    experiment, combination, reasons = result
    filled = [experiment is not None, combination is not None, bool(reasons)]
    assert filled.count(True) == 1, f"exactly one of the three; got {result!r}"
    return experiment, combination, list(reasons)


def row_g(baseline: str, paths: list[str]) -> str:
    return (
        f"the config differs from the baseline {baseline} in {len(paths)} parameters: "
        f"{', '.join(paths)}; an experiment run differs in exactly one"
    )


def no_record(index: str, indexes: Path) -> str:
    return f"the index {index} has no build record in {indexes.as_posix()}"


def unreadable(index: str, indexes: Path) -> str:
    return f"the build record of the index {index} in {indexes.as_posix()} cannot be read"


# =============================================================================================
# Step 10a: the rule holds
# =============================================================================================


def test_a_change_of_the_embedding_model_counts_as_one_parameter(pool, tmp_path):
    registry = pool.registry(tmp_path / "runs", "base")
    base = pool.id("base")
    experiment, combination, reasons = against(
        pool, large_config(pool), base, registry, indexes_of(tmp_path)
    )
    assert reasons == [] and combination is None
    assert experiment == {
        "baseline": base,
        "parameter": "models.embedding",
        "baseline_value": SMALL,
        "value": LARGE,
        "baseline_index": OLD_INDEX,
        "index": NEW_INDEX,
    }
    assert list(experiment) == [
        "baseline",
        "parameter",
        "baseline_value",
        "value",
        "baseline_index",
        "index",
    ]


def test_other_fields_of_the_build_records_may_differ(pool, tmp_path):
    """Only the model, the corpus and the rule are compared: the dimensions, the number of
    passages and the cost of a build follow from them or describe the build."""
    registry = pool.registry(tmp_path / "runs", "base")
    new = build_record(NEW_INDEX, LARGE, passages=7, tokens_embedded=99, cost_usd=1.5)
    new["embedding"]["dimensions"] = 16
    experiment, _, reasons = against(
        pool, large_config(pool), pool.id("base"), registry, indexes_of(tmp_path, new=new)
    )
    assert reasons == [] and experiment["parameter"] == "models.embedding"


# =============================================================================================
# Step 10a: the rule does not hold, and the step refuses with the reason
# =============================================================================================


@pytest.mark.parametrize("which", ["new", "old"])
def test_a_missing_build_record_refuses_with_its_reason(pool, tmp_path, which):
    registry = pool.registry(tmp_path / "runs", "base")
    base = pool.id("base")
    indexes = indexes_of(tmp_path, **{which: "missing"})
    index = NEW_INDEX if which == "new" else OLD_INDEX
    assert against(pool, large_config(pool), base, registry, indexes) == (
        None,
        None,
        [row_g(base, THREE), no_record(index, indexes)],
    )


def test_a_missing_indexes_directory_refuses_with_the_reasons(pool, tmp_path):
    registry = pool.registry(tmp_path / "runs", "base")
    base = pool.id("base")
    indexes = tmp_path / "no-indexes"
    assert against(pool, large_config(pool), base, registry, indexes)[2] == [
        row_g(base, THREE),
        no_record(OLD_INDEX, indexes),
        no_record(NEW_INDEX, indexes),
    ]


def test_an_unreadable_build_record_refuses_with_its_reason(pool, tmp_path):
    registry = pool.registry(tmp_path / "runs", "base")
    base = pool.id("base")
    indexes = indexes_of(tmp_path, new="{")
    assert against(pool, large_config(pool), base, registry, indexes)[2] == [
        row_g(base, THREE),
        unreadable(NEW_INDEX, indexes),
    ]


def test_an_index_built_with_another_model_refuses(pool, tmp_path):
    registry = pool.registry(tmp_path / "runs", "base")
    base = pool.id("base")
    indexes = indexes_of(tmp_path, new=build_record(NEW_INDEX, SMALL))
    assert against(pool, large_config(pool), base, registry, indexes)[2] == [
        row_g(base, THREE),
        f"the index {NEW_INDEX} was built with the embedding model {SMALL}, "
        f"the config names {LARGE}",
    ]


def test_a_baseline_index_built_with_another_model_refuses(pool, tmp_path):
    registry = pool.registry(tmp_path / "runs", "base")
    base = pool.id("base")
    indexes = indexes_of(tmp_path, old=build_record(OLD_INDEX, "other-model"))
    assert against(pool, large_config(pool), base, registry, indexes)[2] == [
        row_g(base, THREE),
        f"the index {OLD_INDEX} was built with the embedding model other-model, "
        f"the config of the baseline {base} names {SMALL}",
    ]


def test_an_index_of_another_corpus_refuses(pool, tmp_path):
    registry = pool.registry(tmp_path / "runs", "base")
    base = pool.id("base")
    other = build_record(
        NEW_INDEX, LARGE, dataset={"name": "example", "revision": "r2", "corpus_sha256": "b" * 64}
    )
    indexes = indexes_of(tmp_path, new=other)
    assert against(pool, large_config(pool), base, registry, indexes)[2] == [
        row_g(base, THREE),
        f"the index {NEW_INDEX} was built from another corpus than the index {OLD_INDEX}",
    ]


def test_an_index_split_by_another_rule_refuses(pool, tmp_path):
    registry = pool.registry(tmp_path / "runs", "base")
    base = pool.id("base")
    other = build_record(NEW_INDEX, LARGE, splitting={"rule": "line-pack-v1", "max_chars": 1000})
    indexes = indexes_of(tmp_path, new=other)
    assert against(pool, large_config(pool), base, registry, indexes)[2] == [
        row_g(base, THREE),
        f"the index {NEW_INDEX} was split by another rule than the index {OLD_INDEX}",
    ]


PRICE_LINE = (
    "the prices differ from those of the baseline {base} in more than the entry of the "
    f"embedding model {SMALL}, replaced by an entry of {LARGE}"
)


def wrong_prices(config: dict, how: str) -> list[dict]:
    prices = json.loads(json.dumps(config["prices"]))
    if how == "another entry changed too":
        prices[1]["usd_per_million_output_tokens"] = 9.0
    elif how == "the old entry kept":
        prices.insert(0, {**prices[0], "model": SMALL})
    elif how == "moved to another place":
        prices.reverse()
    elif how == "another model named":
        prices[0]["model"] = "a-third-model"
    return prices


@pytest.mark.parametrize(
    "how",
    [
        "another entry changed too",
        "the old entry kept",
        "moved to another place",
        "another model named",
    ],
)
def test_prices_that_differ_in_more_than_the_entry_of_the_model_refuse(pool, tmp_path, how):
    registry = pool.registry(tmp_path / "runs", "base")
    base = pool.id("base")
    config = large_config(pool)
    config = with_leaf(config, "prices", wrong_prices(config, how))
    assert against(pool, config, base, registry, indexes_of(tmp_path))[2] == [
        row_g(base, THREE),
        PRICE_LINE.format(base=base),
    ]


def test_every_condition_that_does_not_hold_has_its_line(pool, tmp_path):
    registry = pool.registry(tmp_path / "runs", "base")
    base = pool.id("base")
    config = large_config(pool)
    config = with_leaf(config, "prices", wrong_prices(config, "another entry changed too"))
    other = build_record(NEW_INDEX, SMALL, splitting={"rule": "other", "max_chars": 2000})
    indexes = indexes_of(tmp_path, new=other)
    assert against(pool, config, base, registry, indexes)[2] == [
        row_g(base, THREE),
        f"the index {NEW_INDEX} was built with the embedding model {SMALL}, "
        f"the config names {LARGE}",
        f"the index {NEW_INDEX} was split by another rule than the index {OLD_INDEX}",
        PRICE_LINE.format(base=base),
    ]


# =============================================================================================
# Step 10a: every other config is counted as today
# =============================================================================================


def test_a_fourth_changed_parameter_is_counted_as_today(pool, tmp_path):
    registry = pool.registry(tmp_path / "runs", "base")
    base = pool.id("base")
    config = large_config(pool, retrieval__top_k=4)
    assert against(pool, config, base, registry, indexes_of(tmp_path))[2] == [
        row_g(base, ["index", "models.embedding", "prices", "retrieval.top_k"])
    ]


def test_the_model_and_the_index_without_the_price_are_counted_as_today(pool, tmp_path):
    registry = pool.registry(tmp_path / "runs", "base")
    base = pool.id("base")
    config = with_leaf(large_config(pool), "prices", pool.config_of("base")["prices"])
    assert against(pool, config, base, registry, indexes_of(tmp_path))[2] == [
        row_g(base, ["index", "models.embedding"])
    ]


def test_a_change_of_the_index_alone_is_counted_as_today(pool, tmp_path):
    registry = pool.registry(tmp_path / "runs", "base")
    base = pool.id("base")
    config = with_leaf(as_made(pool.config_of("base")), "index", NEW_INDEX)
    experiment, _, reasons = against(pool, config, base, registry, indexes_of(tmp_path))
    assert reasons == []
    assert experiment == {
        "baseline": base,
        "parameter": "index",
        "baseline_value": OLD_INDEX,
        "value": NEW_INDEX,
    }


def test_the_indexes_directory_is_evals_indexes_by_default():
    assert runs().settings.INDEXES_DIR == Path("evals", "indexes")


# =============================================================================================
# Step 10a on the recorded baseline and the config exp-large-k20
# =============================================================================================


def recorded_large_config() -> dict:
    """The `config` that `run make` would record for `exp-large-k20` before step 10a: the
    config file without its `name`, as `PipelineConfig.document` gives it."""
    of_baseline = read_run(RECORDED_RUNS, RECORDED_BASELINE)["config"]
    document = json.loads(
        (REPOSITORY_ROOT / "evals" / "configs" / "exp-large-k20.json").read_text(encoding="utf-8")
    )
    del document["name"]
    return {
        "dataset": of_baseline["dataset"],
        "question_set": of_baseline["question_set"],
        **document,
        "experiment": None,
    }


def recorded_indexes(tmp_path: Path, *, with_large: bool) -> Path:
    """A copy of the build record of `wixqa-001`, and, with `with_large`, a record of
    `wixqa-003` made from it as AC-005 of spec 18 states it."""
    indexes = tmp_path / "indexes"
    (indexes / "wixqa-001").mkdir(parents=True)
    shutil.copyfile(
        RECORDED_INDEXES / "wixqa-001" / "build.json", indexes / "wixqa-001" / "build.json"
    )
    if with_large:
        record = json.loads((indexes / "wixqa-001" / "build.json").read_text(encoding="utf-8"))
        record["index"] = "wixqa-003"
        record["embedding"] = {
            "provider": "openai",
            "model_requested": "text-embedding-3-large",
            "model_reported": "text-embedding-3-large",
            "dimensions": 3072,
        }
        record["price_usd_per_million_tokens"] = 0.13
        write_record(indexes, "wixqa-003", record)
    return indexes


def test_exp_large_k20_is_an_experiment_of_the_embedding_model(tmp_path):
    indexes = recorded_indexes(tmp_path, with_large=True)
    experiment, combination, reasons = runs().against_baseline(
        recorded_large_config(), RECORDED_BASELINE, RECORDED_RUNS, RECORDED_SETS, indexes
    )
    assert reasons == [] and combination is None
    assert experiment == {
        "baseline": RECORDED_BASELINE,
        "parameter": "models.embedding",
        "baseline_value": "text-embedding-3-small",
        "value": "text-embedding-3-large",
        "baseline_index": "wixqa-001",
        "index": "wixqa-003",
    }


def test_exp_large_k20_is_refused_while_wixqa_003_has_no_build_record(tmp_path):
    indexes = recorded_indexes(tmp_path, with_large=False)
    experiment, combination, reasons = runs().against_baseline(
        recorded_large_config(), RECORDED_BASELINE, RECORDED_RUNS, RECORDED_SETS, indexes
    )
    assert experiment is None and combination is None
    assert reasons == [row_g(RECORDED_BASELINE, THREE), no_record("wixqa-003", indexes)]


# =============================================================================================
# Difference 16: the check of a recorded run of the embedding model
# =============================================================================================


def large_record(pool: Pool, registry: Path, experiment_changes: dict | None = None) -> str:
    """A copy of `base` as a run of the large model on `base`: the three leaves, the tokens of
    its entries under the large model (the price per token kept, so that every cost stays the
    same), the audit of the summary of the new index, and the experiment block of the rule."""
    base = pool.id("base")
    run = copy_run(registry, base, base.replace("Z-base", "Z-large"))

    def edit(document: dict) -> None:
        config = document["config"]
        config["index"] = NEW_INDEX
        config["models"]["embedding"] = LARGE
        config["prices"] = [
            {**price, "model": LARGE} if price["model"] == SMALL else price
            for price in config["prices"]
        ]
        config["experiment"] = {
            "baseline": base,
            "parameter": "models.embedding",
            "baseline_value": SMALL,
            "value": LARGE,
            "baseline_index": OLD_INDEX,
            "index": NEW_INDEX,
            **(experiment_changes or {}),
        }
        for key, value in (experiment_changes or {}).items():
            if value is None:
                del config["experiment"][key]

    change_run(registry, run, edit)
    results = registry / run / "results.jsonl"
    lines = []
    for line in results.read_text(encoding="utf-8").splitlines():
        entry = json.loads(line)
        for count in entry.get("tokens") or []:
            if count["model"] == SMALL:
                count["model"] = LARGE
        lines.append(json.dumps(entry, ensure_ascii=False))
    results.write_text("\n".join(lines) + "\n", encoding="utf-8")
    summary = registry / run / "summary.json"
    document = json.loads(summary.read_text(encoding="utf-8"))
    document["audit"]["index"] = NEW_INDEX
    summary.write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")
    return run


def examined(pool: Pool, registry: Path, run: str, indexes: Path) -> list[str]:
    return runs().examine(run, registry, pool.sets, indexes_dir=indexes).differences


def test_a_recorded_run_of_the_embedding_model_passes_its_check(pool, tmp_path):
    registry = pool.registry(tmp_path / "runs", "base")
    run = large_record(pool, registry)
    assert examined(pool, registry, run, indexes_of(tmp_path)) == []


def test_a_recorded_run_without_the_two_indexes_in_its_block_passes_its_check(pool, tmp_path):
    registry = pool.registry(tmp_path / "runs", "base")
    run = large_record(pool, registry, {"baseline_index": None, "index": None})
    assert examined(pool, registry, run, indexes_of(tmp_path)) == []


def test_the_check_reports_the_rule_that_does_not_hold(pool, tmp_path):
    registry = pool.registry(tmp_path / "runs", "base")
    base = pool.id("base")
    run = large_record(pool, registry)
    indexes = indexes_of(tmp_path, new="missing")
    assert examined(pool, registry, run, indexes) == [
        f"the config differs from the baseline {base} in index, "
        "which is not the parameter the experiment names",
        f"the config differs from the baseline {base} in prices, "
        "which is not the parameter the experiment names",
        no_record(NEW_INDEX, indexes),
    ]


def test_the_check_compares_the_recorded_indexes_with_the_configs(pool, tmp_path):
    registry = pool.registry(tmp_path / "runs", "base")
    base = pool.id("base")
    run = large_record(pool, registry, {"baseline_index": "wixqa-009", "index": "wixqa-008"})
    assert examined(pool, registry, run, indexes_of(tmp_path)) == [
        f'the experiment records the baseline_index "wixqa-009", '
        f'the config of the baseline {base} has "{OLD_INDEX}"',
        f'the experiment records the index "wixqa-008", the config has "{NEW_INDEX}"',
    ]


def test_a_run_that_names_the_index_as_its_parameter_is_checked_as_today(pool, tmp_path):
    registry = pool.registry(tmp_path / "runs", "base")
    base = pool.id("base")
    run = large_record(
        pool,
        registry,
        {
            "parameter": "index",
            "baseline_value": OLD_INDEX,
            "value": NEW_INDEX,
            "baseline_index": None,
            "index": None,
        },
    )
    assert examined(pool, registry, run, indexes_of(tmp_path)) == [
        f"the config differs from the baseline {base} in models.embedding, "
        "which is not the parameter the experiment names",
        f"the config differs from the baseline {base} in prices, "
        "which is not the parameter the experiment names",
    ]
