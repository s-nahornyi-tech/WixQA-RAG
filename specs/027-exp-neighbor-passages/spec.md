# Feature Specification: Neighbor passages of the generation list in the context

**Feature Branch**: `027-exp-neighbor-passages`

**Created**: 2026-12-18

**Status**: Approved by the owner on 2026-12-18 (in chat, in Russian: "Готовь #1 и #2 в разных ветках, делай платный прогон", with "Да" for the paid runs). The window, the reference run and the cap of spending wait for the owner's answers to the questions of 2026-12-18; the values below are the recommended ones, each chosen as a starting point, no run. The branch starts from `026-baseline-noselect` (pull request #67), whose config `baseline-006` it changes.

**Input**: The owner's request of 2026-12-18 (idea 1 of the list given in chat): give the generator, around each passage that the search and the reranker placed in the generation list, the passage before it and the passage after it in the same article. The judgings of specs 022 to 024 show that most rejected answers leave out a condition (a period, a plan, a requirement) that the retrieved article states near the passage that was found. Spec 024 passes whole articles (at most 6 passages each) at 2.5 times the cost of a run; this spec passes a window around each found passage, between the passages alone (`baseline-006`) and whole articles.

## Clarifications

### Choices of this spec (each chosen as a starting point, no run)

1. **New values of `context.passages`: `neighbors-1-v1` and `neighbors-2-v1`.** With `neighbors-<w>-v1`, for each passage of the generation list the context holds the passages of the same article whose `passage_no` is at most `w` away from it, read from the index. The generation list, and so every retrieval metric, is unchanged.
2. **Overlapping windows are merged.** The windows of one article that overlap or touch become one span with no passage twice; each span is one block `[i] <url>` with its passages in the order of `passage_no`, joined by a line feed. The blocks are in the order of the first passage of the generation list that each span holds.
3. **The window of the experiment is ±1** (`neighbors-1-v1`), the owner's choice pending (±2 is the alternative). A computation on the recorded generation lists of `20261217T055646Z-baseline-noselect`, which counts `passage_no - w` from 0 but not the end of an article, gives at most 42.4 passages per question on average for ±1 (59 at most) and 60.9 for ±2 (98 at most), against 20 today.
4. **The passages come from the index** (`article_id`, `passage_no` in the store), so the context is made of the texts the index audit checks (Principle I).
5. **The bound of a question** (spec 3, `bounds`) is computed with `(2w + 1) × top_k` passages of the longest passage, so a run never spends above its bound.
6. **One parameter.** The config `exp-neighbor-passages` is `baseline-006` with `context.passages: "neighbors-1-v1"` and its name.
7. **Reference.** The run is compared with the run of the adopted experiment without the selection, `20261217T052126Z-exp-noselect-large` (98 of 200 on *correct*, judging `20261217T053234Z-judge-002-noselect`), the only judged run of the config `baseline-006`; the owner's choice pending. The entry of the run says `"baseline": true`, so `run make` also records the comparison with the current baseline of `evals/baseline.json`.
8. **Budgets.** The run: 1.00 US dollar; it is expected at about 0.28 US dollar (estimate, no run). The judging: 1.00 US dollar (expected about 0.35; estimate, no run).

## User Scenarios & Testing

### User Story 1 - The pipeline can pass neighbor passages (Priority: P1)

An operator writes `context.passages: "neighbors-1-v1"` in a config; a run passes, around each passage of the generation list, the passages next to it in its article. Without the value, nothing changes.

**Acceptance Scenarios**:

1. **Given** a config with `neighbors-1-v1`, **When** a question is asked, **Then** the context holds one block per merged span, each with the article's url and the passages of the span in the order of `passage_no`.
2. **Given** a config with `all-retrieved`, **When** a question is asked, **Then** the context is byte for byte what it is today.
3. **Given** a config with another value, **When** it is read, **Then** it is refused with a reason that names the field.

### User Story 2 - The run is made and judged (Priority: P2)

One run `exp-neighbor-passages` on `golden-001`, then its judging `judge-002-neighbors` with `judge-002`, each after the owner's go-ahead; `experiment.md` records the result against the reference run.

## Requirements

- **FR-001**: `context.passages` MUST accept `all-retrieved`, `neighbors-1-v1` and `neighbors-2-v1`, and refuse any other value with a reason that names the field.
- **FR-002**: With `neighbors-<w>-v1`, the context MUST hold the merged spans of choice 2: for each passage of the generation list, the passages of its article with `passage_no` from `max(0, p - w)` to `p + w` that the index holds; spans of one article that overlap or touch merged; one block per span, `[i] <url>` and the texts in the order of `passage_no` joined by a line feed; blocks in the order of their first passage in the generation list. A passage of the generation list that the read does not return keeps its own text.
- **FR-003**: The generation list, the retrieved list, the reranked list and the sources of a run MUST be what they are with `all-retrieved`; only `context` and what follows from it (answer, tokens, cost) may differ.
- **FR-004**: A failed read of the neighbor passages MUST end the question with the status `error` and a reason; it is never answered from the passages alone.
- **FR-005**: The bound of a question MUST hold for the larger context (choice 5).
- **FR-006**: A config with `all-retrieved` MUST give byte for byte the requests of today.
- **FR-007**: `evals/configs/exp-neighbor-passages.json` equals `baseline-006` but for its name and `context.passages`.
- **FR-008**: The run and the judging are made on GitHub Actions by their labels after the owner's go-ahead, each within 1.00 US dollar. No recorded run or judging, the golden set, the calibration set, `evals/baseline.json` or the dataset changes.

## Acceptance Checks

- **AC-001** (US1, FR-001): config reading of `neighbors-1-v1` and `neighbors-2-v1` accepted, of `neighbors-3-v1` refused naming `context.passages` (unit test)
- **AC-002** (US1, FR-002, FR-003): a question with stand-ins and a reader of the index → the context holds the merged spans in order, and the generation list equals that of the same question with `all-retrieved` (unit test)
- **AC-003** (FR-002): `store.passages_by_number` in a real store returns the texts of the asked `(article_id, passage_no)` pairs that exist and nothing else (integration test, marked `store`)
- **AC-004** (FR-005): the bound of a generation call of `neighbors-<w>-v1` covers `(2w + 1) × top_k` passages (unit test)
- **AC-005** (FR-006): `python -m pytest -m "not real_data and not paid"` → no new failure
- **AC-006** (paid, at most 1.00 US dollar, once): the run of the label `run:exp-neighbor-passages` → complete, passes `run check`, one changed parameter `context.passages`
- **AC-007** (paid, at most 1.00 US dollar, once): the judging `judge-002-neighbors` → `judging complete: yes`, `judge check: passed`

## Decision rule (experiment.md, section 5)

Against the reference run, on a complete run and a complete judging whose TPR and TNR of *correct* reach 0.90: adopted when *correct* over all questions rises by at least 0.01 (2 of 200), *correct* over single-article questions falls by at most 0.01, `no_answer` does not rise by more than 2, and the median latency stays at most 3.5 seconds. Chosen as a starting point, no run. The decision is the owner's.

## Evidence

Unit and integration tests; the records of the run and its judging; the result in `experiment.md`.
