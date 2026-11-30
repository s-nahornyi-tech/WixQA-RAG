# WixQA-RAG

What actually makes a support knowledge-base assistant answer better? An open, reproducible study on the [WixQA](https://huggingface.co/datasets/Wix/WixQA) dataset: every design decision is backed by a measurement you can re-run.

**Status:** early. The dataset is pinned, and the retrieval index of the corpus is built and audited: 6,221 articles in 11,656 passages, with zero mismatches against the dataset (records in [`evals/indexes/wixqa-001/`](evals/indexes/wixqa-001/)). The three question sets are fixed and recorded in [`evals/golden/`](evals/golden/): the golden set `golden-001` with 200 questions (100 of `wixqa_expertwritten` and 100 of `wixqa_simulated`, drawn with a recorded seed; 159 single-article and 41 multi-article), the held-out set `held-out-001` with the other 200 questions of the same two parts (162 single-article and 38 multi-article), and the synthetic held-out set `synthetic-001` with 300 questions of `wixqa_synthetic`, all single-article. Each record can be produced again and checked against the dataset (`set build`, `set check`), and the audit of the index passed with each of the three sets on 2026-11-27 (workflow run 46016911377). The form of a run record is fixed, and a record can be checked against its own results, reported and compared with another run on the same question set (`run check`, `run report`, `run compare`). The end-to-end pipeline exists: `run make` audits the index, retrieves passages for each question of a set, generates an answer with its sources, keeps the run within its budget, and writes and checks the run record. The config of the baseline is [`evals/configs/baseline-001.json`](evals/configs/baseline-001.json): `text-embedding-3-small` and `gpt-6-luna` on the index `wixqa-001`, with 5 passages for each question. A check with the real providers on three questions came first: workflow run 46317986894, started on 2026-11-29, spent 0.00026068 US dollar of a budget of 0.01; it is not recorded in the repository. The baseline run [`20261129T223523Z-baseline`](evals/runs/20261129T223523Z-baseline/) was made by workflow run 46318578972 on commit `9fdbb45`, started on 2026-11-29, recorded by commit `e4d69d3`, and accepted by the owner as the baseline on 2026-11-30 (`PROJECT.md`). It asked the 200 questions of `golden-001`: answered 167, no_answer 33, error 0, timeout 0, call_limit 0. On the list passed to generation, which is the retrieved list of 5 passages: mean share_found 0.6317, all_found 118 of 200; single-article 105 of 159, multi-article 13 of 41. It spent 0.03684222 US dollar of a budget of 1.00; median latency 1.445 s, p95 2.047 s (`run report --run 20261129T223523Z-baseline`). What these numbers are not: no judge and no hand label exist, so nothing says whether an answer is correct; "answered" means only that the pipeline returned an answer. The numbers are retrieval at article level and the statuses. No held-out set has been run. The first experiment, [more passages](specs/004-exp-more-passages/experiment.md), is measured, and k = 10 was adopted by the owner on 2026-11-30 (section 8 of its experiment document): `run make --baseline <run id>` makes a run that is recorded as an experiment on a baseline run, and refuses one whose config differs from the baseline's in no parameter or in more than one. Four more runs of `golden-001` are recorded, each made on GitHub with the owner's go-ahead and compared with the baseline run: the repeat run [`20261130T003933Z-baseline-repeat`](evals/runs/20261130T003933Z-baseline-repeat/), the config `baseline-001` once more, which gave the same lists for all 200 questions (gained 0, lost 0), while 20 questions changed status between `answered` and `no_answer`; the experiment run [`20261130T004700Z-exp-k10`](evals/runs/20261130T004700Z-exp-k10/), the config [`exp-k10`](evals/configs/exp-k10.json) with 10 passages instead of 5, which gained 23 questions and lost 0 (all_found 141 of 200; multi-article 16 of 41) and spent 0.06530682 US dollar; the experiment run [`20261130T085525Z-exp-title`](evals/runs/20261130T085525Z-exp-title/) of the second experiment, [the article title at the start of each passage](specs/005-exp-title-in-passage/experiment.md). For it, `index build --splitting title-line-pack-v1` built the index `wixqa-002`, whose passages after the first of an article start with the article's title (records in [`evals/indexes/wixqa-002/`](evals/indexes/wixqa-002/)): workflow run 46383326327, started on 2026-11-30, 11,656 passages, 0.06011286 US dollar, audit passed. The run, the config [`exp-title`](evals/configs/exp-title.json) (`baseline-001` with the index `wixqa-002`), was made by workflow run 46385713461, started on 2026-11-30; it gained 6 questions and lost 9 (all_found 115 of 200; multi-article 7 of 41, 0 gained and 6 lost) and spent 0.03856132 US dollar. The owner did not adopt it on 2026-11-30, as the decision rule gives. The fourth run is that of the fourth experiment, below. By the owner's decision of 2026-11-30 an adopted change does not become the starting point of the other experiments: the baseline stays `20261129T223523Z-baseline`, and the adopted k = 10 enters the run that combines the experiments. The code of the fourth experiment, [a reranker over a wider set of candidates](specs/007-exp-reranker/experiment.md), exists: a config may name a reranking recipe in `reranking.enabled`, and the search then returns the candidates of the recipe, a reranker scores each pair of the question and a candidate, and the first k by that score go to generation; the record keeps both lists and the score of every candidate of a question whose reranking ended (a question that ran out of time during the reranking keeps its retrieved list without scores). The recipe [`ce-minilm-l6-n50`](evals/rerankers/ce-minilm-l6-n50.json) names the cross-encoder `cross-encoder/ms-marco-MiniLM-L6-v2` at a pinned revision, with the size and the SHA-256 of its two files, run on the CPU, and 50 candidates; the config of the experiment is [`exp-rerank-n50`](evals/configs/exp-rerank-n50.json). Its run [`20261130T080441Z-exp-rerank-n50`](evals/runs/20261130T080441Z-exp-rerank-n50/) was made by workflow run 46378554147 on commit `fc7236c`, started on 2026-11-30, and recorded by commit `d2336d7`, as an experiment on the baseline run (`reranking.enabled`, `false` -> `"ce-minilm-l6-n50"`). Compared with the baseline run it gained 18 questions and lost 26 (sign test p ≈ 0.29; multi-article gained 3, lost 5), with all_found 110 of 200 on the list passed to generation (single-article 99 of 159, multi-article 11 of 41), answered 162, no_answer 38; it spent 0.04083912 US dollar, median latency 2.951 s, p95 3.957 s. On its retrieved list of 50 candidates, all_found is 186 of 200. The rule of the experiment gives not adopted, and the owner decided on 2026-11-30 not to adopt it (section 8 of its experiment document).

## Approach

Measurement comes first, the pipeline second:

- a fixed set of questions on which every version is compared;
- one change per run, with the run's settings stored next to its results;
- an automatic judge whose verdicts are checked against human labels;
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
| `evals/` | Everything used to measure quality: the golden set and the two held-out sets, the pipeline configs, hand labels, the run registry, and the records of indexes. Three question sets, four configs, one reranking recipe, five runs and two indexes are recorded; there are no labels yet |
| `evals/golden/` | The records of the question sets: the golden set `golden-001` and the two held-out sets `held-out-001` and `synthetic-001`, each with its selection rule, its seed and the list of its questions |
| `evals/configs/` | The pipeline configs, one file each: the models, the prompts, the retrieval settings, the limits and the prices of a run. `baseline-001.json` is the config of the baseline run `20261129T223523Z-baseline`; `exp-k10.json` is the same config with 10 passages, the config of the first experiment; `exp-title.json` is the same config with the index `wixqa-002`, the config of the second experiment; `exp-rerank-n50.json` is the same config with the reranking recipe `ce-minilm-l6-n50`, the config of the fourth experiment |
| `evals/rerankers/` | The reranking recipes, one file each: the model and its revision, the size and the SHA-256 of each of its files, the settings of the runtime, the number of candidates, how a long pair is cut and how equal scores are ordered. A recipe is never changed once a run has used it |
| `evals/runs/` | The run registry: one folder per run, holding its config (`run.json`), one entry per question (`results.jsonl`) and its summary (`summary.json`). It holds five runs: the baseline `20261129T223523Z-baseline`, the repeat run `20261130T003933Z-baseline-repeat` and the experiment runs `20261130T004700Z-exp-k10`, `20261130T080441Z-exp-rerank-n50` and `20261130T085525Z-exp-title`. An experiment run names its baseline in `config.experiment` |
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

The first checks one of the example datasets and ends with `dataset check: passed`. The second checks an example question set against its example dataset, and the third checks four example run records; both end with `passed`. The fourth checks the run registry of the study and reports `runs: 5`, then `run check: passed`. The fifth checks an example record of an incomplete run, one that stopped at its budget: `incomplete run: 3 of 8 questions asked`, then `run check: passed`. The last runs the tests that need neither a database, nor a key, nor the dataset host. It also leaves out the tests of three markers: `paid`, the test that calls the generation provider and spends money, which runs only on GitHub when a person starts it; `baseline`, the tests that read the record of the baseline run that `PROJECT.md` names; and `experiment`, the tests that read the records of the experiments and their experiment documents. The tests marked `reranker` need the extra `rerank` and the model files of a recipe; without them they are skipped. More steps on example data, with the outcome to expect from each, are in [`specs/002-evaluation-harness/quickstart.md`](specs/002-evaluation-harness/quickstart.md). Without activating the environment, put `uv run` in front of a command.

Making a run needs a PostgreSQL with pgvector. On example data, stand-ins take the place of both providers, so no key is read and nothing is spent:

```sh
python -m wixqa_rag index build --data-dir tests/data/harness --index harness --stand-in tests/data/stand-in
python -m wixqa_rag run make --config tests/data/configs/harness.json --data-dir tests/data/harness --sets-dir tests/data/sets --set harness --stand-in tests/data/stand-in --runs-dir data/runs --name harness
```

The first builds an example index with the stand-in embedding, with the splitting rule `line-pack-v1`; the same command with `--splitting title-line-pack-v1` builds one whose passages after the first of an article start with the article's title ([`specs/005-exp-title-in-passage/quickstart.md`](specs/005-exp-title-in-passage/quickstart.md)). The second makes a run of the eight example questions on it and ends with `run make: done`. The same `run make` with `--config tests/data/configs/harness-k4.json --name k4 --baseline <run id of the first run>` makes an experiment run on it and prints `changed parameter: retrieval.top_k, 3 -> 4` ([`specs/004-exp-more-passages/quickstart.md`](specs/004-exp-more-passages/quickstart.md)). A run with stand-ins, or on data other than the pinned dataset, is refused when its record would go to `evals/runs/`, so the example run names another directory with `--runs-dir`. These steps and the others of this feature, with the outcome to expect from each, are in [`specs/003-end-to-end-skeleton/quickstart.md`](specs/003-end-to-end-skeleton/quickstart.md). The baseline run was made on GitHub (part B of that file), with the owner's go-ahead; every paid run is.

On the same example index, `run make --config tests/data/configs/harness-rerank.json --name rerank --baseline <run id of the first run>`, with the other options as above, makes a run with the stand-in reranker: it prints `reranking: stand-in-rerank-n6, 6 candidates, first 3 to generation` and records the six candidates of each question, their scores, and the three passages passed to generation. The reranker of a real recipe runs on the CPU with `onnxruntime`, which comes with an optional extra:

```sh
uv sync --locked --extra rerank
python -m wixqa_rag rerank fetch --recipe ce-minilm-l6-n50
python -m wixqa_rag rerank check --config evals/configs/exp-rerank-n50.json --set golden-001
```

`rerank fetch` fetches the files of the recipe from Hugging Face at its pinned revision into `data/models/ce-minilm-l6-n50/` and keeps each only when its size and its SHA-256 are those of the recipe; it needs no key. `rerank check` needs the pinned dataset and the index `wixqa-001`: it scores the 50 longest passages of the index against the longest question of the set twice, prints the time of each round and whether the scores of the two rounds are equal, and calls no provider. Both run on GitHub, where the agents' workspaces cannot reach Hugging Face ([`specs/007-exp-reranker/quickstart.md`](specs/007-exp-reranker/quickstart.md)).

Building and auditing the index of the pinned dataset needs a PostgreSQL with pgvector, and building also needs a key of the embedding provider. The steps, on GitHub Actions and on a computer, are in [`specs/001-corpus-and-audit/quickstart.md`](specs/001-corpus-and-audit/quickstart.md); the names of the two settings, which `run make` also reads, are in `.env.example`.

## How we work

Spec-driven development with GitHub Spec Kit, plus seven additions of our own. They are listed in `PROJECT.md` under "Process".
