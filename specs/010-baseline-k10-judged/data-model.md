# Data model: A new baseline with ten passages, judged

No new kind of record. The feature adds one pipeline config, one request file, two lines of `PROJECT.md` and their readers, one line of `judge report`, one test marker, and the records that the existing commands write.

## The pipeline config `baseline-002`

File `evals/configs/baseline-002.json`, written once by the coding agent (T017).

| Field | Value |
|---|---|
| `name` | `baseline-002` |
| `retrieval.top_k` | `10` |
| every other field | the value of `evals/configs/baseline-001.json`, in the same order and form |

Rules: AC-001 holds (only `name` and `retrieval.top_k` differ from `baseline-001`); the file has the form that `pipelineconfig.read` accepts; it names no reranker (`reranking.enabled: false`), so the job "make a run" installs nothing extra (research.md, section 1).

## The request file `runs.json`

File `specs/010-baseline-k10-judged/runs.json` (T018), in the form of spec 004's data-model.md and spec 009's contracts/workflow.md:

```json
{
  "runs": [
    {
      "name": "baseline-k10",
      "config": "baseline-002",
      "baseline": false
    },
    {
      "kind": "judging",
      "name": "judge-001",
      "judge_config": "judge-001"
    }
  ]
}
```

| Label | Outputs of `read-run-request.sh` (AC-008) |
|---|---|
| `run:baseline-k10` | `config=evals/configs/baseline-002.json`, `name=baseline-k10`, `baseline=` (empty), `artifact=run-baseline-k10` |
| `run:judge-001` | `kind=judging`, `name=judge-001`, `judge_config=evals/judges/judge-001.json`, `artifact=judging-judge-001`; no `config` |
| `run:baseline` | as today: `config=evals/configs/baseline-001.json`, `name=baseline`, `baseline=`, `artifact=baseline-run` |

*Changed on 2026-12-06, issue #38, by the owner's decision of 2026-12-04 (task 2 of the plan of that day, without a spec of its own):* a `judging` entry also has the field `run`, the run identifier of the run it judges, with a record `evals/runs/<run>/run.json`, and may have `other_than_baseline`, only `true`: the owner's explicit choice to judge a run that is not the current baseline. `read-run-request.sh` refuses, before anything is installed, an entry without `run`, a run that is not recorded, and a run that is not the current baseline of `evals/baseline.json` unless `other_than_baseline` is `true`; its outputs do not change. The judging step passes that run to `judge make`, with `--other-than-baseline` when the entry says `true`, instead of reading the current baseline. In the registry of the study `judge make` refuses, before any call, a run that is not the current baseline without that option (step J1) and a run that already has a complete judging with a judge config of the same name (step J2). The judging entry of this feature's `runs.json` names the run it judged. The example above is the file as it was approved; since then its judging entry also has `"run": "20261203T154719Z-baseline-k10"`. The outputs of the table do not change.

## The new baseline run

Written by `run make` in the job "make a run" and added to the branch by the job "record the run" (T023): `evals/runs/<YYYYMMDDTHHMMSSZ>-baseline-k10/` with `run.json`, `results.jsonl`, `summary.json` in the format of spec 002. What this spec requires of it (AC-002, AC-003): `pipeline_config` `baseline-002`; `config.retrieval.top_k` 10; index `wixqa-001`; `config.experiment` `null` and no key `combination`; `uncommitted_changes` false; question set `golden-001` (golden), 200 entries, none `not_asked`; `budget_usd` 1.0 and `spent_usd` at most 1.0.

States: recorded and complete → accepted by the owner (T026, T029) → judged (T032). A run that stopped at its budget is recorded, named incomplete, and goes no further (spec, Edge Cases).

## The two lines of `PROJECT.md`

Written by the spec agent after the owner's acceptance (T029), in the list under `### Decided`, in this order, the first in place of the line that is there today:

```
- Baseline run: `<new run id>`, accepted by the owner on <YYYY-MM-DD>.
- Former baseline run: `20261129T223523Z-baseline`, accepted by the owner on 2026-11-30, replaced on <YYYY-MM-DD>.
```

The two days are the day of the owner's acceptance. Rules: exactly one line of each form (AC-005); each starts at the first column; the identifier stands between the only two backticks; the line ends with the full stop and nothing else stands on it.

| Line | Shell reader (as the checks type it) |
|---|---|
| `- Baseline run:` | `` sed -n 's/^- Baseline run: `\([^`]*\)`, accepted by the owner on [0-9]\{4\}-[0-9]\{2\}-[0-9]\{2\}\.$/\1/p' PROJECT.md `` (unchanged, spec 003, AC-034) |
| `- Former baseline run:` | `` sed -n 's/^- Former baseline run: `\([^`]*\)`, accepted by the owner on 2026-11-30, replaced on [0-9]\{4\}-[0-9]\{2\}-[0-9]\{2\}\.$/\1/p' PROJECT.md `` (AC-005) |

*Changed on 2026-12-04, issue #37:* the checks no longer read these lines with `sed`. They read `evals/baseline.json`: the current baseline with `` jq -r '.baselines[] | select(.replaced == null) | .run' evals/baseline.json `` and the former one with `` jq -r '.baselines[] | select(.accepted == "2026-11-30") | .run' evals/baseline.json ``. `python -m wixqa_rag baseline check` reads the two lines with the readers of `src/wixqa_rag/baselines.py`, which replace those of `tests/conftest.py` named below, and confirms that they agree with the file. The table above is how the checks read the lines until then.

Python readers for tests (T027, `tests/conftest.py`): beside `BASELINE_LINE` and `read_baseline_record`, a `FORMER_BASELINE_LINE`

```
- Former baseline run: `(?P<run>[0-9]{8}T[0-9]{6}Z-[a-z0-9]+(?:-[a-z0-9]+)*)`, accepted by the owner on (?P<accepted>[0-9]{4}-[0-9]{2}-[0-9]{2}), replaced on (?P<replaced>[0-9]{4}-[0-9]{2}-[0-9]{2})\.
```

and `read_former_baseline_record(project_file)` with the same rules as `read_baseline_record` (at most one line that starts with `- Former baseline run: `; under `### Decided`; of the form; no line is no defect). `tests/acceptance/_judge_checks.py` gets the same change for its `BASELINE_RUN` expression and `baseline_run_of_project`.

Other changes of `PROJECT.md` that wait for the acceptance (spec, P1, P2, P4): the sentence of P1 at the end of the line "Reference of the experiments"; the line "Cost of the baseline run" renamed "Cost of the former baseline run", followed by a line with the cost of the new run from its record (T029), to which the cost of its judging is added after the judging (T034).

## The 15 checks of FR-009

Changed by the testing agent in T027 (tests) and by the spec agent in T029 (the command text in each spec):

| Spec | Check | Test file | How it reads the line today |
|---|---|---|---|
| 003 | AC-034 | `tests/acceptance/test_s3_ac_034_baseline_record.py` | `sed` of the command; `read_baseline_record` |
| 004 | AC-010 | `tests/acceptance/test_s4_ac_010_experiment_run_record.py` | `sed` of the command (`b=`) |
| 004 | AC-011 | `tests/acceptance/test_s4_ac_011_experiment_document_result.py` | the commands of AC-010 |
| 004 | AC-013 | `tests/acceptance/test_s4_ac_013_repeat_run.py` | `sed` of the command (`b=`) |
| 005 | AC-009 | `tests/acceptance/test_s5_ac_009_experiment_run_record.py` | `sed` of the command |
| 005 | AC-010 | `tests/acceptance/test_s5_ac_010_experiment_document_result.py` | the commands of AC-009 |
| 006 | AC-008 | `tests/acceptance/test_s6_ac_008_experiment_run_record.py` | `sed` of the command |
| 006 | AC-009 | `tests/acceptance/test_s6_ac_009_experiment_document_result.py` | the commands of AC-008 |
| 007 | AC-009 | `tests/acceptance/test_s7_ac_009_experiment_run_record.py` | `sed` of the command |
| 007 | AC-010 | `tests/acceptance/test_s7_ac_010_experiment_document_result.py` | the commands of AC-009 |
| 008 | AC-010 | `tests/acceptance/test_s8_ac_010_combination_run_record.py` | `sed` of the command |
| 008 | AC-011 | `tests/acceptance/test_s8_ac_011_experiment_document_result.py` | the commands of AC-010 |
| 009 | AC-016 | `tests/acceptance/test_s9_ac_016_baseline_judging_record.py` | `_judge_checks.BASELINE_RUN`, `baseline_run_of_project` |
| 009 | AC-017 | `tests/acceptance/test_s9_ac_017_baseline_judging_report.py` | the same |
| 009 | AC-018 | `tests/acceptance/test_s9_ac_018_threshold_recorded.py` | the same |

The testing agent confirms the list with `grep -rln "Baseline run" tests/acceptance` at T027 and reports any test that reads the line of the repository's `PROJECT.md` and is not in it. Helper modules that these tests share (`_experiment_document.py`, `_combination_document.py`) are read for the same expression. The five checks of paid steps that also contain the line stay as written (research.md, section 3).

## The judging of the new baseline

Written by `judge make` in the job "make a run" and added by the job "record the judging" (T032): `evals/runs/<new run id>/judgings/<YYYYMMDDTHHMMSSZ>-judge-001/` with `judging.json`, `items.jsonl`, `questions.jsonl`, `summary.json` in the format of spec 009. What this spec requires (AC-009): calibration set `calibration-001`, judge config `judge-001`, `items.judged` 400, `complete` true, `budget_usd` 2.0, `spent_usd` at most 2.0. The former baseline keeps its one judging `20261201T161935Z-judge-001` (AC-011).

## The line of `judge report` for `no_answer`

(research.md, section 6; contracts/commands.md)

```
correct, no_answer of the run: <n> of <d> questions
```

`<n>`: the entries of the run whose status is `no_answer`; `<d>`: the questions of the run's question set. Printed right after `correct, multi-article questions: …`, only when the three lines of *correct* are printed.

## The marker `replacement`

`pyproject.toml`, `[tool.pytest.ini_options] markers`:

```
"replacement: needs the new baseline run of spec 010, its judging, the lines of the replacement in PROJECT.md, or the texts that report them",
```

Carried by the tests of T006, T007, T008, T010, T011 and T014. Excluded from `checks` and from the scopes `example` and `full` of `acceptance` from T021 until T035.

## The texts

`evals/README.md`, a new section `## Baselines` (T034): for the former and the new baseline, side by side, the values that FR-015 lists, each with its denominator, copied from `run report` and `judge report`; the comparison with `exp-k10` (AC-004) and the count of questions whose lists differ (research.md, section 8), each with its command; the judging of the new baseline with TPR and TNR, the calibration note, and each figure or its withholding line; the count of `no_answer` next to the figure of *correct*. `README.md`: the status paragraph. `PROJECT.md`: P4.

## The results manifest and the README section (amendment D)

`evals/results-manifest.json` and the section `## Results` of `README.md`, built by `scripts/render_results.py` (`912ce14`). The fields, their rules and the three states of the manifest are in contracts/results.md:

| Field | Kind | Rule (contracts/results.md) |
|---|---|---|
| `ResultsManifest.baseline` | run identifier | the run of the line `- Baseline run:` of `PROJECT.md` |
| `ResultsManifest.runs[].role` | one of `baseline`, `former-baseline`, `candidate`, `repeat`, `change`, `combination` | exactly one `baseline`; at most one `former-baseline`; at most one `candidate`; never `candidate` with `former-baseline`; agrees with `run.json` |
| `ResultsManifest.runs[].decision` | `adopted`, `not adopted` or `null` | `null` for every role but `change` and `combination` |
| `ResultsManifest.runs[].compared_with` | run identifier or `null`; absent for `change` and `combination` | a run of the manifest with the role `baseline` or `former-baseline`, not the run itself |

States: 1 (from T021b), 2 candidate (from T023a), 3 replaced (from T029).
