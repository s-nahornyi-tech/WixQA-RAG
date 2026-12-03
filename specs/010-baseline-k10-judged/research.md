# Research: A new baseline with ten passages, judged

**Feature**: `specs/010-baseline-k10-judged` | **Date**: 2026-12-02 | **Spec**: [spec.md](spec.md), approved by the owner on 2026-12-02

Every number below is one of three things, and says which: a value read from a record of the repository (with its file), a value computed in the planning workspace from such records by a method stated here, or an estimate. No run and no judging of this spec exists. Facts about the provider could not be read again on the day of this plan; they are listed under "Not checked" with the run that confirms them.

## 1. The config `baseline-002` and the run `baseline-k10`

**Decision**: `evals/configs/baseline-002.json` is `evals/configs/baseline-001.json` with `"name": "baseline-002"` and `"retrieval": {"top_k": 10}`, every other byte the same (two spaces of indent, the keys in the same order, a newline at the end). The run is made by the label `run:baseline-k10`, which reads the entry `baseline-k10` of `specs/010-baseline-k10-judged/runs.json`: config `baseline-002`, `"baseline": false`.

**Rationale**:

- The owner decided both names on 2026-12-02 (spec, "Clarifications", choices 1 and 2).
- `diff evals/configs/baseline-001.json evals/configs/exp-k10.json` prints exactly two differences, the name and `top_k` (run in the planning workspace on 2026-12-02). So `baseline-002` is also `exp-k10` with another name, and AC-001 compares it with `baseline-001` as the spec writes.
- An entry with `"baseline": false` makes the request that `run:baseline-repeat` of spec 004 made: `run make` is typed without `--baseline`, so the run names no baseline and no experiment, and prints no line `baseline:` or `changed parameter:` (`src/wixqa_rag/making.py`, lines 530 to 550, read on 2026-12-02). That is what AC-002 and AC-003 require.
- `.github/scripts/read-run-request.sh` already reads such an entry and the kind `judging` (read on 2026-12-02). No change to the script or to `acceptance.yml` is needed for either label; AC-008 checks the outputs.

**Alternatives considered**: reusing `run:baseline` with another config: refused, since FR-005 requires that `run:baseline` keeps doing what it does today. An entry with `"baseline": true`: it would make the new run an experiment of the former baseline, which FR-002 forbids.

## 2. The bound and the cost of the run

**Decision**: The run uses the budget 1.00 US dollar (the value of `run make` when none is given). The bound of one question is expected to be 0.00877476 US dollar, the bound that `20261130T004700Z-exp-k10` recorded.

**Rationale**: `run make` computes the bound of a question from `retrieval.top_k`, the instructions, the prices, `limits.max_calls`, the longest passage of the index, the longest URL of the corpus and the longest question of the set (`src/wixqa_rag/making.py`, lines 569 to 591; `src/wixqa_rag/bounds.py`). The name of the config is not part of it. `baseline-002` and `exp-k10` differ only in the name, use the same index `wixqa-001`, the same corpus and the same question set, so the same bound is computed (FR-004). Cross-check: the bounds recorded for `baseline-001` (0.00527526) and `exp-k10` (0.00877476) differ by 0.0034995 = 3 calls × 5 more passages × 2,333 bytes × 0.10 US dollar per million, so one passage with its URL and layout is bounded at 2,333 bytes.

**Estimate, not a measurement**: about 0.065 US dollar, the recorded spend of `exp-k10` (0.06530682). The run stops at its budget only if it has spent more than 1.00 − 0.00877476 = 0.99122524 before a question, about 15 times the estimate.

## 3. When the 15 earlier checks move to `- Former baseline run:`

FR-009 lists 15 checks: AC-034 of spec 003; AC-010, AC-011, AC-013 of spec 004; AC-009, AC-010 of spec 005; AC-008, AC-009 of spec 006; AC-009, AC-010 of spec 007; AC-010, AC-011 of spec 008; AC-016, AC-017, AC-018 of spec 009. Their tests are the 15 files listed in data-model.md, "The 15 checks of FR-009".

**Decision**: The testing agent changes the 15 tests in task T027, after the owner has said that the new run is accepted (T026) and before the two lines are written into `PROJECT.md` (T029). The red run of T028 shows them failing because `PROJECT.md` has no line `- Former baseline run:` yet; T029 makes them pass. The text of the 15 checks in the seven spec files is changed in T029 by the spec agent, in the same push as the lines.

**Rationale**: Until the replacement, the line `- Baseline run:` names the former baseline, and the 15 tests as they are check the right records. Moving them earlier would make them fail, or need to be left out of every tier, during the paid run and the owner's review of it, so the checks of specs 3 to 9 would protect nothing while the registry receives its eighth run. Moving them at the replacement keeps them running until the last moment, gives them a red run on GitHub Actions (tests first) and ends with a green run once the lines exist.

**Alternatives considered**: (a) moving them with the other tests at the start and marking them `replacement`: they would be left out of `checks` for the whole paid phase. (b) A reading that falls back on `- Baseline run:` when no `- Former baseline run:` exists: it passes before and after, but FR-009 says the checks read the line `- Former baseline run:`, and a fallback would hide a missing line.

**What else depends on the line** (FR-009: "the plan finds every other check and test"), searched with `grep -rn "Baseline run"` over `tests/`, `src/`, `.github/` and `specs/` on 2026-12-02:

- Five checks of paid steps contain the line, each "made once, not repeated by a test suite": AC-009 of spec 004, AC-007 of spec 005, AC-007 of spec 006, AC-008 of spec 007, AC-009 of spec 008. They describe a command typed once, on a day when the line named the former baseline; no test types them. They stay as written: FR-009 does not list them, and a run is never made again (constitution, "Run Record Format").
- `.github/scripts/read-run-request.sh` (an entry with `"baseline": true` and the kind `judging`) and the step "Read the run and the calibration set of the judging" of `.github/workflows/acceptance.yml`: after the replacement they read the new baseline, which is what the judging of this spec and the next experiment need. They do not change. Their unit tests (`tests/unit/test_read_run_request.py`, `tests/unit/test_read_run_request_kinds.py`) write their own `PROJECT.md` in a temporary folder and do not change.
- `tests/unit/test_baseline_line.py` and `read_baseline_record` of `tests/conftest.py` read files written for the test; they stay. The reader of the new line is added beside them (data-model.md).
- No code under `src/` reads `PROJECT.md`.
- The data-model of spec 003 says that no other line of `PROJECT.md` starts with `- Baseline run: `; `- Former baseline run: ` does not, and `grep -c '^- Baseline run: '` counts only the first line (tried on a file written for the purpose on 2026-12-02: 1 and 1).

## 4. How a test reads the former baseline

**Decision**: The shell commands of the 15 checks replace the expression of the line `- Baseline run:` by the expression of AC-005 of this spec for the line `- Former baseline run:`. Where a test reads the line in Python (`tests/conftest.py`, `tests/acceptance/_judge_checks.py`), a second reader with the same rules reads the new form (data-model.md, "The two lines of `PROJECT.md`"). The assertion of each test that the identifier is `20261129T223523Z-baseline`, where it has one, stays.

**Rationale**: The checks keep checking what they check today (FR-009); only the line they find it on changes.

## 5. The marker `replacement` and the tiers

**Decision**: A new marker `replacement: needs the new baseline run of spec 010, its judging, the lines of the replacement in PROJECT.md, or the texts that report them`. The marker is added in Setup (T003) without any exclusion; the red run of all new tests on GitHub Actions comes next (T016); then the DevOps agent adds `and not replacement` to the selection of `checks.yml` and of the scopes `example` and `full` of `acceptance.yml` (T021); the exclusion is removed in a commit of its own once the judging and the texts are on the branch (T035).

**Rationale**: The order of work asks for a red run on GitHub Actions before any code. The tests of AC-003, AC-004, AC-005, AC-010 and AC-012 and the record test of AC-009 can only pass after the paid steps and the owner's acceptance; without the exclusion, `checks` would be red during the paid phase, and the paid labels require a green head (quickstart.md). This is the way spec 009 handled its marker `judging` (its tasks T004 and T071), with the red run moved before the exclusion.

**Alternatives considered**: the exclusion from the start, as in spec 009: no red run of these tests on GitHub Actions. No marker: `checks` red for days.

## 6. The count of `no_answer` next to the figure of *correct* (FR-016, AC-010)

**Finding**: `judge report` of spec 009 prints the three lines `correct, <breakdown> questions: <n> of <d> (<share>)` and nothing about `no_answer` (`src/wixqa_rag/judgereport.py`, lines 296 to 312, read on 2026-12-02). FR-016 and AC-010 require the count of `no_answer` of the run next to the figure. So `judge report` needs one addition. The spec's Assumption that the paid steps "use the commands of specs 003 and 009 as they are" holds for `run make` and `judge make`, which do not change; the report is not a paid step.

**Decision**: Right after the three lines of *correct*, and only when they are printed, `judge report` prints one line `correct, no_answer of the run: <n> of <d> questions`, where `<n>` is the number of entries of the run with the status `no_answer` and `<d>` the number of questions of its set (contracts/commands.md). Nothing else in the output changes. When *correct* is withheld, the line is not printed: FR-016 asks for it "where the share of `correct` is printed".

**Rationale**: A line of its own keeps every line that the tests of spec 009 look for unchanged; they test lines by membership (`tests/unit/test_judge_report.py`, read on 2026-12-02). The line is computed from the run's entries, which `judging.Run` already holds.

**Alternatives considered**: appending the count to the line `correct, all questions:`: it would change a line that the tests of spec 009 compare exactly. Printing it in `run report` only: that is not "next to" the figure.

This changes no requirement of spec 009 and is within FR-016 of this spec; the code review agent checks that nothing else in the output changed.

## 7. The judging: bound, estimate, input limit (FR-012)

**Method.** Computed in the planning workspace on 2026-12-02 with `wixqa_rag.judgeconfig` (`message`, `input_limit`, `request_bound`) and `evals/judges/judge-001.json`, from: the 178 answered questions of `20261130T004700Z-exp-k10` (same config, so the nearest record of what the new run will hold), the question and gold-answer texts recorded in the judging `20261201T161935Z-judge-001` (for the 11 answered questions of `exp-k10` that the former baseline did not answer, the mean lengths, 85 and 689 bytes, are used), and the tokens that judging reported.

**Measured in the former judging** (read from `evals/runs/20261129T223523Z-baseline/judgings/20261201T161935Z-judge-001/questions.jsonl`): 4.71 bytes per input token for *correct* and 4.78 for *grounded*; 51.5 and 50.6 output tokens per request; one call per request. Recomputing that judging's cost from these counts gives 0.4750, its recorded 0.475033.

| Quantity | Value | Kind |
|---|---|---|
| Answers to judge | about 178 (178 in `exp-k10`; it changes between runs) | estimate |
| Cost of judging the answers | about 0.75 US dollar | estimate |
| Cost of judging the calibration set | about 0.52 (recorded 0.524968 for the same 400 items; the judge is not repeatable word for word, so the output tokens can differ) | estimate |
| Whole judging | about 1.28 of the budget 2.00, a margin of about 0.72 | estimate |
| Bound of the judging (`bound_of_the_judging_usd`, 3 calls per request) | about 20.7: about 11.9 for the answers and 8.84 for the items | computed; the items' part is the recorded 16.664337 minus 7.827429 recomputed for the former answers |
| Largest bound of one answer | about 0.097 | computed |
| Largest input limit of one request | about 21,100 tokens (a *grounded* request; the largest context of `exp-k10` has 19,276 bytes) | computed |

**Reading of "fits the budget with a margin".** The bound of the judging is about ten times the budget by construction (every byte counted as a token, every reply at 400 tokens, every request at 3 calls), as in spec 009 (its research.md, section 7: 16.66 for the former judging). What keeps the spend within 2.00 is the stop of spec 009: before each item and each answer, the spend plus the bound of that unit is compared with the budget. With the estimate, the judging would stop early only if it spent more than 2.00 − 0.097 = 1.90, about 0.6 above the estimate. So the estimate fits the budget with a margin, the bound does not, and the stop protects the budget. The plan reads FR-012 this way (plan.md, "Points the spec leaves open", 2); the owner sees both numbers before the go-ahead (T031).

**Input limit.** `judge make` refuses, before any call, a request whose input limit is above 272,000 tokens (`LONGEST_INPUT` of `src/wixqa_rag/judgeconfig.py`, step in `src/wixqa_rag/judging.py`, line 680), the level above which the provider bills a request at a higher price (spec 009, research.md, section 2). No ten-passage context can be near it: a passage with its URL and layout is bounded at 2,333 bytes (section 2), so ten are at most 23,330 bytes, and a *grounded* request is then below 40,000 tokens even with a question of 5,000 bytes and an answer of 8,000 bytes (the longest recorded are 257 and 1,778). The provider's context window, 1,050,000 tokens, was read on 2026-11-30 (spec 009) and could not be read again today ("Not checked", 1).

**Recomputed on 2026-12-03 from the new run** (T031), by the same method, with the 178 answered questions of `20261203T154719Z-baseline-k10` instead of those of `exp-k10`: judging the answers about 0.75 US dollar (estimate); the calibration set about 0.52 (estimate; the two judgings of the same 400 items cost 0.524968 and 0.524218); together about 1.28 of 2.00. Bound of the judging about 20.71 (computed: 11.87 for the answers, 8.84 for the items); largest bound of one answer about 0.095; largest input limit of one request 21,113 tokens. The stop would come early only above a spend of about 1.90.

## 8. Whether the same config gives the same lists (FR-018, AC-004)

**Decision**: AC-004's `run compare` gives gained and lost on `all_found`. Whether the lists are the same is read from the two records with one command that writes nothing (quickstart.md, step 6): for each question, the generation list of `exp-k10` and of the new run are compared, and the identifiers of the questions whose lists differ are printed. The count and the identifiers go into `evals/README.md` next to the comparison, with the command. Where a list differs, the recorded similarities (`retrieved` of each entry) show whether the question vector differed.

**Rationale**: `all_found` can be the same for two different lists; FR-018 asks whether the lists are the same. A read of two recorded files needs no new command.

**Alternatives considered**: a new command `run lists`: more code for a one-time report; FR-019 keeps this spec small.

## 9. Where the results are written

**Decision**: `evals/README.md` gets a section "Baselines" with the former and the new baseline side by side (FR-015), the comparison with `exp-k10` (AC-004, section 8), and the judging (FR-015, FR-016) with the calibration note. `README.md` gets the new state in its status paragraph. `PROJECT.md` gets P4 (the cost lines). Every number is copied from the output of `run report`, `run compare` and `judge report` (AC-012).

## 10. For the next spec, not this one

A change of the generation model adds a price entry to the config (`prices`) besides `models.generation`. Before the experiment on the generation model is specified, its spec has to check how `run make --baseline` and `run check` count the changed parameters of such a config (`src/wixqa_rag/making.py`, lines 530 to 550): one parameter, as Principle VI requires, or two. This spec does not touch it (spec, Assumptions).

## 11. The results section of the README (amendment D)

**Finding** (code review of `542f9be`, 2026-12-03): `scripts/render_results.py` of `912ce14` refuses a registry in which a run folder has no manifest entry, allows exactly one role `baseline`, and computes every row against it (lines 121 to 131 and `render`). Its test runs in `checks`.

**Decision** (amendment D, approved by the owner on 2026-12-03; contracts/results.md): two new roles, `candidate` and `former-baseline`; a field `compared_with` for the rows whose `run.json` names no baseline; the rows of experiments and the combination compared with the baseline that their own `run.json` names; the manifest's `baseline` equal to the line `- Baseline run:`. The manifest entry of the new run is committed by the coding agent right after the record (T023a), and the swap of roles in the same commit as the two lines of `PROJECT.md` (T029).

**Rationale**: The run's identifier is known only after the run, so no entry can be written before it. Reading the baseline of a change from its own `run.json` keeps one source for it, the record, which is never edited. The swap in the commit of the lines keeps the README's labels and `PROJECT.md` in agreement on every commit. The commit of the record is not used by any task, so no head that a task uses has a red `checks`.

**Alternatives considered**: (a) The recording job writes the manifest entry and runs the script: the job that may write to the repository would run the repository's code, which the workflow avoids today (its comment: it "runs no code of the repository"), and its label and role would be a choice made by a workflow. (b) The new run as `baseline` at once: compares the five experiments with it (FR-008, Principle VI). (c) A role for every row's reference in the manifest, including the experiments: a second source for what `run.json` already records.

## Facts checked

| Fact | Source | Checked on |
|---|---|---|
| `baseline-001.json` and `exp-k10.json` differ only in `name` and `retrieval.top_k` | `diff` of the two files | 2026-12-02 |
| `run make` prints no `baseline:` or `changed parameter:` line without `--baseline` | `src/wixqa_rag/making.py`, lines 530 to 550 | 2026-12-02 |
| The bound of a question does not depend on the config's name | `src/wixqa_rag/making.py`, lines 569 to 591; `src/wixqa_rag/bounds.py` | 2026-12-02 |
| `exp-k10` recorded bound 0.00877476, spent 0.06530682, 178 answered, 22 `no_answer`, 141 of 200 `all_found` | `evals/runs/20261130T004700Z-exp-k10/run.json`, `summary.json` | 2026-12-02 |
| `read-run-request.sh` reads an entry `{"name", "config", "baseline": false}` and the kind `judging` | `.github/scripts/read-run-request.sh` | 2026-12-02 |
| The judging workflow reads the run from the line `- Baseline run:` | `.github/workflows/acceptance.yml`, step "Read the run and the calibration set of the judging" | 2026-12-02 |
| `grep -c '^- Baseline run: '` does not count a line `- Former baseline run: `; the two `sed` expressions of AC-005 read their identifiers | the commands on a file written for the purpose | 2026-12-02 |
| `judge make` refuses a request above 272,000 input tokens before any call | `src/wixqa_rag/judgeconfig.py` (`LONGEST_INPUT`), `src/wixqa_rag/judging.py`, line 680 | 2026-12-02 |
| `judge report` prints no count of `no_answer` | `src/wixqa_rag/judgereport.py`, lines 296 to 312 | 2026-12-02 |
| The former judging: 400 items, 167 questions judged, 0.475033 and 0.524968 spent, bound 16.664337, one call per request | its `summary.json`, `judging.json`, `questions.jsonl` | 2026-12-02 |
| The tests of spec 009 test the report's lines by membership | `tests/unit/test_judge_report.py`, `tests/acceptance/test_s9_ac_011_judge_report_threshold_050.py` | 2026-12-02 |
| The job "make a run" has a limit of 240 minutes | `.github/workflows/acceptance.yml`, job `make-run` | 2026-12-02 |
| `render_results.py` refuses a run folder without a manifest entry and allows one role `baseline`; its test runs in `checks` | `scripts/render_results.py`, `load_runs`; `tests/unit/test_render_results.py` (no marker) | 2026-12-03 |
| The experiment runs name their baseline in `config.experiment.baseline`, the combination in `config.combination.baseline`; the repeat run names none | their `run.json` | 2026-12-03 |
| The record job copies files and calls git, and runs no code of the repository | `.github/workflows/acceptance.yml`, job `record-run` | 2026-12-03 |
| Standard price of `gpt-6.1-terra`: input 1.00, output 5.00 US dollars per million tokens, as `evals/judges/judge-001.json` records | https://developers.openai.com/api/docs/pricing, read by the orchestrating agent through web search (not by a person) | 2026-12-03 |
| The new run `20261203T154719Z-baseline-k10`: 178 answered, 22 `no_answer`, 141 of 200 `all_found`, spent 0.06496252, bound of a question 0.00877476; its generation lists differ from those of `exp-k10` on 3 questions | its `run.json`, `summary.json`; quickstart.md, step 6 | 2026-12-03 |
| `checks.yml` fetches the whole history (AC-006 needs `7fde34f`) | `.github/workflows/checks.yml`, `fetch-depth: 0` | 2026-12-02 |

## Not checked

| What | Why not | What confirms it |
|---|---|---|
| 1. The provider's page of `gpt-6.1-terra` still gives a context window of 1,050,000 tokens and the 272,000 level | Read on 2026-11-30 (spec 009, research.md, "Facts checked"), not read again. The price was read again on 2026-12-03 ("Facts checked") | The judging's line `replies off price` (T032); a request above the level is refused by `judge make` before any call |
| 2. The prices of `gpt-6-luna` and `text-embedding-3-small` in `baseline-002` | Not read again; they are those of `baseline-001` and `exp-k10`, whose replies were all at price (`replies_off_price: 0`) | The run's line `replies off price` (T023) |
| 3. The cost of the run and of the judging | Estimates only | `spent_usd` of the run (T023) and of the judging (T032) |
| 4. That the new run's lists equal those of `exp-k10` | Needs the run | Section 8, after T023 |
| 5. That no earlier test notices an eighth run in the registry | The registry-wide tests read every run; none was found that counts runs, but not every test was read | The `checks` run on the head that holds the recorded run (T024) |
| 6. That a push made with the workflow's token starts no `checks` run on the record commit | GitHub's documented rule for `GITHUB_TOKEN`, not read again on this day | Not needed for safety: no task uses that head (contracts/results.md); the `checks` run of T023a's head is the one reported |
