# Quickstart: End-to-end skeleton

**Feature**: `003-end-to-end-skeleton` | **Date**: 2026-11-29 | **Plan**: [plan.md](plan.md)

How to see, end to end, that this feature works. Part A runs on example data with stand-ins in place of the two providers: no key, nothing spent. Part B is the way the study makes its paid runs: on GitHub, started by a person, each with the owner's go-ahead.

On 2026-11-29 part A was run step by step on commit `2858e39`, in an agent's workspace with PostgreSQL 16.2 and pgvector 0.6.2, with `OPENAI_API_KEY` unset; every step gave the outcome stated below. `checks` uses PostgreSQL 18 with pgvector 0.8.7; its run 46296782088 on the same commit, started on 2026-11-29, passed with 3045 tests passed and 25 deselected, the selection of step 12. Part B has run once, step by step. Its step 2 was workflow run 46317986894 of `acceptance`, started on 2026-11-29: the test of AC-032 passed, with 0.00026068 US dollar spent of a budget of 0.01; in step 3 the output was read from the job's log, because the artifact could not be downloaded in the agents' workspaces. Its step 5 was workflow run 46318578972 on commit `9fdbb45`, started on 2026-11-29: it made the run `20261129T223523Z-baseline` on the 200 questions of `golden-001`, ending with `run make: done`, and commit `e4d69d3` recorded it in `evals/runs/`. In step 6 `run report` printed answered 167, no_answer 33, error 0, timeout 0, call_limit 0; on the generation list, which is the retrieved list with k = 5, mean share_found 0.6317 and all_found 118 of 200 (single-article 105 of 159, multi-article 13 of 41); `spent_usd` 0.03684222 of a budget of 1.00; median latency 1.445 s, p95 2.047 s. In step 7 the owner accepted the run as the baseline on 2026-11-30 (`PROJECT.md`). No judge and no hand label exist, so nothing says whether an answer is correct: the numbers are retrieval at article level and the statuses. No held-out set has been run, and no experiment exists.

## A. On example data, with stand-ins

### What is needed

uv, as the README describes, and for steps 4 to 12 a PostgreSQL with pgvector that `DATABASE_URL` names, as for the integration tests of spec 1. The address below is the one `checks` uses; for another PostgreSQL, put its connection string in its place:

```sh
uv sync --locked
source .venv/bin/activate
export DATABASE_URL=postgresql://postgres@localhost:5432/wixqa
```

No provider key: the commands below are typed with `OPENAI_API_KEY` unset. `data/` is outside version control and is not cleaned by the commands; remove `data/runs` and `data/runs-budget` before a second pass. The tests of step 12 use the same two folders and remove them, with the records of steps 5 and 8 in them.

### Without a database

| # | Command | Expected outcome |
|---|---|---|
| 1 | `python -m wixqa_rag run check --runs-dir tests/data/runs-invalid-003 --sets-dir tests/data/sets --run 20261105T100000Z-example-e` | `incomplete run: 3 of 8 questions asked`, `run check: passed` |
| 2 | `python -m wixqa_rag run compare --runs-dir tests/data/runs-invalid-003 --sets-dir tests/data/sets --first 20261101T100000Z-example-a --second 20261105T100000Z-example-e` | Exit code 2; a reason that names `example-e` as an incomplete run; `run compare: refused` |
| 3 | `python -m wixqa_rag run make --config tests/data/configs/harness.json --data-dir tests/data/harness --sets-dir tests/data/sets --set harness --stand-in tests/data/stand-in --name harness` | Exit code 2; `reason: a run with stand-ins is not written to evals/runs`; `run make: refused` |

### With a database

The commands below share two pieces, written once here:

```sh
MAKE="python -m wixqa_rag run make --sets-dir tests/data/sets --set harness --stand-in tests/data/stand-in"
DATA="--data-dir tests/data/harness"
```

| # | Command | Expected outcome |
|---|---|---|
| 4 | `python -m wixqa_rag index build --data-dir tests/data/harness --index harness --stand-in tests/data/stand-in` | `embedding model: stand-in-embedding`, `articles: 6`, `tokens embedded: 300`, `index build: done`; a second time `index: harness (already complete)` |
| 5 | `$MAKE $DATA --config tests/data/configs/harness.json --runs-dir data/runs --name harness` | `question set: harness (golden)`, `audit outcome: passed`, `status, all questions: 8 questions, answered 4, no_answer 1, error 1, timeout 1, call_limit 1`, `calls counted at their bound: 5`, `record check: passed`, `run make: done`. The run takes a little more than two seconds: the time limit of `hxb-001` |
| 6 | `python -m wixqa_rag run report --runs-dir data/runs --sets-dir tests/data/sets --run "$(ls data/runs)" --per-question` | `generation list, all questions: 7 questions, mean share_found 0.6667, all_found 4 of 7 (0.5714)`; `retrieval misses: 3`; `cost_usd answering, all questions: 8 questions, total 0.00868000, per question 0.00108500`; `hxa-005: error; generation list absent; retrieved list absent` |
| 7 | Open `data/runs/<run id>/results.jsonl` | Eight lines in the order of the set. The entry of `hxa-001` holds the context with three passages numbered `[1]` to `[3]`, the answer, and three sources with their urls; the entry of `hxa-004` holds the answer `I don't know.` and no sources |
| 8 | `$MAKE $DATA --config tests/data/configs/harness-budget.json --runs-dir data/runs-budget --budget-usd 0.012 --name budget; echo "exit code $?"` | `bound of a question: 0.00900000`, `questions asked: 3`, `questions not asked: 5`, `spent_usd: 0.00400000`, a reason that names the budget, `run make: stopped`, `exit code 3` |
| 9 | `python -m wixqa_rag run check --runs-dir data/runs-budget --sets-dir tests/data/sets` | `runs: 1`, `failed runs: 0`, `incomplete runs: 1`, `run check: passed` |
| 10 | `$MAKE $DATA --config tests/data/configs/harness-budget.json --runs-dir data/runs-budget --budget-usd 0.005 --name too-little` | Exit code 2; `reason: the budget 0.00500000 does not cover one question, whose bound is 0.00900000`; `run make: refused`; `data/runs-budget` holds what it held |
| 11 | `$MAKE --data-dir tests/data/harness-one-more-article --config tests/data/configs/harness.json --runs-dir data/runs --name one-more` | Exit code 2; `missing from index: 1`, `hx-007`, `audit outcome: failed`, `run make: not carried out`; `data/runs` holds what it held |
| 12 | `pytest -m "not provider and not real_data and not paid and not baseline"` | Every test that needs neither a key nor the dataset host passes, and the tests marked `paid` and `baseline` are left out: the 31 acceptance tests AC-001 to AC-031 of this feature among them, and every test of specs 1 and 2 of that tier |

## B. The paid runs, on GitHub

Nothing is installed on a computer, and no key leaves GitHub. The provider key is the repository secret that spec 1 uses. **Each step that calls a provider starts only with the owner's go-ahead for that step.**

Before the first paid step, a person opens the provider's pricing page and reads the standard prices of `gpt-6-luna` and `text-embedding-3-small`. If they differ from `evals/configs/baseline-001.json` (0.10 and 0.50; 0.02), the config and `example-provider.json` are corrected in a commit of their own before anything is paid for (research.md, section 3).

| # | Who | What | Expected outcome |
|---|---|---|---|
| 1 | The owner | Go-ahead for the three-question check. Its budget is 0.01 US dollar | |
| 2 | A person | The label `acceptance:paid` on the pull request | The workflow builds the example index of spec 1, which embeds a few hundred tokens, and runs the test of AC-032: `questions: 3`, a `status,` line with `error 0`, `record check: passed`, `run make: done`. Nothing is recorded in the repository |
| 3 | An agent | Reads the output of the run and its three entries, which the workflow keeps as an artifact | `calls above their bound: 0` and `replies off price: 0`; `reasoning_tokens` 0 in every entry; the reported model name; the input and output tokens of three real questions, which are the first measurement behind the estimate of research.md, section 8. If one of the two counts is not 0, the work stops and the owner is told: the bound or the price of a token does not hold as planned |
| 4 | The owner | Go-ahead for the baseline run. Its budget is 1.00 US dollar; the estimate of research.md, section 8, is between 0.06 and 0.16, and it is an estimate | |
| 5 | A person | The label `run:baseline` on the pull request | The workflow restores the index `wixqa-001` from its snapshot, fetches the dataset, and types `python -m wixqa_rag run make --config evals/configs/baseline-001.json --set golden-001 --name baseline` once. The output: `question set: golden-001 (golden)`, `questions: 200`, `audit outcome: passed`, the three bounds, the `status,` line, `spent_usd:` not above `1.00000000`, `record check: passed`, `run make: done`. One commit adds `evals/runs/<run id>/` to the branch |
| 6 | An agent | `python -m wixqa_rag run check`, `python -m wixqa_rag run check --run <run id>` and `python -m wixqa_rag run report --run <run id>`, in a workspace with the branch | `failed runs: 0`, `runs on held-out sets: 0`; a line `incomplete runs:` only when an earlier attempt stopped at its budget; for the run, `questions: 200`, `run check: passed` and no line `incomplete run:`; the report with both retrieval metrics in the three breakdowns, the cost and the latency. These are the first numbers of the study |
| 7 | The owner | Reads the report and says whether this run is the baseline (FR-026) | The acceptance is recorded in `PROJECT.md` with the run identifier, in the same pull request: one line under "Decided", `` - Baseline run: `<run id>`, accepted by the owner on <YYYY-MM-DD>. `` From then on the command of AC-034 finds the run by this line |

If the run of step 5 ends with `run make: stopped`, the workflow still records it, and its job is marked as failed: the record shows how many questions were asked and what was spent, the run is not the baseline, and the owner decides what follows. If it ends as not carried out, nothing was recorded; the output states the reason and what was spent.

A second attempt is a new run with a new identifier and a new go-ahead. The first record stays in the registry as it is; `PROJECT.md` names only the run that the owner accepts.
