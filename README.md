# WixQA-RAG

Which changes make a support assistant answer better? This is an open, reproducible study on the [WixQA](https://huggingface.co/datasets/Wix/WixQA) support dataset. Every design decision is backed by a measurement that anyone can re-run.

## Status

| Stage | State |
|---|---|
| Dataset and search index | Done: 6,221 help articles, 11,656 passages, audit passed |
| Question sets | Done: a golden set of 200 questions, plus held-out sets |
| End-to-end pipeline | Done: the baseline run was accepted on 30 Nov 2026 |
| Single-change experiments | Done: 4 measured, 1 adopted |
| Combined run | Done: not adopted |
| Answer-quality judge | Calibrated and applied to the baseline; correctness not reported yet |
| Held-out sets | Not run yet |

Settings are chosen on the golden set only. The held-out sets are used rarely, at milestones the owner names, and never to choose a setting.

### Key findings

- **More passages helped.** Giving the answer model 10 passages instead of 5 raised the share of questions with every needed article found from 59.0% to 70.5%. 23 questions gained, none lost.
- **Three changes did not help.** Adding article titles to passages, hybrid search and a reranker each scored below the baseline.
- **Combining everything did not beat 10 passages.** All four changes together reached 68.5%, at about 15% more cost and about 2.5 times the latency.
- **Measurements are stable.** Re-running the baseline gave the same search results.

For the full record (every run, judge calibration, statistical tests), see the [study log](docs/study-log.md). To reproduce any number, see [Setting up](#setting-up).

<!-- results:start -->
## Results

![every gold article found, best change](https://img.shields.io/badge/best_change-90.0%25-blue) ![cost of the best change](https://img.shields.io/badge/cost%2C_best_change-%240.135-green) ![golden set](https://img.shields.io/badge/golden_set-200_questions-lightgrey)

**Best single change:** Large embedding model moved the share of questions with every gold article found from 88.0% to 90.0%: 6 questions gained, 2 lost, for $0.003 more per run.

### Retrieval: baselines and changes

```mermaid
---
config:
  xyChart:
    showDataLabel: true
---
xychart-beta horizontal
    title "Questions with every gold article found, % (golden-001, 200 questions)"
    x-axis ["Former baseline (5 passages)", "10 passages", "Title in passage", "Hybrid search", "Reranker", "All four combined", "Former baseline (10 passages)", "20 passages (ARGO)", "Former baseline (20 passages)", "Article selection", "Fused int8 reranker", "Article selection + fused int8 reranker", "Former baseline (selection + fused reranker)", "Large embedding model", "Former baseline (large embedding model)", "No article selection", "Baseline (no article selection)", "30 passages", "40 passages"]
    y-axis "%" 0 --> 100
    bar [59.0, 70.5, 57.5, 53.0, 55.0, 68.5, 70.5, 79.0, 79.0, 85.0, 81.5, 88.0, 88.0, 90.0, 90.0, 86.0, 86.0, 91.5, 94.0]
```

Each change alters **one** setting of the baseline it names and is compared with it; the combination row alters all four changes together. The row of the baseline compares it with the former baseline that it replaced and carries no decision; each change and the combination stay compared with the baseline that they name.

| Run | What changed | Compared with | Every gold article found | Δ vs compared run | Share of gold articles found | Questions gained / lost | Decision |
| --- | --- | --- | ---: | ---: | ---: | ---: | --- |
| [Former baseline (5 passages)](evals/runs/20261129T223523Z-baseline/) | none: dense search, 5 passages | — | 59.0% | — | 63.2% | — | — |
| [Former baseline, repeated](evals/runs/20261130T003933Z-baseline-repeat/) | none: the former baseline's config run again | [Former baseline (5 passages)](evals/runs/20261129T223523Z-baseline/) | 59.0% | +0.0 pp | 63.2% | 0 / 0 | — |
| [10 passages](evals/runs/20261130T004700Z-exp-k10/) | 10 passages instead of 5 | [Former baseline (5 passages)](evals/runs/20261129T223523Z-baseline/) | 70.5% | +11.5 pp | 75.2% | 23 / 0 | [✅ adopted](specs/004-exp-more-passages/experiment.md) |
| [Title in passage](evals/runs/20261130T085525Z-exp-title/) | article title at the start of each passage | [Former baseline (5 passages)](evals/runs/20261129T223523Z-baseline/) | 57.5% | -1.5 pp | 64.0% | 6 / 9 | [❌ not adopted](specs/005-exp-title-in-passage/experiment.md) |
| [Hybrid search](evals/runs/20261130T093313Z-exp-hybrid/) | dense + full-text search, fused with RRF | [Former baseline (5 passages)](evals/runs/20261129T223523Z-baseline/) | 53.0% | -6.0 pp | 58.5% | 12 / 24 | [❌ not adopted](specs/006-exp-hybrid-search/experiment.md) |
| [Reranker](evals/runs/20261130T080441Z-exp-rerank-n50/) | cross-encoder reranker over 50 candidates | [Former baseline (5 passages)](evals/runs/20261129T223523Z-baseline/) | 55.0% | -4.0 pp | 60.3% | 18 / 26 | [❌ not adopted](specs/007-exp-reranker/experiment.md) |
| [All four combined](evals/runs/20261130T162118Z-exp-combination/) | the four changes together | [Former baseline (5 passages)](evals/runs/20261129T223523Z-baseline/) | 68.5% | +9.5 pp | 74.3% | 30 / 11 | [❌ not adopted](specs/008-exp-combination/experiment.md) |
| [Former baseline (10 passages)](evals/runs/20261203T154719Z-baseline-k10/) | the former baseline's config with 10 passages, adopted on 2026-11-30 | [Former baseline (5 passages)](evals/runs/20261129T223523Z-baseline/) | 70.5% | +11.5 pp | 75.2% | 23 / 0 | — |
| [20 passages (ARGO)](evals/runs/20261215T113636Z-argo-retrieval-top-k-20/) | 20 passages instead of 10, run by an ARGO session | [Former baseline (10 passages)](evals/runs/20261203T154719Z-baseline-k10/) | 79.0% | +8.5 pp | 81.6% | 17 / 0 | [✅ adopted](specs/013-baseline-k20/spec.md) |
| [Former baseline (20 passages)](evals/runs/20261215T142345Z-baseline-k20/) | the config of the baseline of 2026-12-03 (baseline-002) with 20 passages, adopted on 2026-12-15 | [Former baseline (10 passages)](evals/runs/20261203T154719Z-baseline-k10/) | 79.0% | +8.5 pp | 81.6% | 17 / 0 | — |
| [Article selection](evals/runs/20261215T171657Z-exp-select-k20/) | 50 candidates; feature-request articles left out, one passage per article, first 20 to generation | [Former baseline (20 passages)](evals/runs/20261215T142345Z-baseline-k20/) | 85.0% | +6.0 pp | 87.4% | 12 / 0 | [✅ adopted](specs/014-exp-article-selection/experiment.md) |
| [Fused int8 reranker](evals/runs/20261215T171658Z-exp-rrf-int8-k20/) | int8 cross-encoder over 50 candidates, its order fused with the search order by RRF, first 20 to generation | [Former baseline (20 passages)](evals/runs/20261215T142345Z-baseline-k20/) | 81.5% | +2.5 pp | 84.5% | 8 / 3 | [❌ not adopted](specs/015-exp-fused-rerank/experiment.md) |
| [Article selection + fused int8 reranker](evals/runs/20261215T174007Z-exp-fused-k20/) | the two changes together: the fused order of search and reranker, then the article selection | [Former baseline (20 passages)](evals/runs/20261215T142345Z-baseline-k20/) | 88.0% | +9.0 pp | 90.1% | 18 / 0 | [✅ adopted](specs/015-exp-fused-rerank/experiment.md) |
| [Former baseline (selection + fused reranker)](evals/runs/20261215T223438Z-baseline-fused/) | the config of the adopted combination exp-fused-k20 (baseline-004), adopted on 2026-12-16 | [Former baseline (20 passages)](evals/runs/20261215T142345Z-baseline-k20/) | 88.0% | +9.0 pp | 90.1% | 18 / 0 | — |
| [Large embedding model](evals/runs/20261216T093041Z-exp-large-k20/) | text-embedding-3-large at 3072 dimensions in place of text-embedding-3-small, with its index wixqa-003 | [Former baseline (selection + fused reranker)](evals/runs/20261215T223438Z-baseline-fused/) | 90.0% | +2.0 pp | 93.1% | 6 / 2 | [✅ adopted](specs/018-exp-embedding-large/experiment.md) |
| [Former baseline (large embedding model)](evals/runs/20261216T125736Z-baseline-large/) | the config of the adopted change exp-large-k20 (baseline-005), adopted on 2026-12-16 | [Former baseline (selection + fused reranker)](evals/runs/20261215T223438Z-baseline-fused/) | 90.0% | +2.0 pp | 93.1% | 6 / 2 | — |
| [No article selection](evals/runs/20261217T052126Z-exp-noselect-large/) | retrieval.selection articles-v1 removed: the first 20 reranked passages reach generation, several per article | [Former baseline (large embedding model)](evals/runs/20261216T125736Z-baseline-large/) | 86.0% | -4.0 pp | 89.0% | 1 / 9 | [✅ adopted](specs/023-exp-no-selection/experiment.md) |
| [Baseline (no article selection)](evals/runs/20261217T055646Z-baseline-noselect/) | the config of the adopted change exp-noselect-large (baseline-006) | [Former baseline (large embedding model)](evals/runs/20261216T125736Z-baseline-large/) | 86.0% | -4.0 pp | 89.0% | 1 / 9 | — |
| [30 passages](evals/runs/20261218T060835Z-exp-passages-k30/) | 30 passages of the reranked order instead of 20 | [Baseline (no article selection)](evals/runs/20261217T055646Z-baseline-noselect/) | 91.5% | +5.5 pp | 94.5% | 11 / 0 | [❌ not adopted](specs/028-exp-more-passages/experiment.md) |
| [40 passages](evals/runs/20261218T064925Z-exp-passages-k40/) | 40 passages of the reranked order instead of 20 | [Baseline (no article selection)](evals/runs/20261217T055646Z-baseline-noselect/) | 94.0% | +8.0 pp | 95.8% | 16 / 0 | [❌ not adopted](specs/028-exp-more-passages/experiment.md) |

### Single-article vs multi-article questions

| Run | Single-article: article found | Multi-article: share of gold articles found | Multi-article: every gold article found |
| --- | ---: | ---: | ---: |
| [Former baseline (5 passages)](evals/runs/20261129T223523Z-baseline/) | 66.0% | 52.0% | 31.7% |
| [Former baseline, repeated](evals/runs/20261130T003933Z-baseline-repeat/) | 66.0% | 52.0% | 31.7% |
| [10 passages](evals/runs/20261130T004700Z-exp-k10/) | 78.6% | 62.2% | 39.0% |
| [Title in passage](evals/runs/20261130T085525Z-exp-title/) | 67.9% | 48.8% | 17.1% |
| [Hybrid search](evals/runs/20261130T093313Z-exp-hybrid/) | 61.0% | 48.8% | 22.0% |
| [Reranker](evals/runs/20261130T080441Z-exp-rerank-n50/) | 62.3% | 52.8% | 26.8% |
| [All four combined](evals/runs/20261130T162118Z-exp-combination/) | 76.7% | 65.0% | 36.6% |
| [Former baseline (10 passages)](evals/runs/20261203T154719Z-baseline-k10/) | 78.6% | 62.2% | 39.0% |
| [20 passages (ARGO)](evals/runs/20261215T113636Z-argo-retrieval-top-k-20/) | 83.0% | 76.0% | 63.4% |
| [Former baseline (20 passages)](evals/runs/20261215T142345Z-baseline-k20/) | 83.0% | 76.0% | 63.4% |
| [Article selection](evals/runs/20261215T171657Z-exp-select-k20/) | 89.3% | 80.1% | 68.3% |
| [Fused int8 reranker](evals/runs/20261215T171658Z-exp-rrf-int8-k20/) | 86.2% | 78.0% | 63.4% |
| [Article selection + fused int8 reranker](evals/runs/20261215T174007Z-exp-fused-k20/) | 92.5% | 80.9% | 70.7% |
| [Former baseline (selection + fused reranker)](evals/runs/20261215T223438Z-baseline-fused/) | 92.5% | 80.9% | 70.7% |
| [Large embedding model](evals/runs/20261216T093041Z-exp-large-k20/) | 95.0% | 85.8% | 70.7% |
| [Former baseline (large embedding model)](evals/runs/20261216T125736Z-baseline-large/) | 95.0% | 85.8% | 70.7% |
| [No article selection](evals/runs/20261217T052126Z-exp-noselect-large/) | 90.6% | 82.9% | 68.3% |
| [Baseline (no article selection)](evals/runs/20261217T055646Z-baseline-noselect/) | 90.6% | 82.9% | 68.3% |
| [30 passages](evals/runs/20261218T060835Z-exp-passages-k30/) | 96.2% | 87.8% | 73.2% |
| [40 passages](evals/runs/20261218T064925Z-exp-passages-k40/) | 96.9% | 91.9% | 82.9% |

### Cost and latency

| Run | Cost per run (200 questions) | Cost per question | Median latency | p95 |
| --- | ---: | ---: | ---: | ---: |
| [Former baseline (5 passages)](evals/runs/20261129T223523Z-baseline/) | $0.0368 | $0.00018 | 1.44 s | 2.05 s |
| [Former baseline, repeated](evals/runs/20261130T003933Z-baseline-repeat/) | $0.0371 | $0.00019 | 1.68 s | 2.47 s |
| [10 passages](evals/runs/20261130T004700Z-exp-k10/) | $0.0653 | $0.00033 | 1.59 s | 2.26 s |
| [Title in passage](evals/runs/20261130T085525Z-exp-title/) | $0.0386 | $0.00019 | 1.64 s | 2.71 s |
| [Hybrid search](evals/runs/20261130T093313Z-exp-hybrid/) | $0.0367 | $0.00018 | 1.83 s | 2.66 s |
| [Reranker](evals/runs/20261130T080441Z-exp-rerank-n50/) | $0.0408 | $0.00020 | 2.95 s | 3.96 s |
| [All four combined](evals/runs/20261130T162118Z-exp-combination/) | $0.0752 | $0.00038 | 4.07 s | 9.51 s |
| [Former baseline (10 passages)](evals/runs/20261203T154719Z-baseline-k10/) | $0.0650 | $0.00032 | 1.61 s | 2.38 s |
| [20 passages (ARGO)](evals/runs/20261215T113636Z-argo-retrieval-top-k-20/) | $0.1208 | $0.00060 | 1.53 s | 2.55 s |
| [Former baseline (20 passages)](evals/runs/20261215T142345Z-baseline-k20/) | $0.1209 | $0.00060 | 1.86 s | 4.18 s |
| [Article selection](evals/runs/20261215T171657Z-exp-select-k20/) | $0.1275 | $0.00064 | 2.39 s | 10.09 s |
| [Fused int8 reranker](evals/runs/20261215T171658Z-exp-rrf-int8-k20/) | $0.1265 | $0.00063 | 3.29 s | 9.87 s |
| [Article selection + fused int8 reranker](evals/runs/20261215T174007Z-exp-fused-k20/) | $0.1325 | $0.00066 | 2.28 s | 4.99 s |
| [Former baseline (selection + fused reranker)](evals/runs/20261215T223438Z-baseline-fused/) | $0.1327 | $0.00066 | 2.45 s | 4.64 s |
| [Large embedding model](evals/runs/20261216T093041Z-exp-large-k20/) | $0.1354 | $0.00068 | 2.34 s | 3.46 s |
| [Former baseline (large embedding model)](evals/runs/20261216T125736Z-baseline-large/) | $0.1354 | $0.00068 | 2.68 s | 4.38 s |
| [No article selection](evals/runs/20261217T052126Z-exp-noselect-large/) | $0.1323 | $0.00066 | 2.73 s | 3.55 s |
| [Baseline (no article selection)](evals/runs/20261217T055646Z-baseline-noselect/) | $0.1322 | $0.00066 | 2.46 s | 3.73 s |
| [30 passages](evals/runs/20261218T060835Z-exp-passages-k30/) | $0.1902 | $0.00095 | 2.57 s | 4.35 s |
| [40 passages](evals/runs/20261218T064925Z-exp-passages-k40/) | $0.2469 | $0.00123 | 2.51 s | 5.77 s |

Budget of one run: $1.00.

### Answers and failures

Counted apart from retrieval misses. "No answer" means the model declined to answer from the passages it got.

| Run | Answered | No answer | Error | Timeout | Call limit |
| --- | ---: | ---: | ---: | ---: | ---: |
| [Former baseline (5 passages)](evals/runs/20261129T223523Z-baseline/) | 167 | 33 | 0 | 0 | 0 |
| [Former baseline, repeated](evals/runs/20261130T003933Z-baseline-repeat/) | 169 | 31 | 0 | 0 | 0 |
| [10 passages](evals/runs/20261130T004700Z-exp-k10/) | 178 | 22 | 0 | 0 | 0 |
| [Title in passage](evals/runs/20261130T085525Z-exp-title/) | 168 | 32 | 0 | 0 | 0 |
| [Hybrid search](evals/runs/20261130T093313Z-exp-hybrid/) | 167 | 33 | 0 | 0 | 0 |
| [Reranker](evals/runs/20261130T080441Z-exp-rerank-n50/) | 162 | 38 | 0 | 0 | 0 |
| [All four combined](evals/runs/20261130T162118Z-exp-combination/) | 173 | 27 | 0 | 0 | 0 |
| [Former baseline (10 passages)](evals/runs/20261203T154719Z-baseline-k10/) | 178 | 22 | 0 | 0 | 0 |
| [20 passages (ARGO)](evals/runs/20261215T113636Z-argo-retrieval-top-k-20/) | 184 | 16 | 0 | 0 | 0 |
| [Former baseline (20 passages)](evals/runs/20261215T142345Z-baseline-k20/) | 183 | 17 | 0 | 0 | 0 |
| [Article selection](evals/runs/20261215T171657Z-exp-select-k20/) | 175 | 25 | 0 | 0 | 0 |
| [Fused int8 reranker](evals/runs/20261215T171658Z-exp-rrf-int8-k20/) | 171 | 27 | 0 | 0 | 2 |
| [Article selection + fused int8 reranker](evals/runs/20261215T174007Z-exp-fused-k20/) | 176 | 24 | 0 | 0 | 0 |
| [Former baseline (selection + fused reranker)](evals/runs/20261215T223438Z-baseline-fused/) | 176 | 24 | 0 | 0 | 0 |
| [Large embedding model](evals/runs/20261216T093041Z-exp-large-k20/) | 182 | 18 | 0 | 0 | 0 |
| [Former baseline (large embedding model)](evals/runs/20261216T125736Z-baseline-large/) | 180 | 20 | 0 | 0 | 0 |
| [No article selection](evals/runs/20261217T052126Z-exp-noselect-large/) | 189 | 11 | 0 | 0 | 0 |
| [Baseline (no article selection)](evals/runs/20261217T055646Z-baseline-noselect/) | 189 | 11 | 0 | 0 | 0 |
| [30 passages](evals/runs/20261218T060835Z-exp-passages-k30/) | 183 | 17 | 0 | 0 | 0 |
| [40 passages](evals/runs/20261218T064925Z-exp-passages-k40/) | 188 | 12 | 0 | 0 | 0 |

### Held-out sets

Runs on question sets that took part in no decision. Each is reported on its own and compared with no run, and no setting is chosen on it.

| Run | Question set | Questions | Every gold article found | Share of gold articles found | Answered | No answer | Cost per run | Median latency |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [Baseline on held-out-001](evals/runs/20261216T175230Z-baseline-large-held-out/) | `held-out-001` | 200 | 88.0% | 90.6% | 173 | 27 | $0.1334 | 2.94 s |
| [Baseline on synthetic-001](evals/runs/20261216T180657Z-baseline-large-synthetic/) | `synthetic-001` | 300 | 67.7% | 67.7% | 251 | 49 | $0.2106 | 2.38 s |

### How the numbers are measured

- **Questions:** golden set `golden-001`: 100 expert-written and 100 simulated questions from [WixQA](https://huggingface.co/datasets/Wix/WixQA), drawn with the recorded seed 20261127. Settings are chosen on this set only.
- **Every gold article found:** for a question, all of its gold articles (`article_ids`) are in the list of passages passed to the answer model. The share of questions is shown in the first column; the share of gold articles is averaged over all questions.
- **Questions gained / lost:** questions that start, or stop, having every gold article found, compared with the run named in the column `Compared with`. With 200 questions, a gain of one or two points can be noise.
- **Models:** embeddings `text-embedding-3-small`, answers `gpt-6-luna`.
- **Every number** comes from the run record linked in its row: `run.json` for the config, `results.jsonl` for each question, `summary.json` for the totals.
- Whether answers are *correct* is judged separately and is not part of this section.

<sub>Generated by `scripts/render_results.py` from `evals/runs`. Do not edit by hand; run the script after each new run.</sub>
<!-- results:end -->

## Approach

Measurement comes first, the pipeline second:

- a fixed set of questions on which every version is compared;
- one change per experiment run, with the run's settings stored next to its results; a run that combines changes is made only of changes each measured alone first;
- an automatic judge, calibrated in every judging on a fixed calibration set of answers whose right verdict is known by how they were made, with no hand labels; its share of correct answers and its share of grounded answers are each shown only when its rates on that set reach the owner's threshold;
- a registry of runs, so each decision points to the evidence behind it.

The rules and their reasons are in `PROJECT.md` under "Measurement invariants"; their exact definitions are in the constitution.

## Where things are

| Path | What it holds |
|---|---|
| `PROJECT.md` | Project facts and decisions; the single source of truth for agents |
| `.specify/memory/constitution.md` | The constitution: binding rules, exact metric definitions, and the workflow |
| `.specify/templates/overrides/` | The project's spec and tasks templates: acceptance checks, evidence, and tests first |
| `.claude/agents/` | The role files of the five agents: testing, coding, code review, DevOps and spec |
| `docs/agent-models.md` | The model and effort level of each agent, and the reasons for them |
| `specs/` | One folder per feature: its spec, plan, contracts and task list |
| `dataset.json` | The pinned revision of the dataset, with the path and the row count of each part |
| `evals/` | Everything used to measure quality: the golden set and the two held-out sets, the pipeline configs, the judge configs, the calibration sets, the run registry with the judgings of its runs, and the records of indexes. Three question sets, six configs, one reranking recipe, one judge config, seven runs, one depth check and two indexes are recorded; one calibration set, one judging and the calibration threshold are recorded, and there are no hand labels |
| `evals/judges/` | The judge configs, one file each: the judge model, the settings of a request, the rubric of each of the two verdicts, *correct* and *grounded*, the limits and the prices. `judge-001.json` is the first |
| `evals/baseline.json` | The baselines the owner has accepted, in the order of acceptance, with their days; the last is the current one. Tests, scripts and workflows find the baseline here; `python -m wixqa_rag baseline check` confirms that `PROJECT.md` says the same |
| `evals/calibration/` | The calibration sets, one file each, made from the golden set by a fixed rule with a recorded seed (`calibration-001` is the first), and the owner's calibration threshold, `threshold.json` (0.90 for TPR and TNR, set on 2026-12-02) |
| `evals/golden/` | The records of the question sets: the golden set `golden-001` and the two held-out sets `held-out-001` and `synthetic-001`, each with its selection rule, its seed and the list of its questions |
| `evals/configs/` | The pipeline configs, one file each: the models, the prompts, the retrieval settings, the limits and the prices of a run. `baseline-001.json` is the config of the baseline run `20261129T223523Z-baseline`; `exp-k10.json` is the same config with 10 passages, the config of the first experiment; `exp-title.json` is the same config with the index `wixqa-002`, the config of the second experiment; `exp-rerank-n50.json` is the same config with the reranking recipe `ce-minilm-l6-n50`, the config of the fourth experiment; `exp-hybrid.json` is the same config with the method `hybrid-rrf-v1`, the config of the third experiment, used by the run `20261130T093313Z-exp-hybrid`; `exp-combination.json` is the same config with the four changes of the four experiments together, the config of the combination run, used by the run `20261130T162118Z-exp-combination` |
| `evals/rerankers/` | The reranking recipes, one file each: the model and its revision, the size and the SHA-256 of each of its files, the settings of the runtime, the number of candidates, how a long pair is cut and how equal scores are ordered. A recipe is never changed once a run has used it |
| `evals/diagnostics/` | The results of depth checks of retrieval alone (`retrieval depth`), one folder each; not a run registry, and no run is compared with them. One is recorded: `20261130T090238Z-depth` |
| `evals/runs/` | The run registry: one folder per run, holding its config (`run.json`), one entry per question (`results.jsonl`) and its summary (`summary.json`). It holds thirteen runs: the three baselines `20261129T223523Z-baseline`, `20261203T154719Z-baseline-k10` and `20261215T142345Z-baseline-k20` (the current one), the repeat run `20261130T003933Z-baseline-repeat`, the experiment runs `20261130T004700Z-exp-k10`, `20261130T080441Z-exp-rerank-n50`, `20261130T085525Z-exp-title`, `20261130T093313Z-exp-hybrid`, `20261215T171657Z-exp-select-k20` and `20261215T171658Z-exp-rrf-int8-k20`, the combination runs `20261130T162118Z-exp-combination` and `20261215T174007Z-exp-fused-k20`, and the run of an ARGO session `20261215T113636Z-argo-retrieval-top-k-20`. An experiment run names its baseline in `config.experiment`; a combination run names its baseline, its changed parameters and the measuring run of each in `config.combination`. A judging of a run is added to the run's folder, under `judgings/<judging id>/`, and changes none of the run's files; one is recorded: `judgings/20261201T161935Z-judge-001/` of the baseline run |
| `evals/indexes/` | For each index built from the pinned dataset: its build record, the audit made right after the build, and where its snapshot is kept |
| `src/` | The system's code |
| `tests/` | Tests, and the small example datasets they use |
| `data/` | Downloaded datasets, and the records of indexes built from example data; kept out of Git |
| `.github/workflows/` | The two CI workflows: `checks.yml` runs for every pull request; `acceptance.yml` runs when a person starts it |

`.specify/` and `.claude/skills/` hold GitHub Spec Kit (version 1.4.2).

## Setting up

The commands of the specs are typed at the repository root, in the project's Python environment. It needs [uv](https://docs.astral.sh/uv/), version 0.11.32 or a later 0.11 release; uv installs Python 3.14 and the locked dependencies:

```sh
uv sync --locked
source .venv/bin/activate
```

A few things can then be tried with nothing else installed:

```sh
python -m wixqa_rag dataset check --data-dir tests/data/example
python -m wixqa_rag set check --version harness-half --data-dir tests/data/harness --sets-dir tests/data/sets
python -m wixqa_rag run check --runs-dir tests/data/runs --sets-dir tests/data/sets
python -m wixqa_rag run check
python -m wixqa_rag run check --runs-dir tests/data/runs-invalid-003 --sets-dir tests/data/sets --run 20261105T100000Z-example-e
pytest -m "not store and not provider and not real_data and not paid and not baseline and not experiment"
```

The first checks one of the example datasets and ends with `dataset check: passed`. The second checks an example question set against its example dataset, and the third checks four example run records; both end with `passed`. The fourth checks the run registry of the study and reports `runs: 7`, then `run check: passed`. The fifth checks an example record of an incomplete run, one that stopped at its budget: `incomplete run: 3 of 8 questions asked`, then `run check: passed`. The last runs the tests that need neither a database, nor a key, nor the dataset host. It also leaves out the tests of three markers: `paid`, the test that calls the generation provider and spends money, which runs only on GitHub when a person starts it; `baseline`, the tests that read the record of the baseline run that `PROJECT.md` names; and `experiment`, the tests that read the records of the experiments and their experiment documents. The tests marked `reranker` need the extra `rerank` and the model files of a recipe; without them they are skipped. More steps on example data, with the outcome to expect from each, are in [`specs/002-evaluation-harness/quickstart.md`](specs/002-evaluation-harness/quickstart.md). Without activating the environment, put `uv run` in front of a command.

Making a run needs a PostgreSQL with pgvector. On example data, stand-ins take the place of both providers, so no key is read and nothing is spent:

```sh
python -m wixqa_rag index build --data-dir tests/data/harness --index harness --stand-in tests/data/stand-in
python -m wixqa_rag run make --config tests/data/configs/harness.json --data-dir tests/data/harness --sets-dir tests/data/sets --set harness --stand-in tests/data/stand-in --runs-dir data/runs --name harness
```

The first builds an example index with the stand-in embedding, with the splitting rule `line-pack-v1`; the same command with `--splitting title-line-pack-v1` builds one whose passages after the first of an article start with the article's title ([`specs/005-exp-title-in-passage/quickstart.md`](specs/005-exp-title-in-passage/quickstart.md)). The second makes a run of the eight example questions on it and ends with `run make: done`. On the same index, `python -m wixqa_rag retrieval depth --data-dir tests/data/harness --sets-dir tests/data/sets --set harness --index harness --stand-in tests/data/stand-in --out-dir data/diagnostics --name depth` makes the depth check of the example and ends with `depth check: done` ([`specs/006-exp-hybrid-search/quickstart.md`](specs/006-exp-hybrid-search/quickstart.md)). The same `run make` with `--config tests/data/configs/harness-k4.json --name k4 --baseline <run id of the first run>` makes an experiment run on it and prints `changed parameter: retrieval.top_k, 3 -> 4` ([`specs/004-exp-more-passages/quickstart.md`](specs/004-exp-more-passages/quickstart.md)). A run with stand-ins, or on data other than the pinned dataset, is refused when its record would go to `evals/runs/`, so the example run names another directory with `--runs-dir`. These steps and the others of this feature, with the outcome to expect from each, are in [`specs/003-end-to-end-skeleton/quickstart.md`](specs/003-end-to-end-skeleton/quickstart.md). The baseline run was made on GitHub (part B of that file), with the owner's go-ahead; every paid run is.

On the same example index, `run make --config tests/data/configs/harness-rerank.json --name rerank --baseline <run id of the first run>`, with the other options as above, makes a run with the stand-in reranker: it prints `reranking: stand-in-rerank-n6, 6 candidates, first 3 to generation` and records the six candidates of each question, their scores, and the three passages passed to generation. The reranker of a real recipe runs on the CPU with `onnxruntime`, which comes with an optional extra:

```sh
uv sync --locked --extra rerank
python -m wixqa_rag rerank fetch --recipe ce-minilm-l6-n50
python -m wixqa_rag rerank check --config evals/configs/exp-rerank-n50.json --set golden-001
```

`rerank fetch` fetches the files of the recipe from Hugging Face at its pinned revision into `data/models/ce-minilm-l6-n50/` and keeps each only when its size and its SHA-256 are those of the recipe; it needs no key. `rerank check` needs the pinned dataset and the index `wixqa-001`: it scores the 50 longest passages of the index against the longest question of the set twice, prints the time of each round and whether the scores of the two rounds are equal, and calls no provider. Both run on GitHub, where the agents' workspaces cannot reach Hugging Face ([`specs/007-exp-reranker/quickstart.md`](specs/007-exp-reranker/quickstart.md)).

The judge and its calibration can be tried on example data with no database and no key:

```sh
python -m wixqa_rag calibration build --question-set harness --size 4 --seed 7 --name example --out-dir data/calibration --data-dir tests/data/harness --sets-dir tests/data/sets
cp -r tests/data/runs data/runs-judge
python -m wixqa_rag judge make --run 20261101T100000Z-example-a --calibration-set example --calibration-dir data/calibration --judge-config tests/data/judges/harness.json --name harness --stand-in tests/data/stand-in --data-dir tests/data/harness --sets-dir tests/data/sets --runs-dir data/runs-judge
```

The first builds the example calibration set of 16 items from four example questions and ends with `calibration build: done`. The third judges an example run and those 16 items with a stand-in judge, which reads its verdicts from a file and spends nothing, and ends with `judge make: done`. `judge make` needs a Git checkout of the repository: it records the commit of the code that made the judging, and it ends as `not carried out` when it cannot read one; the other two commands, `calibration build` and the copy, do not. How to check and report the judging, with the outcome to expect from each step, is in [`specs/009-judge-and-calibration/quickstart.md`](specs/009-judge-and-calibration/quickstart.md); the rates it prints are those of the stand-in's verdicts, not of a judge.

Building and auditing the index of the pinned dataset needs a PostgreSQL with pgvector, and building also needs a key of the embedding provider. The steps, on GitHub Actions and on a computer, are in [`specs/001-corpus-and-audit/quickstart.md`](specs/001-corpus-and-audit/quickstart.md); the names of the two settings, which `run make` also reads, are in `.env.example`.

## How we work

Spec-driven development with GitHub Spec Kit, plus seven additions of our own. They are listed in `PROJECT.md` under "Process".
