# Feature Specification: Keyword candidates added to the dense candidates of the reranker

**Feature Branch**: `019-exp-keyword-candidates`

**Created**: 2026-12-15

**Status**: Requested by the owner on 2026-12-15 as experiment G, one of the experiments started from the baseline of spec 016 (`baseline-004`, experiment E); the owner approved the changes and the pull requests of these experiments. No run of this spec is made yet; the paid run waits for the owner's go-ahead on its label.

**Input**: Experiment G of 2026-12-15. A new optional config setting adds the first 10 passages of PostgreSQL full-text search (the keyword side of `hybrid-rrf-v1`, spec 006) to the 50 dense candidates of the reranker. The passages are deduplicated by passage. The keyword-only passages come after the dense ones, and the rest of E is unchanged: the fused int8 reranker over all candidates, then the article selection, top 20. The results record which candidates came from the keyword search.

## Clarifications

### Choices of this spec

1. **One setting `retrieval.keyword_candidates`, one written value `fts-top10-v1`.** Absent means today's behaviour, so every earlier config and record is read as before, as `retrieval.method` (spec 006) and `retrieval.selection` (spec 014) were added. Another number of keyword passages or another keyword ranking needs a new name and a new experiment.
2. **The keyword search is that of spec 006.** It uses the same temporary keyword side of the session, made from the passages of the audited index and checked against them (step 10h). The configuration is `english` and the ranking is `ts_rank` with normalization 1, highest first, equal ranks by article id and then passage number. The query is `store.keyword_search`, asked for 10 passages.
3. **Deduplication by passage.** A keyword passage that is already a dense candidate, by `(article_id, passage_no)`, is not added again. Another passage of an article that is already among the dense candidates is added.
4. **The rank in the search of an added passage** is its position in the list of candidates: the number of dense candidates (50) plus its place among the added passages, in keyword order (51, 52, ...). The fused order of `rrf-c60-first-top_k` (spec 015) reads the rank in the search from the position of a candidate. So the run and the run check use this rule without code of their own. The keyword place of a passage does not enter the fused score.
5. **The setting needs a reranking recipe.** The added candidates are placed by the reranker's score. Without a recipe they would only stand after the dense ones. A config with the setting and `reranking.enabled` = `false` is not sound. A config with the setting and `retrieval.method` = `hybrid-rrf-v1` is not sound either, because that method already has a keyword list of its own.
6. **10 passages** is chosen as a starting point, no run.
7. **The decision rule** is that of the experiments started from E (experiment.md, section 5), with the median latency limit of 3.5 seconds the owner set on 2026-12-15 for these experiments.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - A run can add keyword candidates (Priority: P1)

An operator writes `retrieval.keyword_candidates: "fts-top10-v1"` in a config with a reranking recipe. For each question, the run asks the dense search for the recipe's candidates and the keyword search for 10 passages. It adds the keyword passages that are not among the dense ones after them and reranks every candidate. The first k of the recipe's order, with the selection if configured, go to generation. Each entry names every keyword passage, its keyword place, its position among the candidates and whether it was added.

**Independent Test**: `tests/unit/test_keyword_candidates.py` passes.

**Acceptance Scenarios**:

1. **Given** dense candidates hx-001 to hx-004, keyword passages hx-003, hx-006, hx-001, hx-005, and reranker scores 3, 6, 5, 4, 2, 9 (hx-001 to hx-006), **When** k = 3 with the fused rule, **Then** the candidates are hx-001 to hx-004, hx-006, hx-005, and the generation list is hx-002, hx-001, hx-006.
2. **Given** a config without the setting, **When** a question is asked, **Then** no keyword search is made and the entry has no key `keyword_candidates`.
3. **Given** a keyword search that fails, **When** a question is asked, **Then** the question ends as `error` with the reason `the keyword search of the index failed (<error type>)`.

### User Story 2 - The record of such a run passes its check, and a wrong record does not (Priority: P2)

**Independent Test**: `tests/unit/test_making_keyword_candidates.py` passes.

**Acceptance Scenarios**:

1. **Given** a run made with the setting on the example with stand-ins, **When** it is checked, **Then** it passes: differences 21 and 23 allow the recipe's candidates plus the keyword candidates.
2. **Given** that record changed by hand, **When** it is checked, **Then** the check reports each of the following: a missing `keyword_candidates` in `run.json`, an entry without `keyword_candidates`, items not at their positions, keyword places that are not 1 to n, added candidates that are not the last passages in keyword order, more passages that are not added than the recipe's candidates, and a passage retrieved twice.

### User Story 3 - The run (Priority: P3)

With the owner's go-ahead, after the baseline of spec 016 replaced `20261215T142345Z-baseline-k20` in `evals/baseline.json`: the run `exp-keyword-k20`, compared with the baseline run.

### Edge Cases

- Every keyword passage is already a dense candidate: nothing is added; the candidates are those of E.
- A question without a stem (only stop words): the keyword list is empty; nothing is added.
- The baseline in `evals/baseline.json` is still `20261215T142345Z-baseline-k20`: `run make` refuses the run before any spend, because the config differs from it in three parameters (row g of spec 004/008).

## Requirements *(mandatory)*

- **FR-001**: `pipelineconfig.read` MUST accept the optional field `retrieval.keyword_candidates` with the one value `fts-top10-v1` and record it last in `retrieval`. It MUST refuse any other value, the setting without a reranking recipe, and the setting with `retrieval.method` `hybrid-rrf-v1`, each with a reason that names the setting.
- **FR-002**: `keywordcandidates.add(dense, keyword)` MUST return the dense passages followed by the keyword passages that are not among them by `(article_id, passage_no)`, in keyword order. It MUST also return one record item per keyword passage: `article_id`, `passage_no`, `keyword_place` (from 1), `retrieved_position` (from 1) and `added`.
- **FR-003**: With the setting, `pipeline.answer` MUST ask `Settings.keyword` for 10 passages after the search and add them by FR-002. It MUST then rerank all candidates, so that an added passage has the rank of Clarification 4 in the fused order, and apply the selection on the full order, as in E.
- **FR-004**: An entry of a run with the setting MUST have `keyword_candidates`, last, `null` exactly when `retrieved` is `null`. `run.json` MUST record `keyword_candidates` (`keywordcandidates.document()`) and `keyword_side` with the method `fts-top10-v1`. `run make` MUST print the result line `keyword candidates:`.
- **FR-005**: A failed keyword search MUST end the question as `error`, not the run.
- **FR-006**: `evals/configs/exp-keyword-k20.json` MUST be `baseline-004` with its name and `retrieval.keyword_candidates` = `fts-top10-v1`. `specs/019-exp-keyword-candidates/runs.json` MUST hold the run with `"baseline": true`.
- **FR-007**: The run check MUST allow, in differences 21 and 23, the recipe's candidates plus the recorded keyword `count`. It MUST check the keyword candidates of every entry by User Story 2, scenario 2.

## Success Criteria *(mandatory)*

- **SC-001**: The run is complete, passes its check, and spends at most 1.00 US dollar.
- **SC-002**: The verdict of `experiment.md`, section 5, is applied against the baseline run.

This spec states no numeric quality target (Principle X); the decision rule is relative to the baseline run.

## Acceptance Checks *(mandatory)*

- **AC-001** (FR-001 to FR-005, FR-007): `uv run pytest tests/unit/test_keyword_candidates.py tests/unit/test_making_keyword_candidates.py` → exit code 0.
- **AC-002** (FR-006): `jq -S 'del(.name) | del(.retrieval.keyword_candidates)' evals/configs/exp-keyword-k20.json` equals `jq -S 'del(.name)' evals/configs/baseline-004.json`.
- **AC-003** (spends money, once, by label, after the baseline of spec 016 is current): `run make --config evals/configs/exp-keyword-k20.json --set golden-001 --name exp-keyword-k20 --baseline <baseline>` → exit code 0, `changed parameter: retrieval.keyword_candidates, null -> "fts-top10-v1"`.

## Evidence *(mandatory)*

| Decision or number in this spec | Justified by | Compared with |
|---|---|---|
| Adding keyword passages at all | estimate, no run: the depth check `20261130T090238Z-depth` places gold articles in the keyword list that dense top 50 misses (experiment.md, section 1) | the pool of E's run `20261215T174007Z-exp-fused-k20` |
| 10 passages, rank after the dense candidates | chosen as a starting point, no run | none |
| Latency limit 3.5 s | the owner's decision of 2026-12-15 for the experiments started from E | none |
| Budget 1.00 US dollar | the owner's decision of 2026-11-29 on the budget of a run | none |

## Assumptions

- The cost is about that of E's run, 0.13 US dollar: the keyword search and the reranker call no provider, and the context still holds at most 20 passages. Estimate, no run.
- The keyword side is made once per run, as in spec 006's hybrid run, on the GitHub runner's PostgreSQL service of the workflow `acceptance`; nothing in the workflow changes.
