# Contract: files

**Feature**: `004-exp-more-passages` | **Date**: 2026-11-30 | **Plan**: [../plan.md](../plan.md)

## `evals/configs/exp-k10.json`

`evals/configs/baseline-001.json` with two values changed and nothing else, so that `diff` shows two lines:

```diff
-  "name": "baseline-001",
+  "name": "exp-k10",
...
-    "top_k": 5
+    "top_k": 10
```

## `run.json` of an experiment run

As spec 2's [contracts/records.md](../../002-evaluation-harness/contracts/records.md) and spec 3's [contracts/records.md](../../003-end-to-end-skeleton/contracts/records.md) fix it. The one difference to a run without a baseline is `config.experiment`:

```json
"experiment": {
  "baseline": "20261129T223523Z-baseline",
  "parameter": "retrieval.top_k",
  "baseline_value": 5,
  "value": 10
}
```

`pipeline_config` is `exp-k10`. Every other field of `run.json`, `results.jsonl` and `summary.json` has the form it has today.

## `run.json` of the repeat run

The form of the baseline's record: `pipeline_config` `baseline-001`, `experiment: null`, and every parameter of `config` equal to the baseline's.

## `specs/004-exp-more-passages/runs.json`

The request file of [../data-model.md](../data-model.md), "The request file". Its content for this feature:

```json
{
  "runs": [
    {"name": "baseline-repeat", "config": "baseline-001", "baseline": false},
    {"name": "exp-k10", "config": "exp-k10", "baseline": true}
  ]
}
```

## `experiment.md`, the lines that the checks read

| Line | Form | Written |
|---|---|---|
| The experiment run | ``- Experiment run: `<run id>` `` | When the record of `exp-k10` is on the branch |
| The repeat run | ``- Repeat run: `<run id>` `` | When the record of `baseline-repeat` is on the branch |

Until then each line reads `not made yet`, which the expressions of AC-010 and AC-013 do not match. Each line stands once.

## Python names

| Name | Kind | Contract |
|---|---|---|
| `runs.experiment_against(config, baseline, runs_dir, sets_dir)` | function | `config` is the `config` object that the run will record. Returns `(experiment, reasons)`: the experiment block and an empty list, or `None` and the reason lines of step 10a in the order of its table. Reads files only; imports neither the store nor a provider |
| `making.command(..., baseline=None)` | function | The keyword `baseline` is the identifier given with `--baseline`, or `None`; with `None`, nothing differs from spec 3 |
