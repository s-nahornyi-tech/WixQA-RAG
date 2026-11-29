# Feature Specification: Experiment 3, hybrid retrieval (dense and keyword search, fused by rank)

**Feature Branch**: `006-exp-hybrid-search`

**Created**: 2026-11-30

**Status**: Draft

**Input**: User description: "The third retrieval experiment of the owner's plan of 2026-11-30 (row 5a of "Spec order" in PROJECT.md): hybrid retrieval. Dense search together with PostgreSQL's built-in full-text ranking (no extension, no new dependency; CI runs PostgreSQL 18), the two ranked lists fused by Reciprocal Rank Fusion (Cormack, Clarke and Büttcher, SIGIR 2009; constant 60 as the paper's default), then the top k = 5 passages to generation as in the baseline. One config setting `retrieval.method`, with `dense` for the baseline and `hybrid-rrf-v1` for a fixed recipe written in the spec, like the splitting rule `line-pack-v1`; any change of the recipe is a new method name and a new experiment. Settle where the keyword index lives and whether it changes the index `wixqa-001`, its record, its snapshot and its audit; prefer a way that leaves the vectors and the audit untouched and needs no new embedding. Settle what the retrieved list and the generation list are under fusion, and what is recorded of the two lists before fusion. Cost: nothing extra for the keyword side, about the baseline's 0.037 US dollar. Decision rule: the template's default; compared with the baseline run. Depends on spec 004 being merged first. Paid runs: the owner's go-ahead of 2026-11-30."

The experiment document of this feature is [experiment.md](experiment.md): the hypothesis, the one change, the baseline, what is measured, the decision rule and the runs. The owner approves it together with this spec.

## User Scenarios & Testing *(mandatory)*

The person who runs a command is the *operator*: the owner, an agent, or a reader of the repository. The *baseline run* is the run that `PROJECT.md` names in its line `- Baseline run:`; today that is `20261129T223523Z-baseline`, the run of the config `baseline-001` on `golden-001`, accepted by the owner on 2026-11-30.

Terms of this spec:

- *Dense search* is the search of spec 3: the passages of the index whose vectors are most similar to the vector of the question, every passage compared.
- *Keyword search* finds the passages that share words with the question, after both are reduced to word stems with stop words removed, and ranks them by how often and how densely those words occur. It uses only what the database already offers and the passage texts that the index already holds; it calls no provider and embeds nothing.
- *Rank fusion* puts two ranked lists together into one: a passage scores more the higher it stands in each list, and a passage high in both lists scores most.
- A *method* is the name of a fixed recipe for finding the passages of a question. `dense` is dense search alone, as in the baseline; `hybrid-rrf-v1` is the recipe of FR-002.

**What exists today, and what spec 004 adds first.** The pipeline has one way to find passages, dense search, and its config has no setting that names the way. Spec 004, which this feature waits for, adds the option of a run to name its baseline, records the one changed parameter, and lets the workflow make a run of any named config. This feature adds the second way, the recipe `hybrid-rrf-v1`, makes the one experiment run with it, and records its result. Dense search, the instructions, the layout of the request and every other value stay as they are.

### User Story 1 - Retrieve with the hybrid recipe on the example data (Priority: P1)

The operator makes a run with a config whose method is `hybrid-rrf-v1`. Before the first question, the run derives the keyword side from the passages of the index it audited and confirms that the keyword side holds exactly those passages. For each question, the run makes the dense list and the keyword list, fuses them by rank, and passes the first k passages of the fused list to generation. The record keeps the two lists before fusion, and for every passage passed on, its place in each list and its fused score. The index itself is not changed.

**Why this priority**: It is what the experiment measures, and it is checked without a key and without spending anything.

**Independent Test**: On the example data with stand-ins, and no key: make a run with the example config, then a run with a copy of it whose method is `hybrid-rrf-v1`, naming the first as its baseline. The second record names `retrieval.method` as the one changed parameter; the lists of the questions that the example fixes by hand are those of the table under "Acceptance Checks"; every generation list is the head of the fused list recomputed from the recorded lists; and the example index is the same after the run as before.

**Acceptance Scenarios**:

1. **Given** a config whose method is `hybrid-rrf-v1`, **When** the operator makes a run, **Then** before the first question the run prints the method, the number of passages of the keyword side and the text-search configuration, and the keyword side holds exactly the passages of the index.
2. **Given** a question whose embedding succeeded, **When** the run retrieves for it, **Then** the retrieved list is the first k passages of the fused list, and the generation list is the same list, passed whole and in that order.
3. **Given** a question that shares no word with any passage after the reduction, **When** the run retrieves for it, **Then** its keyword list is empty, and its fused list is its dense list in the same order.
4. **Given** the run has finished, **When** the index is examined, **Then** it holds the same tables, the same columns and the same passages as before the run, and a later run with the method `dense` gives the same lists as a run made before.
5. **Given** a config that names `dense` as its method in writing, or a method that does not exist, **When** the operator makes a run, **Then** the run is refused before anything is retrieved, with a reason that names `retrieval.method`.
6. **Given** a config without a method, **When** the operator makes a run, **Then** it is made exactly as before this feature, with dense search, and its record has none of the additions of this feature.

---

### User Story 2 - The experiment run on the golden set (Priority: P2)

With the owner's go-ahead of 2026-11-30, the operator makes the run of the experiment config on `golden-001`, naming the baseline run, on GitHub Actions, in the way spec 004 provides: started by a person from the pull request of this spec, with the provider key from the repository secret, the index `wixqa-001` restored from its recorded snapshot as it is, and the record added to the branch.

**Why this priority**: It is the measurement the feature exists for. It needs User Story 1, spec 004 and money.

**Independent Test**: After the run, the record is in the registry: 200 entries, none with the status `not_asked`; it passes its check as an experiment run whose only changed parameter is `retrieval.method`; it spent no more than 1 US dollar; its keyword side holds the 11,656 passages that the build record of `wixqa-001` names; and the records of `wixqa-001` are unchanged.

**Acceptance Scenarios**:

1. **Given** the go-ahead and the branch of this spec, **When** the operator starts the experiment run on GitHub, **Then** exactly one run is made: the experiment config on `golden-001`, with the index `wixqa-001`, the budget of 1.00 US dollar, and the baseline run that `PROJECT.md` names.
2. **Given** the index `wixqa-001` restored from its snapshot, **When** the run starts, **Then** nothing is embedded for the index, the audit gives the result it gave for the baseline, and the keyword side is derived from the restored passages.
3. **Given** a run that ended complete or stopped at its budget, **When** its record passes its check, **Then** the three files of the record are added to the branch in one commit, as for the baseline run; a run that stopped at its budget is recorded, named incomplete, and not compared.
4. **Given** a run that is not complete, **When** the operator wants to make it again, **Then** the owner is told before the next attempt, and the first record stays as it is.

---

### User Story 3 - The result and the decision are recorded in the experiment document (Priority: P3)

After the run, the experiment document records the run, the pairwise comparison with the baseline run, both runs' numbers side by side, and the verdict of the decision rule fixed before the run. The difference between two runs of one config, measured by spec 004's repeat run, is read next to the verdict. The owner then records the decision.

**Why this priority**: Every decision has to be traced to a run (constitution, Principle X). It needs the run.

**Independent Test**: The run identifier in the experiment document is the run in the registry; the numbers of its comparison equal what the comparison command prints for the two runs; its cost and latency equal those of the two reports.

**Acceptance Scenarios**:

1. **Given** a complete experiment run, **When** its result is recorded, **Then** the experiment document names the run and the baseline run, and every number in it is copied from the records or from the comparison.
2. **Given** the comparison, **When** the verdict is written, **Then** it follows the decision rule of the experiment document as approved.
3. **Given** the verdict, **When** the owner decides, **Then** the decision, its day and the identifiers of the experiment run, the baseline run and spec 004's repeat run stand in the experiment document.

### Edge Cases

- What happens when fusion pushes a gold passage that dense search placed in its first five out of the first five? The question is counted as lost, as every lost question is. Unlike in experiment 1, a loss is possible here by design, so the decision rule counts it.
- What happens when two passages have the same fused score? This is common: a passage fifth in one list and absent from the other scores the same as any other passage in that position. The order is fixed by the recipe (FR-002, step 4), so the result does not depend on the database's choice.
- What happens when several of the five passages come from one article? All five are passed to generation, and the article is counted once by the metrics, as in the baseline.
- What happens when a question consists only of stop words, or of words found in no passage? Its keyword list is empty, its fused list is its dense list, and it is retrieved as in the baseline.
- What happens when a passage holds no word that survives the reduction? It stays in the keyword side and is never found by keyword search; the record counts such passages.
- What happens when the embedding of a question fails? Neither search is made, and the question ends as in the baseline. The keyword side alone could have run, but then the method would change what a failed embedding means, and the statuses of the two runs would not be comparable.
- What happens when either search fails or does not answer in time? The question ends as `error` or `timeout`, as when dense search fails today, with no lists.
- What happens when the keyword side cannot be derived, or does not hold exactly the passages of the index? The run is not carried out, nothing is spent, and no record is written, as when the audit is not carried out.
- What happens when the passages chosen are longer than those of the baseline? The request is longer and the run costs more; the number of passages stays 5, so the bound of a question is that of the baseline. The cost is reported.
- What happens when the run stops at its budget? It is recorded as incomplete and is not compared (constitution, Principle III).
- What happens when spec 004's repeat run shows that two runs of one config differ in many questions? The difference is read next to the verdict; the decision rule stays as approved.

## Requirements *(mandatory)*

### Functional Requirements

**The one parameter**

- **FR-001**: The way of finding passages MUST be one config setting, `retrieval.method`, and nothing else. Its values are `dense`, dense search alone as in spec 3, and `hybrid-rrf-v1`, the recipe of FR-002. A config without the setting has the method `dense`: the config `baseline-001` and the record of the baseline run have no such setting, and both stay as they are. A config MUST NOT write the value `dense`: a run of such a config would differ from the baseline in a parameter while doing the same thing, so it is refused as not sound, with a reason that names `retrieval.method`. Any other value is refused in the same way.
- **FR-002**: The recipe `hybrid-rrf-v1` is fixed here, in every value. Changing any value of it, or the meaning of any step, gives a method with another name, and running it is a new experiment with a spec of its own; the recipe of `hybrid-rrf-v1` never changes. Every value below is chosen as a starting point, no run, unless its origin is named.
  1. **Dense list.** Dense search of spec 3 over every passage of the index, the [NEEDS CLARIFICATION: how many candidates each list holds before fusion; recommended 50] passages most similar to the question, most similar first; passages of equal similarity by article id and then by passage number.
  2. **Keyword list.** Each passage's text, exactly as the index stores it, and the question, exactly as published, are each reduced to word stems by the database's built-in text-search configuration `english`, which also removes English stop words. A passage is found when it holds at least one stem of the question; it need not hold all of them. The passages found are ranked by the database's built-in frequency ranking, with its default weights and with the rank divided by one plus the logarithm of the length of the passage, so that a long passage is not favoured only for being long. The list holds the same number of passages as the dense list, highest rank first; passages of equal rank by article id and then by passage number. A question without any stem has an empty keyword list.
  3. **Fusion** (Reciprocal Rank Fusion, Cormack, Clarke and Büttcher, SIGIR 2009). Each passage in either list gets the score: the sum, over the lists it is in, of 1 ÷ (60 + its place in that list), the first place being 1. The constant 60 is the value of the paper, which fixed it in a pilot and reports it as near-optimal and not critical; it is not chosen on WixQA. The scores are computed exactly, as fractions.
  4. **Order of the fused list.** Highest score first. Of passages with equal score, the one with the better place in the dense list comes first, and a passage that is in the dense list comes before one that is not; of passages still equal, the one with the better place in the keyword list comes first. No two different passages remain equal after these two rules.
  5. **To generation.** The first k passages of the fused list, k being `retrieval.top_k` (5 in this experiment, as in the baseline), are the retrieved list. They are passed to generation whole and in that order, with the instructions and the layout of the request of `baseline-001`.
- **FR-003**: The pipeline config of this experiment MUST be named `exp-hybrid` and MUST be `baseline-001` with two differences only: its name, and the setting `retrieval.method` with the value `hybrid-rrf-v1`. The check of its record then finds exactly one changed parameter, `retrieval.method`, with the value `null` in the baseline, which has no such setting, and `"hybrid-rrf-v1"` in the experiment; the record's experiment entry names them so.

**The keyword side and the index**

- **FR-004**: The keyword side MUST NOT be part of the index: the index `wixqa-001` keeps its passages, its vectors, its tables and their columns, its build record, its audit result and its snapshot exactly as they are. Nothing is embedded again, and no new index is built or recorded.
- **FR-005**: A run with the method `hybrid-rrf-v1` MUST derive the keyword side itself, after the audit of the index and before the first question, from the passage texts of the index that it audited, and it MUST NOT keep it after the run. It MUST then confirm that the keyword side holds exactly the pairs of article id and passage number of the index, none missing and none extra; any difference stops the run before anything is spent, with a reason, and no record is written (constitution, Principle I: the keyword side is a part of what retrieval queries, so it is checked against what was audited). Deriving the keyword side calls no provider and costs nothing.
- **FR-006**: The snapshot of `wixqa-001` and its restore stay as they are: the restored passages are all the keyword side needs. The workflow needs no step beyond those that spec 004 provides.
- **FR-007**: The record of a run with the method `hybrid-rrf-v1` MUST state, outside the config, what the keyword side was: the method, the index it was derived from, the text-search configuration, the number of its passages, the number of its passages that hold no stem, and the version of the database that derived it. These facts are not config parameters: they describe the run's surroundings, as the versions in the snapshot record do, and a config parameter that they added would be a second change.

**The lists of a question**

- **FR-008**: The retrieved list of a question MUST be the first k passages of the fused list, mapped to article ids, and the generation list MUST be the same list, since nothing reorders or cuts it between retrieval and generation. Every retrieval metric of the run is computed on these two lists, as the constitution defines them (Principle II).
- **FR-009**: The record of each question whose searches returned MUST also keep the two lists before fusion: the dense list, each passage with its similarity, and the keyword list, each passage with its keyword rank value, in their order. For each passage of the retrieved list, the record MUST keep its similarity to the question, its place in the dense list and in the keyword list (or that it is absent from one), and its fused score. No retrieval metric is computed on the two lists before fusion, and no part of them is reported as a list of the pipeline: they are kept so that the fusion of every question can be recomputed and examined.
- **FR-010**: When the embedding of a question fails, neither search is made; when either search fails or the time of the question passes during the searches, the question ends as it does today when the search fails or the time passes, without lists. Each status keeps the meaning it has in the baseline.
- **FR-011**: A run without the setting `retrieval.method` MUST be made, recorded and reported exactly as before this feature: the same config, question set, index and stand-ins give the same statuses, lists, contexts, answers and token counts, and its record has none of the additions of FR-007 and FR-009.

**The run of the experiment**

- **FR-012**: The experiment run MUST be the run of `exp-hybrid` on `golden-001` with the index `wixqa-001`, the budget of 1.00 US dollar, named `exp-hybrid`, with the baseline run that the line `- Baseline run:` of `PROJECT.md` names, made on GitHub Actions under the conditions of spec 004, FR-008. The owner's go-ahead for this paid run was given on 2026-11-30. When a further attempt is needed, the owner is told before it is started.
- **FR-013**: The record of the experiment run MUST reach `main` through the pull request of this spec. The line `- Baseline run:` of `PROJECT.md` stays as it is.
- **FR-014**: The bound of a question and the largest request stay those of the baseline, because both depend on the number of passages, which stays 5, and on the longest passage of the index, which is the same. The plan MUST confirm it with the numbers the command prints for `exp-hybrid` and give an estimate of the cost from the baseline's token counts, written as an estimate.
- **FR-015**: No other value of the pipeline changes: k stays 5, the limit on output tokens 1,000, the time limit for one question 60 seconds, the limit on model calls 4, the concurrency 1; the instructions and the layout of the request stay those of `baseline-001`.

**The result**

- **FR-016**: The experiment run MUST be compared pairwise with the baseline run, the baseline first, on `all_found` of the generation list, with the command of spec 2. The experiment document MUST record gained and lost with their questions and the questions left out, and gained and lost among the single-article and the multi-article questions.
- **FR-017**: The experiment document MUST record, for both runs side by side and from their reports: `all_found` and mean `share_found` of the generation list in the three breakdowns, the status counts, the number of answers cut off, the cost of answering, total and per question, what each run spent, and the median and the 95th percentile of the latency. Both runs have concurrency 1, so their latencies are compared; the latency of the experiment includes the keyword search and the fusion.
- **FR-018**: The verdict MUST follow the decision rule of the experiment document, section 5, the default of the experiment template, as approved before the run.
- **FR-019**: The decision MUST be the owner's and MUST be recorded in the experiment document with its day and the identifiers of the experiment run and the baseline run, and with spec 004's repeat run named next to them as the measured difference between two runs of one config. This feature judges no answer.
- **FR-020**: A run that is not complete MUST NOT be compared, and no decision MUST be taken on it (constitution, Principle III).

### Key Entities *(include if feature involves data)*

- **Method**: the name of a fixed recipe for finding the passages of a question; `dense` (no setting written) or `hybrid-rrf-v1`. A new recipe is a new name.
- **Keyword side**: the passage texts of the index reduced to word stems, derived by a run from the index it audited, checked against it, and not kept after the run. It is not part of the index.
- **Dense list, keyword list, fused list**: the two ranked lists of a question before fusion, and the one list after it. The first k of the fused list are the retrieved list and the generation list.
- **Experiment config**: `exp-hybrid`; `baseline-001` with the method `hybrid-rrf-v1` and its own name.
- **Experiment run**: the run of `exp-hybrid` on `golden-001` whose record names the baseline run and the one changed parameter `retrieval.method`.
- **Experiment document**: `experiment.md` next to this spec.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: On the example data with stand-ins, a run with the method `hybrid-rrf-v1` on a baseline run with dense search is recorded with the parameter `retrieval.method` and the values `null` and `"hybrid-rrf-v1"`; its record passes its check; its status counts and costs are those of the dense run; the questions that the example fixes by hand have the lists given under "Acceptance Checks", and both are among the gained questions of the comparison.
- **SC-002**: In every entry of that run whose searches returned, the generation list equals the first k passages of the fused list recomputed from the two recorded lists by the recipe of FR-002.
- **SC-003**: After a run with the method `hybrid-rrf-v1`, the example index holds the same tables, columns and passages as before, and a run with dense search gives the same lists as before; a config that writes `dense` or an unknown method is refused before anything is retrieved.
- **SC-004**: Every acceptance check of specs 1, 2, 3 and 004 that needs no provider passes after this feature, with the same numbers as before.
- **SC-005**: The experiment run of `exp-hybrid` on `golden-001` is in the registry: 200 entries, none `not_asked`; it passes its check as an experiment run whose only changed parameter is `retrieval.method`; it spent no more than 1 US dollar; its keyword side holds 11,656 passages, the number in the build record of `wixqa-001`; and the build record, the audit result and the snapshot record of `wixqa-001` are, byte for byte, those that existed when this spec was written.
- **SC-006**: The experiment document names the run, and its comparison, retrieval numbers, status counts, cost and latency equal those of the records and of the comparison command, for both runs.
- **SC-007**: After the feature, the registry passes its check with no failed run and no run on a held-out set, and `PROJECT.md` names the same baseline run as before.

## Acceptance Checks *(mandatory)*

Each check is one command and the result a reader can observe. Every check fails before the feature is implemented and passes once it is implemented. The testing agent turns each check into an automated acceptance test before any implementation is written (constitution, "Development Workflow"). This section alone names commands; the sections above stay technology-agnostic.

Exit codes, verdict lines and the option `--baseline` of `run make` are those of specs 1 to 3 and 004. One new result line of `run make` follows the line `audit outcome:` of a run with the method `hybrid-rrf-v1`: `keyword side: hybrid-rrf-v1, <n> passages, configuration english`; a run without the setting prints no such line. Every check starts with the directories under `data/` that it names absent or empty. The checks that need the store use the store that `DATABASE_URL` names, as those of spec 3 do.

**The record of a hybrid run**, in addition to what spec 3 records:

| Where | Field | Content |
|---|---|---|
| `run.json` | `keyword_side` | `method`, `index`, `text_search_configuration` (`english`), `passages`, `passages_without_stems`, `postgresql` (the server's version). Absent for a run without the setting |
| An entry of `results.jsonl` | `candidates` | `dense`: list of `article_id`, `passage_no`, `similarity`; `keyword`: list of `article_id`, `passage_no`, `keyword_rank_value`; both in their order. `null` when the searches did not return. Absent for a run without the setting |
| Each item of `retrieved` | besides `article_id`, `passage_no`, `similarity` | `dense_place` and `keyword_place` (whole numbers from 1, or `null` when absent from that list) and `fused_score` (the exact score as a number) |

**The example data.** The checks use the example of spec 3: the data `tests/data/harness/`, the question sets `harness` (golden) and `harness-hxc` (held-out), the stand-ins `tests/data/stand-in/` and the config `tests/data/configs/harness.json` (k = 3). This feature adds three configs to `tests/data/configs/`:

| File | Content |
|---|---|
| `harness-hybrid.json` | `harness.json` with `name` `harness-hybrid` and `retrieval.method` `hybrid-rrf-v1` |
| `harness-method-dense.json` | `harness.json` with `name` `harness-method-dense` and `retrieval.method` `dense` |
| `harness-method-unknown.json` | `harness.json` with `name` `harness-method-unknown` and `retrieval.method` `hybrid-rrf-v2` |

The example index has six passages, one per article, fewer than a list holds, so the dense list of every question holds all six: its three nearest passages of spec 3's table, then the other three, whose similarity is 0, by article id. Two questions are fixed by hand, because their keyword lists depend only on which passages hold their stems, not on the rank values:

| Question | Gold articles | Stems of the question | Keyword list | Dense list, first three | Generation list at k = 3 | `all_found`, dense → hybrid |
|---|---|---|---|---|---|---|
| `hxb-002` | `hx-006` | `back`, `cancel`, `get`, `money`, `plan` | `hx-006`, `hx-002`: only these two hold `cancel` or `plan` | `hx-003`, `hx-002`, `hx-001`; then `hx-004`, `hx-005`, `hx-006` | `hx-002` (1/62 + its keyword term), `hx-006` (1/66 + its keyword term), `hx-003` (1/61), in this order whichever of the two is first in the keyword list | 0 → 1: gained |
| `hxa-004` | `hx-002`, `hx-003`, `hx-004` | `browser`, `check`, `mailbox`, `messag`, `new`, `receiv`, `say`, `secur`, `site` | exactly `hx-002`, `hx-003` and `hx-004`: no other passage holds one of these stems | `hx-002`, `hx-003`, `hx-005`; then `hx-001`, `hx-004`, `hx-006` | `hx-002`, `hx-003` and `hx-004`, in an order that depends on the keyword list: each scores at least 1/65 + 1/63, above `hx-005` (1/63) and `hx-001` (1/64), which are in the dense list only | 0 → 1: gained |

The stems are those that the configuration `english` gives; the testing agent confirms them on the store before the tests are written, and a difference is reported as a gap of this spec. The stand-in prescribes the same reply and the same token counts for a question whatever its context, so each status and each cost is that of spec 3's table. The lists of the other questions depend on the rank values and are checked by AC-002 alone.

**Without a key, nothing spent**

- **AC-001** (covers US1, FR-001, FR-002, FR-003, FR-005, FR-007, FR-008, FR-010, SC-001): `env -u OPENAI_API_KEY python -m wixqa_rag index build --data-dir tests/data/harness --index harness --stand-in tests/data/stand-in && env -u OPENAI_API_KEY python -m wixqa_rag run make --config tests/data/configs/harness.json --data-dir tests/data/harness --sets-dir tests/data/sets --set harness --stand-in tests/data/stand-in --runs-dir data/runs --name dense && env -u OPENAI_API_KEY python -m wixqa_rag run make --config tests/data/configs/harness-hybrid.json --data-dir tests/data/harness --sets-dir tests/data/sets --set harness --stand-in tests/data/stand-in --runs-dir data/runs --name hybrid --baseline "$(ls data/runs | grep -- '-dense$')" && python -m wixqa_rag run check --runs-dir data/runs --sets-dir tests/data/sets --run "$(ls data/runs | grep -- '-hybrid$')" && python -m wixqa_rag run compare --runs-dir data/runs --sets-dir tests/data/sets --first "$(ls data/runs | grep -- '-dense$')" --second "$(ls data/runs | grep -- '-hybrid$')"` → exit code 0; the output of the second run contains `keyword side: hybrid-rrf-v1, 6 passages, configuration english`, `changed parameter: retrieval.method, null -> "hybrid-rrf-v1"`, `status, all questions: 8 questions, answered 4, no_answer 1, error 1, timeout 1, call_limit 1` and `run make: done`; the output of the first run contains no line that starts with `keyword side:`; the check prints `run check: passed`; the comparison prints `compared: 7`, `left out: 1` followed by `  hxa-005`, a line `gained:` under which `  hxa-004` and `  hxb-002` both appear, and `run compare: done`; in `run.json` of the second run, `config.retrieval.method` is `hybrid-rrf-v1`, `config.experiment` names the parameter `retrieval.method` with `baseline_value` `null` and `value` `hybrid-rrf-v1`, and `keyword_side` has `index` `harness`, `text_search_configuration` `english` and `passages` 6; in its `results.jsonl` the generation list of `hxb-002` is `hx-002`, `hx-006`, `hx-003`, the generation list of `hxa-004` holds `hx-002`, `hx-003` and `hx-004`, the keyword list of `hxb-002` holds exactly `hx-006` and `hx-002`, that of `hxa-004` exactly `hx-002`, `hx-003` and `hx-004`, the dense list of every entry with lists holds six passages, and the entry of `hxa-005` has `candidates` `null`; the cost of every entry equals that of the first run, and the first run's `run.json` has no field `keyword_side` and its entries no field `candidates`
- **AC-002** (covers US1, FR-002, FR-008, FR-009, SC-002): the commands of AC-001 → exit code 0; in `results.jsonl` of the second run, recomputed from that file alone, for every entry whose `candidates` is not `null`: the fused list computed from `candidates.dense` and `candidates.keyword` by steps 3 and 4 of FR-002, with exact fractions, begins with the passages of `retrieved` in the same order; `retrieved_list` and `generation_list` are their article ids; each item's `dense_place`, `keyword_place` and `fused_score` are those of the recomputation; and each list before fusion is in the order of step 1 or step 2 of its own values
- **AC-003** (covers US1, FR-004, FR-005, FR-011, SC-003): `env -u OPENAI_API_KEY python -m wixqa_rag index build --data-dir tests/data/harness --index harness --stand-in tests/data/stand-in && env -u OPENAI_API_KEY python -m wixqa_rag run make --config tests/data/configs/harness.json --data-dir tests/data/harness --sets-dir tests/data/sets --set harness --stand-in tests/data/stand-in --runs-dir data/runs --name before && env -u OPENAI_API_KEY python -m wixqa_rag run make --config tests/data/configs/harness-hybrid.json --data-dir tests/data/harness --sets-dir tests/data/sets --set harness --stand-in tests/data/stand-in --runs-dir data/runs --name hybrid && env -u OPENAI_API_KEY python -m wixqa_rag run make --config tests/data/configs/harness.json --data-dir tests/data/harness --sets-dir tests/data/sets --set harness --stand-in tests/data/stand-in --runs-dir data/runs --name after && python -m wixqa_rag index audit --data-dir tests/data/harness --index harness` → exit code 0; the audit prints `audit outcome: passed`; the schema of the index `harness` holds the tables `build` and `passages` and no other, `passages` has the columns `article_id`, `passage_no`, `text` and `embedding` and no other, and no other schema or table that the hybrid run made remains in the database; for every question, the entries of the runs `before` and `after` have the same status, lists, `retrieved`, context, answer and token counts
- **AC-004** (covers US1, FR-001, SC-003): the first two commands of AC-001, followed by `&& { env -u OPENAI_API_KEY python -m wixqa_rag run make --config tests/data/configs/harness-method-dense.json --data-dir tests/data/harness --sets-dir tests/data/sets --set harness --stand-in tests/data/stand-in --runs-dir data/runs --name written-dense; test $? -eq 2; } && { env -u OPENAI_API_KEY python -m wixqa_rag run make --config tests/data/configs/harness-method-unknown.json --data-dir tests/data/harness --sets-dir tests/data/sets --set harness --stand-in tests/data/stand-in --runs-dir data/runs --name unknown; test $? -eq 2; }` → exit code 0; each refused command prints a `reason:` line that names `retrieval.method`, and `run make: refused`, and no line that starts with `status,`; `data/runs/` holds exactly one directory
- **AC-005** (covers US1, FR-011, SC-004): `python -m pytest -m "not real_data and not paid"` → exit code 0, with no test failed. The selection holds every acceptance test of specs 1, 2, 3 and 004 that needs no provider, unchanged, and the tests of this spec except that of AC-007, which is marked as paid. So the command fails before this feature is implemented, and it passes only once the record of the experiment run and its result are in the branch, because the tests of AC-008 and AC-009 read them
- **AC-006** (covers US2, FR-003, FR-015): `python -c "import json, sys; a = json.load(open('evals/configs/baseline-001.json')); b = json.load(open('evals/configs/exp-hybrid.json')); assert b['name'] == 'exp-hybrid' and b['retrieval']['method'] == 'hybrid-rrf-v1' and 'method' not in a['retrieval']; [d.pop('name') for d in (a, b)]; b['retrieval'].pop('method'); sys.exit(0 if a == b else 1)"` → exit code 0

**With the real providers.** This check calls the providers and spends money. It runs on GitHub Actions, started by a person from the pull request of this spec; the owner's go-ahead was given on 2026-11-30 (FR-012). No such run has been made.

- **AC-007** (covers US2, FR-004, FR-005, FR-006, FR-012, FR-014, SC-005; spends at most 1 US dollar; made once, not repeated by a test suite): `` r=$(sed -n 's/^- Baseline run: `\([^`]*\)`, accepted by the owner on [0-9]\{4\}-[0-9]\{2\}-[0-9]\{2\}\.$/\1/p' PROJECT.md) && test -n "$r" && python -m wixqa_rag run make --config evals/configs/exp-hybrid.json --set golden-001 --name exp-hybrid --baseline "$r" `` → exit code 0; the output contains `question set: golden-001 (golden)`, `questions: 200`, `index: wixqa-001`, `audit outcome: passed`, `keyword side: hybrid-rrf-v1, 11656 passages, configuration english`, `baseline: 20261129T223523Z-baseline`, `changed parameter: retrieval.method, null -> "hybrid-rrf-v1"`, `bound of a question: 0.00527526`, a line that starts with `status, all questions: 200 questions,`, a line `spent_usd:` with a value that is not above `1.00000000`, `record check: passed` and `run make: done`. A run that ends with `run make: stopped` and exit code 3 leaves the record of an incomplete run and does not pass this check

**After the run, nothing spent**

- **AC-008** (covers US2, US3, FR-004, FR-013, FR-016, FR-020, SC-005, SC-007): `` b=$(sed -n 's/^- Baseline run: `\([^`]*\)`, accepted by the owner on [0-9]\{4\}-[0-9]\{2\}-[0-9]\{2\}\.$/\1/p' PROJECT.md) && e=$(sed -n 's/^- Experiment run: `\([^`]*\)`$/\1/p' specs/006-exp-hybrid-search/experiment.md) && test "$b" = 20261129T223523Z-baseline && test -n "$e" && printf '%s\n' '5960d04c82bb8325008c026a7d034fd28e00246c0dc846c5b9e632585d4da9c7  evals/indexes/wixqa-001/audit.json' '35af5182978080ba70ea90cc2f1162dad5a61d75ebe488c5632a22f895093d8c  evals/indexes/wixqa-001/build.json' '8803f274affc84b486b7ff30e1c7fcdb208e7e3705c337c338d6ae3d456054f8  evals/indexes/wixqa-001/snapshot.json' | sha256sum --check && python -m wixqa_rag run check && python -m wixqa_rag run check --run "$e" && python -m wixqa_rag run compare --first "$b" --second "$e" `` → exit code 0; `experiment.md` holds exactly one line that starts with `- Experiment run: `; the build record, the audit result and the snapshot record of `wixqa-001` have the SHA-256 fingerprints that they had when this spec was written; the check of the registry prints `failed runs: 0`, `runs on held-out sets: 0` and `run check: passed`; the check of the run prints `question set: golden-001 (golden)`, `questions: 200`, `baseline: 20261129T223523Z-baseline` and `run check: passed`, and no line that starts with `incomplete run:`; `run.json` of the run names the pipeline config `exp-hybrid`, `config.experiment` with the baseline `20261129T223523Z-baseline`, the parameter `retrieval.method`, the baseline value `null` and the value `hybrid-rrf-v1`, `keyword_side` with `index` `wixqa-001` and `passages` 11656, and states that the code did not differ from its commit; the comparison prints `compared:`, `left out:`, `gained:`, `lost:` and `run compare: done`
- **AC-009** (covers US3, FR-016, FR-017, FR-018, FR-019, SC-006): the commands of AC-008, followed by `&& python -m wixqa_rag run report --run "$b" && python -m wixqa_rag run report --run "$e"` → exit code 0; in section 7 of `experiment.md`, the counts of compared, left out, gained and lost over all questions and the identifiers under gained and lost are those that the comparison printed; gained and lost among the single-article and the multi-article questions add up to those over all questions; for each run, `all_found` and mean `share_found` of the generation list in the three breakdowns, the status counts, the total cost of answering and the median and 95th percentile of the latency are those of its report; and section 8 names spec 004's repeat run

## Evidence *(mandatory)*

| Decision or numeric target in this spec | Justified by run | Compared with run |
|---|---|---|
| FR-002: the recipe `hybrid-rrf-v1` (the configuration `english`, any stem matches, the frequency ranking divided by one plus the logarithm of the length, the number of candidates per list, the order of equal scores) | chosen as a starting point, no run | none |
| FR-002, step 3: the constant 60 | the value of Cormack, Clarke and Büttcher (SIGIR 2009), fixed in their pilot; no run on WixQA | none |
| FR-002, step 5, FR-015: k = 5 | the value of the baseline, chosen as a starting point (`20261129T223523Z-baseline`) | none |
| FR-018 and experiment document, section 5: the decision rule, relative to the baseline's numbers | `20261129T223523Z-baseline` (its numbers are the reference) | none |
| FR-012: the budget of 1.00 US dollar | owner's decision of 2026-11-29, `PROJECT.md` | none |
| Experiment document, section 2: the cost of the paid run, about 0.037 US dollar, at most about 0.054 | an estimate from the token counts of `20261129T223523Z-baseline`, not a measurement | none |

The decision on the method is taken after the run, in the experiment document, and the pull request names the run (`Run:`) and the baseline run (`Compared-With:`).

## Assumptions

- Spec 004 is merged before the implementation of this feature starts: the option of `run make` that names a baseline, the record of the changed parameter, and the workflow that makes a run of a named config come from it, and its repeat run is the measured difference between two runs of one config that this experiment reads.
- The constitution in force is version 1.4.0. The experiment changes one parameter and is compared with the baseline run, as Principle VI requires. Under spec 2, every leaf of the config is a parameter; the recipe is one leaf, because its values are fixed by its name, as the splitting rule `line-pack-v1` fixes its own values in the build record of the index.
- This feature changes the config contract of spec 3, whose rule 2 refuses any field it does not know: `retrieval.method` becomes an optional field with the one written value `hybrid-rrf-v1`. The plan records the change in spec 3's data model, as spec 3 did for spec 2.
- The database of the workflows is PostgreSQL 18 with pgvector, from the image pinned in the workflows; its built-in full-text search needs no extension and no new dependency. The plan checks, with source and day, the behaviour of the configuration `english` and of the ranking that the recipe uses.
- The keyword side reads the passage text as the index stores it, without the article's title or url. Experiment 2 changes what a passage holds; this experiment keeps the passages of the baseline, so the two changes stay apart.
- The estimate of the cost assumes that the passages chosen are as long on average as those of the baseline, or at most as long as the longest passage of the index; neither is measured.
- Not part of this feature: a judge or any answer-quality number (spec 4); a full-text extension of the database such as one for BM25; a stored keyword index; the other experiments of row 5a; the combination run; a run on a held-out set; any change of the index, the instructions or the layout of the request.
