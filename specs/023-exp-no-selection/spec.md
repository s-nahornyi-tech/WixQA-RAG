# Feature Specification: The baseline without the selection of one passage per article

**Feature Branch**: `023-exp-no-selection`

**Created**: 2026-12-17

**Status**: Approved by the owner on 2026-12-17 (in chat, in Russian: "Запускай", the go-ahead for this experiment, its run and its judging). The branch starts from `022-judge-correct-j-vs-k20`, because the judging of this spec uses `judge-002` (spec 022); it is brought up to date with `main` once pull request #63 is merged.

**Input**: The owner's request of 2026-12-17, after the judgings of spec 022. On *correct*, the baseline J (`20261216T125736Z-baseline-large`) accepted 75 of 200 answers and the former baseline k20 (`20261215T142345Z-baseline-k20`) 85 of 200, although J's generation list holds every gold article for 180 questions and k20's for 158. Of the 22 questions that J lost against k20, 19 have every gold article in both generation lists, and the judge's reasons name missing conditions (a period, a plan, a requirement of a document). Of the 11 questions that only J answers "I don't know.", 9 have every gold article in J's generation list. The hypothesis to test: the selection `articles-v1` of spec 014, which keeps only the first passage of each article, removes passages that the answer needs.

## Clarifications

### Choices of this spec (owner's go-ahead of 2026-12-17; each chosen as a starting point, no run)

1. **One parameter.** The config `exp-noselect-large` is `baseline-005` without `retrieval.selection`; nothing else changes. Without the setting the pipeline passes the first 20 passages of the reranked order of the reranker's 50 candidates to generation, as the run `20261215T171658Z-exp-rrf-int8-k20` did with the small embedding model; several passages of one article and passages of `feature_request` articles may be among them.
2. **No code change.** The pipeline reads a config without the setting as before spec 014 (spec 014, FR-001).
3. **Answer quality decides, not retrieval.** The run is judged with `judge-002` on *correct* (spec 022), and the verdict rests on *correct*. The retrieval metrics are reported next to it: dropping the selection is expected to lower `all_found` of the generation list, since fewer distinct articles reach generation.
4. **Budgets.** The run: 1.00 US dollar, the default of `run make` (expected about 0.13, as J's 0.13535478; estimate, no run). The judging: 1.00 US dollar (expected about 0.34, as J's judging 0.339285; estimate, no run).

## Requirements

- **FR-001**: `evals/configs/exp-noselect-large.json` MUST equal `evals/configs/baseline-005.json` but for its name and the absence of `retrieval.selection`.
- **FR-002**: One run `exp-noselect-large` on `golden-001`, against the current baseline of `evals/baseline.json`, MUST be made on GitHub Actions by the label `run:exp-noselect-large`, with the owner's go-ahead (given 2026-12-17).
- **FR-003**: After the run is recorded, a judging entry `judge-002-noselect` of the kind `judging`, with the judge config `judge-002`, the run's identifier, `"other_than_baseline": true` and `budget_usd` 1.00, MUST be added to `runs.json` and made by its label.
- **FR-004**: The result in `experiment.md` MUST give, from the records: *correct* of the run and of J (`20261216T231234Z-judge-002-large`) in the three breakdowns, gained and lost on *correct*, the counts of `no_answer`, TPR and TNR of *correct* of the new judging with the calibration note, and the retrieval report of `run compare` against the baseline.
- **FR-005**: No recorded run, judging, the golden set, the calibration set, `evals/baseline.json` and the dataset MUST change. The baseline is not replaced by this spec; that is the owner's decision after the result.

## Acceptance Checks

- **AC-001**: `python -c "import json,sys; a=json.load(open('evals/configs/baseline-005.json')); b=json.load(open('evals/configs/exp-noselect-large.json')); a.pop('name'); b.pop('name'); a['retrieval'].pop('selection'); sys.exit(0 if a==b else 1)"` → exit code 0
- **AC-002** (paid, at most 1.00 US dollar, once, by the label): `python -m wixqa_rag run make --config exp-noselect-large` on GitHub Actions → a complete run that passes `run check` and names one changed parameter, `retrieval.selection`, against the baseline
- **AC-003** (paid, at most 1.00 US dollar, once, by the label): `judge make` of the entry `judge-002-noselect` → `judging complete: yes`, `judge check: passed`
- **AC-004**: `test -z "$(git diff --name-status main HEAD -- evals/runs evals/golden evals/calibration evals/baseline.json dataset.json | grep -v '^A')"` → exit code 0

## Evidence

The records of the run and of its judging under `evals/runs/<run id>/`, and the result in `experiment.md`, section 7.
