# Feature Specification: A new baseline with the article selection and the fused reranker

**Feature Branch**: `016-baseline-fused`

**Created**: 2026-12-15

**Status**: Approved by the owner on 2026-12-15 ("make E the new baseline, run the baseline run"), with the six choices under "Clarifications" as written. The decision that this spec applies is recorded in section 8 of `specs/015-exp-fused-rerank/experiment.md`: the owner adopted `exp-fused-k20` on 2026-12-15 on the combination run `20261215T174007Z-exp-fused-k20`, compared with `20261215T142345Z-baseline-k20` ("Evidence"). The owner gave the go-ahead for the run on 2026-12-15 (budget 1.00 US dollar, config `baseline-004`, run `baseline-fused`). The run `20261215T223438Z-baseline-fused` (workflow run 49664466539) was made on 2026-12-15 and the owner accepted it as the baseline, dated 2026-12-16 (FR-007).

**Input**: The owner's request of 2026-12-15: make the adopted experiment E (`specs/015-exp-fused-rerank`, merged in pull request #55) the next baseline, and make the baseline run. A new baseline run is made on `golden-001` with the config of the run of E under a new name; the owner accepts it as the baseline; the next experiments are compared with it.

## Clarifications

### Choices of this spec, confirmed by the owner with the approval

1. **The adoption is the one already recorded.** Spec 015 records the owner's decision of 2026-12-15 to adopt `exp-fused-k20` (its section 8), and the results manifest already shows `20261215T174007Z-exp-fused-k20` as an adopted combination. This spec cites that decision (FR-001) and records no new one.
2. **A new run, not the run of E.** The run of E names a combination on `20261215T142345Z-baseline-k20`, and a baseline names no experiment and no combination (Principle VI). A new run costs about 0.13 US dollar (estimate, no run yet; "Assumptions") and also shows whether the config gives the same lists a second time.
3. **A new config `baseline-004`, a run named `baseline-fused`.** `baseline-004` is `exp-fused-k20` with its name, and nothing else changed. It therefore differs from `baseline-003` in its name and in the two adopted parameters, `retrieval.selection` (`articles-v1`) and `reranking.enabled` (`ce-minilm-l6-int8-rrf-n50`).
4. **`PROJECT.md` keeps two lines.** The line `- Baseline run:` names the new run, and the line `- Former baseline run:` names the baseline it replaces, `20261215T142345Z-baseline-k20`. The two earlier baselines stay in `evals/baseline.json` with their days and in the text of "Decided". This keeps the form of the two lines (spec 010, FR-007; spec 013, choice 4).
5. **The new baseline is not judged in this spec.** The owner did not ask for it.
6. **No amendment of the constitution.** Principle VI, "Replacing the baseline", already allows a third replacement: this spec only applies it.

## User Scenarios & Testing *(mandatory)*

The person who runs a command is the *operator*: the owner, an agent, or a reader of the repository.

**Words of this spec.**

- The *current baseline run* is `20261215T142345Z-baseline-k20`: the run of `baseline-003` (dense search, twenty passages), accepted by the owner on 2026-12-15.
- The *earlier baselines* are `20261129T223523Z-baseline` (accepted 2026-11-30, replaced 2026-12-03) and `20261203T154719Z-baseline-k10` (accepted 2026-12-03, replaced 2026-12-15).
- The *run of E* is `20261215T174007Z-exp-fused-k20`: the combination run of spec 015, config `exp-fused-k20`, which is `baseline-003` with `retrieval.selection` = `articles-v1` and `reranking.enabled` = `ce-minilm-l6-int8-rrf-n50`.
- The *new baseline run* is the run that this spec makes: the run of `baseline-004` on `golden-001`.

**What exists today.**

- `main` (`94ddabb`) holds the run of E and its manifest entry (role `combination`, decision `adopted`).
- The run of E, compared with the current baseline run on `all_found` of the generation list: 18 questions gained and 0 lost of 200; multi-article questions 29 of 41 against 26 of 41; single-article questions 147 of 159 against 132 of 159; median latency 2.281 against 1.858 seconds; cost 0.1325 against 0.1209 US dollar ("Evidence").
- `evals/results-manifest.json` allows several former baselines and a candidate next to them since spec 013.
- The approved checks of spec 013 find the run they check as "the current baseline". After the replacement those words name another run.

### User Story 1 - The adoption of E is on record (Priority: P1)

The run of E passes its check and stands in the results manifest as a combination adopted by the owner, citing spec 015.

**Why this priority**: Principle VI allows the replacement only after a decision that cites the run that measured the change. Every later step needs it.

**Independent Test**: AC-001 passes.

**Acceptance Scenarios**:

1. **Given** `main` at `94ddabb`, **When** the manifest is read, **Then** the run of E has the role `combination`, the decision `adopted` and the spec `specs/015-exp-fused-rerank/experiment.md`, and its run check passes.

---

### User Story 2 - The new baseline run is made (Priority: P2)

The operator makes one run of `baseline-004` on `golden-001`, on GitHub Actions, with the owner's go-ahead for that run. The run names no baseline, no experiment and no combination.

**Why this priority**: It is the run the owner asked for. The acceptance needs it.

**Independent Test**: After the run, its record is in the registry: 200 entries, none `not_asked`; it passes its check; it names no experiment and no combination; its config equals `exp-fused-k20` in everything but its name; it spent no more than 1.00 US dollar.

**Acceptance Scenarios**:

1. **Given** the owner's go-ahead and the approved spec, **When** the operator starts the run, **Then** exactly one run is made, with the config `baseline-004`, the question set `golden-001`, the index `wixqa-001` and the budget 1.00 US dollar; the workflow installs the extra `rerank` and fetches the model files of the recipe `ce-minilm-l6-int8-rrf-n50`, as for the run of E.
2. **Given** a run that ended complete, or stopped at its budget, **When** its record passes its check, **Then** the record is added to the branch; a run that stopped at its budget is recorded, is named incomplete, and is not accepted as the baseline.
3. **Given** the record, **When** it is entered in the manifest, **Then** it is a `candidate` compared with the current baseline run, with no decision, until the owner's acceptance.
4. **Given** the record, **When** it is compared with the run of E, **Then** gained and lost are reported with their questions. Nothing is decided on this comparison.

---

### User Story 3 - The owner accepts the new run as the baseline (Priority: P3)

After the owner sees that the new run is complete and passes its check, the owner accepts it as the baseline. `evals/baseline.json` gains its entry and records the day the current baseline was replaced; `PROJECT.md` names the new run and the run it replaced. No recorded run changes, and every experiment keeps the baseline it names.

**Why this priority**: It is the goal of the spec, and it comes after the run it accepts.

**Independent Test**: `baseline check` passes and names the new run as the baseline and `20261215T142345Z-baseline-k20` as the former baseline; no file of a recorded run changed; every approved check of the specs 003 to 015 still checks the run it checked before.

**Acceptance Scenarios**:

1. **Given** the accepted run, **When** `evals/baseline.json` is read, **Then** it holds four entries in the order of acceptance: the two earlier baselines with their days; the current baseline run, replaced on the day of the acceptance; the new run, not replaced.
2. **Given** the accepted run, **When** `PROJECT.md` is read, **Then** it holds exactly one line `- Baseline run:` that names the new run, and exactly one line `- Former baseline run:` that names `20261215T142345Z-baseline-k20`.
3. **Given** the experiments and combinations of the registry, **When** their checks run, **Then** each is compared with the baseline that its own `run.json` names.

---

### User Story 4 - The public texts say what was measured (Priority: P4)

The README results section, `evals/README.md` and `PROJECT.md` say what the new baseline is and how it was made, with every number copied from the output of the commands.

**Why this priority**: Every number can be traced and repeated (constitution, "Public texts"). It needs the numbers.

**Independent Test**: Every number about the new baseline in those texts equals the one printed by `run report` or `run compare`.

**Acceptance Scenarios**:

1. **Given** the recorded run, **When** the texts are written, **Then** each number equals the output of the report.

### Edge Cases

- The new run is incomplete (stopped at its budget): it is recorded, not compared, not accepted; the owner is told before another attempt.
- The new run is complete but its lists differ from those of the run of E for some question: it is reported with the question, and it is not a failure of this spec. Specs 004 and 013 showed that runs of one config can differ.
- The new run is complete but its latency or its share of multi-article questions with every gold article found is worse than that of the run of E: it is reported. The acceptance is the owner's, and this spec sets no threshold for it.
- The reranker's model files cannot be fetched on the runner: the workflow stops before anything is spent, and the owner is told.
- The owner does not accept the new run: `evals/baseline.json` and `PROJECT.md` are not changed, and the new run stays in the registry as a candidate.

## Requirements *(mandatory)*

### Functional Requirements

**The decision**

- **FR-001**: This spec MUST cite the owner's decision of 2026-12-15 to adopt `exp-fused-k20` (section 8 of `specs/015-exp-fused-rerank/experiment.md`), measured by the run of E against `20261215T142345Z-baseline-k20` ("Evidence").
- **FR-002**: The records of the run of E and its manifest entry (role `combination`, decision `adopted`, spec `specs/015-exp-fused-rerank/experiment.md`) MUST stay as `main` holds them at `94ddabb`.

**The config and the run**

- **FR-003**: The pipeline config of the new baseline MUST be named `baseline-004` and MUST be `exp-fused-k20` with one difference only: its name. Against `baseline-003` it differs only in its name, `retrieval.selection` and `reranking.enabled`.
- **FR-004**: The run MUST be of `baseline-004` on `golden-001` with the index `wixqa-001`, named `baseline-fused`, with the budget of 1.00 US dollar, and MUST name no baseline. Its request is the entry of that name in `specs/016-baseline-fused/runs.json`.
- **FR-005**: The run MUST be made on GitHub Actions, started by the label `run:baseline-fused`, with the provider key from the repository secret, under the conditions of the earlier paid runs (spec 010, FR-005), after the owner's go-ahead for that run.
- **FR-006**: Every attempt, also one that failed or stopped at its budget, MUST stay in the registry or be listed with its outcome. A further attempt is started only after the owner is told.

**The replacement**

- **FR-007**: When the owner accepts the new run, `evals/baseline.json` MUST gain its entry with the day of the acceptance, and the entry of `20261215T142345Z-baseline-k20` MUST get that day as `replaced`. The line `- Baseline run:` of `PROJECT.md` MUST name the new run, and the line `- Former baseline run:` MUST name `20261215T142345Z-baseline-k20`, accepted on 2026-12-15, replaced on the day of the acceptance, in the forms of spec 010, FR-007. `baseline check` refuses two baselines accepted on the same day, so the day of the acceptance is a day after 2026-12-15, the day `20261215T142345Z-baseline-k20` was accepted. No command writes them; the owner approves the change in the pull request of this spec.
- **FR-008**: No file of a recorded run, no recorded comparison and no recorded decision MUST change.
- **FR-009**: Every approved check that finds the run it checks as "the current baseline" MUST keep checking the same run after the replacement. The approved checks of spec 013 that did so (AC-006, AC-009, AC-010) find it as the third baseline of `evals/baseline.json`, by its place in the order of acceptance. The plan lists every such check. These changes to approved checks are approved with this spec; they change no requirement of spec 013. The checks of this spec find the new run as the fourth baseline, so that a later replacement does not change them.
- **FR-010**: The results section of the README MUST show the new run truthfully at every commit that holds it: before the acceptance as a candidate compared with the current baseline run, and after it as the baseline compared with `20261215T142345Z-baseline-k20`, with the three earlier baselines shown as former baselines. Every experiment and combination stays compared with the baseline that its own `run.json` names.

**What is reported**

- **FR-011**: The report of the new run MUST give, from the records: the retrieval metrics of `run report` in the three breakdowns with denominators, the status counts, the cost and the latency, next to those of the current baseline run and of the run of E; and the comparison of the new run with the run of E (User Story 2, scenario 4) as a report of whether the same config gives the same lists. It carries no decision rule.
- **FR-012**: `PROJECT.md`, the README and `evals/README.md` MUST record the new baseline run and its cost with the numbers of the commands. The pull request names the new run on `Run:` and `20261215T142345Z-baseline-k20` on `Compared-With:`.

### Key Entities

- **Baseline record**: one entry of `evals/baseline.json`: a run, the day the owner accepted it, the day it was replaced.
- **Manifest entry**: one row of the results section: a run, its role, its decision and the spec that records it.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: One complete run of `baseline-004` on `golden-001` is recorded, passes its check, and spent at most 1.00 US dollar.
- **SC-002**: After the acceptance, `baseline check` passes and names the new run and `20261215T142345Z-baseline-k20`; no recorded file changed.
- **SC-003**: Every check of the specs 003 to 015 that passed before this spec passes after it.
- **SC-004**: Every number about the new baseline in the public texts equals the output of a command.

This spec states no numeric quality target (Principle X): the owner decides the acceptance on the report.

## Acceptance Checks *(mandatory)*

Each check is one command and the result a reader can observe. Every check fails before the feature is implemented and passes once it is implemented, except AC-001 and AC-007, which guard what must not change and pass from the start; their tests are shown failing on a state where what they check does not hold. The testing agent turns each check into an automated acceptance test before any implementation is written. In the commands, `N=…` stands for `N=$(jq -r '.baselines[3].run // empty' evals/baseline.json)`, the fourth baseline of the file.

- **AC-001** (covers US1, FR-001, FR-002): `python -m wixqa_rag run check --run 20261215T174007Z-exp-fused-k20 && jq -e '.runs[] | select(.id == "20261215T174007Z-exp-fused-k20") | .role == "combination" and .decision == "adopted" and .spec == "specs/015-exp-fused-rerank/experiment.md"' evals/results-manifest.json` → exit code 0; the run check prints `run check: passed`
- **AC-002** (covers US2, FR-003, SC-001): a `python -c` that loads `exp-fused-k20`, `baseline-004` and `baseline-003`, asserts that `baseline-004` is named `baseline-004`, that without their names `exp-fused-k20` equals `baseline-004`, and that without `retrieval.selection` and `reranking.enabled` `baseline-004` equals `baseline-003`; then `pipelineconfig.read` of `baseline-004` gives the selection `articles-v1`, k = 20 and a reranker (the whole command is `AC_002` of `tests/acceptance/_s16_checks.py`) → exit code 0
- **AC-003** (covers US2, FR-004, FR-005): `LABEL=run:baseline-fused BRANCH=016-baseline-fused bash .github/scripts/read-run-request.sh` → exit code 0; it prints the config `evals/configs/baseline-004.json`, the name `baseline-fused` and no baseline
- **AC-004** (covers US2, FR-004, FR-005, SC-001; spends at most 1.00 US dollar; made once on GitHub Actions by the label `run:baseline-fused`, not repeated by a test suite): `python -m wixqa_rag run make --config evals/configs/baseline-004.json --set golden-001 --name baseline-fused` → exit code 0; the output contains `question set: golden-001 (golden)`, `questions: 200` and `index: wixqa-001`; its record is added to the branch
- **AC-005** (covers US2, FR-004, FR-010, SC-001): `` N=…; test -n "$N" || N=$(jq -r '.runs[] | select(.role == "candidate") | .id' evals/results-manifest.json); test -n "$N" && jq -e '.pipeline_config == "baseline-004" and .config.experiment == null and (.config.combination == null)' "evals/runs/$N/run.json" && jq -e --arg n "$N" '.runs[] | select(.id == $n) | (.role | IN("candidate", "baseline", "former-baseline")) and .compared_with == "20261215T142345Z-baseline-k20" and .decision == null' evals/results-manifest.json && python -m wixqa_rag run check --run "$N" && python scripts/render_results.py --check `` → exit code 0
- **AC-006** (covers US3, FR-007, SC-002): `` N=…; test -n "$N" && jq -e '[.baselines[:4][].run] == ["20261129T223523Z-baseline", "20261203T154719Z-baseline-k10", "20261215T142345Z-baseline-k20", "'"$N"'"]' evals/baseline.json && jq -e '.pipeline_config == "baseline-004" and .config.experiment == null and .config.combination == null' "evals/runs/$N/run.json" && python -m wixqa_rag run check --run "$N" && python -m wixqa_rag baseline check `` → exit code 0; while `N` is the current baseline, `baseline check` prints `baseline: <N>`, `former baseline: 20261215T142345Z-baseline-k20` and `baseline check: passed`
- **AC-007** (covers US3, FR-008, SC-002): `test -z "$(git diff --name-status 94ddabb HEAD -- evals/runs evals/golden evals/calibration dataset.json | grep -v '^A')"` → exit code 0: files were added and none was changed or removed
- **AC-008** (covers US3, FR-009, SC-003): `python -m pytest -m "not real_data and not paid"` → exit code 0 with no test failed that passed before this spec, both before and after the owner's acceptance; the tests of the checks that the plan lists under FR-009 find their runs as before
- **AC-009** (covers US2, US4, FR-011, FR-012, SC-004): `` N=…; test -n "$N" && python -m wixqa_rag run report --run "$N" && python -m wixqa_rag run compare --first 20261215T174007Z-exp-fused-k20 --second "$N" && python -m wixqa_rag run compare --first 20261215T142345Z-baseline-k20 --second "$N" `` → exit code 0; the status counts, `all_found` and mean `share_found` of the generation list in the three breakdowns, and gained and lost of both comparisons stand with the same values in `evals/README.md`
- **AC-010** (covers US3, US4, FR-010): `` N=…; python scripts/render_results.py --check && jq -e --arg n "$N" --arg c "$(jq -r '.baselines[] | select(.replaced == null) | .run' evals/baseline.json)" '.baseline == $c and ((["20261129T223523Z-baseline", "20261203T154719Z-baseline-k10", "20261215T142345Z-baseline-k20"] + (if $n == $c then [] else [$n] end)) - [.runs[] | select(.role == "former-baseline") | .id] == [])' evals/results-manifest.json `` → exit code 0, and the test also requires that `N` names a run

## Evidence *(mandatory)*

| Decision or numeric target in this spec | Justified by run | Compared with run |
|---|---|---|
| FR-001, FR-003: the article selection and the fused int8 reranker in the pipeline of the new baseline | `20261215T174007Z-exp-fused-k20` (adopted by the owner on 2026-12-15, section 8 of `specs/015-exp-fused-rerank/experiment.md`: 18 gained, 0 lost on `all_found` of the generation list; multi-article 29 of 41 against 26 of 41; single-article 147 of 159 against 132 of 159; `no_answer` 24 against 17; median latency 2.281 against 1.858 seconds, p95 4.988 against 4.180; cost 0.13247682 against 0.12085782 US dollar for answering) | `20261215T142345Z-baseline-k20` |
| FR-003: `retrieval.selection` measured alone | `20261215T171657Z-exp-select-k20` (adopted, `specs/014-exp-article-selection/experiment.md`) | `20261215T142345Z-baseline-k20` |
| FR-003: every other parameter equal to `exp-fused-k20` | chosen as a starting point, no run (as `baseline-003`) | none |
| FR-004: budget of 1.00 US dollar | the owner's decision of 2026-11-29 on the budget of a run, no run | none |

The numbers are those printed on 2026-12-15 by `python -m wixqa_rag run report` and `run compare` on the records of the two runs. This spec states no numeric quality target. The run recorded while it is implemented is named in the pull request, not here. This spec is not an experiment: it has no hypothesis and no decision rule, so it has no experiment document.

## Changes to PROJECT.md

Made after the owner's acceptance of the new run, in the pull request of this spec.

| # | Place | After |
|---|---|---|
| P1 | "Decided", the line "Reference of the experiments" | Adds at its end: "Third replacement of the baseline (owner's decision of 2026-12-15, spec `specs/016-baseline-fused`): the article selection and the fused int8 reranker, measured together by the combination run `20261215T174007Z-exp-fused-k20` against `20261215T142345Z-baseline-k20`, are adopted (spec `specs/015-exp-fused-rerank`), and the baseline is a run of `baseline-004`, which is `exp-fused-k20` with its name. The earlier baselines `20261129T223523Z-baseline` and `20261203T154719Z-baseline-k10` stay in `evals/baseline.json`." |
| P2 | "Decided", the lines `- Baseline run:` and `- Former baseline run:` | Name the new run, with the day of the owner's acceptance, and `20261215T142345Z-baseline-k20`, accepted on 2026-12-15, replaced on that day. |
| P3 | "Decided", the cost of the baseline run, and the line `- Baseline file:` | A line with the cost of the new baseline run, copied from its record; the line of the cost of `20261215T142345Z-baseline-k20` names it as a former baseline since that day; the line `- Baseline file:` counts four baselines. |

## Assumptions

- The cost of the new run is about 0.13 US dollar: the run of E, with the same config apart from its name, spent 0.13247682. An estimate, no run yet. The stop at the budget keeps the spend within 1.00.
- The workflow `acceptance.yml` reads the request of a label `run:<name>` from `specs/<branch>/runs.json` and installs the reranker of a config that names a recipe, as it did for the run of E; AC-003 confirms the request for this branch.
