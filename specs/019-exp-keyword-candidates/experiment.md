# Experiment: Keyword candidates added to the dense candidates of the reranker (G)

**Spec**: [`specs/019-exp-keyword-candidates/spec.md`](spec.md)

**Created**: 2026-12-15

**Status**: Planned. No run of this document is made yet.

Experiment G of 2026-12-15, started from the baseline of spec 016 (`baseline-004`, which is experiment E). Sections 1 to 6 are written before the run and are not changed after it except by an amendment that the owner approves. Sections 7 and 8 are written after the run.

## 1. Hypothesis

Dense search misses some gold articles that keyword search ranks near the top, mostly articles that share the question's exact words: product names, menu labels. If the first 10 keyword passages join the 50 dense candidates, the reranker can score them. The fused order and the article selection can then pass them to generation.

**Estimate from recorded data, no run.** The depth check `20261130T090238Z-depth` records, for each gold article of `golden-001`, its best place among the dense passages and among the keyword passages of spec 006's keyword side (same index `wixqa-001`, same configuration `english`, same ranking), up to place 200. Its dense places agree with the candidates of E's run `20261215T174007Z-exp-fused-k20`: for all 245 gold articles, "dense place ≤ 50" holds exactly when the article is in E's retrieved list.

| | Multi-article (41 questions, 86 gold articles) | Single-article (159) |
|---|---|---|
| Gold articles in keyword top 10 and not in dense top 50 | 1: `expertwritten-067`, dense 190, keyword 2 | 2: `expertwritten-102`, dense > 200, keyword 7; `simulated-037`, dense 58, keyword 3 |
| Questions with every gold article in the pool, E | 33 | 153 |
| The same with keyword top 10 added | 33 (`-067` still misses its second article: dense 97, keyword 23) | 155 |

The three examples of the earlier analysis: `expertwritten-067` (keyword 2, dense 190) gains one gold article in the pool. `expertwritten-104` (keyword 9, dense 40) is already in the pool by dense search. `expertwritten-103` (keyword 15, dense 31) is outside the keyword top 10 and already in the pool. With the keyword top 50 in place of 10, `-067`'s second article (keyword 23) would join as well, and `-067` would have every gold article in the pool: 34 of 41.

**What follows for the rule.** Of the 12 multi-article questions that E misses, a pool change alone can complete none. One more question, `expertwritten-104`, could still be completed: its missing article (dense 40, keyword 9) is already in the pool, and the change helps only if its keyword passage is another passage than the dense one and the reranker places it in the top 20. The depth check records places by article, not by passage, so this is unknown. At most, multi-article `share_all_found` rises by 1/41 = 0.024 (only through `-104`), and single-article by 2/159 = 0.013 (`-102`, `simulated-037`), and only if the reranker then places those passages in the top 20. An added passage starts with rank 51 to 60 in the search, so its fused score is low unless the reranker ranks it near the top. Added passages can also push a gold article out of the top 20 of any question. Whether the reranker places them in the top 20 is unknown without their scores: **estimate, no run**. The most likely verdict is "not adopted" (no multi-article gain of 0.01).

What would refute the hypothesis: the run does not raise multi-article `share_all_found` of the generation list by at least 0.01 over the baseline run, or lowers single-article by more than 0.01.

## 2. The change

| Parameter (dotted path in `config` of `run.json`) | Baseline run | This run `exp-keyword-k20` |
|---|---|---|
| `retrieval.keyword_candidates` | absent | `"fts-top10-v1"` |

The config `evals/configs/exp-keyword-k20.json` is `baseline-004` with its name and this setting.

### The rule `fts-top10-v1`

1. The dense search gives the 50 candidates of the recipe `ce-minilm-l6-int8-rrf-n50`, as in E.
2. The keyword search of spec 006 gives the first 10 passages of the question: PostgreSQL full-text search, configuration `english`, `ts_rank` with normalization 1, highest first, ties by article id and passage number.
3. Each keyword passage that is not a dense candidate, by `(article_id, passage_no)`, is added after the 50, in keyword order. At most 60 candidates.
4. The reranker scores every candidate. The fused order of `rrf-c60-first-top_k` gives an added passage the rank in the search of its position, 51 to 60 (spec.md, Clarification 4).
5. The selection `articles-v1` is made on the full fused order; the first 20 go to generation, as in E.

### What the record holds

- `run.json`: `keyword_candidates` (name, count 10, configuration, ranking, deduplication, the place of the added passages and their rank in the search), and `keyword_side` with the method `fts-top10-v1`.
- Each entry: `keyword_candidates`, every keyword passage with its keyword place, its position among the candidates (`retrieved_position`, from 1) and `added`. The candidates that came only from the keyword search are the items with `added: true`. They are the last items of `retrieved`.

### Everything else that the change touches

- **Latency.** Each question adds one keyword query and the scoring of up to 10 more pairs. Spec 006's hybrid run (dense 50 + keyword 50) had a median latency 0.38 s above its baseline. The int8 reranker took about 30 ms per pair on the runner (E's recipe alone: +1.43 s for 50 pairs). This suggests +0.2 to +0.7 s over E's 2.28 s median, under the 3.5 s of the rule. Estimate, no run.
- **Cost.** The keyword search and the reranker call no provider. The context still holds at most 20 passages: about E's 0.133 US dollar. Estimate, no run.

## 3. Baseline

The run is compared with the current baseline of `evals/baseline.json` when it is made: the run of `baseline-004` (`run:baseline-fused`, spec 016), which the owner is expected to accept on 2026-12-16. It is not recorded yet. Until it is current, `run make` refuses this run before any spend: the config would differ from `baseline-003` in three parameters.

For reference, E's run `20261215T174007Z-exp-fused-k20` (the same config as `baseline-004`, under another name): multi-article `share_all_found` 0.707 (29 of 41), single-article 0.925 (147 of 159), median latency 2.28 s, cost 0.133 US dollar, 24 "I don't know".

## 4. What is measured

- **The verdict rests on** the run `exp-keyword-k20` against the baseline run. The numbers are `share_all_found` of the generation list for the multi-article and the single-article questions and the median latency over all questions, from `run report`, plus `run compare` against the baseline run (gained and lost questions).
- **Reported next to it, not decided on:** how many candidates were added per question (from `keyword_candidates`). Also how many added passages reached generation, the questions of section 1, `all_found` of the retrieved list, status counts, cost and the 95th percentile of latency.
- **Not measured:** answer quality (no judging is asked).

## 5. Decision rule

Chosen as a starting point, no run; the latency limit is the owner's decision of 2026-12-15 for the experiments started from E. The rule is applied only to a complete run that passes its check. The change is **adopted** when all hold, against the baseline run:

1. multi-article `share_all_found` of the generation list rises by at least 0.01;
2. single-article `share_all_found` of the generation list falls by at most 0.01;
3. the median latency over all questions is at most 3.5 seconds.

Otherwise it is **not adopted**. The cost is reported next to the verdict and is not part of the rule. The decision is the owner's; the rule gives a verdict.

## 6. Runs

| Run | Identifier | Config | Status |
|---|---|---|---|
| Baseline | `20261215T223438Z-baseline-fused` | `baseline-004` | Complete, passes its check; accepted 2026-12-16 (spec 016) |
| G | `20261216T060452Z-exp-keyword-k20` | `exp-keyword-k20` | Complete, passes its check (workflow run 49731601362) |

Every attempt, also one that failed or stopped at its budget, is listed here with its outcome.

## 7. Result

From `run report` and `run compare --first 20261215T223438Z-baseline-fused --second 20261216T060452Z-exp-keyword-k20` (`share_all_found` of the generation list):

| | Baseline | G | Change |
|---|---|---|---|
| Multi-article | 0.707 (29 of 41) | 0.707 (29 of 41) | 0.000 |
| Single-article | 0.925 (147 of 159) | 0.918 (146 of 159) | -0.006 |
| Median latency, all | 2.45 s | 2.54 s | +0.09 s |
| 95th percentile latency | 4.64 s | 3.54 s | |
| Cost | 0.133 USD | 0.134 USD | |
| "I don't know" | 24 | 21 | -3 |

Gained 1 (`wixqa_simulated-037`), lost 2 (`wixqa_expertwritten-112`, `wixqa_simulated-074`). The keyword search added 5 passages per question on average (at most 10). Verdict of the rule: **not adopted** (condition 1 fails: multi-article does not rise).

## 8. Decision

Not adopted, by the owner on 2026-12-16. The run is kept in the results table as a change that was not adopted; the baseline stays `20261215T223438Z-baseline-fused`.

## Amendments

None.
