# Quickstart: Experiment 2, the article title at the start of each passage

**Feature**: `005-exp-title-in-passage` | **Date**: 2026-11-30 | **Plan**: [plan.md](plan.md)

Part B has run. Its step 1 is workflow run 46377672270, started on 2026-11-30, on the commit `612e8c2`, which held the tests of this feature and none of its code (research.md, section 10). Its step 2 built `wixqa-002`: workflow run 46383326327, started on 2026-11-30, recorded by commit `67665ba`. Its step 4 made the run `20261130T085525Z-exp-title`: workflow run 46385713461, started on 2026-11-30, recorded by commit `4f60a7e`. Steps 5 to 7 are written in sections 6 and 7 of `experiment.md`, and the owner's decision of 2026-11-30, not adopted, in section 8. Step 8 waits for the commit that runs the tests marked `experiment` again (tasks.md, T040).

## Part A: without a key, nothing spent

In a checkout with a PostgreSQL with pgvector, `DATABASE_URL` set and `OPENAI_API_KEY` unset; start with `data/indexes/titled-a/`, `data/indexes/titled-b/` and `data/runs/` absent and a store that holds neither index.

1. Build the two example indexes:
   `python -m wixqa_rag index build --data-dir tests/data/titled --index titled-a --stand-in tests/data/stand-in`, then the same with `--index titled-b --splitting title-line-pack-v1`. The lines `splitting rule:` name the two rules; both print `passages: 3`.
2. Compare the two build records: they differ in `index`, `splitting.rule`, `tokens_embedded`, `cost_usd`, `started_at` and nothing else that FR-007 lists (AC-001).
3. Make a run with each index, the second naming the first as its baseline:
   `python -m wixqa_rag run make --config tests/data/configs/titled-a.json --data-dir tests/data/titled --sets-dir tests/data/sets --set titled --stand-in tests/data/stand-in --runs-dir data/runs --name ta`, then the same with `--config tests/data/configs/titled-b.json --name tb --baseline "$(ls data/runs | grep -- '-ta$')"`. The output has `changed parameter: index, "titled-a" -> "titled-b"`.
4. Compare: `python -m wixqa_rag run compare --runs-dir data/runs --sets-dir tests/data/sets --first <ta> --second <tb>` prints `compared: 2`, `left out: 0`, `gained: 1` (`ttq-001`), `lost: 0`.
5. An unknown rule (`--splitting no-such-rule`) ends with `index build: not carried out`; `titled-a` built again with `--splitting title-line-pack-v1` ends with `index build: refused` (AC-002).
6. `python -m pytest -m "not provider and not real_data and not paid and not experiment"` passes.

## Part B: the steps on GitHub

The build and the run have the owner's go-ahead of 2026-11-30. Before each label: the head of the pull request on GitHub equals the local head (compare the two hashes); from the moment a label is set until its recording job has ended, nothing is pushed; afterwards the branch is pulled.

1. **The corpus check, free** (red phase). Set `acceptance:full`. Read the lines of the corpus check in the job log (research.md, section 3). The run is red because the test of AC-006 fails at the unknown option; nothing is embedded. The spec agent writes the numbers into research.md, section 10, and tells the owner the articles whose first line does not match their url.
2. **The build of `wixqa-002`, paid** (after the review). Set `acceptance:full` on the reviewed head. The test of AC-006 builds the index; the workflow adds `evals/indexes/wixqa-002/build.json`, `audit.json` and `snapshot.json` in one commit and creates the release `index-wixqa-002`. Pull.
3. **Check the index records, free**: the command of AC-008.
4. **The experiment run, paid.** Set `run:exp-title`. The job makes the run of AC-007 and adds its record. Pull.
5. **Read the result** from the recorded files and the job logs:
   - `python -m wixqa_rag run check`, then `run check --run <id>`;
   - `python -m wixqa_rag run compare --first 20261129T223523Z-baseline --second <id>`;
   - `python -m wixqa_rag run report --run <id>` and `--per-question`, for both runs.
6. **Count the distinct articles of each generation list**, for both runs: `python -c "import collections, json, sys; c = collections.Counter(len(set(e['generation_list'])) for e in map(json.loads, open(sys.argv[1])) if e['generation_list'] is not None); print(sorted(c.items(), reverse=True))" evals/runs/<id>/results.jsonl`. For the baseline it prints `[(5, 123), (4, 57), (3, 17), (2, 3)]` (spec 004, experiment.md, section 1).
7. **Record** the identifiers in section 6 of `experiment.md`, the result in section 7, and the line `- Repeat run (spec 004):` with the identifier from spec 004's `experiment.md`.
8. `python -m pytest -m "not real_data and not paid"` passes (AC-005), with AC-008 to AC-010.

The estimate of both paid steps together is about 0.097 to 0.100 US dollar (research.md, section 7). If the build or the run fails or stops at its budget, nothing is compared, and the owner is told before another attempt.
