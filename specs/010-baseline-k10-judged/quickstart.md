# Quickstart: A new baseline with ten passages, judged

How to check this feature, in order. Nothing of it has been run yet. Steps marked **paid** spend money at the provider and start only with the owner's go-ahead for that step.

## Part A: without a key, in a workspace

1. `uv sync --locked`
2. The config (AC-001): the command of AC-001 as the spec writes it → exit code 0.
3. The requests (AC-008): `LABEL=run:baseline-k10 BRANCH=010-baseline-k10-judged bash .github/scripts/read-run-request.sh`, then `LABEL=run:judge-001 …` and `LABEL=run:baseline …` → the outputs of data-model.md, "The request file `runs.json`".
4. The amendment (AC-013) and the recorded runs (AC-006): the commands as written → exit code 0.
5. The tests: `uv run pytest -m "not provider and not real_data and not paid and not reranker and not replacement"` → no test failed.

## Part B: on GitHub Actions, in order

| Step | What | Who | Result |
|---|---|---|---|
| 1 | `checks` green on the head; head on GitHub equals the local head | DevOps agent | the identifier of the `checks` run |
| 2 | The owner's go-ahead for the run (T022) | the owner | the day, in the pull request |
| 3 | **paid** Label `run:baseline-k10` (AC-002) | a person | the run recorded on the branch by the job "record the run"; the lines of AC-002 in the job log |
| 4 | Pull; `checks` green with the eighth run in the registry (T024) | coding agent | the identifier |
| 5 | AC-004: `run compare --first 20261130T004700Z-exp-k10 --second <new run id>` (before the replacement, with the identifier typed) | coding agent | compared, left out, gained, lost |
| 6 | Whether the lists are the same (FR-018), see below | coding agent | the count and the identifiers |
| 7 | The owner reads `run report` of the new run and steps 5 and 6 and says whether it is the baseline (T026) | the owner | the day of the acceptance |
| 8 | The 15 tests read `- Former baseline run:`; red run (T027, T028) | testing agent | the `checks` run, red for the reason "no line" |
| 9 | The lines of `PROJECT.md` and the 15 command texts (T029); `checks` green (T030) | spec agent, then DevOps agent | the identifier |
| 10 | AC-003, AC-005 in the workspace | coding agent | exit code 0 |
| 11 | The bound and the estimate of the judging before the owner; the model page read again (T031) | spec agent; a person | the owner's go-ahead |
| 12 | **paid** Label `run:judge-001` (AC-009) | a person | the judging recorded by the job "record the judging"; its two reports in the log |
| 13 | AC-010, AC-011 (scope `full` after T035, or a workspace with the pinned dataset copy) | coding agent | exit code 0; the lines |
| 14 | The texts (T034); the exclusion removed (T035); `acceptance:full` green | coding agent, DevOps agent | AC-012 green |

### Step 6: whether the same config gives the same lists

```bash
N=<new run id>
diff <(jq -c '[.question_id, .generation_list]' evals/runs/20261130T004700Z-exp-k10/results.jsonl) \
     <(jq -c '[.question_id, .generation_list]' "evals/runs/$N/results.jsonl") \
  | sed -n 's/^> \["\([^"]*\)".*/\1/p'
```

It prints the identifier of each question whose generation list differs, one per line, and writes nothing; `| wc -l` gives the count. Both files list the 200 questions of `golden-001` in the same order (spec 002). For a question that it prints, `jq` on the field `retrieved` of both entries shows the recorded similarities.
