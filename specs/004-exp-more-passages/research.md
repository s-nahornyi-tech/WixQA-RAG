# Research: Experiment 1, more passages (k = 10)

**Feature**: `004-exp-more-passages` | **Date**: 2026-11-30 | **Plan**: [plan.md](plan.md)

Each section gives a decision, its reasons and the alternatives considered. Facts about the provider are listed at the end with their source and the day of the check. Numbers about the baseline are read from `evals/runs/20261129T223523Z-baseline/`; every estimate is called one.

## 1. Where the command finds the changed parameter

**Decision**: A function `runs.experiment_against(config, baseline, runs_dir, sets_dir)` takes the config that the run will record (with `dataset`, `question_set` and `experiment: null`) and the identifier of the baseline. It examines the baseline with `runs.examine`, compares the question sets and the configs, and returns either the `experiment` object or the list of reasons. The check of an experiment run of spec 2 (`_differences_of_an_experiment`) uses the same comparison of configs, `config_differences`, which it already uses.

**Rationale**: The command and the check must agree on what a parameter is and on which differences count; one function for both makes a refusal by one and an acceptance by the other impossible. `runs.py` already holds the reading and the check of a record and imports neither the store nor a provider, so `run make` needs no new dependency for this step.

**Alternatives considered**: the operator types the parameter and the two values: three more inputs that the command would only check, with no gain (the spec, FR-003, excludes it). The comparison in `making.py`: a second definition of a parameter.

## 2. When the step runs

**Decision**: Step 10a, after step 10 and before step 11. Without `--baseline` the step is skipped.

**Rationale**: At that point the config is sound, the question set has passed its check, the registry and the commit have been checked, and the audit has passed; nothing has been retrieved and no model has been called. The two new lines then follow `index:` and `audit outcome:` as the spec's checks read them. Earlier, before step 9, the lines would come before `index:`.

**Alternatives considered**: before step 8: the question set, which the comparison needs, has not been checked yet.

## 3. The bound of a question and the largest request at k = 10

**Decision**: No change in `bounds.py`; it already multiplies by k. The command prints and records the bound as before.

The arithmetic, from the bound that the baseline run records (0.00527526) and the formula of spec 3, research.md, section 7, in units of 10⁻⁸ US dollar: the embedding bound is 2 × (*Q* + 16), a generation bound is 10 × *L* + 50,000, and *L* = 356 + 32 + 5 × *P* + *Q* + 256, where *P* is the bytes of the longest passage plus the longest url plus 16, and *Q* the bytes of the longest question. With four calls the bound is the embedding bound plus three generation bounds: 527,526 = 2*Q* + 32 + 30*L* + 150,000, which gives 150*P* + 32*Q* = 358,174. For any *Q* of at least 32 bytes, *P* ≤ 2,381.

| | k = 5 (recorded) | k = 10 (at most) |
|---|---|---|
| Input limit of a generation request, tokens counted as bytes | 12,581 | 12,581 + 5 × 2,381 = 24,486 |
| Bound of a question, US dollars | 0.00527526 | 0.00527526 + 3 × 5 × 2,381 × 0.10 ÷ 10⁶ = 0.00884676 |

The budget of 1.00 covers the bound at k = 10 more than 100 times, so the run stops at its budget only after it has spent more than 0.99. The largest generation request of the baseline had 2,285 input tokens; the limit by bytes is about five times the true count.

**FR-011**: the provider's model page lists 922,000 input tokens at most for `gpt-6-luna` ("Facts checked"). 24,486 is far below it.

## 4. The estimate of the cost

This section is an estimate, not a measurement.

| Part | Repeat of `baseline-001` | `exp-k10`, low | `exp-k10`, high |
|---|---|---|---|
| Embedding, 3,596 tokens × 0.02 ÷ 10⁶ | 0.0000719 | 0.0000719 | 0.0000719 |
| Generation input | 286,543 × 0.10 ÷ 10⁶ = 0.0286543 | 551,086 × 0.10 ÷ 10⁶ = 0.0551086 | 573,086 × 0.10 ÷ 10⁶ = 0.0573086 |
| Generation output, 16,232 × 0.50 ÷ 10⁶ | 0.0081160 | 0.0081160 | 0.0081160 |
| Total | about 0.0368 | about 0.0633 | about 0.0655 |

The token counts are the sums of the baseline's 200 entries. "Low" doubles only the passages: about 110 tokens of each request (instructions, question, fixed words) stay, 22,000 in all, so 22,000 + 2 × 264,543. "High" doubles every input token. Both assume that passages 6 to 10 are as long as passages 1 to 5 and that answers stay as long; if every answer reached its limit of 1,000 tokens, output alone would cost 0.10. Together the two runs: about 0.10 US dollar.

## 5. How the workflow knows which run to make

**Decision**: A label `run:<name>` on the pull request makes the run that `specs/<branch>/runs.json` lists under `<name>`: its config, and whether it names the baseline. The question set is `golden-001` and the budget the default of 1.00, both fixed in the workflow. The baseline, when one is named, is read from the line `- Baseline run:` of `PROJECT.md` with the expression of AC-034. The label `run:baseline` is kept as it is: it makes the run of `baseline-001` named `baseline` and reads no file. The job that makes the run and the job that records it are the jobs of `run:baseline`, which read their request in a first step; everything after that step is the same for every run.

**Rationale**: A label carries no value, so the request has to come from the commit that is run; a file in the spec's directory is reviewed with the spec and states, before a label is set, exactly what each label will run. One job for every run keeps the guarantees of the baseline job (never `main`, the key only in the one step, the clean checkout, the search for the key, one commit per record, exit code 3 recorded and failing) in one place. The branch is named like the spec's directory (constitution, "Development Workflow"), so the file is found without a setting.

**Alternatives considered**: the "Run workflow" button with inputs: it runs the workflow file of `main`, so a new input works only after the merge. One label per run with the values in the workflow file: the workflow would change for every experiment. A copy of the baseline jobs for experiments: about 400 lines twice, and two places to keep the guarantees.

## 6. Tests and markers

**Decision**: One acceptance test per check, `tests/acceptance/test_s4_ac_NNN_<words>.py`, except AC-009 and AC-012, which are the commands of a workflow step, made once (as AC-033 of spec 3). A new marker `experiment` marks the tests that read the recorded runs and the experiment document (AC-010, AC-011, AC-013). `checks.yml` and the scopes of `acceptance.yml` leave it out until both records and section 7 are on the branch; the DevOps agent then removes the exclusion in a commit of its own.

| Checks | Needs | Marker | Runs in |
|---|---|---|---|
| AC-001 to AC-006 | PostgreSQL | `store` | `checks`, `acceptance`, a workspace with a PostgreSQL |
| AC-007 | Everything of the selection | none (a test that runs the selection is not written; the command is run by the DevOps agent and in `acceptance`) | `acceptance`, scope `example` |
| AC-008 | The checkout | none | Everywhere |
| AC-009, AC-012 | The key, the dataset, the snapshot | none: a step of the workflow | `acceptance`, labels `run:exp-k10` and `run:baseline-repeat` |
| AC-010, AC-011, AC-013 | The recorded runs and `experiment.md` | `experiment` | Everywhere, once they are on the branch |

**Rationale**: As spec 3's `baseline`: the tests are written before the runs and are red, without making `checks` red while the runs are pending. AC-007 is the selection itself; it is the command that `acceptance` scope `example` already types, so it needs no test of its own.

**Alternatives considered**: no marker: `checks` red from the tests until the records. A marker per feature: a new marker for every experiment.

## 7. Reading the result

**Decision**: `run compare --first <baseline> --second <run>` for gained, lost and left out; `run report --run <id>` for the numbers in the three breakdowns, the cost and the latency; `run report --run <id> --per-question` of both runs for the status of each question and the number of its gold articles. Nothing is read from an artifact.

**Rationale**: The commands of spec 2 are the one computation (constitution, "Run Record Format": the summary can be recomputed). The artifacts of a run cannot be downloaded in the agents' workspaces; the records are on the branch.

## Facts checked on 2026-11-29 (UTC; 2026-11-30 the owner's local date)

| Fact | Source |
|---|---|
| `gpt-6-luna`: context window 1,050,000; "Maximum input tokens: 922,000"; 128,000 output tokens at most; `gpt-6-luna` is the only snapshot ("Default snapshot"); 0.10 per million input tokens, 0.01 cached input, 0.125 cache writes, 0.50 output; no deprecation notice | `https://developers.openai.com/api/docs/models/gpt-6-luna.md` |
| `text-embedding-3-small`: 0.02 per million tokens; no deprecation notice | `https://developers.openai.com/api/docs/models/text-embedding-3-small.md` |
| `config.experiment` has the fields `baseline`, `parameter`, `baseline_value`, `value`; the check verifies them against both configs (differences 13 to 16, 20) | `specs/002-evaluation-harness/contracts/records.md`; `src/wixqa_rag/runs.py`, `_differences_of_an_experiment` |
| `run make` writes `experiment: null` for every run | `src/wixqa_rag/making.py` |
| The baseline job types `run make --config evals/configs/baseline-001.json --set golden-001 --name baseline` and records only identifiers that end with `-baseline` | `.github/workflows/acceptance.yml`, jobs `baseline-run` and `record-run` |

## Not confirmed here, and the run that confirms it

| Point | Confirmed by |
|---|---|
| The exact bound of a question at k = 10 | The line `bound of a question:` of AC-009 |
| Whether two runs of one config give the same lists and statuses | The repeat run, AC-012 and AC-013 |
| The cost and the latency at k = 10 | The record of the experiment run |
