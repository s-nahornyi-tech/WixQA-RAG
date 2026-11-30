# WixQA-RAG

What actually makes a support knowledge-base assistant answer better? An open, reproducible study on the [WixQA](https://huggingface.co/datasets/Wix/WixQA) dataset: every design decision is backed by a measurement you can re-run.

**Status:** early. The dataset is pinned, and the retrieval index of the corpus is built and audited: 6,221 articles in 11,656 passages, with zero mismatches against the dataset (records in [`evals/indexes/wixqa-001/`](evals/indexes/wixqa-001/)). The three question sets are fixed and recorded in [`evals/golden/`](evals/golden/): the golden set `golden-001` with 200 questions (100 of `wixqa_expertwritten` and 100 of `wixqa_simulated`, drawn with a recorded seed; 159 single-article and 41 multi-article), the held-out set `held-out-001` with the other 200 questions of the same two parts (162 single-article and 38 multi-article), and the synthetic held-out set `synthetic-001` with 300 questions of `wixqa_synthetic`, all single-article. Each record can be produced again and checked against the dataset (`set build`, `set check`), and the audit of the index passed with each of the three sets on 2026-11-27 (workflow run 46016911377). The form of a run record is fixed, and a record can be checked against its own results, reported and compared with another run on the same question set (`run check`, `run report`, `run compare`). The end-to-end pipeline exists: `run make` audits the index, retrieves passages for each question of a set, generates an answer with its sources, keeps the run within its budget, and writes and checks the run record. The config of the baseline is [`evals/configs/baseline-001.json`](evals/configs/baseline-001.json): `text-embedding-3-small` and `gpt-6-luna` on the index `wixqa-001`, with 5 passages for each question. A check with the real providers on three questions came first: workflow run 46317986894, started on 2026-11-29, spent 0.00026068 US dollar of a budget of 0.01; it is not recorded in the repository. The baseline run [`20261129T223523Z-baseline`](evals/runs/20261129T223523Z-baseline/) was made by workflow run 46318578972 on commit `9fdbb45`, started on 2026-11-29, recorded by commit `e4d69d3`, and accepted by the owner as the baseline on 2026-11-30 (`PROJECT.md`). It asked the 200 questions of `golden-001`: answered 167, no_answer 33, error 0, timeout 0, call_limit 0. On the list passed to generation, which is the retrieved list of 5 passages: mean share_found 0.6317, all_found 118 of 200; single-article 105 of 159, multi-article 13 of 41. It spent 0.03684222 US dollar of a budget of 1.00; median latency 1.445 s, p95 2.047 s (`run report --run 20261129T223523Z-baseline`). What these numbers are not: no judge and no hand label exist, so nothing says whether an answer is correct; "answered" means only that the pipeline returned an answer. The numbers are retrieval at article level and the statuses. No held-out set has been run. The first experiment, [more passages](specs/004-exp-more-passages/experiment.md), was adopted by the owner on 2026-11-30 (10 passages instead of 5; it enters the combination run and does not become the starting point of the other experiments). `run make --baseline <run id>` makes a run that is recorded as an experiment on a baseline run, and refuses one whose config differs from the baseline's in no parameter or in more than one. Two more runs of `golden-001` are recorded, each made on GitHub with the owner's go-ahead and compared with the baseline run: the repeat run [`20261130T003933Z-baseline-repeat`](evals/runs/20261130T003933Z-baseline-repeat/), the config `baseline-001` once more, which gave the same lists for all 200 questions (gained 0, lost 0), while 20 questions changed status between `answered` and `no_answer`; and the experiment run [`20261130T004700Z-exp-k10`](evals/runs/20261130T004700Z-exp-k10/), the config [`exp-k10`](evals/configs/exp-k10.json) with 10 passages instead of 5, which gained 23 questions and lost 0 (all_found 141 of 200; multi-article 16 of 41) and spent 0.06530682 US dollar. The baseline stays `20261129T223523Z-baseline`. The third experiment, [hybrid retrieval](specs/006-exp-hybrid-search/experiment.md), is measured and was not adopted by the owner on 2026-11-30, as its decision rule gives. A config can name the method `hybrid-rrf-v1` in `retrieval.method`, which fuses the dense list with a list of PostgreSQL's built-in full-text ranking by Reciprocal Rank Fusion, with 50 candidates per list, and passes the first 5 fused passages to generation. The number of candidates was chosen by the owner from the depth check [`20261130T090238Z-depth`](evals/diagnostics/20261130T090238Z-depth/) (`retrieval depth`, which records where the gold articles stand in each list; workflow run 46386798759, spent 0.00007192 US dollar). The experiment run [`20261130T093313Z-exp-hybrid`](evals/runs/20261130T093313Z-exp-hybrid/), made by workflow run 46391508178 on commit `4408ac1` and recorded by commit `487f225`, gained 12 questions and lost 24 against the baseline run (all_found 106 of 200; multi-article 9 of 41), answered 167, no_answer 33, and spent 0.03669842 US dollar; median latency 1.829 s. The depth check had forecast the same 106 questions.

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
| `evals/` | Everything used to measure quality: the golden set and the two held-out sets, the pipeline configs, hand labels, the run registry, and the records of indexes. Three question sets, three configs and three runs are recorded; there are no labels yet |
| `evals/golden/` | The records of the question sets: the golden set `golden-001` and the two held-out sets `held-out-001` and `synthetic-001`, each with its selection rule, its seed and the list of its questions |
| `evals/configs/` | The pipeline configs, one file each: the models, the prompts, the retrieval settings, the limits and the prices of a run. `baseline-001.json` is the config of the baseline run `20261129T223523Z-baseline`; `exp-k10.json` is the same config with 10 passages, the config of the first experiment; `exp-hybrid.json` is the same config with the method `hybrid-rrf-v1`, the config of the third experiment, used by the run `20261130T093313Z-exp-hybrid` |
| `evals/diagnostics/` | The results of depth checks of retrieval alone (`retrieval depth`), one folder each; not a run registry, and no run is compared with them. None is recorded yet |
| `evals/runs/` | The run registry: one folder per run, holding its config (`run.json`), one entry per question (`results.jsonl`) and its summary (`summary.json`). It holds three runs: the baseline `20261129T223523Z-baseline`, the repeat run `20261130T003933Z-baseline-repeat` and the experiment run `20261130T004700Z-exp-k10`. An experiment run names its baseline in `config.experiment` |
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

The first checks one of the example datasets and ends with `dataset check: passed`. The second checks an example question set against its example dataset, and the third checks four example run records; both end with `passed`. The fourth checks the run registry of the study and reports `runs: 3`, then `run check: passed`. The fifth checks an example record of an incomplete run, one that stopped at its budget: `incomplete run: 3 of 8 questions asked`, then `run check: passed`. The last runs the tests that need neither a database, nor a key, nor the dataset host. It also leaves out the tests of two markers: `paid`, the test that calls the generation provider and spends money, which runs only on GitHub when a person starts it; `baseline`, the tests that read the record of the baseline run that `PROJECT.md` names; and `experiment`, the tests that read the records of the first experiment and its experiment document. More steps on example data, with the outcome to expect from each, are in [`specs/002-evaluation-harness/quickstart.md`](specs/002-evaluation-harness/quickstart.md). Without activating the environment, put `uv run` in front of a command.

Making a run needs a PostgreSQL with pgvector. On example data, stand-ins take the place of both providers, so no key is read and nothing is spent:

```sh
python -m wixqa_rag index build --data-dir tests/data/harness --index harness --stand-in tests/data/stand-in
python -m wixqa_rag run make --config tests/data/configs/harness.json --data-dir tests/data/harness --sets-dir tests/data/sets --set harness --stand-in tests/data/stand-in --runs-dir data/runs --name harness
```

The first builds an example index with the stand-in embedding; the second makes a run of the eight example questions on it and ends with `run make: done`. On the same index, `python -m wixqa_rag retrieval depth --data-dir tests/data/harness --sets-dir tests/data/sets --set harness --index harness --stand-in tests/data/stand-in --out-dir data/diagnostics --name depth` makes the depth check of the example and ends with `depth check: done` ([`specs/006-exp-hybrid-search/quickstart.md`](specs/006-exp-hybrid-search/quickstart.md)). The same `run make` with `--config tests/data/configs/harness-k4.json --name k4 --baseline <run id of the first run>` makes an experiment run on it and prints `changed parameter: retrieval.top_k, 3 -> 4` ([`specs/004-exp-more-passages/quickstart.md`](specs/004-exp-more-passages/quickstart.md)). A run with stand-ins, or on data other than the pinned dataset, is refused when its record would go to `evals/runs/`, so the example run names another directory with `--runs-dir`. These steps and the others of this feature, with the outcome to expect from each, are in [`specs/003-end-to-end-skeleton/quickstart.md`](specs/003-end-to-end-skeleton/quickstart.md). The baseline run was made on GitHub (part B of that file), with the owner's go-ahead; every paid run is.

Building and auditing the index of the pinned dataset needs a PostgreSQL with pgvector, and building also needs a key of the embedding provider. The steps, on GitHub Actions and on a computer, are in [`specs/001-corpus-and-audit/quickstart.md`](specs/001-corpus-and-audit/quickstart.md); the names of the two settings, which `run make` also reads, are in `.env.example`.

## How we work

Spec-driven development with GitHub Spec Kit, plus seven additions of our own. They are listed in `PROJECT.md` under "Process".
