# Experiment: One passage per article, feature requests left out (k = 20)

**Spec**: [`specs/014-exp-article-selection/spec.md`](spec.md)

**Created**: 2026-12-15

**Status**: Planned

Sections 1 to 6 are approved with the spec, before the run, and are not changed after it except by an amendment that the owner approves. Sections 7 and 8 are written after the run.

## 1. Hypothesis

In the baseline the dense search passes its first 20 passages to generation. Two kinds of passage take places there without bringing a new gold article: a second or later passage of an article already in the list, and a passage of an article of type `feature_request`. Feature requests are 2,049 of the 6,221 articles of the corpus, but only 2 of the 245 gold articles of `golden-001` (counted from the corpus file and the golden set). When the search is asked for 50 candidates, feature requests are dropped, only the first (best-ranked) passage of each article is kept, and the first 20 that remain go to generation, the 20 places hold more distinct articles that can be gold. So more questions are expected to have every gold article in their generation list, most of all the multi-article questions, which need two articles or more.

The change can also lose: a question whose answer is in the second passage of an article, or in one of the two gold feature requests, loses that passage.

**Prediction from recorded data, no run.** The run `20261130T080441Z-exp-rerank-n50` recorded the first 50 candidates of the dense search for every question of `golden-001` on the index `wixqa-001`, the index and the embedding model of the baseline. The search is exact, so the first 20 of those candidates are the 20 passages of the baseline; replayed over them, the dense order gives the baseline's numbers, `share_all_found` 0.634 (multi-article) and 0.830 (single-article). Replayed with this selection over the same 50 candidates and 20 passed passages, it gives 0.683 (multi-article, 28 of 41) and 0.893 (single-article, 142 of 159). This is a replay of recorded lists with the article types of the corpus file, not a run: the answers, the status counts, the cost and the latency of the change are not predicted by it, and the question vectors of a new run may differ.

The hypothesis is wrong if the multi-article `share_all_found` of the generation list does not rise by 0.01 or more, or if the single-article one falls by more than 0.01.

## 2. The one change

| Parameter (dotted path in `config` of `run.json`) | Value in the baseline run | Value in this experiment | Origin of the new value |
|---|---|---|---|
| `retrieval.selection` | absent (`null` in the comparison) | `"articles-v1"` | The recipe below; chosen as a starting point, no run (the prediction of section 1 is a replay, not a run) |

The pipeline config of the experiment is `evals/configs/exp-select-k20.json`. It differs from `evals/configs/baseline-003.json` in this parameter and in its name, and in nothing else: k stays 20 and there is no reranker. The run check confirms it (constitution, Principle VI). As with `retrieval.method` (spec 006), a config without the setting is read exactly as before, so the record of the baseline run and every earlier config stay as they are.

### The recipe `articles-v1`

| Part | Value |
|---|---|
| Candidates | 50 from the search of the baseline, fixed in the recipe as the reranker's N is; with a reranker, the reranker's candidates |
| Order | The order of the search; with a reranker, the full reranked order of its candidates, before any cut to k |
| Dropped | Every passage of an article whose `article_type` in the corpus file is `feature_request` |
| Per article | The first passage in the order; later passages of the same article are dropped |
| To generation | The first k (20) that remain, each passage whole, in the layout of the baseline; fewer when fewer remain |

### Everything else that the change touches, without being a parameter of its own

- **The retrieved list grows from 20 to 50 candidates; the generation list stays at most 20.** Both are recorded and both are measured (Principle II). The retrieved list's `all_found` is the most that any selection of these 50 could reach.
- **The record grows.** Each entry holds 50 retrieved items instead of 20, and a new key `selected` that names each passage of the generation list with its number and its position among the candidates. `run.json` holds `selection`, the recipe as the run carried it out. With them a reader can redo the selection from the record and the corpus file.
- **The run reads the `article_type` of every article** from the corpus file, as it reads the urls.
- **The bound of a question** is unchanged: it counts k = 20 passages of the longest length.
- **Cost and latency.** The request still holds at most 20 passages, so cost is expected near the baseline's 0.121 US dollar and latency near its median 1.86 seconds; distinct articles may give longer or shorter passages. An estimate, not a measurement.

## 3. Baseline

The baseline run is the run that `PROJECT.md` names in its line `- Baseline run:`. Commands and checks find it in `evals/baseline.json`, with `` jq -r '.baselines[] | select(.replaced == null) | .run' evals/baseline.json ``; `python -m wixqa_rag baseline check` confirms that the file and the line agree.

| | |
|---|---|
| Baseline run | `20261215T142345Z-baseline-k20` |
| Its pipeline config | `baseline-003` |
| Question set | `golden-001` (golden), fingerprint `c5c7e3997778cd85cfb824c4605e771354a9c929ec061e5c06a3b62ebb71a2fa` |
| Index | `wixqa-001` |

Copied from `evals/runs/20261215T142345Z-baseline-k20/summary.json`. The baseline has no reranker and no selection, so its retrieved list is its generation list.

| Number | All questions | Single-article | Multi-article |
|---|---|---|---|
| Questions | 200 | 159 | 41 |
| `all_found` on the generation list | 158 (0.7900) | 132 (0.8302) | 26 (0.6341) |
| Mean `share_found` on the generation list | 0.8158 | 0.8302 | 0.7602 |
| Status counts | answered 183, no_answer 17 | answered 149, no_answer 10 | answered 34, no_answer 7 |
| Cost of answering (US dollars) | 0.12085782 | 0.09544222 | 0.0254156 |
| Latency, median and 95th percentile (seconds) | 1.858; 4.180 | 1.845; 4.180 | 1.985; 6.001 |

## 4. What is measured

- **The outcome the decision rests on:** `share_all_found` of the generation list among the multi-article and among the single-article questions, in both runs, and the median latency over all questions of the experiment run, each from `run report`.
- **Reported next to it, not decided on:** the pairwise comparison of the baseline run (first) with the experiment run (second) on `all_found` of the generation list, gained and lost with their questions; mean `share_found` on both lists in the three breakdowns; the retrieved list of 50 candidates; the status counts; the answers cut off; the cost of answering and what the run spent; the 95th percentile of latency.
- **Not measured:** answer quality. The experiment run is not judged in this spec; both records keep every context and answer, so a later judging can score them.

## 5. Decision rule

ARGO's acceptance rule, chosen as a starting point, no run. It is applied only to a run that is complete, passes its check, and differs from the baseline run in `retrieval.selection` alone. Any other run is not compared, and no decision is taken on it.

The change is **adopted** when all three hold:

1. among the multi-article questions, `share_all_found` of the generation list rises by 0.01 or more over the baseline run (0.6341);
2. among the single-article questions, it falls by 0.01 or less (from 0.8302);
3. the median latency over all questions of the experiment run is 2.5 seconds or less.

Otherwise it is **not adopted**. The cost is reported next to the result and is not part of the rule; a change adopted at a higher cost is named as such in the decision.

**Chance.** The golden set is one draw of 200 questions, 41 of them multi-article: one multi-article question is 0.024 of that share, so the first condition asks for at least one more multi-article question with every gold article found. Gained and lost are reported with their questions so that a change carried by one or two questions can be seen. How much two runs of the same config differ was measured once, by the repeat run `20261130T003933Z-baseline-repeat` of `baseline-001` (specs/004-exp-more-passages/experiment.md, section 7): its lists were equal to those of the baseline run for all 200 questions.

The decision is the owner's. The rule gives a verdict; the owner records the decision in section 8.

## 6. Runs

| Run | Identifier | Config | Status |
|---|---|---|---|
| Baseline | `20261215T142345Z-baseline-k20` | `baseline-003` | Recorded; accepted by the owner on 2026-12-15 |
| Experiment | not made yet | `exp-select-k20` | Not made |

- Experiment run: not made yet; requested by the label `run:exp-select-k20` (`specs/014-exp-article-selection/runs.json`), budget 1.00 US dollar
- Compared with: `20261215T142345Z-baseline-k20`

## 7. Result

Run `20261215T171657Z-exp-select-k20` (workflow run 49600137431), compared with `20261215T142345Z-baseline-k20`. Share of questions with every gold article in the list passed to generation:

| | Baseline k20 | exp-select-k20 |
|---|---|---|
| multi-article (41) | 0.634 | 0.683 |
| single-article (159) | 0.830 | 0.893 |
| all (200) | 0.790 | 0.850 |
| median latency | 1.86 s | 2.39 s |
| p95 latency | 4.18 s | 10.09 s |
| cost | $0.1209 | $0.1275 |
| "I don't know" answers | 17 | 25 |

The retrieval numbers equal the prediction from recorded data (0.683 / 0.893). The run was made at the same time as `exp-rrf-int8-k20`, which likely raised its latency. Thirteen questions answered by the baseline got "I don't know" and five went the other way; in six of the thirteen the baseline had passed a later passage of a gold article that the rule "first passage of each article" leaves out. Answer quality is not judged.

## 8. Decision

Adopted by the owner on 2026-12-15, as part of the combination `exp-fused-k20` (specs/015-exp-fused-rerank), which the owner chose as the best result. The rule of section 5 holds: multi-article +0.049, single-article +0.063, median latency 2.39 s. The baseline is not replaced by this decision.

## Amendments

None.
