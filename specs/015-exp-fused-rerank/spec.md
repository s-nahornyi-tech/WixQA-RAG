# Feature Specification: The fused order of the search and a faster reranker, after the article selection

**Feature Branch**: `015-exp-fused-rerank`

**Created**: 2026-12-15

**Status**: Requested by the owner on 2026-12-15 as experiment E, built on experiment C (`specs/014-exp-article-selection`); the owner approved the changes, the pull requests and the paid runs of experiments C and E on 2026-12-15. No run of this spec is made yet.

**Input**: Experiment E of 2026-12-15. Experiment C sets `retrieval.selection` = `articles-v1` (drop the passages of `feature_request` articles, keep one passage per article, also on the full reranked order). Experiment E adds a reranker to it: a new recipe with the int8 model of the reranker of spec 007 and 50 candidates, whose order to generation fuses the order of the search and the order of the reranker by Reciprocal Rank Fusion (c = 60) in place of the reranker order alone.

## Clarifications

### Choices of this spec

1. **A new recipe, not a change of `ce-minilm-l6-n50`.** A recipe is a fixed, named set of values (spec 007). The recipe `ce-minilm-l6-int8-rrf-n50` differs from `ce-minilm-l6-n50` in its model file and in `to_generation`; everything else is equal.
2. **The int8 file is `onnx/model_qint8_avx512_vnni.onnx`** of the same repository and revision. The four int8 files of the revision are two different files: `model_quint8_avx2.onnx` (unsigned 8-bit weights) and one file of signed 8-bit weights that the revision stores three times under the names `model_qint8_arm64.onnx`, `model_qint8_avx512.onnx` and `model_qint8_avx512_vnni.onnx` (same bytes, same SHA-256). On the CPU where it was timed, the unsigned file was not faster than fp32 and the signed one was ("Evidence", local measurement, not a WixQA-RAG run).
3. **The fused order.** For the N = 50 candidates in the order of the search, the fused score of a candidate is 1/(60 + its rank in the search) + 1/(60 + its rank in the reranker order), both ranks from 1; the reranker order is that of spec 007 (score descending, the earlier candidate first on equal scores). The fused order is by fused score descending, the earlier candidate of the search first on equal fused scores. The sums are compared exactly, as fractions. c = 60 is the constant of `hybrid-rrf-v1` (spec 006), chosen as a starting point, no run.
4. **With the selection**, the selection of spec 014 is made on the full fused order, as it is made on the full reranked order for a recipe of spec 007.
5. **Two runs.** Against the baseline, the run of E differs in two parameters (`retrieval.selection` and `reranking.enabled`), so under Principle VI it is a combination run, and `run make` refuses it until each of the two is measured alone against the same baseline: C's run `exp-select-k20` measures the first; the run `exp-rrf-int8-k20` of this spec measures the second. Against C's run, the run of E differs in one parameter, `reranking.enabled`; that comparison is reported next to the verdict.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - A recipe can fuse the search order with the reranker order (Priority: P1)

A recipe record may state `"to_generation": "rrf-c60-first-top_k"`. A run with such a recipe passes the first k of the fused order to generation, records the reranker scores as before, and its check restores the fused order from the record.

**Independent Test**: The unit tests of `tests/unit/test_rerank_fused_order.py` pass; every test of spec 007 still passes.

**Acceptance Scenarios**:

1. **Given** the stand-in scores 3, 6, 5, 4, 2, 1 of six candidates in the order of the search, **When** k = 3 with the rule, **Then** the generation list is the 2nd, the 1st and the 3rd candidate.
2. **Given** a recorded run whose recipe states the rule, **When** its generation list is the reranker order instead, **Then** `run check` reports `<question>: the generation list is not the first <k> of its fused order`.

### User Story 2 - The recipe `ce-minilm-l6-int8-rrf-n50` (Priority: P2)

The recipe names the int8 model and the tokenizer of the revision of spec 007 with their bytes and SHA-256, which agree with the Hugging Face API of that revision; `rerank fetch` keeps the files only when they match.

### User Story 3 - The runs (Priority: P3)

With the owner's go-ahead: the run `exp-rrf-int8-k20` (baseline + the recipe), compared with the baseline run; then, once C's run `exp-select-k20` is recorded and complete, the run `exp-fused-k20` (baseline + selection + recipe), a combination run compared with the baseline run, and compared with C's run as the one change of the recipe.

### Edge Cases

- C's run is not complete or not recorded on this branch: `run make` of `exp-fused-k20` refuses before any spend (row g of spec 004/008); nothing is made.
- Fewer candidates than k remain after the selection: fewer passages go to generation, as in spec 014.
- The int8 scores differ from the fp32 scores (they do: median absolute difference 0.22 on the 10,000 recorded pairs, local measurement), so the order may differ from that of `ce-minilm-l6-n50`; that is part of the change measured.

## Requirements *(mandatory)*

- **FR-001**: A recipe record MUST accept `to_generation` = `first-top_k` or `rrf-c60-first-top_k`, and no other value; `Recipe.to_generation` gives it; a stand-in recipe has `first-top_k`.
- **FR-002**: The fused order MUST be that of Clarification 3, exact on equal sums.
- **FR-003**: `reranking.reranked(passages, scores, top_k, rule)` MUST give the order of the rule and its first `top_k`, `first-top_k` when no rule is given, and refuse an unknown rule.
- **FR-004**: `pipeline.answer` with a recipe of the rule MUST pass the first k of the fused order (of the selection, with `retrieval.selection`) to generation; `reranked` of the entry names those passages in that order with their reranker scores and their positions in the search. Nothing else in the entry or the run record changes.
- **FR-005**: The check of a run record (difference 21) MUST restore the order of the rule of the recorded recipe; a recorded recipe with an unknown rule is reported.
- **FR-006**: `evals/rerankers/ce-minilm-l6-int8-rrf-n50.json` MUST be `ce-minilm-l6-n50` with the model file `onnx/model_qint8_avx512_vnni.onnx` (23,200,716 bytes, SHA-256 `3573b6b9593cb2f75987a31815d409ca3dd8808629118fd20451bb1a5d90cec7`) and `to_generation` = `rrf-c60-first-top_k`.
- **FR-007**: `evals/configs/exp-rrf-int8-k20.json` MUST be `baseline-003` with its name and `reranking.enabled` = `"ce-minilm-l6-int8-rrf-n50"`; `evals/configs/exp-fused-k20.json` MUST be C's `exp-select-k20` with its name and the same `reranking.enabled`, so it is `baseline-003` with its name, `retrieval.selection` and `reranking.enabled`.
- **FR-008**: `specs/015-exp-fused-rerank/runs.json` MUST hold both runs with `"baseline": true`.
- **FR-009**: The runs are made on GitHub Actions by the labels `run:exp-rrf-int8-k20` and `run:exp-fused-k20`, each after the owner's go-ahead, budget 1.00 US dollar each.

## Success Criteria *(mandatory)*

- **SC-001**: Both runs are complete, pass their checks, and spend at most 1.00 US dollar each.
- **SC-002**: The verdict of `experiment.md`, section 5, is applied to `exp-fused-k20` against the baseline run, and the comparison with C's run is reported.

This spec states no numeric quality target (Principle X); the decision rule is relative to the baseline run.

## Acceptance Checks *(mandatory)*

- **AC-001** (FR-001 to FR-005): `uv run pytest tests/unit/test_rerank_fused_order.py tests/unit/test_reranking.py tests/unit/test_pipeline_rerank.py tests/unit/test_runs_difference_21.py` → exit code 0.
- **AC-002** (FR-006): `uv run python -m wixqa_rag rerank fetch --recipe ce-minilm-l6-int8-rrf-n50` → `model files: matched`, `rerank fetch: done`.
- **AC-003** (FR-007): `jq -S 'del(.name, .reranking)' evals/configs/exp-rrf-int8-k20.json` equals the same of `baseline-003.json`, and `jq -S 'del(.name, .reranking)' evals/configs/exp-fused-k20.json` equals the same of `exp-select-k20.json`.
- **AC-004** (FR-008, FR-009; spends money, once, by label): `run make --config evals/configs/exp-rrf-int8-k20.json --set golden-001 --name exp-rrf-int8-k20 --baseline <baseline>` → exit code 0, `changed parameter: reranking.enabled, false -> "ce-minilm-l6-int8-rrf-n50"`; then the same for `exp-fused-k20` → `combination: 2 parameters`, each measured by its run.

## Evidence *(mandatory)*

| Decision or number in this spec | Justified by | Compared with |
|---|---|---|
| Fusing the reranker order with the search order, c = 60 | prediction from recorded data, no run: over the 50 candidates of `20261130T080441Z-exp-rerank-n50`, RRF then selection gives multi 0.732 / single 0.918 at 20 passages (experiment.md, section 1) | dense order of the same candidates, 0.634 / 0.830 |
| The int8 file | local measurement on the agent's container CPU, not a WixQA-RAG run (experiment.md, section 2) | fp32 `onnx/model.onnx` |
| N = 50, k = 20 | N of `ce-minilm-l6-n50` (spec 007, chosen as a starting point, no run); k of the baseline `baseline-003` | none |
| Budget 1.00 US dollar per run | the owner's decision of 2026-11-29 on the budget of a run | none |

## Assumptions

- The cost of each run is about that of the baseline, 0.12 US dollar: the reranker calls no provider. Estimate, no run.
- The int8 model's speed on the GitHub runner is not measured; see experiment.md, section 2.
