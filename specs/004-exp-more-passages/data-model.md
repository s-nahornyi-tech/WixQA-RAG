# Data Model: Experiment 1, more passages (k = 10)

**Feature**: `004-exp-more-passages` | **Date**: 2026-11-30 | **Plan**: [plan.md](plan.md)

Only what this feature adds. The run record, the pipeline config and the steps before a run are those of specs 2 and 3 ([spec 2 data-model.md](../002-evaluation-harness/data-model.md), [spec 3 data-model.md](../003-end-to-end-skeleton/data-model.md)).

## The experiment block of a run record

`config.experiment` of `run.json`, in the form of spec 2's [contracts/records.md](../002-evaluation-harness/contracts/records.md): `null` for a run without `--baseline`; otherwise an object with four fields in this order:

| Field | Type | Value |
|---|---|---|
| `baseline` | string | The identifier given with `--baseline` |
| `parameter` | string | The one dotted path that `config_differences` gives for the two configs |
| `baseline_value` | any JSON value | The value of that leaf in the config of the baseline's `run.json` |
| `value` | any JSON value | Its value in this run's config |

For the experiment run of this feature: `{"baseline": "20261129T223523Z-baseline", "parameter": "retrieval.top_k", "baseline_value": 5, "value": 10}`.

## Step 10a: the baseline of an experiment run

Between step 10 and step 11 of spec 3's "The steps before a run", only when `--baseline` is given. Every condition below that does not hold and can be examined gives one reason line; when there is at least one, the command prints them, ends with `run make: refused` and exit code 2, and nothing is retrieved, no model is called and nothing is written.

| # | Holds when | Reason line otherwise | Examined when |
|---|---|---|---|
| a | The identifier has the form of a run identifier and names a directory of the runs directory of the run | `the baseline <ID> does not exist in <runs directory>` | Always |
| b | The record of the baseline passes its check | `the baseline <ID> does not pass its check` | a holds |
| c | The baseline is complete | `the baseline <ID> is an incomplete run: <m> of <n> questions asked` | a holds and its record can be read |
| d | The question set of the run has the role golden | `the run is an experiment on the held-out set <V>; an experiment run is made on a golden set` | Always |
| e | The baseline is on the same version of the question set, with the same fingerprint | `the baseline <ID> is on the question set <W>, the run is on <V>`; `the baseline <ID> is on another record of the question set <V>` | a holds and its config can be read |
| f | The two configs differ in at least one parameter | `the config does not differ from the baseline <ID> in any parameter` | As e |
| g | They differ in at most one parameter *(Changed on 2026-11-30 by spec 008, `specs/008-exp-combination`, FR-003 and FR-004: when they differ in two or more and every changed parameter has exactly one measuring run in the registry, the run is a combination run and row g holds; otherwise this reason line is printed unchanged, followed by the lines of spec 008 about the measuring runs when at least one changed parameter has one.)* | `the config differs from the baseline <ID> in <k> parameters: <p1>, <p2>, …; an experiment run differs in exactly one` | As e |

In f and g, the parameters are those of `config_differences(baseline config, run config)`, without `experiment` and, when e does not hold, without the leaves under `question_set`, as the check of spec 2 counts them. The parameters in g are listed in the order that function returns, which is sorted.

When the step holds, the command prints, after `audit outcome:` and before the bounds:

```text
baseline: <ID>
changed parameter: <path>, <baseline value as JSON> -> <value as JSON>
```

and writes the experiment block into `run.json`. At step 14 the check of the new record verifies it again against the baseline (spec 2, differences 13 to 16 and 20).

## The request file `runs.json`

`specs/<branch>/runs.json`, read by the job that makes a run for a label `run:<name>` other than `run:baseline` ([contracts/workflow.md](contracts/workflow.md)).

| Field | Type | Rule |
|---|---|---|
| `runs` | list | One object per run that the feature makes; no name twice |
| `runs[].name` | string | The name in the run identifier, of the form of a name of a run; `baseline` is not allowed |
| `runs[].config` | string | The name of a file `evals/configs/<config>.json` of the commit |
| `runs[].baseline` | boolean | `true`: the run names the baseline that `PROJECT.md` names; `false`: it names none |

No other field. The file of this feature: [runs.json](runs.json).

## Example data for the checks

Written by hand; the content is in the spec's "Acceptance Checks".

| File | Content |
|---|---|
| `tests/data/configs/harness-k4.json` | `harness.json` with `name` `harness-k4` and `retrieval.top_k` 4 |
| `tests/data/configs/harness-k4-two-changes.json` | `harness.json` with `name` `harness-k4-two-changes`, `retrieval.top_k` 4 and `generation.max_output_tokens` 200 |
| `tests/data/configs/harness-budget-k4.json` | `harness-budget.json` with `name` `harness-budget-k4` and `retrieval.top_k` 4 |

What the example gives at k = 4 is the table of the spec: `hxa-002` gains `hx-002` as its fourth passage, nothing is lost, and `hxa-005` is left out. Statuses and costs are those of spec 3's example, since the stand-in replies do not depend on the context.

## The experiment config

`evals/configs/exp-k10.json`: the bytes of `evals/configs/baseline-001.json` with `"name": "exp-k10"` and `"top_k": 10`, in the same key order and layout, so that `diff` of the two files shows exactly two lines.
