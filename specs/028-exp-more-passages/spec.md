# Feature Specification: More passages in the context (k = 30 and k = 40)

**Feature Branch**: `028-exp-more-passages`

**Created**: 2026-12-18

**Status**: Approved by the owner on 2026-12-18 (in chat, in Russian: "Готовь #1 и #2 в разных ветках, делай платный прогон. ... \"Да\" на платные прогоны.", and "Твои рекомендации" in answer to the proposals: k = 30 and k = 40, the baseline without the article selection, a judging on *correct* of each run, at most 3 US dollars in all for this experiment and the neighbouring-passages experiment of spec 027). The baseline `20261217T055646Z-baseline-noselect` was accepted on 2026-12-18 in branch `026-baseline-noselect` (pull request #67), from which this branch starts.

**Input**: The owner's request of 2026-12-18: give the generator more passages. The baseline `baseline-006` (spec 026) passes the first 20 passages of the reranked order of the reranker's 50 candidates to generation (`retrieval.top_k` = 20, `context.passages` = `all-retrieved`). Its run `20261217T055646Z-baseline-noselect` has every gold article in the generation list for 172 of 200 questions and in the 50 candidates for 191. The hypothesis to test: some of the 19 questions whose gold articles are among the candidates but below position 20 are answered correctly when more of the reranked order reaches generation, without losing questions to the added noise.

## Clarifications

1. **One parameter, two values.** `exp-passages-k30` and `exp-passages-k40` are `baseline-006` with `retrieval.top_k` 30 and 40, and their names; nothing else changes. k stays at most 50, the candidates of the recipe `ce-minilm-l6-int8-rrf-n50` (`making`, the check of k against the recipe).
2. **No code change.** k is already a field of the config; the bound of a question grows with k (`bounds.generation_input_limit`) and stays far below the budget: about 0.016 US dollar at k = 20 (record of `20261217T055646Z-baseline-noselect`), so about 0.024 at k = 30 and 0.032 at k = 40 (estimate, no run).
3. **Free replay, not a measurement of answers.** From the recorded scores of the 50 candidates of `20261217T055646Z-baseline-noselect`, the order of the rule `rrf-c60-first-top_k` gives the recorded generation list for 200 of 200 questions. Questions with every gold article in the first k: k = 20: 172 (multi-article 28 of 41), k = 30: 183 (30), k = 40: 188 (34), k = 50: 191 (36). Whether answers improve is known only from a judged run.
4. **The baseline.** A run is an experiment on the current baseline of `evals/baseline.json` (Principle VI): `20261217T055646Z-baseline-noselect` (`baseline-006`), accepted on 2026-12-18. Against it each config differs in one parameter, `retrieval.top_k`; against J (`baseline-005`) it would differ in two and be refused.
5. **Answer quality decides.** Each run is judged with `judge-002` on *correct* (spec 022). The verdict rests on *correct*, compared with the judging of `20261217T052126Z-exp-noselect-large` (`20261217T053234Z-judge-002-noselect`, 98 of 200), the judged run of the same config as `baseline-006`, unless the owner chooses to judge the baseline run itself.
6. **Budgets.** Each run: 1.00 US dollar, the default of `run make` (expected about 0.18 at k = 30 and 0.24 at k = 40, from the median of 6,048 input tokens of generation at k = 20 scaled by k; estimate, no run). Each judging: 1.00 US dollar (expected about 0.35, as `20261217T053234Z-judge-002-noselect` spent 0.34657; the judge does not read the context; estimate, no run).

## Requirements

- **FR-001**: `evals/configs/exp-passages-k30.json` and `evals/configs/exp-passages-k40.json` MUST equal `evals/configs/baseline-006.json` but for `name` and `retrieval.top_k` (30 and 40).
- **FR-002**: `specs/028-exp-more-passages/runs.json` MUST ask for the runs `exp-passages-k30` and `exp-passages-k40`, each against the current baseline.
- **FR-003**: Each run MUST be made once by its label `run:<name>`, at most 1.00 US dollar, with the owner's go-ahead (given 2026-12-18).
- **FR-004**: After a run is recorded, a judging entry `judge-002-k30` or `judge-002-k40` of the kind `judging`, with the judge config `judge-002`, the run's identifier, `"other_than_baseline": true` and `budget_usd` 1.00, MUST be added to `runs.json` and made by its label.
- **FR-005**: The result in `experiment.md` MUST give, from the records: *correct* of each run and of the comparison judging in the three breakdowns, gained and lost on *correct* with an exact sign test, `no_answer`, `all_found` of the generation list, cost, latency median and p95, and TPR and TNR of *correct* with the calibration note.
- **FR-006**: No recorded run, judging, the golden set, the calibration set, `evals/baseline.json` and the dataset MUST change in this branch beyond what spec 026 adds.

## Acceptance Checks

- **AC-001**: `python -c "import json,sys; b=json.load(open('evals/configs/baseline-006.json')); b.pop('name'); r=[]; [r.append((lambda c: (c.pop('name'), c['retrieval'].__setitem__('top_k', 20), c==b)[2])(json.load(open(f'evals/configs/exp-passages-k{k}.json')))) for k in (30, 40)]; sys.exit(0 if all(r) else 1)"` → exit code 0
- **AC-002**: `LABEL=run:exp-passages-k30 BRANCH=028-exp-more-passages bash .github/scripts/read-run-request.sh` → exit code 0, `config=evals/configs/exp-passages-k30.json` and `baseline=20261217T055646Z-baseline-noselect`; the same for k40.
- **AC-003** (paid, at most 1.00 US dollar each, once, by the label): each run is complete, passes `run check`, and names one changed parameter, `retrieval.top_k`, against the baseline.
- **AC-004** (paid, at most 1.00 US dollar each, once, by the label): `judge make` of each judging entry → `judging complete: yes`, `judge check: passed`.
- **AC-005**: `test -z "$(git diff --name-status origin/026-baseline-noselect HEAD -- evals/runs evals/golden evals/calibration dataset.json | grep -v '^A')"` → exit code 0

## Assumptions

- Costs and latencies above are estimates from the records of k = 20; no run of k = 30 or 40 exists yet.
