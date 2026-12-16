# Feature Specification: The large embedding model at its full size

**Feature Branch**: `018-exp-embedding-large`

**Created**: 2026-12-15

**Status**: Requested by the owner on 2026-12-15 as experiment J, after experiment E became the baseline config `baseline-004` (`specs/016-baseline-fused`). No index and no run of this spec is made yet. The owner's decision of Clarification 4 is made: option A, on 2026-12-16, built and tested (T012).

**Input**: Experiment J of 2026-12-15. A new index `wixqa-003`: the corpus and the splitting of `wixqa-001`, embedded with OpenAI `text-embedding-3-large` at its full 3072 numbers per vector (owner's decision of 2026-12-15). A config `exp-large-k20` = `baseline-004` with `index` = `wixqa-003`, `models.embedding` = `text-embedding-3-large` and that model's price.

## Clarifications

### Choices of this spec

1. **Same corpus, same splitting.** `wixqa-003` is built from the pinned dataset (revision `d662dc42479c14e202eccd832f8c4b66a035c4cc`, corpus SHA-256 `46b852c6…`) with the rule `line-pack-v1`, `max_chars` 2000, as `evals/indexes/wixqa-001/build.json` records. Only the embedding fields and their price and cost differ.
2. **Full size, 3072.** No `dimensions` parameter is sent to the provider; the model's default is its full size. The size is a property of the model in a table of the code, not an option of the command: no shortened vector is asked for, so none needs to be named.
3. **pgvector.** The schema stores a vector in a column `vector(<dimensions>)` and the search is exact, with no index on the column (spec 3, research.md, section 10). pgvector's limit of 2,000 numbers applies to an HNSW or IVFFlat index, not to the column, so 3072 works with the search as it is (checked locally: a column `vector(3072)` stores and searches; `CREATE INDEX ... USING hnsw` on it is refused with "column cannot have more than 2000 dimensions for hnsw index").
4. **One change, and what the code counts.** The index and the embedding model of the questions change together: a question embedded with one model cannot be compared with passages embedded with another, and `run make` refuses a config whose `models.embedding` is not the model of its index's build record (spec 3, step 10). The price entry follows the model. So the one thing that changes is the embedding model (experiment.md, section 2). The code of `run make` (step 10a, `runs.against_baseline`) and the check of an experiment run (difference 16) count leaves of the config: `index`, `models.embedding` and `prices`, three parameters, and refuse the run as neither an experiment run (one parameter) nor a combination run (each parameter measured alone, which is impossible here). How the run is to be counted was left to the owner (plan.md, "The owner's decision"). Spec 010 foresaw the same question for a change of the generation model (`specs/010-baseline-k10-judged/research.md`, line 108). **Decided by the owner on 2026-12-16: option A.** A change of the embedding model counts as the one parameter `models.embedding` when the config differs from its baseline's in exactly `index`, `models.embedding` and `prices`, the build records of the two indexes under `evals/indexes` name the two models and the same corpus and splitting, and the prices differ only by the entry of the embedding model; the experiment block records the two indexes next to the two models (`baseline_index`, `index`). Step 10a of `run make` and difference 16 of `run check` apply it; every other config is counted leaf by leaf, as before. The rule and its reason lines are in plan.md, "The owner's decision".

## User Scenarios & Testing *(mandatory)*

### User Story 1 - An index built with another embedding model (Priority: P1)

`index build --embedding-model text-embedding-3-large` builds an index whose vectors have 3072 numbers and whose build record names that model, its size and its price. Without the option nothing changes.

**Independent Test**: The unit tests of `tests/unit/test_index_build_embedding_model.py` and the store test `tests/integration/test_store_3072_dimensions.py` pass; every earlier test still passes.

**Acceptance Scenarios**:

1. **Given** the example corpus `tests/data/titled` and an embedder double of the large model, **When** the index is built, **Then** the column has 3072 numbers, the record names `text-embedding-3-large`, 3072 and 0.13, and the line `embedding model: text-embedding-3-large` is printed.
2. **Given** an index built with one model, **When** the same identifier is built with the other, **Then** the build is refused: `index <ID> exists with other settings`.
3. **Given** `--embedding-model` and `--stand-in` together, **Then** a wrong argument: the stand-in directory names its own model.

### User Story 2 - The index `wixqa-003` (Priority: P2)

With the owner's go-ahead, the workflow `acceptance`, scope `full`, builds `wixqa-003` from the pinned dataset, audits and dumps it, publishes the release `index-wixqa-003` and adds its three records to the branch.

### User Story 3 - The run (Priority: P3)

After the owner's decision of Clarification 4 (option A, 2026-12-16) and the go-ahead, the run `exp-large-k20` on `golden-001`, compared with the baseline run.

### Edge Cases

- The provider answers with vectors of another size than the model's: the build stops with an error; nothing is stored, nothing is recorded.
- A label `run:exp-large-k20` before the owner's decision: `run make` refuses at step 10a, before any question is asked or anything is spent. Since option A (2026-12-16), step 10a refuses only while the rule does not hold, for example while `evals/indexes/wixqa-003/build.json` is missing: row g's line and `the index wixqa-003 has no build record in evals/indexes`.
- A label `run:exp-large-k20` before `wixqa-003` is recorded on the branch: `run make` stops at the audit, the index does not exist; nothing is spent.

## Requirements *(mandatory)*

- **FR-001**: `embedding.MODELS` MUST name exactly `text-embedding-3-small` (1536, 0.02 US dollar per million tokens) and `text-embedding-3-large` (3072, 0.13 US dollar per million tokens); `embedding.MODEL` is `text-embedding-3-small`.
- **FR-002**: `embedding.Embedder(client, model=...)` MUST send that model, have its size and price, refuse an unknown model before any request, and stop with an error on a vector whose size is not the model's. Without `model` it is the embedder of spec 1.
- **FR-003**: `index build` MUST accept `--embedding-model MODEL`, one of the models of FR-001; without it the build is that of specs 1 and 005. An unknown model is a wrong argument that names the value and the models. The option with `--stand-in` is a wrong argument.
- **FR-004**: The build record and the store of a build MUST name the model, its size, its price and the cost, as for `wixqa-001`; the comparison of settings with an existing index is unchanged.
- **FR-005**: An index of 3072 numbers per vector MUST be built and searched exactly in the store as one of 1536 is.
- **FR-006**: `wixqa-003` MUST be built from the pinned dataset with `line-pack-v1` and `text-embedding-3-large`, by the workflow, with its build record, audit and snapshot recorded on the branch.
- **FR-007**: `evals/configs/exp-large-k20.json` MUST be `baseline-004` with its name, `index` `wixqa-003`, `models.embedding` `text-embedding-3-large`, and the price entry of `text-embedding-3-large` (0.13 input, 0.0 output) in place of that of `text-embedding-3-small`; nothing else.
- **FR-008**: `specs/018-exp-embedding-large/runs.json` MUST hold the entry `exp-large-k20` with `"baseline": true`.

## Success Criteria *(mandatory)*

- **SC-001**: `wixqa-003` holds the 6,221 articles in 11,656 passages, passes its audit, and its build costs what its record states (estimate 0.38 US dollar, no build).
- **SC-002**: After the owner's decision, the run is complete, passes its check and spends at most 1.00 US dollar; the verdict of experiment.md, section 5, is applied to it.

This spec states no numeric quality target (Principle X); the decision rule is relative to the baseline run.

## Acceptance Checks *(mandatory)*

- **AC-001** (FR-001 to FR-005): `uv run pytest tests/unit/test_index_build_embedding_model.py tests/integration/test_store_3072_dimensions.py` → exit code 0 (the second file needs `DATABASE_URL`).
- **AC-002** (FR-007): the command of `tests/acceptance/_s18_checks.py`, `AC_002`: `exp-large-k20` minus its name, `index`, `models.embedding` and `prices` equals `baseline-004` minus the same; its values are `wixqa-003`, `text-embedding-3-large` and the price list with the large model's entry first and `gpt-6-luna`'s unchanged; `pipelineconfig.read` reads it → exit code 0.
- **AC-003** (FR-008): `LABEL=run:exp-large-k20 BRANCH=018-exp-embedding-large bash .github/scripts/read-run-request.sh` → exit code 0; config `evals/configs/exp-large-k20.json`, name `exp-large-k20`, the current baseline of `evals/baseline.json`.
- **AC-004** (FR-006; spends money, once, by the label `acceptance:full`): `python -m wixqa_rag index build --index wixqa-003 --embedding-model text-embedding-3-large` → exit code 0; `index: wixqa-003`, `embedding model: text-embedding-3-large`, `splitting rule: line-pack-v1 (max_chars=2000)`, `articles: 6221`, `passages: 11656`, `articles without passages: 0`, a line `cost_usd:`, `index build: done`; afterwards the workflow has added `evals/indexes/wixqa-003/build.json`, `audit.json` and `snapshot.json` to the branch in one commit.
- **AC-005** (FR-006, after AC-004 is recorded): `evals/indexes/wixqa-003/build.json` equals `evals/indexes/wixqa-001/build.json` in `dataset`, `splitting`, `articles`, `passages` and `articles_without_passages`; its `embedding` is `{"provider": "openai", "model_requested": "text-embedding-3-large", "model_reported": <as reported>, "dimensions": 3072}` and its price 0.13; `uncommitted_changes` is false; `audit.json` has `outcome` `passed` and 6,221 articles in the index; `snapshot.json` names the release `index-wixqa-003`; `evals/indexes/wixqa-001/` is unchanged.
- **AC-006** (FR-008; spends money, once, by the label `run:exp-large-k20`, after the owner's decision of Clarification 4): `run make --config evals/configs/exp-large-k20.json --set golden-001 --name exp-large-k20 --baseline <current baseline>` → exit code 0 and the run is recorded.

## Evidence *(mandatory)*

| Decision or number in this spec | Justified by | Compared with |
|---|---|---|
| The large model at 3072 | the owner's decision of 2026-12-15 | `text-embedding-3-small` at 1536, the model of every recorded run |
| Price 0.13 US dollar per million tokens | OpenAI's pricing page, `https://developers.openai.com/api/docs/pricing`, Embeddings, read on 2026-12-15 | 0.02 for `text-embedding-3-small`, same page |
| Build cost about 0.38 US dollar | estimate, no build: the 2,946,269 tokens of `wixqa-001`'s build record × 0.13 ÷ 1,000,000; both models use the same tokenizer | 0.0589, the recorded cost of `wixqa-001` |
| The prediction of experiment.md, section 1 | estimate, no run | the baseline run |
| Budget 1.00 US dollar per run | the owner's decision of 2026-11-29 | none |

## Assumptions

- The token count of the corpus is the same for both models (the same tokenizer, `cl100k_base`), so `tokens_embedded` of `wixqa-003` is expected to equal that of `wixqa-001`, 2,946,269. Estimate, no build.
- The cost of the run is about that of E, 0.133 US dollar: the question embeddings cost 6.5 times more per token, but they are about 1 % of the cost of a run. Estimate, no run.
- The exact search over vectors of 3072 numbers takes longer than over 1536: about 125 against 71 milliseconds per search over 11,656 random vectors, local measurement on the agent's container (pgvector 0.6.0, PostgreSQL 16, 4 CPUs), not a WixQA-RAG run.
