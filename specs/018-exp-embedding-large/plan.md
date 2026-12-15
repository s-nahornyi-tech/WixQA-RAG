# Implementation Plan: The large embedding model at its full size

**Branch**: `018-exp-embedding-large` | **Date**: 2026-12-15 | **Spec**: [spec.md](spec.md)

## Summary

A table of the embedding models in `src/wixqa_rag/embedding.py` (`MODELS`, `MODEL`), an `Embedder` that takes its model from it, and the option `--embedding-model` of `index build` in `src/wixqa_rag/cli.py`. `index.py`, `store.py` and the workflows are unchanged: the build already records the embedder's model, size and price, creates the column with the embedder's size and compares those settings with an existing index. One new config and one entry of `runs.json`. The index `wixqa-003` is built by the workflow `acceptance`, scope `full`, as `wixqa-002` was (spec 005, T035).

## Technical Context

Python 3.14 with uv; pytest; ruff. Nothing new is installed. The store is PostgreSQL with pgvector (0.8.7 in the workflow, as `evals/indexes/wixqa-001/snapshot.json` records); the column `vector(3072)` needs no change of `store.py` (spec.md, Clarification 3).

## Constitution Check

- Principle VI (one change, one run): the one change is the embedding model (experiment.md, section 2); the code counts three leaves and refuses the run. Not passed until the owner decides (below). Nothing in this spec goes around the rule.
- Principle IX (cost and latency): the build cost is recorded in `build.json`; the run's cost and latency in its record.
- Principle X: the prediction and the cost of the build are marked as estimates; the decision rule is relative to the baseline run.
- Development Workflow: tests first (a commit with the spec and the tests, shown red, before the implementation); paid steps only by label, after the owner's go-ahead.

## Decisions

1. **A table of models, not two options.** `embedding.MODELS` maps each model to its full size and its price. The option names the model only; the size follows (Clarification 2). A model outside the table is refused by the parser.
2. **The default stays.** `Embedder()` and `index build` without the option are those of spec 1, so `wixqa-001`, `wixqa-002` and every test of a build are unchanged.
3. **The size of every vector is checked** in `Embedder.embed` against the model's size, so that a change of the provider's default is an error before anything is stored, not a failed insert in the middle of a paid build.
4. **Not with a stand-in.** A stand-in directory names its own model, size and price; the option given with `--stand-in` is a wrong argument (`index build: not carried out`, exit code 2).
5. **The test of the records (AC-005) is written after the build.** In the scope `full` every test runs, and the workflow records a new index only when every test passed. A test that reads `evals/indexes/wixqa-003/` would be red until the index is recorded, so it would stop the recording that makes it green. It is written and shown green once the records are on the branch (tasks.md, T011).

## The labels, in order

1. **`acceptance:full`** (paid; owner's go-ahead). The job of the scope `full`: it restores `wixqa-001` and `wixqa-002` from their releases, runs every test not marked `paid`, `reranker` or `replacement` (the example-data tests, among them those marked `provider`, which make small embedding calls on the example data, and the real-data tests, among them the builds of `wixqa-001` and `wixqa-002`, found complete, 0 tokens, and the audits and question sets of the dataset, free), and with them the test of AC-004, which builds `wixqa-003`: about 0.38 US dollar, estimate (spec.md, "Evidence"). When every test passed, it audits and dumps `wixqa-003`, publishes the release `index-wixqa-003` and commits `build.json`, `audit.json` and `snapshot.json` to the branch. When a test failed, the index is only saved as an artifact for 7 days, and the provider is paid all the same. Before the label: `checks` green on the head, the head on GitHub equal to the local head; no push until the recording job has ended; then pull.
2. **`run:exp-large-k20`** (paid; owner's go-ahead), only after: `wixqa-003` is recorded on the branch (label 1); the run `baseline-fused` of spec 016 is recorded and is the current baseline in `evals/baseline.json` of this branch (merge `main` once spec 016 is merged); and the owner's decision below is made and, where it needs code, built and green. At most 1.00 US dollar, about 0.13 expected. Before the decision, the label would end at step 10a with `run make: refused` and spend nothing.

## The owner's decision

How the run `exp-large-k20` is counted against the baseline. Checked on 2026-12-15 (experiment.md, section 2): `runs.against_baseline` counts `index`, `models.embedding` and `prices`, three parameters, and refuses the run; a combination run cannot be made either, because no one of the three can be measured alone. The same will hold for any change of a model, the generation model included (`specs/010-baseline-k10-judged/research.md`, line 108). The options, for the owner:

- **A. Count the embedding model as one parameter.** An amendment of the rule of spec 004/008 (step 10a of `run make` and difference 16 of `run check`): when the config differs from the baseline's in `models.embedding`, in `index` to an index built with that model from the same corpus and rule (the build records say so), and in `prices` only by the entry of that model, the three are one parameter, recorded as `experiment.parameter` = `models.embedding` with the index named next to it. Tests first; the check of recorded runs stays the same for every other config. The most faithful to Principle VI; needs the owner's approval of the amendment.
- **B. Run it without the baseline.** The entry in `runs.json` gets `"baseline": false`; the run is recorded as a plain run, and `run compare --first <baseline> --second <exp-large-k20>` gives the comparison. Needs no code, but the record does not say that it is an experiment and `run check` does not check what differs.
- **C. Leave it** until a spec on model changes (the generation model is the next one) settles the rule for both.

Recommended: A, in this spec or a small spec of its own before the run. Until the owner decides, this spec builds the option and the config, and the index can be built (label 1), because the index does not depend on the decision.

## Project Structure

```text
src/wixqa_rag/embedding.py                       MODELS, MODEL, Embedder(client, model)
src/wixqa_rag/cli.py                             index build --embedding-model MODEL
evals/configs/exp-large-k20.json                 new
specs/018-exp-embedding-large/                   spec, plan, tasks, experiment, checklists, runs.json
tests/unit/test_index_build_embedding_model.py   new
tests/integration/test_store_3072_dimensions.py  new (marker store)
tests/acceptance/_s18_checks.py                  new
tests/acceptance/test_s18_ac_002_config_exp_large_k20.py   new
tests/acceptance/test_s18_ac_003_run_request.py            new
tests/acceptance/test_s18_ac_004_index_build_real.py       new (markers real_data, store, provider)
```
