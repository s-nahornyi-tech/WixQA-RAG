# Feature Specification: Whole articles of the selected passages in the context

**Feature Branch**: `024-exp-whole-articles`

**Created**: 2026-12-17

**Status**: Draft, waiting for the owner's approval. Nothing of FR-001 to FR-008 is made before it; the paid run and its judging need the owner's go-ahead. The branch starts from `022-judge-correct-j-vs-k20`, whose `judge-002` the judging uses.

**Input**: The owner's request of 2026-12-17 (technique 1 of the list given in chat, "small-to-big"): give the generator more of the articles that the search found. The judgings of spec 022 show that 19 of the 22 questions that J (`20261216T125736Z-baseline-large`) lost on *correct* against k20 have every gold article in J's generation list, and the judge's reasons name conditions that the answer left out. J passes one passage per article (selection `articles-v1`, spec 014); an article of the corpus is split into passages of at most 2,000 characters (`line-pack-v1`), so a condition in a later passage of an article never reaches generation. Spec 023 measures the plain removal of the selection; this spec keeps the selection of articles and passes each selected article whole.

## Clarifications

### Choices of this spec (each chosen as a starting point, no run)

1. **A new value of `context.passages`, `articles-whole-v1`.** Today the field has one value, `all-retrieved`. With `articles-whole-v1`, the context holds, for each article of the generation list in its order, every passage of that article from the index in the order of `passage_no`, under the article's url, as one block. The generation list, and so every retrieval metric, is unchanged.
2. **A cap of 6 passages per article** (12,000 characters at most), the first 6 by `passage_no`, so that one long article cannot fill the context. Chosen as a starting point, no run; the plan reports how many articles of the corpus have more than 6 passages.
3. **The passages come from the index** (`article_id`, `passage_no` in the store), not from the corpus file, so the context is made of the same texts the index audit checks (Principle I).
4. **The bound of a question** (spec 3, `bounds`) is computed with 6 × top_k passages of the longest passage instead of top_k, so a run never spends above its bound.
5. **One parameter.** The config `exp-whole-articles` is `baseline-005` with `context.passages: "articles-whole-v1"` and its name.
6. **Budgets.** The run: 1.00 US dollar. The context grows to about 20 articles × 1.9 passages (11,656 passages over 6,221 articles in `wixqa-003`), about 2 times J's, so the run is expected at about 0.25 to 0.30 US dollar (estimate, no run). The judging: 1.00 US dollar (expected about 0.35; estimate, no run).

## User Scenarios & Testing

### User Story 1 - The pipeline can pass whole articles (Priority: P1)

An operator writes `context.passages: "articles-whole-v1"` in a config; a run passes, for each article of the generation list, its passages in order, at most 6. Without the value, nothing changes.

**Acceptance Scenarios**:

1. **Given** a config with the value, **When** a question is asked, **Then** the context holds one block per article of the generation list, in the list's order, each with the article's url and its first passages by `passage_no`, at most 6, joined by a line feed.
2. **Given** a config with `all-retrieved`, **When** a question is asked, **Then** the context is byte for byte what it is today.
3. **Given** a config with another value, **When** it is read, **Then** it is refused with a reason that names the field.

### User Story 2 - The run is made and judged (Priority: P2)

One run `exp-whole-articles` on `golden-001` against the baseline, then its judging `judge-002-whole` with `judge-002`, each after the owner's go-ahead; `experiment.md` records the result against J's judging.

## Requirements

- **FR-001**: `context.passages` MUST accept `all-retrieved` and `articles-whole-v1`, and refuse any other value with a reason that names the field.
- **FR-002**: With `articles-whole-v1`, the context MUST hold one block per distinct article of the generation list, in the order of the list: the line `[i] <url>` and the texts of the article's passages with the lowest `passage_no`, at most 6, in that order, joined by a line feed.
- **FR-003**: The generation list, the retrieved list and the entry fields of a run MUST be what they are with `all-retrieved`; only `context` and what follows from it (answer, tokens, cost) may differ.
- **FR-004**: The bound of a question MUST hold for the larger context (choice 4), and `run make` MUST record the value in `run.json` as part of the config.
- **FR-005**: A config without `articles-whole-v1` MUST give byte for byte the requests of today (checked on the example with stand-ins).
- **FR-006**: `evals/configs/exp-whole-articles.json` equals `baseline-005` but for its name and `context.passages`.
- **FR-007**: The run `exp-whole-articles` and the judging `judge-002-whole` are made on GitHub Actions by their labels after the owner's go-ahead, each within 1.00 US dollar.
- **FR-008**: `experiment.md` gives *correct* against J in the three breakdowns, gained and lost with an exact sign test, `no_answer`, TPR and TNR with the calibration note, the size of the context, cost and latency. No recorded run or judging, the golden set, the calibration set, `evals/baseline.json` or the dataset changes.

## Acceptance Checks

- **AC-001** (US1, FR-001): config reading of `articles-whole-v1` accepted, of `articles-whole-v2` refused naming `context.passages` (unit test)
- **AC-002** (US1, FR-002, FR-003): a run on the example with stand-ins and an example index whose article has 8 passages → its context block holds passages 0 to 5 in order, and its generation list equals that of the same run with `all-retrieved`
- **AC-003** (FR-005): `python -m pytest -m "not real_data and not paid"` → exit code 0, including the existing tests of the requests with stand-ins
- **AC-004** (FR-004): the bound of a question with `articles-whole-v1` is at least the cost of a request whose context holds 6 × top_k longest passages (unit test)
- **AC-005** (paid, at most 1.00 US dollar, once): the run of the label `run:exp-whole-articles` → complete, passes `run check`, one changed parameter `context.passages`
- **AC-006** (paid, at most 1.00 US dollar, once): the judging `judge-002-whole` → `judging complete: yes`, `judge check: passed`

## Decision rule (experiment.md, section 5)

Against J, on a complete run and a complete judging whose TPR and TNR of *correct* reach 0.90: adopted when *correct* over all questions rises by at least 0.01 (2 of 200), *correct* over single-article questions falls by at most 0.01, and the median latency stays at most 3.5 seconds. Chosen as a starting point, no run. The decision is the owner's.

## Evidence

Unit and acceptance tests; the records of the run and its judging; the result in `experiment.md`.
