# Feature Specification: The decomposition of the question into search queries

**Feature Branch**: `017-exp-query-decomposition`

**Created**: 2026-12-15

**Status**: Requested by the owner on 2026-12-15 as experiment H, built on the new baseline `baseline-004` (experiment E, `specs/016-baseline-fused`). No run of this spec is made yet.

**Input**: Experiment H of 2026-12-15. A new optional setting `retrieval.queries`: before the search, one call to the generation model of the config (`gpt-6-luna`, the same provider, key and prices, reasoning effort `none`) rewrites the user's question into 1 to 3 short search queries, returned as strict JSON; a simple question stays one query. Each query is embedded and searched for the candidates (50, as in E); the per-query lists are merged into one list of candidates; the rest is E: the fused int8 reranker scores the candidates against the original question, the article selection, the first 20 to generation. The call counts toward cost and latency and is recorded.

## Clarifications

### Choices of this spec

1. **One written value**, `decompose-luna-v1`: a fixed, named recipe (plan.md, "The recipe `decompose-luna-v1`"). Absent, a question is handled exactly as today. The recipe is written only with the method `dense` and with `limits.max_calls` of 3 or more.
2. **The call.** One call to the generation model of the config with the fixed instructions of the recipe and the question as published as its message, with the config's reasoning effort, output limit and service tier. Its time limit is 15 seconds within the time left of the question. It is made once and never tried again.
3. **The reply** is read strictly: a JSON object with the one key `queries`, a list of 1 to 3 texts that are not empty, at most 1,000 bytes together; one code fence around it is allowed; a query given twice is kept once. The instructions ask for the question itself, unchanged, as the one query of a question about one thing.
4. **A failure falls back** to the question itself as the one query, so the question is searched as by E and goes on; the reason is recorded. A reply that cannot be read, a reply cut off at the output limit, a temporary failure, a failure for good and a call that runs out of its own 15 seconds all fall back. A failure about the run (key, quota) stops the run, as for every call. A question whose own time limit passes during the call ends as `timeout`.
5. **The queries are searched, not the question.** When the reply has queries, the question itself is not searched besides them (the instructions keep a simple question as its one query).
6. **One embedding call** carries all queries of a reply (the Embeddings endpoint takes a list); one query is embedded as the question is today. So a question makes three model calls when nothing fails: the decomposition, the embedding, the generation; with `limits.max_calls` = 4, as in `baseline-004`, one further attempt of the embedding or the generation remains. `limits.max_calls` is not changed.
7. **The merge** of the per-query lists: Reciprocal Rank Fusion with c = 60 over the dense rank of each list, one item per passage (article and passage number); ties by the best rank, then by the earlier query; the first N of the merged list, N = the candidates of the reranker (50 in `baseline-004`). One list stays as it is. c = 60 is the constant of spec 006 and spec 015, chosen as a starting point, no run.
8. **The reranker and the generation keep the original question**: the reranker scores each candidate against the question as published, and the message to the generation model holds it.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - A config can decompose the question (Priority: P1)

A config with `retrieval.queries` = `decompose-luna-v1` makes the decomposition call before the embedding, searches each query, merges the lists and goes on with the merged list as its candidates.

**Independent Test**: `tests/unit/test_queries.py`, `tests/unit/test_pipelineconfig_queries.py`, `tests/unit/test_pipeline_queries.py`, `tests/unit/test_embed_all.py` pass.

**Acceptance Scenarios**:

1. **Given** a reply with the queries `connect a domain` and `create a mailbox`, **When** the question is answered, **Then** the two are embedded in one call, each is searched, the retrieved list is their merged list, and the entry records the queries with the tokens of the call.
2. **Given** a reply that is not JSON, or a failed call, **When** the question is answered, **Then** the question itself is searched, the question is answered, and the entry records the fallback and its reason.

### User Story 2 - The run records and checks the decomposition (Priority: P2)

`run.json` records the recipe with the totals of the run; each entry records its queries and the cost of its decomposition; the run check (difference 24) restores the merged order from the recorded places.

### User Story 3 - The run (Priority: P3)

With the owner's go-ahead: the run `exp-decompose-k20` (baseline `baseline-004` + the setting), compared with the baseline run.

### Edge Cases

- The decomposition answers late: the question's time keeps running; the 15 seconds of the call bound it.
- Three queries whose lists share no passage: the merged list interleaves them, 1/61 each at rank 1, by the order of the queries.
- A query whose list is shorter than N: its places stop where its list stops.
- The baseline run's question fails in E as well: the decomposition does not change that.

## Requirements *(mandatory)*

- **FR-001**: `pipelineconfig.read` MUST accept `retrieval.queries` = `"decompose-luna-v1"`, recorded last in `retrieval`, and refuse every other value, the setting with the method `hybrid-rrf-v1`, and the setting with `limits.max_calls` below 3; absent, the config is read byte for byte as before.
- **FR-002**: With the setting, the first model call of a question MUST be the decomposition of Clarifications 2 and 3.
- **FR-003**: The queries MUST be embedded in one call (`embed_all`); one query by `embed`.
- **FR-004**: Each query MUST be searched for the candidates; the lists merged as in Clarification 7; each item of `retrieved` records `query_places`.
- **FR-005**: The reranker MUST score against the question as published; the message to the generation model holds it.
- **FR-006**: The decomposition MUST count: its call is one of `model_calls`, its tokens are in `tokens`, its cost in `cost_usd`, its time in the latency. An entry has `queries`, last: the queries, `decomposed`, `fallback`, the tokens and the cost of the call (`null` before the decomposition ended). `run.json` has `queries`: the recipe and the totals of the run (`decomposed`, `fallbacks`, tokens, cost).
- **FR-007**: A failure of the call MUST fall back as in Clarification 4.
- **FR-008**: The bound of an embedding call MUST cover 1,000 bytes of queries; every call to the generation model MUST be counted at the larger of the bounds of a generation call and of a decomposition call; `run make` prints `queries:` and `bound of a decomposition call:`.
- **FR-009**: An experiment run with the setting MUST name `retrieval.queries`, `null` -> `"decompose-luna-v1"`, as its one change.
- **FR-010**: The run check MUST report (difference 24) a record without `queries`, totals that are not the sums of the entries, an entry with a retrieved list and no `queries`, `queries` not of its form, a cost that its tokens do not give, more retrieved items than the candidates, `query_places` not of the number of queries, a place of a query twice, and a retrieved list out of its merged order.
- **FR-011**: `evals/configs/exp-decompose-k20.json` MUST be `baseline-004` with its name and `retrieval.queries` = `"decompose-luna-v1"`.
- **FR-012**: `specs/017-exp-query-decomposition/runs.json` MUST hold the run `exp-decompose-k20` with `"baseline": true`; the run is made by the label `run:exp-decompose-k20` after the owner's go-ahead, budget 1.00 US dollar.

## Success Criteria *(mandatory)*

- **SC-001**: The run is complete, passes its check, and spends at most 1.00 US dollar.
- **SC-002**: The verdict of `experiment.md`, section 5, is applied against the baseline run.

This spec states no numeric quality target (Principle X); the decision rule is relative to the baseline run.

## Acceptance Checks *(mandatory)*

- **AC-001** (FR-001, FR-011): the command of `tests/acceptance/_s17_checks.py`, `AC_001`: `exp-decompose-k20` is `baseline-004` with its name and the setting, and `pipelineconfig.read` reads it → exit code 0.
- **AC-002** (FR-012): `LABEL=run:exp-decompose-k20 BRANCH=017-exp-query-decomposition bash .github/scripts/read-run-request.sh` → the config, the name and the baseline of `evals/baseline.json`.
- **AC-003** (FR-001 to FR-010): `uv run pytest tests/unit/test_queries.py tests/unit/test_pipelineconfig_queries.py tests/unit/test_pipeline_queries.py tests/unit/test_embed_all.py tests/unit/test_making_queries.py` → exit code 0.
- **AC-004** (FR-012; spends money, once, by label): `run make --config evals/configs/exp-decompose-k20.json --set golden-001 --name exp-decompose-k20 --baseline <baseline>` → exit code 0, `changed parameter: retrieval.queries, null -> "decompose-luna-v1"`.

## Evidence *(mandatory)*

| Decision or number in this spec | Justified by | Compared with |
|---|---|---|
| Decomposing the question | the owner's request of 2026-12-15 (experiment H); PROJECT.md lists "query decomposition with a call limit" as a candidate for multi-article questions | none |
| 1 to 3 queries, 1,000 bytes, 15 seconds, c = 60, N = 50 | chosen as a starting point, no run; c and N as in specs 006 and 015 | none |
| `limits.max_calls` unchanged at 4 | three calls when nothing fails (Clarification 6) | `baseline-004` |
| Budget 1.00 US dollar per run | the owner's decision of 2026-11-29 on the budget of a run | none |

## Assumptions

- The cost of the run is that of the baseline run and about 0.01 to 0.02 US dollar more; the latency about 0.6 to 1.2 seconds more in median. Estimates, no run (experiment.md, section 2).
