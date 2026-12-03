# WixQA-RAG

What actually makes a support knowledge-base assistant answer better? An open, reproducible study on the [WixQA](https://huggingface.co/datasets/Wix/WixQA) dataset: every design decision is backed by a measurement you can re-run.

**Status:** early. The dataset is pinned, and the retrieval index of the corpus is built and audited: 6,221 articles in 11,656 passages, with zero mismatches against the dataset (records in [`evals/indexes/wixqa-001/`](evals/indexes/wixqa-001/)). The three question sets are fixed and recorded in [`evals/golden/`](evals/golden/): the golden set `golden-001` with 200 questions (100 of `wixqa_expertwritten` and 100 of `wixqa_simulated`, drawn with a recorded seed; 159 single-article and 41 multi-article), the held-out set `held-out-001` with the other 200 questions of the same two parts (162 single-article and 38 multi-article), and the synthetic held-out set `synthetic-001` with 300 questions of `wixqa_synthetic`, all single-article. Each record can be produced again and checked against the dataset (`set build`, `set check`), and the audit of the index passed with each of the three sets on 2026-11-27 (workflow run 46016911377). The form of a run record is fixed, and a record can be checked against its own results, reported and compared with another run on the same question set (`run check`, `run report`, `run compare`). The end-to-end pipeline exists: `run make` audits the index, retrieves passages for each question of a set, generates an answer with its sources, keeps the run within its budget, and writes and checks the run record. The config of the baseline is [`evals/configs/baseline-001.json`](evals/configs/baseline-001.json): `text-embedding-3-small` and `gpt-6-luna` on the index `wixqa-001`, with 5 passages for each question. A check with the real providers on three questions came first: workflow run 46317986894, started on 2026-11-29, spent 0.00026068 US dollar of a budget of 0.01; it is not recorded in the repository. The baseline run [`20261129T223523Z-baseline`](evals/runs/20261129T223523Z-baseline/) was made by workflow run 46318578972 on commit `9fdbb45`, started on 2026-11-29, recorded by commit `e4d69d3`, and accepted by the owner as the baseline on 2026-11-30 (`PROJECT.md`). It asked the 200 questions of `golden-001`: answered 167, no_answer 33, error 0, timeout 0, call_limit 0. On the list passed to generation, which is the retrieved list of 5 passages: mean share_found 0.6317, all_found 118 of 200; single-article 105 of 159, multi-article 13 of 41. It spent 0.03684222 US dollar of a budget of 1.00; median latency 1.445 s, p95 2.047 s (`run report --run 20261129T223523Z-baseline`). What these numbers are not: the judging of the baseline run is recorded (see the paragraph on the judge below), but no share of correct answers is reported yet; "answered" means only that the pipeline returned an answer. The numbers are retrieval at article level and the statuses. No held-out set has been run. The first experiment, [more passages](specs/004-exp-more-passages/experiment.md), is measured, and k = 10 was adopted by the owner on 2026-11-30 (section 8 of its experiment document): `run make --baseline <run id>` makes a run on a baseline run: when its config differs from the baseline's in one parameter, an experiment run, recorded in `config.experiment`; it refuses a config that differs from the baseline's in no parameter. A config that differs in two or more is the combination run described at the end of this paragraph. Six more runs of `golden-001` are recorded, each made on GitHub with the owner's go-ahead and compared with the baseline run: the repeat run [`20261130T003933Z-baseline-repeat`](evals/runs/20261130T003933Z-baseline-repeat/), the config `baseline-001` once more, which gave the same lists for all 200 questions (gained 0, lost 0), while 20 questions changed status between `answered` and `no_answer`; the experiment run [`20261130T004700Z-exp-k10`](evals/runs/20261130T004700Z-exp-k10/), the config [`exp-k10`](evals/configs/exp-k10.json) with 10 passages instead of 5, which gained 23 questions and lost 0 (all_found 141 of 200; multi-article 16 of 41) and spent 0.06530682 US dollar; the experiment run [`20261130T085525Z-exp-title`](evals/runs/20261130T085525Z-exp-title/) of the second experiment, [the article title at the start of each passage](specs/005-exp-title-in-passage/experiment.md). For it, `index build --splitting title-line-pack-v1` built the index `wixqa-002`, whose passages after the first of an article start with the article's title (records in [`evals/indexes/wixqa-002/`](evals/indexes/wixqa-002/)): workflow run 46383326327, started on 2026-11-30, 11,656 passages, 0.06011286 US dollar, audit passed. The run, the config [`exp-title`](evals/configs/exp-title.json) (`baseline-001` with the index `wixqa-002`), was made by workflow run 46385713461, started on 2026-11-30; it gained 6 questions and lost 9 (all_found 115 of 200; multi-article 7 of 41, 0 gained and 6 lost) and spent 0.03856132 US dollar. The owner did not adopt it on 2026-11-30, as the decision rule gives. The fourth and the fifth run are those of the third and the fourth experiment, and the sixth is the combination run, below. By the owner's decision of 2026-11-30 an adopted change does not become the starting point of the other experiments: the baseline stays `20261129T223523Z-baseline`, and the adopted k = 10 enters the run that combines the experiments. The third experiment, [hybrid retrieval](specs/006-exp-hybrid-search/experiment.md), is measured and was not adopted by the owner on 2026-11-30, as its decision rule gives. A config can name the method `hybrid-rrf-v1` in `retrieval.method`, which fuses the dense list with a list of PostgreSQL's built-in full-text ranking by Reciprocal Rank Fusion, with 50 candidates per list, and passes the first 5 fused passages to generation. The number of candidates was chosen by the owner from the depth check [`20261130T090238Z-depth`](evals/diagnostics/20261130T090238Z-depth/) (`retrieval depth`, which records where the gold articles stand in each list; workflow run 46386798759, spent 0.00007192 US dollar). The experiment run [`20261130T093313Z-exp-hybrid`](evals/runs/20261130T093313Z-exp-hybrid/), made by workflow run 46391508178 on commit `4408ac1` and recorded by commit `487f225`, gained 12 questions and lost 24 against the baseline run (all_found 106 of 200; multi-article 9 of 41), answered 167, no_answer 33, and spent 0.03669842 US dollar; median latency 1.829 s. The depth check had forecast the same 106 questions. The code of the fourth experiment, [a reranker over a wider set of candidates](specs/007-exp-reranker/experiment.md), exists: a config may name a reranking recipe in `reranking.enabled`, and the search then returns the candidates of the recipe, a reranker scores each pair of the question and a candidate, and the first k by that score go to generation; the record keeps both lists and the score of every candidate of a question whose reranking ended (a question that ran out of time during the reranking keeps its retrieved list without scores). The recipe [`ce-minilm-l6-n50`](evals/rerankers/ce-minilm-l6-n50.json) names the cross-encoder `cross-encoder/ms-marco-MiniLM-L6-v2` at a pinned revision, with the size and the SHA-256 of its two files, run on the CPU, and 50 candidates; the config of the experiment is [`exp-rerank-n50`](evals/configs/exp-rerank-n50.json). Its run [`20261130T080441Z-exp-rerank-n50`](evals/runs/20261130T080441Z-exp-rerank-n50/) was made by workflow run 46378554147 on commit `fc7236c`, started on 2026-11-30, and recorded by commit `d2336d7`, as an experiment on the baseline run (`reranking.enabled`, `false` -> `"ce-minilm-l6-n50"`). Compared with the baseline run it gained 18 questions and lost 26 (sign test p ≈ 0.29; multi-article gained 3, lost 5), with all_found 110 of 200 on the list passed to generation (single-article 99 of 159, multi-article 11 of 41), answered 162, no_answer 38; it spent 0.04083912 US dollar, median latency 2.951 s, p95 3.957 s. On its retrieved list of 50 candidates, all_found is 186 of 200. The rule of the experiment gives not adopted, and the owner decided on 2026-11-30 not to adopt it (section 8 of its experiment document). The code of the run that combines the four experiments, [the combination run](specs/008-exp-combination/experiment.md), exists. When the config differs from the baseline's in two or more parameters, `run make --baseline` looks in the run registry, for each changed parameter, for its measuring run: a complete experiment run on the same baseline, whose record passes its check, that changed that one parameter with the same two values. When each changed parameter has exactly one, the run is made as a combination run, and `config.combination` of its `run.json` names the baseline and, for each parameter, its two values and its measuring run; otherwise the run is refused before anything is retrieved. A config may now name the method `hybrid-rrf-v1` and a reranking recipe together: the reranker scores the first N passages of the fused list, N being the number of candidates of the recipe, and the first k by its score go to generation. The config of the combination is [`exp-combination`](evals/configs/exp-combination.json): `baseline-001` with the index `wixqa-002`, 10 passages, the method `hybrid-rrf-v1` and the recipe `ce-minilm-l6-n50`, each the value of its experiment. Its run [`20261130T162118Z-exp-combination`](evals/runs/20261130T162118Z-exp-combination/) was made by workflow run 46460788168 on commit `5f0828c`, started on 2026-11-30, and recorded by commit `fa8f7b7`, as a combination run on the baseline run with four changed parameters, each with its measuring run. Compared with the baseline run it gained 30 questions and lost 11 (sign test p ≈ 0.0043; multi-article gained 5, lost 3), with all_found 137 of 200 on the list passed to generation (single-article 122 of 159, multi-article 15 of 41) and 181 of 200 on its retrieved list of 50 candidates, answered 173, no_answer 27; it spent 0.07516042 US dollar, median latency 4.066 s, p95 9.509 s. The decision rule of its experiment document is met. Compared with the k = 10 run, for information only, it gained 14 questions and lost 18 (p ≈ 0.60). The owner decided on 2026-11-30 not to adopt the four changes together, although the rule is met: against the k = 10 run the three other changes add nothing that can be told from chance on 200 questions, while the set is about 2.5 times slower and about 15% dearer (section 8 of its experiment document). The baseline stays `20261129T223523Z-baseline`.

The code of the judge and its calibration exists ([spec 009](specs/009-judge-and-calibration/spec.md)), and its first results are recorded. There are no hand labels (owner's decision of 2026-11-30): the judge is calibrated on a calibration set, answers whose right verdict is known by how they were made. `calibration build` makes such a set from the golden set by the fixed rule `known-labels-v2` and a recorded seed, with no model involved: for each question it takes, the gold answer is an answer to accept under *correct*, and the gold answer with one error put in on purpose (a step removed, a number changed) or the answer of an unrelated question is one to reject; under *grounded*, the gold answer with its own articles is to be accepted, and the gold answer with a sentence of another question added, or set against the articles of an unrelated question, is to be rejected. `calibration check` makes every item again and compares. `judge make` judges every answered question of a run, and every item of the calibration set with the same judge, with the judge config [`judge-001`](evals/judges/judge-001.json) (the model `gpt-6.1-terra`, which is never the generation model of the run it judges) and a budget of at most 2.00 US dollars; it writes the judging into the run's folder, under `judgings/`. `judge check` checks a judging, and `judge report` prints the TPR and TNR of each verdict on the calibration set, and the run's share of correct and of grounded answers only when both rates reach the owner's calibration threshold. The first calibration set, [`calibration-001`](evals/calibration/calibration-001.json) (100 questions of `golden-001`, seed 20261130, 400 items), was built by workflow run 46636370038 on 2026-12-01 and recorded by commit `fe00467`. The baseline run was judged with it by workflow run 46689698470, started on 2026-12-01 on commit `c9340ce`: the judging `20261201T161935Z-judge-001` is complete (400 of 400 items judged, 167 of 200 questions judged, the other 33 have no answer in the run), spent 0.475033 US dollar on the answers and 0.524968 on the calibration set of a budget of 2.00, and is recorded by commit `5f7d22e`. On the calibration set, *correct* has TPR 100 of 100 and TNR 95 of 100; *grounded* has TPR 45 of 100 and TNR 99 of 100. The judge rejected 55 of the 100 gold answers set against their own articles, mostly because an expert's answer holds links or remarks that the articles do not. The owner set the calibration threshold on 2026-12-02: TPR 0.90 and TNR 0.90 for both verdicts (`evals/calibration/threshold.json`, constitution 2.0.1). With it the figure of *correct* may be reported and the figure of *grounded* is withheld; the share of correct answers of the baseline run is not recorded yet. These rates come with the caution that follows: the errors of the calibration set are put in on purpose and are easier to find than the mistakes of real answers, so TPR and TNR measured on it are likely higher than they would be on a run's answers. Two more limits hold: the TPR of *correct* is measured only on answers identical to the gold answer, so it says nothing about a right answer worded differently; and a known label can itself be wrong, for example when a removed step was not needed, and such an item then counts as an error of the judge.

<!-- results:start -->
## Results

![every gold article found, best change](https://img.shields.io/badge/best_change-70.5%25-blue) ![cost of the best change](https://img.shields.io/badge/cost%2C_best_change-%240.065-green) ![golden set](https://img.shields.io/badge/golden_set-200_questions-lightgrey)

**Best single change:** 10 passages moved the share of questions with every gold article found from 59.0% to 70.5%: 23 questions gained, 0 lost, for $0.028 more per run.

### Retrieval: baseline vs changes

```mermaid
---
config:
  xyChart:
    showDataLabel: true
---
xychart-beta horizontal
    title "Questions with every gold article found, % (golden-001, 200 questions)"
    x-axis ["Baseline", "10 passages", "Title in passage", "Hybrid search", "Reranker", "All four combined"]
    y-axis "%" 0 --> 100
    bar [59.0, 70.5, 57.5, 53.0, 55.0, 68.5]
```

Each change alters **one** setting of the baseline and is compared with it. The last row alters all four changes together.

| Run | What changed | Every gold article found | Δ vs baseline | Share of gold articles found | Questions gained / lost | Decision |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| [Baseline](evals/runs/20261129T223523Z-baseline/) | none: dense search, 5 passages | 59.0% | — | 63.2% | — | — |
| [Baseline, repeated](evals/runs/20261130T003933Z-baseline-repeat/) | none: the same config run again | 59.0% | +0.0 pp | 63.2% | 0 / 0 | — |
| [10 passages](evals/runs/20261130T004700Z-exp-k10/) | 10 passages instead of 5 | 70.5% | +11.5 pp | 75.2% | 23 / 0 | [✅ adopted](specs/004-exp-more-passages/experiment.md) |
| [Title in passage](evals/runs/20261130T085525Z-exp-title/) | article title at the start of each passage | 57.5% | -1.5 pp | 64.0% | 6 / 9 | [❌ not adopted](specs/005-exp-title-in-passage/experiment.md) |
| [Hybrid search](evals/runs/20261130T093313Z-exp-hybrid/) | dense + full-text search, fused with RRF | 53.0% | -6.0 pp | 58.5% | 12 / 24 | [❌ not adopted](specs/006-exp-hybrid-search/experiment.md) |
| [Reranker](evals/runs/20261130T080441Z-exp-rerank-n50/) | cross-encoder reranker over 50 candidates | 55.0% | -4.0 pp | 60.3% | 18 / 26 | [❌ not adopted](specs/007-exp-reranker/experiment.md) |
| [All four combined](evals/runs/20261130T162118Z-exp-combination/) | the four changes together | 68.5% | +9.5 pp | 74.3% | 30 / 11 | [❌ not adopted](specs/008-exp-combination/experiment.md) |

### Single-article vs multi-article questions

| Run | Single-article: article found | Multi-article: share of gold articles found | Multi-article: every gold article found |
| --- | ---: | ---: | ---: |
| [Baseline](evals/runs/20261129T223523Z-baseline/) | 66.0% | 52.0% | 31.7% |
| [Baseline, repeated](evals/runs/20261130T003933Z-baseline-repeat/) | 66.0% | 52.0% | 31.7% |
| [10 passages](evals/runs/20261130T004700Z-exp-k10/) | 78.6% | 62.2% | 39.0% |
| [Title in passage](evals/runs/20261130T085525Z-exp-title/) | 67.9% | 48.8% | 17.1% |
| [Hybrid search](evals/runs/20261130T093313Z-exp-hybrid/) | 61.0% | 48.8% | 22.0% |
| [Reranker](evals/runs/20261130T080441Z-exp-rerank-n50/) | 62.3% | 52.8% | 26.8% |
| [All four combined](evals/runs/20261130T162118Z-exp-combination/) | 76.7% | 65.0% | 36.6% |

### Cost and latency

| Run | Cost per run (200 questions) | Cost per question | Median latency | p95 |
| --- | ---: | ---: | ---: | ---: |
| [Baseline](evals/runs/20261129T223523Z-baseline/) | $0.0368 | $0.00018 | 1.44 s | 2.05 s |
| [Baseline, repeated](evals/runs/20261130T003933Z-baseline-repeat/) | $0.0371 | $0.00019 | 1.68 s | 2.47 s |
| [10 passages](evals/runs/20261130T004700Z-exp-k10/) | $0.0653 | $0.00033 | 1.59 s | 2.26 s |
| [Title in passage](evals/runs/20261130T085525Z-exp-title/) | $0.0386 | $0.00019 | 1.64 s | 2.71 s |
| [Hybrid search](evals/runs/20261130T093313Z-exp-hybrid/) | $0.0367 | $0.00018 | 1.83 s | 2.66 s |
| [Reranker](evals/runs/20261130T080441Z-exp-rerank-n50/) | $0.0408 | $0.00020 | 2.95 s | 3.96 s |
| [All four combined](evals/runs/20261130T162118Z-exp-combination/) | $0.0752 | $0.00038 | 4.07 s | 9.51 s |

Budget of one run: $1.00.

### Answers and failures

Counted apart from retrieval misses. "No answer" means the model declined to answer from the passages it got.

| Run | Answered | No answer | Error | Timeout | Call limit |
| --- | ---: | ---: | ---: | ---: | ---: |
| [Baseline](evals/runs/20261129T223523Z-baseline/) | 167 | 33 | 0 | 0 | 0 |
| [Baseline, repeated](evals/runs/20261130T003933Z-baseline-repeat/) | 169 | 31 | 0 | 0 | 0 |
| [10 passages](evals/runs/20261130T004700Z-exp-k10/) | 178 | 22 | 0 | 0 | 0 |
| [Title in passage](evals/runs/20261130T085525Z-exp-title/) | 168 | 32 | 0 | 0 | 0 |
| [Hybrid search](evals/runs/20261130T093313Z-exp-hybrid/) | 167 | 33 | 0 | 0 | 0 |
| [Reranker](evals/runs/20261130T080441Z-exp-rerank-n50/) | 162 | 38 | 0 | 0 | 0 |
| [All four combined](evals/runs/20261130T162118Z-exp-combination/) | 173 | 27 | 0 | 0 | 0 |

### How the numbers are measured

- **Questions:** golden set `golden-001`: 100 expert-written and 100 simulated questions from [WixQA](https://huggingface.co/datasets/Wix/WixQA), drawn with the recorded seed 20261127. Settings are chosen on this set only; no held-out set has been run yet.
- **Every gold article found:** for a question, all of its gold articles (`article_ids`) are in the list of passages passed to the answer model. The share of questions is shown in the first column; the share of gold articles is averaged over all questions.
- **Questions gained / lost:** questions that start, or stop, having every gold article found, compared with the baseline run. With 200 questions, a gain of one or two points can be noise.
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
| `specs/` | One folder per feature: its spec, plan, contracts and task list |
| `dataset.json` | The pinned revision of the dataset, with the path and the row count of each part |
| `evals/` | Everything used to measure quality: the golden set and the two held-out sets, the pipeline configs, the judge configs, the calibration sets, the run registry with the judgings of its runs, and the records of indexes. Three question sets, six configs, one reranking recipe, one judge config, seven runs, one depth check and two indexes are recorded; one calibration set, one judging and the calibration threshold are recorded, and there are no hand labels |
| `evals/judges/` | The judge configs, one file each: the judge model, the settings of a request, the rubric of each of the two verdicts, *correct* and *grounded*, the limits and the prices. `judge-001.json` is the first |
| `evals/calibration/` | The calibration sets, one file each, made from the golden set by a fixed rule with a recorded seed (`calibration-001` is the first), and the owner's calibration threshold, `threshold.json` (0.90 for TPR and TNR, set on 2026-12-02) |
| `evals/golden/` | The records of the question sets: the golden set `golden-001` and the two held-out sets `held-out-001` and `synthetic-001`, each with its selection rule, its seed and the list of its questions |
| `evals/configs/` | The pipeline configs, one file each: the models, the prompts, the retrieval settings, the limits and the prices of a run. `baseline-001.json` is the config of the baseline run `20261129T223523Z-baseline`; `exp-k10.json` is the same config with 10 passages, the config of the first experiment; `exp-title.json` is the same config with the index `wixqa-002`, the config of the second experiment; `exp-rerank-n50.json` is the same config with the reranking recipe `ce-minilm-l6-n50`, the config of the fourth experiment; `exp-hybrid.json` is the same config with the method `hybrid-rrf-v1`, the config of the third experiment, used by the run `20261130T093313Z-exp-hybrid`; `exp-combination.json` is the same config with the four changes of the four experiments together, the config of the combination run, used by the run `20261130T162118Z-exp-combination` |
| `evals/rerankers/` | The reranking recipes, one file each: the model and its revision, the size and the SHA-256 of each of its files, the settings of the runtime, the number of candidates, how a long pair is cut and how equal scores are ordered. A recipe is never changed once a run has used it |
| `evals/diagnostics/` | The results of depth checks of retrieval alone (`retrieval depth`), one folder each; not a run registry, and no run is compared with them. One is recorded: `20261130T090238Z-depth` |
| `evals/runs/` | The run registry: one folder per run, holding its config (`run.json`), one entry per question (`results.jsonl`) and its summary (`summary.json`). It holds seven runs: the baseline `20261129T223523Z-baseline`, the repeat run `20261130T003933Z-baseline-repeat`, the experiment runs `20261130T004700Z-exp-k10`, `20261130T080441Z-exp-rerank-n50`, `20261130T085525Z-exp-title` and `20261130T093313Z-exp-hybrid`, and the combination run `20261130T162118Z-exp-combination`. An experiment run names its baseline in `config.experiment`; a combination run names its baseline, its changed parameters and the measuring run of each in `config.combination`. A judging of a run is added to the run's folder, under `judgings/<judging id>/`, and changes none of the run's files; one is recorded: `judgings/20261201T161935Z-judge-001/` of the baseline run |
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
