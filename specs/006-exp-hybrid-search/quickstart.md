# Quickstart: Experiment 3, hybrid retrieval

**Feature**: `006-exp-hybrid-search` | **Date**: 2026-11-30 | **Plan**: [plan.md](plan.md)

What has run: steps 1 to 5 of part A were run on 2026-11-30 with the code of commit `4408ac1` (*N* = 50) in a workspace with a PostgreSQL, with the outcomes written below; step 6 is the workspace tier, green in `checks` run 46388887572 on that commit (3483 passed). Part B was made on GitHub: the depth check `20261130T090238Z-depth` (workflow run 46386798759), the owner's *N* = 50, and the experiment run `20261130T093313Z-exp-hybrid` (workflow run 46391508178); the result and the owner's decision are in sections 7 and 8 of experiment.md. Step 7 of part B (AC-005 with AC-008, AC-009 and AC-012 in a tier) waits for T053.

## Part A: without a key, nothing spent

In a checkout with a PostgreSQL with pgvector, `DATABASE_URL` set and `OPENAI_API_KEY` unset; start with `data/runs/` and `data/diagnostics/` absent.

1. Build the example index: `python -m wixqa_rag index build --data-dir tests/data/harness --index harness --stand-in tests/data/stand-in`.
2. The depth check on the example: `python -m wixqa_rag retrieval depth --data-dir tests/data/harness --sets-dir tests/data/sets --set harness --index harness --stand-in tests/data/stand-in --out-dir data/diagnostics --name depth`. It prints `keyword side: hybrid-rrf-v1, 6 passages, configuration english`, `left out: 1` (`hxa-005`) and `depth check: done`, and writes `data/diagnostics/<id>-depth/` with three files.
3. A dense run and a hybrid run on it (only once *N* is set, research.md, section 5): `python -m wixqa_rag run make --config tests/data/configs/harness.json --data-dir tests/data/harness --sets-dir tests/data/sets --set harness --stand-in tests/data/stand-in --runs-dir data/runs --name dense`, then the same with `--config tests/data/configs/harness-hybrid.json --name hybrid --baseline "$(ls data/runs | grep -- '-dense$')"`. The second prints `changed parameter: retrieval.method, null -> "hybrid-rrf-v1"`.
4. Compare: `python -m wixqa_rag run compare --runs-dir data/runs --sets-dir tests/data/sets --first <dense> --second <hybrid>` prints `compared: 7`, `hxa-005` under `left out:`, `hxa-002`, `hxa-004` and `hxb-002` under `gained:`, `hxa-003` under `lost:`, and `run compare: done`.
5. The refusals of AC-004 end with `run make: refused` and leave `data/runs/` as it was.
6. `python -m pytest -m "not real_data and not paid and not experiment"` passes.

## Part B: on GitHub, in this order

Both paid steps have the owner's go-ahead of 2026-11-30. Before each label: the reviewed head is pushed, and the head of the pull request on GitHub equals the local head (compare the hashes); no push from the moment a label is set until its recording job has ended; then pull.

1. **The depth check.** Set the label `run:depth`. The job types `retrieval depth --set golden-001 --index wixqa-001 --name depth` (AC-011) and adds `evals/diagnostics/<id>-depth/` to the branch. About 0.00007 US dollar (an estimate).
2. **The owner chooses *N*** from the result, presented by the spec agent in plain words; the spec agent writes the amendment of FR-002, step 1, and of section 2 of `experiment.md`; the owner approves it.
3. **The value in the code.** `hybrid.CANDIDATES_PER_LIST` is set to that value; the test that compares it with the spec passes; the review checks that diff.
4. **The experiment run.** Set the label `run:exp-hybrid`. The job makes the run of AC-007 with `--baseline 20261129T223523Z-baseline` and adds the record. About 0.037 to 0.054 US dollar (an estimate).
5. **Read the results** from the recorded files and the job logs: `python -m wixqa_rag run check`, `run check --run <id>`, `run compare --first 20261129T223523Z-baseline --second <id>`, `run report --run <id>` and `--per-question` for both runs.
6. **Record** the identifiers in section 6 of `experiment.md` and the result in section 7, with spec 004's measured difference and the note that *N* was chosen on `golden-001`.
7. `python -m pytest -m "not real_data and not paid"` passes (AC-005), with AC-008, AC-009 and AC-012.

If a step stops at its budget or fails, nothing is compared, and the owner is told before another attempt.
