# Feature Specification: One passage per article, feature requests left out

**Feature Branch**: `014-exp-article-selection`

**Created**: 2026-12-15

**Status**: Approved by the owner on 2026-12-15, with experiment C of the owner's request of that day. The paid run `exp-select-k20` is not made yet.

**Input**: Experiment C of the owner's request of 2026-12-15: a new optional pipeline setting that changes which passages go to generation. The search is asked for more candidates; passages of `feature_request` articles are dropped; only the first passage of each article is kept; the first k that remain go to generation. With a reranker, the same selection is made on the full reranked order of its candidates, so that a later experiment can combine both. One run of the baseline config with this one setting, compared with the baseline run.

## Clarifications

### Choices of this spec

1. **One setting `retrieval.selection`, one written value `articles-v1`.** Absent means today's behaviour, so every earlier config and record is read as before, as `retrieval.method` was added in spec 006. A different number of candidates or another rule is a new name and a new experiment.
2. **50 candidates, fixed in the recipe**, as the reranker's N of spec 007 is; with a reranker, its candidates. Chosen as a starting point, no run.
3. **Only `feature_request` is dropped.** `known_issue` articles stay. Feature requests are 2,049 of the 6,221 corpus articles and 2 of the 245 gold articles of `golden-001`.
4. **The article type is read from the corpus file**, as the run already reads the urls; the index is not changed.
5. **The decision rule is ARGO's acceptance rule** (experiment.md, section 5), chosen as a starting point, no run.
6. **The metrics code is not changed.** The retrieved list is the candidate list and the generation list the selected list, so the metrics of Principle II measure both as they are.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - The pipeline can select passages by article (Priority: P1)

An operator writes `retrieval.selection: "articles-v1"` in a config; a run of it asks the search for 50 candidates and passes to generation the first k that remain after feature requests and repeated articles are dropped. Without the setting, nothing changes.

**Why this priority**: The experiment needs it, and the combination of experiment E builds on it.

**Independent Test**: The unit tests of the selection, the config reading, the pipeline and a run on the example with stand-ins.

**Acceptance Scenarios**:

1. **Given** a config with the setting and no reranker, **When** a question is asked, **Then** the search is asked for 50 candidates, the retrieved list is the candidates, and the generation list has no `feature_request` article, no article twice, and at most k passages, in the order of the search.
2. **Given** a config with the setting and a reranker, **When** a question is asked, **Then** the selection is made on the full reranked order of the reranker's candidates before the cut to k.
3. **Given** a config without the setting, **When** a question is asked, **Then** it is handled exactly as before this feature.

### User Story 2 - The run of the experiment is made and decided (Priority: P2)

The operator makes one run of `exp-select-k20` on `golden-001` against the baseline run, with the owner's go-ahead, and the experiment document records its result and the owner's decision.

**Why this priority**: It is the measurement the owner asked for. It needs User Story 1.

**Independent Test**: The run passes its check as an experiment run whose one change is `retrieval.selection`; section 7 of the experiment document copies its numbers from `run report` and `run compare`.

**Acceptance Scenarios**:

1. **Given** the label `run:exp-select-k20`, **When** the workflow runs, **Then** one run is made with the config `exp-select-k20`, the baseline `20261215T142345Z-baseline-k20` and the budget 1.00 US dollar.
2. **Given** the record, **When** the rule of experiment.md, section 5, is applied, **Then** the verdict and its numbers are written in section 7 and the owner's decision in section 8.

### Edge Cases

- Fewer than k passages remain after the selection: all that remain go to generation.
- An article of a candidate has no `article_type` in the corpus file: the run fails rather than pass the passage unchecked; the audit of spec 1 makes this impossible for `wixqa-001`.
- k above 50 with the setting: the config is not sound.
- A question that ends before generation (error, timeout, call limit): `selected` is `null`, as `reranked` is.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: A pipeline config MAY have `retrieval.selection`. Absent, the config is read and recorded exactly as before. Its one sound value is `articles-v1`; any other value, and `articles-v1` with k above 50, is not sound, with a reason that names `retrieval.selection`.
- **FR-002**: With the setting and no reranker, the search MUST be asked for 50 candidates; with a reranker, for the reranker's candidates.
- **FR-003**: From the candidates in their order the pipeline MUST drop every passage of an article whose `article_type` in the corpus file is `feature_request`, keep only the first passage of each article, and pass the first k that remain to generation.
- **FR-004**: With a reranker, the selection MUST be made on the full reranked order of its candidates, before the cut to k.
- **FR-005**: The record MUST hold what is needed to audit the selection: the retrieved list is the candidate list, the generation list the selected list; every entry of a run with the setting has `selected`, the passages of the generation list with their numbers and positions among the candidates (`null` without a generation list); `run.json` has `selection`, the recipe as carried out. With a reranker, `reranked` names the selected passages with their scores and positions.
- **FR-006**: Without the setting, a question, an entry and a record MUST be as before this feature.
- **FR-007**: The config `exp-select-k20` MUST be `baseline-003` with its name and `retrieval.selection` `articles-v1`, and nothing else.
- **FR-008**: The check of a run record MUST verify, for a run with the setting, that `run.json` names the selection, that `selected` names passages of the retrieved list at their positions, at most k, no article twice, each the first passage of its article in the order of the candidates (the reranked order with a reranker), in that order, and that the generation list is the articles of `selected`. The article types are not in the record and are audited against the corpus file.
- **FR-009**: The request `run:exp-select-k20` MUST be the entry of `specs/014-exp-article-selection/runs.json`, naming the config `exp-select-k20` and the current baseline.
- **FR-010**: The metrics code MUST NOT change.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: The tests of the selection, the config, the pipeline, the record and its check pass, and the suite of `checks` stays green.
- **SC-002**: One complete run of `exp-select-k20` on `golden-001` is recorded, passes its check as an experiment run on `20261215T142345Z-baseline-k20`, and spent at most 1.00 US dollar.
- **SC-003**: Every number in sections 7 and 8 of the experiment document equals the output of a command.

This spec states no numeric quality target (Principle X); the decision rule of the experiment document is relative to the baseline run.

## Acceptance Checks *(mandatory)*

- **AC-001** (covers FR-001, FR-007): `python -c "import json, sys; L = lambda n: json.load(open('evals/configs/' + n + '.json')); a, b = L('baseline-003'), L('exp-select-k20'); assert b['name'] == 'exp-select-k20' and b['retrieval']['selection'] == 'articles-v1'; [d.pop('name') for d in (a, b)]; b['retrieval'].pop('selection'); sys.exit(0 if a == b else 1)" && python -c "from pathlib import Path; from wixqa_rag import pipelineconfig; c = pipelineconfig.read(Path('evals/configs/exp-select-k20.json')); assert c.selection == 'articles-v1' and c.top_k == 20 and c.reranking is None"` → exit code 0
- **AC-002** (covers FR-009): `LABEL=run:exp-select-k20 BRANCH=014-exp-article-selection bash .github/scripts/read-run-request.sh` → exit code 0; it prints the config `evals/configs/exp-select-k20.json`, the name `exp-select-k20` and the current baseline of `evals/baseline.json`
- **AC-003** (covers FR-001 to FR-006, FR-008, FR-010, SC-001): `python -m pytest -m "not provider and not real_data and not paid and not reranker and not replacement"` → exit code 0; it includes `tests/unit/test_selection.py`, `test_pipelineconfig_selection.py`, `test_pipeline_selection.py` and `test_making_selection.py`
- **AC-004** (covers US2, SC-002; spends at most 1.00 US dollar; made once on GitHub Actions by the label `run:exp-select-k20`, not repeated by a test suite): `python -m wixqa_rag run make --config evals/configs/exp-select-k20.json --set golden-001 --name exp-select-k20 --baseline 20261215T142345Z-baseline-k20` → exit code 0; the output contains `selection: articles-v1, 50 candidates, dropped article types feature_request, first passage of each article, first 20 to generation` and `changed parameter: retrieval.selection, null -> "articles-v1"`
- **AC-005** (covers US2, SC-003): `python -m wixqa_rag run report --run <experiment run> && python -m wixqa_rag run compare --first 20261215T142345Z-baseline-k20 --second <experiment run>` → exit code 0; the numbers of experiment.md, section 7, stand in its output

## Evidence *(mandatory)*

| Decision or numeric target in this spec | Justified by run | Compared with run |
|---|---|---|
| The selection `articles-v1`, 50 candidates | chosen as a starting point, no run; the prediction of experiment.md, section 1, is a replay of the candidates recorded by `20261130T080441Z-exp-rerank-n50`, not a run | none |
| The decision rule | ARGO's acceptance rule, chosen as a starting point, no run | none |
| Every other parameter equal to `baseline-003` | `20261215T142345Z-baseline-k20` (the baseline) | `20261203T154719Z-baseline-k10` |

The run recorded while this spec is implemented is named in the pull request and in experiment.md, section 6.

## Assumptions

- The cost of the run is about that of the baseline run, 0.12 US dollar: the request still holds at most 20 passages. An estimate, no run yet.
- The workflow `acceptance.yml` reads the request of the label from `specs/<branch>/runs.json`, as for specs 004 to 013 (AC-002).
