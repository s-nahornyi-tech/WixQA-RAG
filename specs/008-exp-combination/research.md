# Research: The combination run, the four retrieval changes together

**Feature**: `008-exp-combination` | **Date**: 2026-11-30 | **Plan**: [plan.md](plan.md)

Each section gives a decision, its reasons and the alternatives considered. Facts about tools and services are listed at the end with their source and the day of the check; what could not be checked is listed apart, with the step that confirms it. Numbers about the recorded runs are read from `evals/runs/` and `evals/indexes/` at commit `4103189`; every estimate is called one. No run of this feature exists, and nothing below is a result of it.

The composition of the two recipes is the owner's answer to Q1 of 2026-11-30 (spec, "Clarifications"; FR-010): the reranker scores the first 50 of the fused list. The comparison with the k = 10 run is the owner's answer to Q2, and the two departures of the experiment document from its template are the answer to Q3. This plan does not reopen them.

## 1. What the feature builds, and what it leaves as it is

**Decision**: Four pieces of code, one config, one request file, and the example data of the checks:

1. step 10a of `run make` (spec 004) recognises a combination run, finds its measuring runs and records the combination entry (sections 2 to 4);
2. the check of a run record gains difference 22, the check of a combination run (section 5);
3. the pipeline hands the first N of the fused list to the reranker (section 6);
4. the guard of the merge of spec 006 is removed from `pipelineconfig.py`, with its two tests and its example config (section 7);
5. `evals/configs/exp-combination.json` and `specs/008-exp-combination/runs.json` (sections 9 and 11);
6. the example data of the spec's "Acceptance Checks" (section 8).

Nothing changes in the recipes `hybrid-rrf-v1` and `ce-minilm-l6-n50`, in `hybrid.py`, `reranking.py`, `store.py`, `bounds.py`, `metrics.py`, `providers.py`, the workflows' jobs, or any record under `evals/runs/`, `evals/indexes/`, `evals/diagnostics/` (FR-002, FR-018, FR-021). The two workflow selections change only by the marker `experiment` (section 12).

**Rationale**: Each change of the four was already built and measured by its own spec; the only behaviour that no merged spec defines is the hand-over from the hybrid method to the reranker, and the only record that no merged spec can write is a run that differs in more than one parameter. Everything else is reused as it is, so that the four values keep the meaning they were measured with (FR-002).

## 2. How a run becomes a combination run

**Decision**: The same command and the same option as an experiment run: `run make --config FILE --set V --name NAME --baseline ID`. Step 10a of spec 004 (data-model.md of spec 004, "Step 10a") is extended in its row g only. When row g is examined and the config differs from the baseline's in two or more parameters, the step looks for the measuring run of each changed parameter (section 3). When every changed parameter has exactly one and rows a to f hold, row g holds and the run is a combination run; otherwise the step refuses, with spec 004's line of row g unchanged and, when at least one changed parameter has a measuring run, one further line for each parameter without one and for each with two or more (FR-004). When the config differs in zero or one parameter, or names no baseline, the step does exactly what it did (FR-016; User Story 1, scenario 5).

The step prints, in place of spec 004's two lines and in the same place (after `keyword side:` of step 10h, before `reranking:` of step 10b of spec 007):

```text
baseline: <ID>
combination: <n> parameters
changed parameter: <path>, <baseline value as JSON> -> <value as JSON>, measured by <run id>
```

with one `changed parameter:` line per parameter in the order of their dotted paths (FR-005; spec, "Acceptance Checks").

**Rationale**:

- The spec fixes that the operator types no further option and that the command finds the measuring runs (FR-003, User Story 1). The workflow is not changed (FR-018): its request names only the config, the name and the baseline, so a combination has to be recognised from those three alone.
- Extending row g keeps every other row and every other reason line of spec 004 byte for byte, which AC-005 requires for the run `early` ("exactly one `reason:` line", word for word).
- The order of the lines follows the order of `config_differences`, which is sorted, as spec 004's reason line already lists the parameters.

**Alternatives considered**:

- An option `--measured-by RUN …` naming the experiment runs: excluded by the spec ("No option is added"; FR-003).
- A field of `runs.json` naming the measuring runs: the workflow and its request file would change (FR-018).
- A separate command `run combine`: a second way to make a run, which would duplicate every step of `run make`.

## 3. Finding the measuring runs

**Decision**: For each changed parameter, the measuring runs are the runs of the registry the run is written to (`--runs-dir`, by default `evals/runs`) that:

1. are not the baseline itself;
2. have a `run.json` that can be read, whose `config.experiment` is an object with `baseline` equal to the baseline, `parameter` equal to the parameter, `baseline_value` the same JSON value as that leaf of the baseline's config (absent counts as `null`, as spec 004 records it), and `value` the same JSON value as that leaf of the config of the run being made;
3. then pass the whole check of a run record, with every difference, 22 included (FR-003, FR-007), and are complete; a run is not examined again inside its own check.

The first two tests read `run.json` only; the full check is made only for the runs that pass them. A run that fails test 3 is neither counted nor named (spec, edge cases). The identifiers of the runs found for one parameter are sorted. `runs.measuring_runs` returns them as a `dict` keyed by the dotted path, the keys in the order of the parameters asked for (contracts/records.md): step 10a and the reason lines look a parameter up by its path, and the order of the keys keeps the order of the lines. A list in the order of the parameters was considered; it ties every reader to the position of a path in the list it passed. "The same JSON value" is the comparison that the check already uses (`runs._same`: `true` is not `1`, `1` is not `1.0`).

**Rationale**:

- FR-003 defines the measuring run by exactly these conditions. A run that passes its check as an experiment run on the baseline is, by difference 14, on the baseline's question set with the same fingerprint, so the question set needs no test of its own (FR-003, last sentences).
- Reading `run.json` first avoids examining every record of the registry for every changed parameter. Measured in the planning workspace on 2026-11-30, `uv run python -m wixqa_rag run check` of the registry of six runs took 0.9 seconds; this is a timing of the planning workspace, not of a runner, and it says only that the lookup is cheap next to a run of 12 to 15 minutes.
- The baseline is the one that the run names, and, for the paid run, the one that the line `- Baseline run:` of `PROJECT.md` names; a measuring run on another baseline is not one (spec, edge cases, last item).

**Alternatives considered**: looking only at the runs named in the experiment documents of specs 004 to 007: the command would read Markdown, and the example data of the checks has no experiment documents. A list of measuring runs kept in a file: a second source that the registry already is.

## 4. The combination entry of the record

**Decision**: `run.json` of a combination run has `config.experiment` `null` and, after it, `config.combination`:

```json
"combination": {
  "baseline": "<run id>",
  "changes": [
    {"parameter": "<dotted path>", "baseline_value": <JSON>, "value": <JSON>, "experiment_run": "<run id>"}
  ]
}
```

one item per changed parameter, in the order of the dotted paths. The record of any other run has no key `combination` at all, so every record that `run make` writes for a run that is not a combination run is byte for byte what it was (FR-006). `combination`, like `experiment`, is not a parameter: `runs._leaves`, and with it `runs.config_differences`, leaves it out.

**Rationale**:

- The constitution's "Run Record Format" requires that "a combination run names the baseline run and, for each parameter that differs, its two values and the experiment run that measured it"; the spec's table of the record names the field and its four item fields.
- Keeping `experiment` as `null` keeps one place where a reader sees whether a run is an experiment run; spec 2's rule that `experiment` is present in every record stays.
- If `combination` were a parameter, its own leaves would differ from the baseline's and every combination run would differ in parameters that it does not change.

**Alternatives considered**: reusing `config.experiment` with a list of parameters: it would change the form of spec 2's experiment block, which every earlier record and test reads. A field outside `config`: the constitution places the naming of the baseline and of the changed parameters in the config of the record.

## 5. The check of a combination run: difference 22

**Decision**: Spec 2's table of differences gains difference 22, examined for a record whose `config` has the key `combination`, and for no other record. It holds when all of the following hold; every failure is a line of its own:

| Part | Holds when | Line when it does not |
|---|---|---|
| Form | `combination` is an object with exactly `baseline` (a text) and `changes` (a list); each item an object with exactly `parameter` (a text), `baseline_value`, `value`, `experiment_run` (a text); the parameters stand in the order of their dotted paths, each once; there are at least two | `run.json: config.combination is not …`; `run.json lacks the field config.combination.…`; `the combination names <n> parameters; a combination run changes at least two` (`1 parameter` when *n* is 1); the full list in contracts/cli.md |
| No experiment entry | `config.experiment` is `null` | `a combination run has an experiment entry` |
| Golden set | The run is on a golden set | `the run is a combination run on the <role> set <V>; a combination run is made on a golden set` |
| Baseline | As differences 13, 14 and 20 for an experiment run: it exists in the registry (or the baselines directory), passes its check, is complete, is on the same version of the question set with the same fingerprint | The lines of differences 13, 14 and 20, word for word |
| Parameters | The config differs from the baseline's in exactly the named parameters; each named `baseline_value` and `value` are those of the two configs | `the config differs from the baseline <ID> in <path>, a parameter that the combination does not name`; `the config does not differ from the baseline <ID> in <path>`; `the combination records the baseline_value <v> for <path>, the config of the baseline <ID> has <w>`; the same for `value` |
| Measuring runs | Each named `experiment_run` exists in the registry (or the baselines directory), passes its check, is complete, and its experiment entry names the same baseline, that parameter and those two values | `the experiment run <run> of <path> does not exist in <runs directory>`; `the experiment run <run> of <path> does not pass its check`; `the experiment run <run> of <path> is an incomplete run: <m> of <n> questions asked`; `<run> is not an experiment run that measured <path> from <v> to <w> on the baseline <ID>` |

The check does not look for further measuring runs (FR-007). The check of the registry checks every run, so it passes only when every combination run in it passes. `run check --run ID` of a combination run prints `baseline: <ID>` and then `combination: <n> parameters` where it prints `baseline:` for an experiment run; `<n>` is the number of items of `changes` when it is a list.

**Rationale**: FR-007 lists exactly these conditions; AC-006 names the two lines that its edited copies must produce ("names the identifier of the run `base` and `retrieval.top_k` and states that it is not an experiment run that measured that parameter"; "names `index` and states that the config differs from the baseline in a parameter that the combination entry does not name"). Reusing the lines of differences 13, 14 and 20 keeps one wording for one fact. Spec 2 allows added fields in a record, so a combination run passes differences 1 to 21 unchanged; difference 21 checks its reranked order as for any run with a recipe (FR-013).

**Where the baselines directory applies**: `run make` checks a new record next to the registry, with the baseline looked for in the registry (`examine(..., baselines_dir=registry)`, spec 004). The measuring runs are looked for in the same directory as the baseline, for the same reason.

**Alternatives considered**: extending differences 13 to 16 to lists of parameters: their lines name "the parameter the experiment names", and every earlier record and test reads them as they are.

## 6. The hybrid method hands its first N to the reranker

**Decision**: In `pipeline._answer`, the search asks `Settings.retrieve` for `wanted` passages, as it already asks `Settings.search`: `wanted` is `retrieval.top_k` without a reranker and the recipe's `candidates` with one. `making.retrieval_of(dense, keyword, wanted, urls)` already returns the first `wanted` of the fused list with their places and fused scores, and the step of the reranking that spec 007 added already scores the retrieved passages one by one, in their order, and places the first k of the reranked order in the request. So the change is the number passed to `retrieve`, and nothing else in the pipeline.

What a question then does, with `hybrid-rrf-v1` and `ce-minilm-l6-n50`, k = 10 (FR-009, FR-010):

1. embed the question once;
2. the dense list of 50 and the keyword list of up to 50, over `wixqa-002` (spec 006, FR-002, steps 1 and 2);
3. fuse them (steps 3 and 4): 50 to 100 passages;
4. the first 50 of the fused list are the retrieved list, each with `dense_place`, `keyword_place` and `fused_score`;
5. the reranker scores each of the 50, from the passage text as `wixqa-002` stores it;
6. the first 10 by score, equal scores by the earlier place in the fused list, are passed to generation in one request.

**Rationale**: Spec 006's step 5 ("the first k passages of the fused list go to generation") becomes the step without a reranker, and spec 007's "N candidates from the search" becomes "the first N of the list that the method makes" (FR-010). The code already composes both in this order; only the number passed was k because no reranker could be named with the method. The record needs no new field: `candidates` (spec 006), the places and fused scores (spec 006), `score` and `reranked` (spec 007) are already written for such an entry (FR-012).

**Timeouts and failures** stay as specs 006 and 007 have them (FR-015): the time left is checked between the two searches and before each pair; a failure or a timeout in the searches ends the question without lists; in the reranking, with its retrieved list and without a generation list. The pipeline does not fall back to the fused order.

**Alternatives considered**: the owner's options B (the whole fused list) and C (the 50 dense candidates) of experiment.md, section 2; set aside by the owner's answer to Q1.

## 7. The guard and its tests

**Decision**: Removed, as FR-008 lists:

- in `src/wixqa_rag/pipelineconfig.py`, the refusal `retrieval.method and reranking.enabled together are not defined by any spec yet` and its comment;
- `tests/unit/test_pipelineconfig_method_with_reranking.py` (the unit test of the config reading);
- `tests/acceptance/test_s6_method_with_reranking_refused.py` (the acceptance test of the refusal);
- `tests/data/configs/harness-hybrid-rerank.json`;
- its entries in the lists of the example data: `CONFIG_NAMES_OF_SPEC_6` and the count of files in `tests/unit/test_skeleton_example_data.py`, and `CONFIGS_OF_SPEC_6` in `tests/unit/test_exp_k4_example_data.py`, with their comments.

The row of the guard in spec 006's data model and the entry in its "Clarifications" are marked as changed by this spec (FR-017; done by the spec agent with this plan). The removal of the tests is the testing agent's; the removal of the guard is the coding agent's; both are in one phase so that the selection never holds a test of a guard that no longer exists, nor a guard without its test (tasks.md).

**Rationale**: FR-008 and SC-003: "the one test that is removed is that of the guard of spec 006". The checks of this spec (AC-001, AC-004) cover a config with both in its place.

**The lists of the example data.** Two unit tests list every file of `tests/data/configs/` by the spec that adds it and count them: `test_skeleton_example_data.py` (`EXPECTED_FILES`, and the count `2 + 5 + 3 + 2 + 4 + 5 + 3 * 7 + 1 + 4`) and `test_exp_k4_example_data.py` (`test_the_configs_directory_holds_…`). They gain a tuple of the four configs of this spec and lose `harness-hybrid-rerank`; the count of the first goes from 47 files to 50 (spec 006's term 4 becomes 3, and a term 4 for this spec is added). These are changes of tests by the testing agent, made because a spec adds and removes example files, as every spec since spec 004 has done.

## 8. The example data

**Decision**: As the spec's table under "The example data" gives it:

| What | How it is made |
|---|---|
| The index `harness-titled` | Built by each check that needs it, with `index build --splitting title-line-pack-v1` (the `BUILD` shorthand); not a file |
| `tests/data/configs/harness-titled.json` | `harness.json` with `name` and `index` changed |
| `tests/data/configs/harness-combination.json` | `harness.json` with `name`, `index` `harness-titled`, `top_k` 4, the line `"method": "hybrid-rrf-v1"` after `top_k`, and `enabled` `"stand-in-rerank-n6"` |
| `tests/data/configs/harness-combination-unmeasured.json` | `harness-combination.json` with `name` and `max_output_tokens` 200 |
| `tests/data/configs/harness-hybrid-rerank-n2.json` | `harness-hybrid.json` with `name`, `top_k` 2 and `enabled` `"stand-in-rerank-n2"` |

No new stand-in file: the stand-in reranker of spec 007 (`tests/data/stand-in/rerank.json`) and its two recipes serve; the stand-in embedding already holds the texts of the six passages, and the six passages of `harness-titled` are those of `harness` (every article of `tests/data/harness/hx.jsonl` has 218 to 345 characters, so each is one passage, and `title-line-pack-v1` changes only passages after the first of an article; checked on 2026-11-30).

**Rationale**: Each experiment run of the example has to differ from the example baseline in exactly one parameter, as the four runs of the study do; `harness-titled.json` is the one config the example lacked for the change of index. The fifth config with a fifth, unmeasured change gives AC-005's refusal with a parameter that has no measuring run while others have one; the run `k4b` (a second run of `harness-k4.json`) gives the parameter with two. `harness-hybrid-rerank-n2.json` gives a fused list longer than N, which the example of six passages with N = 6 cannot show (FR-010, AC-004).

## 9. The bound of a question and the largest request (FR-019)

**Decision**: The bound of a question of the combination run is **0.00889776 US dollar**, which the command computes, prints before the first question and records; AC-009 checks the printed value. The largest generation request is at most **24,641 input tokens**, within the 922,000 input tokens that the provider documents for `gpt-6-luna` (checked again on 2026-11-30, "Facts checked").

**The arithmetic**, from the recorded bounds (`bound_of_a_question_usd` of each `run.json`) and the formulas of `src/wixqa_rag/bounds.py`:

- The bound of a question is the embedding bound plus 3 generation bounds (`max_calls` 4). A generation bound is (instructions + 32 + k × (longest passage + longest url + 16) + longest question + 256) × 0.10 ÷ 1,000,000 + 1,000 × 0.50 ÷ 1,000,000, counting one token per byte.
- Baseline, k = 5, `wixqa-001`: 0.00527526. k = 10, `wixqa-001`: 0.00877476. The difference, 0.00349950 = 3 × 5 × (P + U + 16) × 0.10 ÷ 1,000,000, gives P + U + 16 = 2,333 bytes for the longest passage of `wixqa-001` with the longest url.
- Title run, k = 5, `wixqa-002`: 0.00533676. The difference to the baseline, 0.00006150 = 3 × 5 × ΔP × 0.10 ÷ 1,000,000, gives ΔP = 41 bytes: the longest passage of `wixqa-002` is 41 bytes longer.
- Combination, k = 10, `wixqa-002`: 0.00877476 + 3 × 10 × 41 × 0.10 ÷ 1,000,000 = 0.00877476 + 0.00012300 = **0.00889776**.
- The input limit of one generation request at k = 10 on `wixqa-001`: the instructions of `baseline-001` have 356 bytes, the longest question of `golden-001` 257 bytes (spec 004, research.md, section 3), so 356 + 32 + 10 × 2,333 + 257 + 256 = 24,231 tokens; on `wixqa-002`, 24,231 + 10 × 41 = **24,641** tokens. 922,000 is about 37 times that.
- The reranker and the keyword side call no provider and add nothing to the bound. The budget of 1.00 covers the bound more than 100 times.

The largest generation request that the k = 10 run actually sent had 3,967 input tokens (counted from its `results.jsonl`; experiment.md, section 2): the limit by bytes is about six times the true count.

## 10. Estimates of cost, time and size

These are estimates, not measurements; the record gives the true numbers.

**Cost** (experiment.md, section 2, from the five records): about 0.065 to 0.11 US dollar for the 200 questions, middle estimate about 0.077; the index is restored, not built, so no index cost; the reranker and the keyword side cost nothing; the embedding of the questions 3,596 tokens, 0.00007192.

**Time**: the median latency of the four experiment runs rose against the baseline's 1.445 seconds by 0.145 (k = 10), 0.198 (title), 0.384 (hybrid) and 1.506 seconds (reranker); added, about 3.7 seconds per question, about 12 to 15 minutes for the run, besides restoring the two indexes, fetching the dataset and the model files. The paid-run job has a limit of 240 minutes. The time limit of one question stays 60 seconds; the timing check of spec 007 measured 2.0 to 2.5 seconds for scoring the 50 longest passages of `wixqa-001`. No new timing check is made (spec, Assumptions).

**Size**: `results.jsonl` about 8 to 10 MB (experiment.md, section 2): the two lists of the hybrid run, the 50 scored candidates of the reranker run and the contexts of ten passages. Within the limits of a git push (the largest file of the registry today is 4,685,502 bytes).

## 11. The workflow and the request file

**Decision**: `specs/008-exp-combination/runs.json`:

```json
{
  "runs": [
    {
      "name": "exp-combination",
      "config": "exp-combination",
      "baseline": true
    }
  ]
}
```

The label `run:exp-combination` starts the paid-run job of spec 004 as extended by specs 006 and 007. No workflow file changes for the run (FR-018). What the job does with this request, read from `.github/scripts/read-run-request.sh` and `.github/workflows/acceptance.yml` at `bf1ef60`:

- reads `specs/008-exp-combination/runs.json` (the branch is named like the spec's directory), takes the config `evals/configs/exp-combination.json`, and, because `baseline` is `true`, the run that the line `- Baseline run:` of `PROJECT.md` names;
- restores every index that has a snapshot record, `wixqa-001` and `wixqa-002` among them;
- sees that `reranking.enabled` of the config is the text `ce-minilm-l6-n50`, installs the extra `rerank` and runs `rerank fetch` for it;
- types `run make --config evals/configs/exp-combination.json --set golden-001 --name exp-combination --baseline <id>` once, with the budget of 1.00;
- after exit code 0 or 3, checks the record and adds its three files to the branch in one commit.

**Rationale**: `read-run-request.sh` reads the request only from `specs/<branch>/runs.json`, and a label `run:<name>` other than `run:baseline` fails without an entry of that name. The entry has the three fields of spec 004's form and no `kind`, so it is of kind `run`.

**Alternatives considered**: none; the workflow is fixed by FR-018.

## 12. Tests and markers

**Decision**: One acceptance test per check, `tests/acceptance/test_s8_ac_NNN_<words>.py`, except AC-007, which is the selection of tests itself, and AC-009, the command of a workflow step, made once:

| Checks | Needs | Marker | Runs in |
|---|---|---|---|
| AC-001 to AC-006 | PostgreSQL | `store` | `checks`, `acceptance`, a workspace with a PostgreSQL |
| AC-007 | Everything of the selection | none (no test runs the selection) | `acceptance`, scope `example`, once `experiment` is no longer left out; typed in a workspace |
| AC-008 | The checkout | none | Everywhere |
| AC-009 | The key, the dataset, the snapshots, the model files | none: a step of the workflow | `acceptance`, label `run:exp-combination` |
| AC-010, AC-011 | The recorded run and `experiment.md` | `experiment` | Everywhere, once they are on the branch |

`checks.yml` and the scopes `example` and `full` of `acceptance.yml` leave out `experiment` again from the start of this feature's work (before the tests of AC-010 and AC-011 are written) until sections 7 and 8 of the experiment document are on the branch; at `bf1ef60` they do not leave it out (spec 007 removed the deselection after its result). This is the step of specs 004, 006 and 007, made by the DevOps agent.

Unit tests, all with stand-ins and no network: the lookup of measuring runs and the reason lines of step 10a; difference 22, one case per row of section 5; `_leaves` without `combination`; the pipeline asking `retrieve` for N with a reranker; a config with both settings sound; the example data against the spec's table.

**AC-010 and AC-011 read the registry of the study**, `evals/runs/`, and the experiment document; the commands of AC-010 run `run check` of the whole registry and `run compare` of the 200 questions, about a second each in the planning workspace (section 3).

## 13. Points of the spec that this plan reads

1. **"Which is marked as paid" in AC-007.** AC-009 has no test of its own: it is the command of the workflow step that makes the paid run, made once and not repeated by a test suite, as AC-009 of spec 004 and AC-008 of spec 007 were. A test marked `paid` would run in the job of `acceptance:paid` and make a second paid run into the registry of the study; the spec says the run is "made once, not repeated by a test suite". The plan reads AC-007's words as "AC-009 is not in the selection".
2. **The order of reason lines** in a refusal of step 10a: the lines of rows a to f in spec 004's order, then the line of row g, then the lines of this spec in the order of the dotted paths, a parameter without a measuring run and one with two or more each in its place in that order.
3. **When rows a to f fail** together with two or more changed parameters, the measuring runs are still looked for whenever row g is examined (spec 004: "a holds and its config can be read"), so that the operator sees every reason at once, as spec 004 shows every reason that can be examined. When the baseline's config cannot be read, neither row g nor the measuring runs are examined, as in spec 004.
4. **The exact words of the new lines.** The spec fixes what each line names and states (AC-005, AC-006); contracts/cli.md fixes their words.
5. **`config.combination` present with a value that is not an object** is examined by difference 22 and fails its form; a record with no key `combination` is not examined by it (FR-007, "a run that is not a combination run MUST be checked exactly as before").
6. **`run report`** prints no line of the combination; the spec asks for none.
7. **The help text of `--baseline`** says "with it, the run is an experiment run or a combination run"; no option is added.
8. **"The workflow is not changed" (FR-018)**: no step, job or request of the workflow changes. The selections of `checks.yml` and of the scopes of `acceptance.yml` leave out `experiment` while the work is in progress (section 12) and are restored before the merge, so the workflow files reach `main` unchanged.

## Facts checked on 2026-11-30

| Fact | Source |
|---|---|
| `gpt-6-luna`: context window 1,050,000; "Maximum input tokens: 922,000"; 128,000 output tokens at most; the only snapshot is `gpt-6-luna`, the default; 0.10 per million input tokens, 0.01 cached input, 0.50 output; no deprecation notice on the page | `https://developers.openai.com/api/docs/models/gpt-6-luna.md`, read on 2026-11-30 |
| `gpt-6-luna` and `text-embedding-3-small` are not listed for deprecation or shutdown; both appear only as replacements (`gpt-5-nano` shuts down on 2026-12-11 with `gpt-6-luna` as replacement) | `https://developers.openai.com/api/docs/deprecations`, read on 2026-11-30, the whole page in two parts |
| The recorded bounds: baseline 0.00527526, repeat 0.00527526, k = 10 0.00877476, reranker 0.00527526, title 0.00533676, hybrid 0.00527526 | `evals/runs/*/run.json`, `bound_of_a_question_usd` |
| The formulas of the bounds; 32 bytes of layout, 16 per passage, 256 of allowance | `src/wixqa_rag/bounds.py` |
| The experiment entries of the four experiment runs name `20261129T223523Z-baseline` and the parameters and values of the spec's table; the repeat run has none | `evals/runs/*/run.json`, `config.experiment` |
| The five `run.json` of AC-010 have the SHA-256 fingerprints that AC-010 lists | `sha256sum --check` at `bf1ef60` |
| `wixqa-002`: 11,656 passages, splitting rule `title-line-pack-v1`; its snapshot is `wixqa-002.dump` of the release `index-wixqa-002` | `evals/indexes/wixqa-002/build.json`, `snapshot.json` |
| The guard, its two tests, its config and its two list entries | `src/wixqa_rag/pipelineconfig.py`; `tests/unit/test_pipelineconfig_method_with_reranking.py`; `tests/acceptance/test_s6_method_with_reranking_refused.py`; `tests/data/configs/harness-hybrid-rerank.json`; `tests/unit/test_skeleton_example_data.py`; `tests/unit/test_exp_k4_example_data.py` |
| `pipeline._answer` asks `Settings.search` for N with a reranker but `Settings.retrieve` for k | `src/wixqa_rag/pipeline.py` |
| `runs._leaves` leaves out `experiment` only | `src/wixqa_rag/runs.py` |
| No difference above 21 is in use | `grep` of `specs/`, `src/`, `tests/` |
| The request of a paid run is read from `specs/<branch>/runs.json`; an entry with `name`, `config`, `baseline` is of kind `run` | `.github/scripts/read-run-request.sh` |
| `LABEL=run:exp-combination BRANCH=008-exp-combination bash .github/scripts/read-run-request.sh` accepts `specs/008-exp-combination/runs.json` as of the form of a request file and stops only at `evals/configs/exp-combination.json, the config of the entry exp-combination, does not exist`, which T033 creates | Typed in the planning workspace |
| The paid-run job restores every index with a snapshot record, installs the extra and fetches the model files when the config names a recipe, and has a limit of 240 minutes | `.github/workflows/acceptance.yml` |
| `checks.yml` selects `not provider and not real_data and not paid and not reranker`; `experiment` is not left out | `.github/workflows/checks.yml` |
| Every article of the example data has fewer than 2,000 characters (218 to 345) | `tests/data/harness/hx.jsonl` |
| `run check` of the registry of six runs: `failed runs: 0`, 0.9 seconds in the planning workspace | `uv run python -m wixqa_rag run check` |

## Not checked here, and what confirms it

| Point | Confirmed by |
|---|---|
| The exact bound 0.00889776 as the command computes it | The line `bound of a question:` of AC-009 |
| That `wixqa-002` restored on the runner gives a keyword side of 11,656 passages | The line `keyword side:` of AC-009 |
| The latency of the combined pipeline on the runner, and whether any question times out | The record of the run |
| The cost of the run | The record of the run; it cannot exceed 1.00 |
| The size of `results.jsonl` | The record of the run |
