# evals

Everything used to measure quality. The rules behind this folder are the measurement invariants in `PROJECT.md`.

| Folder | What it holds |
|---|---|
| `golden/` | The question sets, one record each, with the selection rule and the seed: the golden set `golden-001` (200 questions: 100 of `wixqa_expertwritten` and 100 of `wixqa_simulated`, drawn by the method `sha256-order-v1` with the seed 20261127), the held-out set `held-out-001` (the other 200 questions of the same two parts: the complement of `golden-001`), and the synthetic held-out set `synthetic-001` (300 questions of `wixqa_synthetic`, drawn by the same method with the seed 20261127). Each record is one file, `<version>.json`: `golden-001.json`, `held-out-001.json` and `synthetic-001.json`. A record is written once by `set build` and never edited by hand; `set check --version <version>` compares it with the dataset |
| `configs/` | The pipeline configs, one file each, `<name>.json`: the index, the embedding and generation models, the prompts, the retrieval, context and generation settings, the limits of a question, and the price of each model. `run make --config` reads a config and copies its fields into `run.json`; no command writes one. `baseline-001.json` is the config of the baseline run: `text-embedding-3-small` and `gpt-6-luna` on the index `wixqa-001`, with 5 passages for each question. `exp-k10.json` is `baseline-001.json` with the name `exp-k10` and 10 passages for each question, and nothing else changed: the config of the first experiment, [`specs/004-exp-more-passages/experiment.md`](../specs/004-exp-more-passages/experiment.md). `exp-rerank-n50.json` is `baseline-001.json` with the name `exp-rerank-n50` and `reranking.enabled` set to the reranking recipe `ce-minilm-l6-n50`, and nothing else changed: the config of the fourth experiment, [`specs/007-exp-reranker/experiment.md`](../specs/007-exp-reranker/experiment.md). `exp-title.json` is `baseline-001.json` with the name `exp-title` and the index `wixqa-002`, and nothing else changed: the config of the second experiment, [`specs/005-exp-title-in-passage/experiment.md`](../specs/005-exp-title-in-passage/experiment.md). `exp-hybrid.json` is `baseline-001.json` with the name `exp-hybrid` and the setting `retrieval.method` with the value `hybrid-rrf-v1`, and nothing else changed: the config of the third experiment, [`specs/006-exp-hybrid-search/experiment.md`](../specs/006-exp-hybrid-search/experiment.md); the owner's number of candidates per list, 50, is in the code since commit `4408ac1`, and the run `20261130T093313Z-exp-hybrid` used it. `exp-combination.json` is `baseline-001.json` with the name `exp-combination` and the four changes of the four experiments together, each with the value of its experiment config: the index `wixqa-002`, `retrieval.top_k` 10, `retrieval.method` `hybrid-rrf-v1` and `reranking.enabled` `ce-minilm-l6-n50`, and nothing else changed: the config of the combination run, [`specs/008-exp-combination/experiment.md`](../specs/008-exp-combination/experiment.md), used by the run `20261130T162118Z-exp-combination` |
| `rerankers/` | The reranking recipes, one file each, `<name>.json`, which a config names in `reranking.enabled`: the model, its repository and its revision, the path, size and SHA-256 of each file the runtime reads, the settings of the runtime, the number of candidates, how a long pair is cut, the score, how equal scores are ordered, and that the first k of the reranked order go to generation. `run make` copies the recipe into `run.json`; no command writes one, and a recipe is never changed once a run has used it. `ce-minilm-l6-n50.json` is the recipe of the fourth experiment: the cross-encoder `cross-encoder/ms-marco-MiniLM-L6-v2` at the revision `233902d25c440f23af6f7d6e94d2946bac0bee0a`, its files `onnx/model.onnx` and `tokenizer.json` with the digests that workflow run 46366349832 took from a download, `onnxruntime` on the CPU, and 50 candidates |
| `judges/` | The judge configs, one file each, `<name>.json`: the judge model and its prices, the rubric of each of the two verdicts, *correct* and *grounded*, the layout of a request and the form of a reply, the settings of a request (the effort of reasoning, the largest output, the tier of service), and the limits of a request (its time, the number of calls, the wait between calls). `judge make --judge-config` reads a config and copies it into the judging; no command writes one. `judge-001.json` is the first: the model `gpt-6.1-terra` (owner's decision of 2026-11-30), which is never the generation model of the run it judges. Neither rubric holds the words `calibration`, `gold` or `known`, so the judge is not told which answers are made |
| `calibration/` | The calibration sets and the owner's threshold. A calibration set is one file, `<name>.json`, written once by `calibration build` and checked by `calibration check`, which makes every item again from the dataset and compares: a set of answers whose right verdict is known by how they were made, drawn from the golden set by the fixed rule `known-labels-v2` with a recorded seed, and no model makes, chooses or changes an item. For each question taken it holds four items: the gold answer, to be accepted under *correct*; the gold answer with one error put in on purpose (a step removed, a number changed) or the answer of an unrelated question, to be rejected under *correct*; the gold answer with its own articles, to be accepted under *grounded*; and the gold answer with a sentence of another question added, or set against the articles of an unrelated question, to be rejected under *grounded*. The record keeps the hashes of the texts and what was changed, not the texts. The first set is `calibration-001`: 100 questions of `golden-001`, 50 of each of its two parts, with the seed 20261130, 400 items, built by workflow run 46636370038 on 2026-12-01 and recorded by commit `fe00467`. The owner's calibration threshold stands here too, as `threshold.json`: TPR 0.90 and TNR 0.90, set on 2026-12-02 after the judging `20261201T161935Z-judge-001`. There are no hand labels (owner's decision of 2026-11-30). TPR and TNR measured on such a set are likely higher than they would be on a run's answers, because errors put in on purpose are easier to find than real ones; the TPR of *correct* is measured only on answers identical to the gold answer; and a known label can itself be wrong, in which case the item counts as an error of the judge |
| `baseline.json` | The baselines that the owner has accepted, in the order of acceptance: for each, the run, the day it was accepted and the day it was replaced (`null` for the current baseline). Tests, scripts and workflows find the baseline in this file; `PROJECT.md` names the same runs in its lines `- Baseline run:` and `- Former baseline run:`, and `python -m wixqa_rag baseline check`, the one command that reads those lines, confirms that they agree. It runs in `checks` and before every paid run or judging that uses the baseline. The commands of the paid runs made once in specs 004 to 008 still show how the baseline was read on the day they were typed. The form of the file is in `src/wixqa_rag/baselines.py`. When the owner accepts a new baseline, the file and the two lines change in the same pull request |
| `runs/` | The run registry: one folder per run, named by the run identifier, with the config (`run.json`), one entry per question (`results.jsonl`) and the summary (`summary.json`). `run make` writes a folder only after its record has passed the run check, and never for a run with stand-ins or on example data. A run record of `run make` also holds, in `run.json`, the name of the pipeline config, whether stand-ins were used, the budget, what was spent, the bound of a question, and the counts of calls at their bound, of calls above their bound and of replies off price; and in each entry of `results.jsonl`, the retrieved passages with their similarity, the sources of the answer, the model name reported, whether the answer was cut off, the number of model calls, the reason of a failure and the usage reported by the generation model. A run that stopped at its budget is recorded as an incomplete run, its questions not asked with the status `not_asked`. A run made with `run make --baseline <run id>` whose config differs from the baseline's in one parameter is an experiment run: `config.experiment` of its `run.json` names the baseline run, the one parameter in which its config differs from the baseline's, and the value of that parameter in each; it is `null` for every other run. A run made with `run make --baseline <run id>` whose config differs from the baseline's in two or more parameters is a combination run, made only when each changed parameter has exactly one measuring run: an experiment run of the registry on the same baseline, complete and passing its check, that changed that parameter with the same two values; otherwise it is refused. Its `config.experiment` is `null`, and `config.combination`, after it, names the baseline run and, for each changed parameter in the order of their dotted paths, the parameter, its value in the baseline's config and in the run's, and its measuring run (`baseline_value`, `value`, `experiment_run`); the record of every other run has no key `combination` in `config`, and `run check` checks the entry against the configs and the measuring runs. A run of the method `hybrid-rrf-v1` also holds, in `run.json`, the facts of its keyword side (`keyword_side`); and in each entry of `results.jsonl`, the dense list and the keyword list before fusion (`candidates`) and, for each retrieved passage, its places in the two lists and its fused score. A run whose config names a reranking recipe also holds, in `run.json`, the recipe as read (`reranking_recipe`) and the installed versions of the runtime (`reranking_runtime`); and in each entry of `results.jsonl`, the score of every candidate of the retrieved list and, in `reranked`, the passages of the generation list with their scores and their positions in the retrieved list. A run without a recipe holds none of these. A config may name the method `hybrid-rrf-v1` and a reranking recipe together: the candidates of the recipe are then the first N passages of the fused list, and they are the retrieved list, each with its places in the dense and the keyword list, its fused score and its reranker score; the first k by that score are the generation list. The passages of the fused list after the N-th are not scored and are not part of the retrieved list; they can be made again from the two recorded lists. `run check` checks every record of the registry, and `run check --run <run id>` checks one. A judging of a run is added to the run's folder as `judgings/<judging id>/`, with four files: `judging.json` (what was judged, with which calibration set and judge config, the budget and what was spent), `items.jsonl` (the verdict on each item of the calibration set), `questions.jsonl` (the verdicts on each question of the run) and `summary.json`; `judge make` writes it after it has passed its check, and `judge check` checks it. A judging changes none of the run's files, and `run check` does not read it. One judging is recorded, that of the baseline. The registry holds seven runs. The baseline: `20261129T223523Z-baseline`, the 200 questions of `golden-001` with the config `baseline-001`, made by workflow run 46318578972 on commit `9fdbb45`, started on 2026-11-29, recorded by commit `e4d69d3`, and accepted by the owner as the baseline on 2026-11-30 (`PROJECT.md`). `run report --run 20261129T223523Z-baseline` prints its numbers: answered 167, no_answer 33, error 0, timeout 0, call_limit 0; on the list passed to generation, which is the retrieved list of 5 passages, mean share_found 0.6317 and all_found 118 of 200 (single-article 105 of 159, multi-article 13 of 41); 0.03684222 US dollar spent of a budget of 1.00; median latency 1.445 s, p95 2.047 s. Its judging `20261201T161935Z-judge-001` is recorded (workflow run 46689698470; on `calibration-001`, *correct* has TPR 100 of 100 and TNR 95 of 100, *grounded* TPR 45 of 100 and TNR 99 of 100; with the threshold 0.90 the figure of *correct* may be reported and that of *grounded* is withheld), but no share of correct answers is reported yet: the numbers above are retrieval at article level and the statuses. The repeat run `20261130T003933Z-baseline-repeat`: the config `baseline-001` once more on `golden-001`, with no experiment, made by workflow run 46330154427 and recorded by commit `303000a`; compared with the baseline run it gained 0 and lost 0, and 20 questions changed status between `answered` and `no_answer` (answered 169, no_answer 31); it spent 0.03710172 US dollar. The experiment run `20261130T004700Z-exp-k10`: the config `exp-k10` on `golden-001`, recorded as an experiment on `20261129T223523Z-baseline` (`retrieval.top_k`, 5 -> 10), made by workflow run 46330899788 and recorded by commit `83b36fd`; compared with the baseline run it gained 23 questions and lost 0, with all_found 141 of 200 (single-article 125 of 159, multi-article 16 of 41), answered 178, no_answer 22; it spent 0.06530682 US dollar. The result and the verdict of the decision rule are in section 7 of `specs/004-exp-more-passages/experiment.md`; k = 10 was adopted by the owner on 2026-11-30 (section 8), and by the owner's decision of 2026-11-30 the adopted change does not become the baseline of the other experiments. The experiment run `20261130T080441Z-exp-rerank-n50`: the config `exp-rerank-n50` on `golden-001`, recorded as an experiment on `20261129T223523Z-baseline` (`reranking.enabled`, `false` -> `"ce-minilm-l6-n50"`), made by workflow run 46378554147 on commit `fc7236c`, started on 2026-11-30, and recorded by commit `d2336d7`; compared with the baseline run it gained 18 questions and lost 26 (multi-article gained 3, lost 5), with all_found 110 of 200 on the generation list (single-article 99 of 159, multi-article 11 of 41) and 186 of 200 on the retrieved list of 50 candidates, answered 162, no_answer 38; it spent 0.04083912 US dollar. The result and the verdict are in section 7 of `specs/007-exp-reranker/experiment.md`; the owner decided on 2026-11-30 not to adopt it (section 8). The experiment run `20261130T085525Z-exp-title`: the config `exp-title` on `golden-001`, recorded as an experiment on `20261129T223523Z-baseline` (`index`, `"wixqa-001"` -> `"wixqa-002"`), made by workflow run 46385713461 on commit `47543c8`, started on 2026-11-30, recorded by commit `4f60a7e`; compared with the baseline run it gained 6 questions and lost 9 (multi-article: gained 0, lost 6), with all_found 115 of 200 (single-article 108 of 159, multi-article 7 of 41), answered 168, no_answer 32; it spent 0.03856132 US dollar. Its result is in section 7 of `specs/005-exp-title-in-passage/experiment.md`; the owner did not adopt the change on 2026-11-30 (section 8). The experiment run `20261130T093313Z-exp-hybrid`: the config `exp-hybrid` on `golden-001`, recorded as an experiment on `20261129T223523Z-baseline` (`retrieval.method`, `null` -> `"hybrid-rrf-v1"`), made by workflow run 46391508178 on commit `4408ac1` and recorded by commit `487f225`; compared with the baseline run it gained 12 questions and lost 24, with all_found 106 of 200 (single-article 97 of 159, multi-article 9 of 41), answered 167, no_answer 33; it spent 0.03669842 US dollar; median latency 1.829 s, p95 2.656 s. The owner did not adopt it on 2026-11-30 (section 8 of `specs/006-exp-hybrid-search/experiment.md`). The combination run `20261130T162118Z-exp-combination`: the config `exp-combination` on `golden-001`, recorded as a combination run on `20261129T223523Z-baseline` with four changed parameters (`index`, `reranking.enabled`, `retrieval.method`, `retrieval.top_k`), each with its measuring run (`20261130T085525Z-exp-title`, `20261130T080441Z-exp-rerank-n50`, `20261130T093313Z-exp-hybrid`, `20261130T004700Z-exp-k10`), made by workflow run 46460788168 on commit `5f0828c`, started on 2026-11-30, and recorded by commit `fa8f7b7`; compared with the baseline run it gained 30 questions and lost 11 (multi-article gained 5, lost 3), with all_found 137 of 200 on the generation list of 10 passages (single-article 122 of 159, multi-article 15 of 41) and 181 of 200 on the retrieved list of 50 candidates, answered 173, no_answer 27; it spent 0.07516042 US dollar; median latency 4.066 s, p95 9.509 s. The decision rule is met; the owner decided on 2026-11-30 not to adopt the four changes together, because against the k = 10 run (gained 14, lost 18, information only) the three other changes add nothing that can be told from chance while the set is slower and dearer (sections 7 and 8 of `specs/008-exp-combination/experiment.md`). Two runs on held-out sets exist since spec 021, both of the config `baseline-005` of the current baseline, each reported on its own and compared with no run: `20261216T175230Z-baseline-large-held-out` on `held-out-001` (workflow run 49864407886; all_found 176 of 200 on the generation list, single-article 150 of 162, multi-article 26 of 38; answered 173; 0.13339925 US dollar) and `20261216T180657Z-baseline-large-synthetic` on `synthetic-001` (workflow run 49867428554; all_found 203 of 300 on the generation list and 300 of 300 on the retrieved list; answered 251; 0.21064401 US dollar); see `specs/021-baseline-held-out/spec.md`, "Results" |
| `diagnostics/` | The results of depth checks, one folder each, named like a run identifier: `depth.json` (what the check was made from, what it spent), `places.jsonl` (for each question, the places of its gold articles in the dense list, the keyword list and the fused list for 20, 50 and 100 candidates) and `summary.json`. `retrieval depth` writes a folder; it is not a run registry: `run check`, `run compare` and `run report` do not read it, and no run is compared with it. One result is recorded: `20261130T090238Z-depth`, the depth check of `golden-001` on the index `wixqa-001`, made by workflow run 46386798759 on commit `bbfa23c`, started on 2026-11-30, and recorded by commit `98e5e50`; it embedded 3,596 tokens and spent 0.00007192 US dollar. For 50 candidates per list it places every gold article in the fused first five for 106 of the 200 questions, against 118 in the first five of the dense list; the owner chose 50 candidates from it (section 6 of `specs/006-exp-hybrid-search/experiment.md`) |
| `indexes/` | For each index built from the pinned dataset, one folder: the build record (`build.json`), the audit made right after the build (`audit.json`), and where the snapshot of the index is kept (`snapshot.json`). The folder appears with the first such index. The build record names the splitting rule of the index: `wixqa-001` has `line-pack-v1`; `wixqa-002` has `title-line-pack-v1`, the same passages with the article's title before each passage after the first. `wixqa-002` was built by workflow run 46383326327 on commit `22933ef`, started on 2026-11-30, and recorded by commit `67665ba`: 6,221 articles, 11,656 passages, 3,005,643 tokens embedded, 0.06011286 US dollar; its audit passed; its snapshot is the asset `wixqa-002.dump` of the release `index-wixqa-002`. It is the index of the experiment run `20261130T085525Z-exp-title`, whose change the owner did not adopt; the baseline config keeps `wixqa-001` |

File formats are fixed by the specs, not here: the records of indexes in `specs/001-corpus-and-audit/contracts/records.md`, the records of question sets and of runs in `specs/002-evaluation-harness/contracts/records.md`, the pipeline config and the fields that `run make` adds to a run record in `specs/003-end-to-end-skeleton/contracts/records.md`, and the judge config, the calibration set and the judging in `specs/009-judge-and-calibration/contracts/records.md`.

## Baselines

The baseline was replaced on 2026-12-03 (spec 010, [`specs/010-baseline-k10-judged`](../specs/010-baseline-k10-judged/spec.md)): the new baseline is `20261203T154719Z-baseline-k10`, the run of `baseline-002` (the former baseline's config with 10 passages); the former baseline is `20261129T223523Z-baseline`. The experiments of 2026-11-30 stay compared with the former baseline. The comparison of the two baselines and the judging of the new one are added here when they are made.

### Fifth replacement (2026-12-18)

The baseline was replaced a fifth time, accepted on 2026-12-18 (spec 026, [`specs/026-baseline-noselect`](../specs/026-baseline-noselect/spec.md)): the owner adopted leaving out the article selection `articles-v1`, measured by the experiment run `20261217T052126Z-exp-noselect-large` against `20261216T125736Z-baseline-large` and judged on *correct* (spec 023: 98 of 200 against 75), and accepted `20261217T055646Z-baseline-noselect`, the run of `baseline-006` (`exp-noselect-large` with its name), as the baseline. The owner's answer of 2026-12-18 (in chat, in Russian, to the proposal "База для обоих: «без отбора» (PR 67), а не J?": "Твои рекомендации") makes it the baseline of the next experiments. The run is not judged; the judging of the experiment run of the same config stands for its answers.

`python -m wixqa_rag run report --run 20261217T055646Z-baseline-noselect`:

```text
status, all questions: 200 questions, answered 189, no_answer 11, error 0, timeout 0, call_limit 0
status, single-article: 159 questions, answered 156, no_answer 3, error 0, timeout 0, call_limit 0
status, multi-article: 41 questions, answered 33, no_answer 8, error 0, timeout 0, call_limit 0
generation list, all questions: 200 questions, mean share_found 0.8900, all_found 172 of 200 (0.8600)
generation list, single-article: 159 questions, mean share_found 0.9057, all_found 144 of 159 (0.9057)
generation list, multi-article: 41 questions, mean share_found 0.8293, all_found 28 of 41 (0.6829)
cost_usd answering, all questions: 200 questions, total 0.13223098, per question 0.00066115
cost_usd answering, single-article: 159 questions, total 0.10464213, per question 0.00065813
cost_usd answering, multi-article: 41 questions, total 0.02758885, per question 0.00067290
latency_seconds, all questions: 200 questions, median 2.462, p95 3.734
latency_seconds, single-article: 159 questions, median 2.458, p95 3.816
latency_seconds, multi-article: 41 questions, median 2.523, p95 3.184
```

`python -m wixqa_rag run compare --first 20261217T052126Z-exp-noselect-large --second 20261217T055646Z-baseline-noselect` (the same config as the experiment run, run a second time; `all_found` of the generation list):

```text
gained: 0
lost: 0
```

`python -m wixqa_rag run compare --first 20261216T125736Z-baseline-large --second 20261217T055646Z-baseline-noselect`:

```text
gained: 1
lost: 9
```

Against `20261216T125736Z-baseline-large` the median latency fell from 2.68 to 2.46 seconds and the 95th percentile from 4.38 to 3.73 seconds; the cost of answering fell from 0.1354 to 0.1322 US dollar per run. `all_found` of the generation list falls, as spec 023 expected, because several passages of one article now reach generation; *correct* rose.

### Fourth replacement (2026-12-17)

The baseline was replaced a fourth time, accepted on 2026-12-17 (spec 020, [`specs/020-baseline-large`](../specs/020-baseline-large/spec.md)): the owner adopted the large embedding model `text-embedding-3-large` with its index `wixqa-003`, measured by the experiment run `20261216T093041Z-exp-large-k20` against `20261215T223438Z-baseline-fused` (spec 018), and accepted `20261216T125736Z-baseline-large`, the run of `baseline-005` (`exp-large-k20` with its name), as the baseline. Its record states 0.13535478 US dollar spent of a budget of 1.00 (workflow run 49801814099), with no call charged at its bound. The former baselines are `20261215T223438Z-baseline-fused`, `20261215T142345Z-baseline-k20`, `20261203T154719Z-baseline-k10` and `20261129T223523Z-baseline`; every experiment stays compared with the baseline it names. The new baseline is not judged.

`python -m wixqa_rag run report --run 20261216T125736Z-baseline-large`:

```text
status, all questions: 200 questions, answered 180, no_answer 20, error 0, timeout 0, call_limit 0
status, single-article: 159 questions, answered 145, no_answer 14, error 0, timeout 0, call_limit 0
status, multi-article: 41 questions, answered 35, no_answer 6, error 0, timeout 0, call_limit 0
generation list, all questions: 200 questions, mean share_found 0.9308, all_found 180 of 200 (0.9000)
generation list, single-article: 159 questions, mean share_found 0.9497, all_found 151 of 159 (0.9497)
generation list, multi-article: 41 questions, mean share_found 0.8577, all_found 29 of 41 (0.7073)
cost_usd answering, all questions: 200 questions, total 0.13535478, per question 0.00067677
cost_usd answering, single-article: 159 questions, total 0.10695033, per question 0.00067264
cost_usd answering, multi-article: 41 questions, total 0.02840445, per question 0.00069279
latency_seconds, all questions: 200 questions, median 2.680, p95 4.381
latency_seconds, single-article: 159 questions, median 2.648, p95 4.470
latency_seconds, multi-article: 41 questions, median 2.833, p95 3.927
```

`python -m wixqa_rag run compare --first 20261216T093041Z-exp-large-k20 --second 20261216T125736Z-baseline-large` (the same config as the experiment run, run a second time; `all_found` of the generation list):

```text
gained: 0
lost: 0
```

`python -m wixqa_rag run compare --first 20261215T223438Z-baseline-fused --second 20261216T125736Z-baseline-large`:

```text
gained: 6
lost: 2
```

Against `20261215T223438Z-baseline-fused` the median latency rose from 2.45 to 2.68 seconds and the 95th percentile fell from 4.64 to 4.38 seconds; the experiment run with the same config had 2.34 and 3.46. The cost of answering rose from 0.1327 to 0.1354 US dollar per run.

### Third replacement (2026-12-16)

The baseline was replaced a third time on 2026-12-16 (spec 016, [`specs/016-baseline-fused`](../specs/016-baseline-fused/spec.md)): the owner adopted the article selection and the fused int8 reranker, measured together by the combination run `20261215T174007Z-exp-fused-k20` against `20261215T142345Z-baseline-k20` (spec 015), and accepted `20261215T223438Z-baseline-fused`, the run of `baseline-004` (`exp-fused-k20` with its name), as the baseline. Its record states 0.13271192 US dollar spent of a budget of 1.00 (workflow run 49664466539), with no call charged at its bound. The former baselines are `20261215T142345Z-baseline-k20`, `20261203T154719Z-baseline-k10` and `20261129T223523Z-baseline`; every experiment stays compared with the baseline it names. The new baseline is not judged.

`python -m wixqa_rag run report --run 20261215T223438Z-baseline-fused`:

```text
status, all questions: 200 questions, answered 176, no_answer 24, error 0, timeout 0, call_limit 0
status, single-article: 159 questions, answered 142, no_answer 17, error 0, timeout 0, call_limit 0
status, multi-article: 41 questions, answered 34, no_answer 7, error 0, timeout 0, call_limit 0
generation list, all questions: 200 questions, mean share_found 0.9008, all_found 176 of 200 (0.8800)
generation list, single-article: 159 questions, mean share_found 0.9245, all_found 147 of 159 (0.9245)
generation list, multi-article: 41 questions, mean share_found 0.8089, all_found 29 of 41 (0.7073)
cost_usd answering, all questions: 200 questions, total 0.13271192, per question 0.00066356
cost_usd answering, single-article: 159 questions, total 0.10503552, per question 0.00066060
cost_usd answering, multi-article: 41 questions, total 0.02767640, per question 0.00067503
latency_seconds, all questions: 200 questions, median 2.454, p95 4.644
latency_seconds, single-article: 159 questions, median 2.424, p95 4.644
latency_seconds, multi-article: 41 questions, median 2.559, p95 8.120
```

`python -m wixqa_rag run compare --first 20261215T174007Z-exp-fused-k20 --second 20261215T223438Z-baseline-fused` (the same config as the combination run, run a second time; `all_found` of the generation list):

```text
gained: 0
lost: 0
```

`python -m wixqa_rag run compare --first 20261215T142345Z-baseline-k20 --second 20261215T223438Z-baseline-fused`:

```text
gained: 18
lost: 0
```

Against `20261215T142345Z-baseline-k20` the median latency rose from 1.86 to 2.45 seconds and the 95th percentile from 4.18 to 4.64 seconds; the combination run with the same config had 2.28 and 4.99. The cost of answering rose from 0.1209 to 0.1327 US dollar per run.

### Second replacement (2026-12-15)

The baseline was replaced again on 2026-12-15 (spec 013, [`specs/013-baseline-k20`](../specs/013-baseline-k20/spec.md)): the owner adopted k = 20, measured by the ARGO run `20261215T113636Z-argo-retrieval-top-k-20` against `20261203T154719Z-baseline-k10` (17 questions gained, 0 lost on `all_found` of the generation list), and accepted `20261215T142345Z-baseline-k20`, the run of `baseline-003` (`baseline-002` with 20 passages), as the baseline. Its record states 0.12611392 US dollar spent of a budget of 1.00 (workflow run 49562121344); `run report` prints 0.12085782 for answering, and the difference is one model call charged at its bound (`calls_at_bound: 1` in `run.json`). The former baselines are `20261203T154719Z-baseline-k10` and, before it, `20261129T223523Z-baseline`; every experiment stays compared with the baseline it names. The new baseline is not judged.

`python -m wixqa_rag run report --run 20261215T142345Z-baseline-k20`:

```text
status, all questions: 200 questions, answered 183, no_answer 17, error 0, timeout 0, call_limit 0
status, single-article: 159 questions, answered 149, no_answer 10, error 0, timeout 0, call_limit 0
status, multi-article: 41 questions, answered 34, no_answer 7, error 0, timeout 0, call_limit 0
generation list, all questions: 200 questions, mean share_found 0.8158, all_found 158 of 200 (0.7900)
generation list, single-article: 159 questions, mean share_found 0.8302, all_found 132 of 159 (0.8302)
generation list, multi-article: 41 questions, mean share_found 0.7602, all_found 26 of 41 (0.6341)
cost_usd answering, all questions: 200 questions, total 0.12085782, per question 0.00060429
cost_usd answering, single-article: 159 questions, total 0.09544222, per question 0.00060027
cost_usd answering, multi-article: 41 questions, total 0.02541560, per question 0.00061989
latency_seconds, all questions: 200 questions, median 1.858, p95 4.180
latency_seconds, single-article: 159 questions, median 1.845, p95 4.180
latency_seconds, multi-article: 41 questions, median 1.985, p95 6.001
```

`python -m wixqa_rag run compare --first 20261215T113636Z-argo-retrieval-top-k-20 --second 20261215T142345Z-baseline-k20` (the same config as the ARGO run, run a second time; `all_found` of the generation list):

```text
gained: 0
lost: 0
```

The two runs of one config did not give the same lists: read from their `results.jsonl`, the generation list differs on 17 questions. On 16 only the order differs (`wixqa_expertwritten-033`, `-039`, `-066`, `-081`, `-104`, `-112`, `-118`, `-122`, `-127`, `-187`, `wixqa_simulated-031`, `-059`, `-093`, `-159`, `-171`, `-183`); on `wixqa_expertwritten-103` one article differs. The status differs on 11 questions (183 answered and 17 `no_answer` against 184 and 16): `wixqa_expertwritten-044`, `-125`, `wixqa_simulated-105`, `-144`, `-171` answered only in the new run, and `wixqa_expertwritten-070`, `-104`, `-150`, `wixqa_simulated-014`, `-084`, `-183` only in the ARGO run. Spec 004 showed the same kind of difference between two runs of one config. No decision rests on it.

`python -m wixqa_rag run compare --first 20261203T154719Z-baseline-k10 --second 20261215T142345Z-baseline-k20`:

```text
gained: 17
lost: 0
```

Against `20261203T154719Z-baseline-k10` the median latency rose from 1.61 to 1.86 seconds and the 95th percentile from 2.38 to 4.18 seconds; the ARGO run with the same config had 1.53 and 2.55. The cost of answering rose from 0.0650 to 0.1209 US dollar per run.

### A second judging of the former baseline (2026-12-03)

Spec 010 says that the former baseline is not judged again. On 2026-12-03 the label `run:judge-001` was added to pull request #30 before `PROJECT.md` named the new baseline, so workflow run 47155227600 judged the run that the line `- Baseline run:` still named, the former baseline. The judging `20261203T165018Z-judge-001` is complete (400 of 400 items, 167 of 200 questions judged, 33 without an answer), spent 0.475163 US dollar on the answers and 0.524218 on the calibration set, 0.999381 in all, and is recorded by commit `690e719`. The owner decided to keep it as a check of the judge's repeatability. Nothing was tuned, and no decision rests on it. Both judgings use `judge-001` and `calibration-001`.

| | `20261201T161935Z-judge-001` | `20261203T165018Z-judge-001` |
|---|---:|---:|
| *correct*, calibration set: TPR | 1.0000 (100 of 100) | 1.0000 (100 of 100) |
| *correct*, calibration set: TNR | 0.9500 (95 of 100) | 0.9500 (95 of 100) |
| *grounded*, calibration set: TPR | 0.4500 (45 of 100) | 0.4200 (42 of 100) |
| *grounded*, calibration set: TNR | 0.9900 (99 of 100) | 0.9900 (99 of 100) |
| *correct*, all questions | 57 of 200 (0.2850) | 58 of 200 (0.2900) |
| questions with the status `no_answer` | 33 of 200 | 33 of 200 |
| *grounded* | withheld: TPR 0.4500 is below 0.9000 | withheld: TPR 0.4200 is below 0.9000 |

The verdict *correct* differs between the two judgings on 5 of the 167 judged questions. The judge is not repeatable word for word, which is why every judging judges the calibration set again (constitution, Principle V). The figures of *correct* are printed because both of its rates reach the owner's threshold of 0.90 in each judging; *grounded* is withheld in both. A question without an answer counts as not correct.

Calibration note: the errors in the calibration set are made on purpose and are easier to find than the errors of real answers, so TPR and TNR are likely higher than on real answers. Two further limits hold: the TPR of *correct* is measured only on answers identical to the gold answer, and a known label can itself be wrong.
