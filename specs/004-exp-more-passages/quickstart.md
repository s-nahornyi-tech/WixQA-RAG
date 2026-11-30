# Quickstart: Experiment 1, more passages (k = 10)

**Feature**: `004-exp-more-passages` | **Date**: 2026-11-30 | **Plan**: [plan.md](plan.md)

Part A was run step by step on 2026-11-30 in an agent's workspace with a PostgreSQL, on the code of commit `594d7ae`, which `checks` run 46327868050 passed; each step gave the outcome written below. Part B was made on GitHub: the repeat run `20261130T003933Z-baseline-repeat` (workflow run 46330154427) and the experiment run `20261130T004700Z-exp-k10` (workflow run 46330899788) are recorded in `evals/runs/`, and their result is in section 7 of [experiment.md](experiment.md).

## Part A: without a key, nothing spent

In a checkout with a PostgreSQL with pgvector, `DATABASE_URL` set and `OPENAI_API_KEY` unset; start with `data/runs/` and `data/runs-budget/` absent.

1. Build the example index and make a run with k = 3:
   `python -m wixqa_rag index build --data-dir tests/data/harness --index harness --stand-in tests/data/stand-in`, then `python -m wixqa_rag run make --config tests/data/configs/harness.json --data-dir tests/data/harness --sets-dir tests/data/sets --set harness --stand-in tests/data/stand-in --runs-dir data/runs --name base`.
2. Make the run with k = 4 on it: the same `run make` with `--config tests/data/configs/harness-k4.json --name k4 --baseline "$(ls data/runs | grep -- '-base$')"`. The output has `changed parameter: retrieval.top_k, 3 -> 4` and ends with `run make: done`.
3. Compare: `python -m wixqa_rag run compare --runs-dir data/runs --sets-dir tests/data/sets --first <base> --second <k4>` prints `compared: 7`, `left out: 1`, `gained: 1` (`hxa-002`), `lost: 0`.
4. The refusals of AC-003 to AC-006 each end with `run make: refused` and exit code 2, and write nothing: `data/runs/` keeps its two runs, and `data/runs-budget/` of AC-006 holds only the run that stopped at its budget.
5. `python -m pytest -m "not provider and not real_data and not paid"` passes. The tests marked `provider` are left out because they need the key; the tests marked `experiment` read the two recorded runs and section 7 of `experiment.md`, and pass once those are on the branch.

## Part B: the paid runs on GitHub

Both have the owner's go-ahead of 2026-11-30. Before each label:

- the reviewed head is pushed, and the head of the pull request on GitHub equals the local head (compare the two hashes);
- no push is made from the moment a label is set until its recording job has ended; afterwards, pull the commit that the job added before the next push.

1. **The repeat run.** Set the label `run:baseline-repeat`. The job makes `run make --config evals/configs/baseline-001.json --set golden-001 --name baseline-repeat` (AC-012) and adds the record to the branch.
2. **The experiment run.** After the first job has ended and its commit is pulled, set the label `run:exp-k10`. The job makes the run of AC-009 with `--baseline 20261129T223523Z-baseline` and adds the record.
3. **Read the results** from the recorded files and the job logs; the artifacts cannot be downloaded in an agent's workspace:
   - `python -m wixqa_rag run check`, then `run check --run <id>` for each new run;
   - `python -m wixqa_rag run compare --first 20261129T223523Z-baseline --second <repeat>` and the same with `<exp-k10>`;
   - `python -m wixqa_rag run report --run <id>` and `--per-question` for the three runs.
4. **Record** the identifiers in section 6 of `experiment.md`, and the measured difference and the result in section 7, the measured difference first.
5. `python -m pytest -m "not real_data and not paid"` passes (AC-007), with AC-010, AC-011 and AC-013.

The estimate of the cost of the two runs together is about 0.10 US dollar (research.md, section 4). If a run stops at its budget or fails, nothing is compared, and the owner is told before another attempt.
