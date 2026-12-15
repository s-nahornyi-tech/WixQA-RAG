# Feature Specification: A new baseline with twenty passages

**Feature Branch**: `013-baseline-k20`

**Created**: 2026-12-15

**Status**: Approved by the owner on 2026-12-15, with the six choices under "Clarifications" as written. With the approval the owner recorded the decision of FR-001: k = 20 is adopted on 2026-12-15 on the ARGO run `20261215T113636Z-argo-retrieval-top-k-20`, compared with `20261203T154719Z-baseline-k10` ("Evidence"). The owner gave the go-ahead for the run on 2026-12-15 (budget 1.00 US dollar, config `baseline-003`, run `baseline-k20`); the run `20261215T142345Z-baseline-k20` was made (workflow run 49562121344) and accepted by the owner as the baseline on 2026-12-15; `PROJECT.md` and `evals/baseline.json` name it since then.

**Input**: The owner's decision of 2026-12-15: adopt k = 20 (the number of passages retrieved and passed to generation), which ARGO session `20261215T113350Z-multi-article` measured in the run `20261215T113636Z-argo-retrieval-top-k-20` against the baseline `20261203T154719Z-baseline-k10`, and make it the new baseline. A new baseline run is made on `golden-001` with the config of the current baseline and k = 20; the owner accepts it as the baseline; the next experiments, ARGO's among them, are compared with it.

## Clarifications

### Choices of this spec, to be confirmed by the owner with the approval

Each is the answer this spec recommends. The owner confirms or changes each with the approval.

1. **The adoption of k = 20 is recorded in this spec.** The run `20261215T113636Z-argo-retrieval-top-k-20` was made by an ARGO session from `specs/012-argo-20261215t113350z-multi-article`, which holds only its request and has no experiment document. Principle VI requires the owner's decision that cites the experiment run that measured the change against the baseline it replaces. This spec records that decision (FR-001) and brings the records of that run to `main` with the commits of pull request #52, which is then closed without merging.
2. **A new run, not the run of ARGO.** The run of ARGO names an experiment on `20261203T154719Z-baseline-k10`, and a baseline names no experiment (Principle VI). A new run costs about 0.12 US dollar (estimate, no run yet; "Assumptions") and also shows whether k = 20 gives the same lists a second time.
3. **A new config `baseline-003`, a run named `baseline-k20`.** `baseline-003` is `baseline-002` with its name and k = 20, and nothing else changed.
4. **`PROJECT.md` keeps two lines.** The line `- Baseline run:` names the new run, and the line `- Former baseline run:` names the baseline it replaces, `20261203T154719Z-baseline-k10`. The first baseline, `20261129T223523Z-baseline`, stays in `evals/baseline.json` with its days and in the text of "Decided"; it no longer has a line of its own. This keeps the form of the two lines (spec 010, FR-007) and the constitution as they are.
5. **The new baseline is not judged in this spec.** The owner did not ask for it. A judging of it with `judge-001` would cost about 1 US dollar (estimate from the judging of `20261203T154719Z-baseline-k10`, no run) and is a spec or a go-ahead of its own.
6. **No amendment of the constitution.** Principle VI, "Replacing the baseline", already allows a second replacement: this spec only applies it.

### Amendments

- Amendment of 2026-12-15 (A), found when the test of AC-006 first ran on the accepted run: the command read `pipeline_config` inside `config` of `run.json`, where it is not; it stands at the top level of `run.json`. AC-006 now reads it there. It was: `jq -e '.config | (.experiment == null) and (.combination == null) and .pipeline_config == "baseline-003"' "evals/runs/$N/run.json"`. Nothing that is built or measured changes. Waits for the owner's approval with the pull request.

## User Scenarios & Testing *(mandatory)*

The person who runs a command is the *operator*: the owner, an agent, or a reader of the repository.

**Words of this spec.**

- The *current baseline run* is `20261203T154719Z-baseline-k10`: the run of `baseline-002` (ten passages), accepted by the owner on 2026-12-03.
- The *first baseline run* is `20261129T223523Z-baseline`: the run of `baseline-001` (five passages), accepted on 2026-11-30 and replaced on 2026-12-03.
- The *ARGO run* is `20261215T113636Z-argo-retrieval-top-k-20`: the experiment run of an ARGO session, config `argo-retrieval-top-k-20`, which is `baseline-002` with k = 20.
- The *new baseline run* is the run that this spec makes: the run of `baseline-003` (twenty passages) on `golden-001`.

**What exists today.**

- `main` holds nine runs. The ARGO run is on the branch of pull request #52 only.
- The ARGO run, compared with the current baseline run on `all_found` of the generation list: 17 questions gained and 0 lost of 200; multi-article questions 26 of 41 against 16 of 41; single-article questions 132 of 159 against 125 of 159; median latency 1.53 against 1.61 seconds; cost 0.1208 against 0.0650 US dollar ("Evidence").
- `evals/results-manifest.json` allows at most one former baseline, and never a former baseline together with a candidate. After this spec there are two former baselines, and before the owner's acceptance the new run is a candidate while a former baseline exists.
- Some approved checks of the specs 003 to 010 find the runs they check as "the current baseline" or "the former baseline". After the replacement those words name other runs.

### User Story 1 - The adoption of k = 20 is on record (Priority: P1)

The records of the ARGO run reach the branch of this spec unchanged, with an entry in the results manifest that shows it as an adopted change compared with the current baseline run, and this spec records the owner's decision.

**Why this priority**: Principle VI allows the replacement only after a decision that cites the experiment run. Every later step needs it.

**Independent Test**: The ARGO run passes its run check, names `20261203T154719Z-baseline-k10` as its baseline and `retrieval.top_k` 10 to 20 as its change, and the results section of the README shows it as adopted.

**Acceptance Scenarios**:

1. **Given** the commits of pull request #52, **When** they are on the branch of this spec, **Then** the files of the ARGO run are byte for byte those recorded by workflow run 49530891899.
2. **Given** the manifest, **When** the results section is built, **Then** the ARGO run's row is compared with `20261203T154719Z-baseline-k10` and carries the decision `adopted`, citing this spec.

---

### User Story 2 - The new baseline run is made (Priority: P2)

The operator makes one run of `baseline-003` on `golden-001`, on GitHub Actions, with the owner's go-ahead for that run. The run names no baseline and no experiment.

**Why this priority**: It is the run the owner asked for. The acceptance needs it.

**Independent Test**: After the run, its record is in the registry: 200 entries, none `not_asked`; it passes its check; it names no experiment; its config equals that of `baseline-002` in everything but its name and k, which is 20; and it spent no more than 1.00 US dollar.

**Acceptance Scenarios**:

1. **Given** the owner's go-ahead and the approved spec, **When** the operator starts the run, **Then** exactly one run is made, with the config `baseline-003`, the question set `golden-001`, the index `wixqa-001` and the budget 1.00 US dollar.
2. **Given** a run that ended complete, or stopped at its budget, **When** its record passes its check, **Then** the record is added to the branch; a run that stopped at its budget is recorded, is named incomplete, and is not accepted as the baseline.
3. **Given** the record, **When** it is compared with the ARGO run, **Then** gained and lost are reported with their questions. Nothing is decided on this comparison.

---

### User Story 3 - The owner accepts the new run as the baseline (Priority: P3)

After the owner sees that the new run is complete and passes its check, the owner accepts it as the baseline. `evals/baseline.json` gains its entry and records the day the current baseline was replaced; `PROJECT.md` names the new run and the run it replaced. No recorded run changes, and every experiment keeps the baseline it names.

**Why this priority**: It is the goal of the spec, and it comes after the run it accepts.

**Independent Test**: `baseline check` passes and names the new run as the baseline and `20261203T154719Z-baseline-k10` as the former baseline; no file of a recorded run changed; every approved check of the specs 003 to 010 still checks the run it checked before.

**Acceptance Scenarios**:

1. **Given** the accepted run, **When** `evals/baseline.json` is read, **Then** it holds three entries in the order of acceptance: the first baseline run, replaced on 2026-12-03; the current baseline run, replaced on the day of the acceptance; the new run, not replaced.
2. **Given** the accepted run, **When** `PROJECT.md` is read, **Then** it holds exactly one line `- Baseline run:` that names the new run, and exactly one line `- Former baseline run:` that names `20261203T154719Z-baseline-k10`.
3. **Given** the five experiments of 2026-11-30, the combination run and the ARGO run, **When** their checks run, **Then** each is compared with the baseline that its own `run.json` names.

---

### User Story 4 - The public texts say what was measured (Priority: P4)

The README results section, `evals/README.md` and `PROJECT.md` say what the new baseline is and how it was made, with every number copied from the output of the commands.

**Why this priority**: Every number can be traced and repeated (constitution, "Public texts"). It needs the numbers.

**Independent Test**: Every number about the new baseline in those texts equals the one printed by `run report` or `run compare`.

**Acceptance Scenarios**:

1. **Given** the recorded run, **When** the texts are written, **Then** each number equals the output of the report.

### Edge Cases

- The new run is incomplete (stopped at its budget): it is recorded, not compared, not accepted; the owner is told before another attempt.
- The new run is complete but its lists differ from those of the ARGO run for some question: it is reported with the question, and it is not a failure of this spec. Spec 004 showed that runs of one config can differ.
- The new run is complete but shows fewer multi-article questions with every gold article found than the ARGO run: it is reported. The acceptance is the owner's, and this spec sets no threshold for it.
- The owner does not accept the new run: `evals/baseline.json` and `PROJECT.md` are not changed, and the new run stays in the registry as a candidate.
- The owner does not approve this spec: nothing of it is made, and pull request #52 stays as it is.

## Requirements *(mandatory)*

### Functional Requirements

**The decision and the records of the ARGO run**

- **FR-001**: This spec MUST record, in its status line once approved, the owner's decision of 2026-12-15 to adopt k = 20, citing the ARGO run and its comparison with `20261203T154719Z-baseline-k10` ("Evidence").
- **FR-002**: The records of the ARGO run (its config, its request and its three run files) MUST reach the branch of this spec in the commits of pull request #52, unchanged. Pull request #52 is closed without merging once this spec's pull request is merged.

**The config and the run**

- **FR-003**: The pipeline config of the new baseline MUST be named `baseline-003` and MUST be `baseline-002` with two differences only: its name, and k of 20 in place of 10.
- **FR-004**: The run MUST be of `baseline-003` on `golden-001` with the index `wixqa-001`, named `baseline-k20`, with the budget of 1.00 US dollar, and MUST name no baseline. Its request is the entry of that name in `specs/013-baseline-k20/runs.json`.
- **FR-005**: The run MUST be made on GitHub Actions, started by the owner's label `run:baseline-k20`, with the provider key from the repository secret, under the conditions of the earlier paid runs (spec 010, FR-005), after the owner's go-ahead for that run.
- **FR-006**: Every attempt, also one that failed or stopped at its budget, MUST stay in the registry or be listed with its outcome. A further attempt is started only after the owner is told.

**The replacement**

- **FR-007**: When the owner accepts the new run, `evals/baseline.json` MUST gain its entry with the day of the acceptance, and the entry of `20261203T154719Z-baseline-k10` MUST get that day as `replaced`. The line `- Baseline run:` of `PROJECT.md` MUST name the new run, and the line `- Former baseline run:` MUST name `20261203T154719Z-baseline-k10`, accepted on 2026-12-03, replaced on the day of the acceptance, in the forms of spec 010, FR-007. No command writes them; the owner approves the change in the pull request of this spec.
- **FR-008**: No file of a recorded run, no recorded comparison and no recorded decision MUST change.
- **FR-009**: Every approved check of the specs 003 to 010 that finds the run it checks as "the current baseline" or "the former baseline" MUST keep checking the same run after the replacement, by finding it in `evals/baseline.json` by the day of its acceptance (2026-11-30 or 2026-12-03). The plan lists every such check. These changes to approved checks are approved with this spec; they change no requirement of those specs.
- **FR-010**: The results section of the README MUST show the new run truthfully at every commit that holds it: before the acceptance as a candidate compared with the current baseline run, and after it as the baseline, with both former baselines shown as former baselines. Every experiment, the combination run and the ARGO run stay compared with the baseline that their own `run.json` names.

**What is reported**

- **FR-011**: The report of the new run MUST give, from the records: the retrieval metrics of `run report` in the three breakdowns with denominators, the status counts, the cost and the latency, next to those of the current baseline run and of the ARGO run; and the comparison of the new run with the ARGO run (User Story 2, scenario 3) as a report of whether the same config gives the same lists. It carries no decision rule.
- **FR-012**: `PROJECT.md`, the README and `evals/README.md` MUST record the new baseline run and its cost with the numbers of the commands. The pull request names the new run on `Run:` and `20261203T154719Z-baseline-k10` on `Compared-With:`.

### Key Entities

- **Baseline record**: one entry of `evals/baseline.json`: a run, the day the owner accepted it, the day it was replaced.
- **Manifest entry**: one row of the results section: a run, its role, its decision and the spec that records it.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: One complete run of `baseline-003` on `golden-001` is recorded, passes its check, and spent at most 1.00 US dollar.
- **SC-002**: After the acceptance, `baseline check` passes and names the new run and `20261203T154719Z-baseline-k10`; no recorded file changed.
- **SC-003**: Every check of the specs 003 to 010 that passed before this spec passes after it.
- **SC-004**: Every number about the new baseline in the public texts equals the output of a command.

This spec states no numeric quality target (Principle X): the owner decides the acceptance on the report.

## Acceptance Checks *(mandatory)*

Each check is one command and the result a reader can observe. Every check fails before the feature is implemented and passes once it is implemented, except AC-007 and AC-008, which guard what must not change and pass from the start; their tests are shown failing on a state where what they check does not hold. The testing agent turns each check into an automated acceptance test before any implementation is written. In the commands, `N=…` stands for `N=$(jq -r '.baselines[] | select(.replaced == null) | .run' evals/baseline.json)`.

- **AC-001** (covers US1, FR-002): `python -m wixqa_rag run check --run 20261215T113636Z-argo-retrieval-top-k-20 && jq -e '.config.experiment == {"baseline": "20261203T154719Z-baseline-k10", "parameter": "retrieval.top_k", "baseline_value": 10, "value": 20}' evals/runs/20261215T113636Z-argo-retrieval-top-k-20/run.json` → exit code 0; the run check prints `run check: passed`
- **AC-002** (covers US1, FR-001, FR-010): `jq -e '.runs[] | select(.id == "20261215T113636Z-argo-retrieval-top-k-20") | .role == "change" and .decision == "adopted" and .spec == "specs/013-baseline-k20/spec.md"' evals/results-manifest.json && python scripts/render_results.py --check` → exit code 0 and the line `README.md Results section is up to date`
- **AC-003** (covers US2, FR-003, SC-001): `python -c "import json, sys; L = lambda n: json.load(open('evals/configs/' + n + '.json')); a, b = L('baseline-002'), L('baseline-003'); assert b['name'] == 'baseline-003' and b['retrieval']['top_k'] == 20; [d.pop('name') for d in (a, b)]; [d['retrieval'].pop('top_k') for d in (a, b)]; sys.exit(0 if a == b else 1)"` → exit code 0
- **AC-004** (covers US2, FR-004, FR-005): `LABEL=run:baseline-k20 BRANCH=013-baseline-k20 bash .github/scripts/read-run-request.sh` → exit code 0; it prints the config `evals/configs/baseline-003.json`, the name `baseline-k20` and no baseline
- **AC-005** (covers US2, FR-004, FR-005, SC-001; spends at most 1.00 US dollar; made once on GitHub Actions by the label `run:baseline-k20`, not repeated by a test suite): `python -m wixqa_rag run make --config evals/configs/baseline-003.json --set golden-001 --name baseline-k20` → exit code 0; the output contains `question set: golden-001 (golden)`, `questions: 200` and `index: wixqa-001`; its record is added to the branch
- **AC-006** (covers US3, FR-007, SC-002): `` N=…; test "$N" != 20261203T154719Z-baseline-k10 && jq -e '[.baselines[].run] == ["20261129T223523Z-baseline", "20261203T154719Z-baseline-k10", "'"$N"'"]' evals/baseline.json && jq -e '.pipeline_config == "baseline-003" and .config.experiment == null and .config.combination == null' "evals/runs/$N/run.json" && python -m wixqa_rag run check --run "$N" && python -m wixqa_rag baseline check `` → exit code 0; `baseline check` prints `baseline: <N>`, `former baseline: 20261203T154719Z-baseline-k10` and `baseline check: passed`
- **AC-007** (covers US3, FR-008, SC-002): `test -z "$(git diff --name-status 1a45a02 HEAD -- evals/runs evals/golden evals/calibration dataset.json | grep -v '^A')"` → exit code 0: files were added and none was changed or removed
- **AC-008** (covers US3, FR-009, SC-003): `python -m pytest -m "not real_data and not paid"` → exit code 0 with no test failed, both before and after the owner's acceptance; the tests of the checks that the plan lists under FR-009 find their runs by the day of acceptance
- **AC-009** (covers US2, US4, FR-011, FR-012, SC-004): `` N=…; python -m wixqa_rag run report --run "$N" && python -m wixqa_rag run compare --first 20261215T113636Z-argo-retrieval-top-k-20 --second "$N" && python -m wixqa_rag run compare --first 20261203T154719Z-baseline-k10 --second "$N" `` → exit code 0; the status counts, `all_found` and mean `share_found` of the generation list in the three breakdowns, the cost, and gained and lost of both comparisons stand with the same values in `evals/README.md`
- **AC-010** (covers US3, US4, FR-010): `python scripts/render_results.py --check && jq -e --arg n "$(jq -r '.baselines[] | select(.replaced == null) | .run' evals/baseline.json)" '.baseline == $n and ([.runs[] | select(.role == "former-baseline") | .id] | sort == ["20261129T223523Z-baseline", "20261203T154719Z-baseline-k10"])' evals/results-manifest.json` → exit code 0

## Evidence *(mandatory)*

| Decision or numeric target in this spec | Justified by run | Compared with run |
|---|---|---|
| FR-001, FR-003: k = 20 in the pipeline of the new baseline | `20261215T113636Z-argo-retrieval-top-k-20` (adopted by the owner on 2026-12-15: 17 gained, 0 lost on `all_found` of the generation list; multi-article 26 of 41 against 16 of 41; single-article 132 of 159 against 125 of 159; `no_answer` 16 against 22; median latency 1.53 against 1.61 seconds, p95 2.55 against 2.38; cost 0.1208 against 0.0650 US dollar) | `20261203T154719Z-baseline-k10` |
| FR-003: every other parameter equal to `baseline-002` | chosen as a starting point, no run (as `baseline-001`) | none |
| FR-004: budget of 1.00 US dollar | the owner's decision of 2026-11-29 on the budget of a run, no run | none |

The numbers are those printed on 2026-12-15 by `python -m wixqa_rag run report` and `run compare` on the records of the two runs. This spec states no numeric quality target. The run recorded while it is implemented is named in the pull request, not here. This spec is not an experiment: it has no hypothesis and no decision rule, so it has no experiment document.

## Changes to PROJECT.md

Made after the owner's acceptance of the new run, in the pull request of this spec.

| # | Place | After |
|---|---|---|
| P1 | "Decided", the line "Reference of the experiments" | Adds at its end: "Second replacement of the baseline (owner's decision of 2026-12-15, spec `specs/013-baseline-k20`): k = 20, measured by the ARGO run `20261215T113636Z-argo-retrieval-top-k-20` against `20261203T154719Z-baseline-k10`, is adopted, and the baseline is a run of `baseline-003`, which is `baseline-002` with k = 20. The first baseline `20261129T223523Z-baseline` stays in `evals/baseline.json`." |
| P2 | "Decided", the lines `- Baseline run:` and `- Former baseline run:` | Name the new run, with the day of the owner's acceptance, and `20261203T154719Z-baseline-k10`, accepted on 2026-12-03, replaced on that day. |
| P3 | "Decided", the cost of the baseline run | A line with the cost of the new baseline run, copied from its record. |

## Assumptions

- The cost of the new run is about 0.12 US dollar: the ARGO run, with the same config apart from its name, spent 0.12077062. An estimate, no run yet. Its bound of a question, 0.01577376 US dollar, times 200 questions exceeds the budget, as for spec 010; the stop at the budget keeps the spend within 1.00.
- The workflow `acceptance.yml` reads the request of a label `run:<name>` from `specs/<branch>/runs.json` as it does for spec 010; the plan confirms it for this branch.
