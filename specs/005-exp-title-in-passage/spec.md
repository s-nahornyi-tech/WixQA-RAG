# Feature Specification: Experiment 2, the article title at the start of each passage

**Feature Branch**: `005-exp-title-in-passage`

**Created**: 2026-11-30

**Status**: Approved by the owner on 2026-11-30

**Input**: User description: "The second retrieval experiment of the owner's plan of 2026-11-30 (row 5a of "Spec order" in PROJECT.md): the article title at the start of each passage. The one changed parameter is how passages are formed for embedding, and so what text the model receives: the article title is put before each passage. This needs a new index, built with a new splitting rule, embedded again, audited and snapshotted as `wixqa-001` was; then a run of a config that differs from `baseline-001` by the index only. State what counts as the one parameter and how the record shows that the index differs only in its passage rule. The generator receives the passage with its title, the same text that was embedded. Decision rule: the default of the experiment template. Compared with the baseline run; the repeat of the baseline made by spec 004 gives the difference between two runs of one config. Paid: the build of the index and the run; the owner's go-ahead for the paid runs of the plan was given on 2026-11-30. Keep it small: reuse what spec 004 builds, and depend on spec 004 being merged first."

The experiment document of this feature is [experiment.md](experiment.md): the hypothesis, the one change, the baseline, what is measured, the decision rule and the runs. The owner approves it together with this spec.

## Clarifications

### Session 2026-11-30

- Q: Who checks that the two indexes differ only in their splitting rule? → A: A check of this spec compares the two build records once (answer "A"). The check of a run record is not changed: it compares the configs of the two runs, which differ in `index`, and the build records of `wixqa-001` and `wixqa-002`, both kept in the repository, show what the change of index consists of (FR-007, AC-008).
- Q: Where does the title of an article come from? → A: The first line of `contents`, as written (answer "A"). The corpus has no title field; the words of the url were set aside because they lose capitals and punctuation and can be an older wording. The plan still checks the first lines of the whole corpus against the urls and reports those that do not match, which are not edited (FR-001, FR-009).
- The owner approved this spec and its experiment document on 2026-11-30.
- Amendment of AC-006, prepared on 2026-11-30 and approved by the owner on 2026-11-30: the check said "made once, not repeated by a test suite", but the repository builds an index of the pinned dataset only through a test of the scope `full`, which runs again in every later run of that scope. There the index is restored from its snapshot and found complete, and nothing is embedded. AC-006 now reads "embedded once" and states what the check is when the index is already complete, as spec 1's AC-004 is tested (plan.md, "Points the spec leaves open", 1). No other requirement changes.

## User Scenarios & Testing *(mandatory)*

The person who runs a command is the *operator*: the owner, an agent, or a reader of the repository. The *baseline run* is the run that `PROJECT.md` names in its line `- Baseline run:`; today that is `20261129T223523Z-baseline`, the run of the config `baseline-001` with the index `wixqa-001` on `golden-001`.

**What exists today.** The corpus has no title field: an article has `id`, `url`, `contents` and `article_type`. The first line of `contents` is the article's title: in each of the 509 articles whose opening passage appears in the generation lists of the baseline run, that line reads as the title of the article. For 412 of them it is exactly the last part of the article's url written out in words, and for 496 it shares at least half of its words with it; the other 13 read as titles that were reworded after the url was made (counted from `evals/runs/20261129T223523Z-baseline/results.jsonl`; the other 5,712 articles have not been looked at). The index `wixqa-001` was built with the splitting rule `line-pack-v1` (spec 1), which adds nothing to a passage. So an article's first passage starts with its title and every later passage does not: `wixqa-001` holds 11,656 passages of 6,221 articles, so 5,435 passages have no title. Of the 1,000 passages in the generation lists of the baseline run, 364 are such passages, and 161 of the 200 questions have at least one of them in their list. The request to the generator already shows the url of each passage's article on the line before the passage (spec 3, layout `passages-question-v1`); the title itself is shown only in an opening passage.

**What this feature needs from spec 004.** Spec 004 adds the option of a run that names its baseline run, so that a run is recorded as an experiment with its one changed parameter, and it makes the workflow on GitHub able to make a run of a named config. It also makes the repeat of the baseline, which measures how much two runs of one config differ. This feature uses all three and builds none of them again: its implementation starts only after spec 004 has been merged into `main`.

**What this feature adds.** A second splitting rule; the option to name the rule when an index is built; the index `wixqa-002`; one experiment run; and its result. Nothing else in the pipeline changes.

**What the one parameter is.** A run config names its index by its identifier, and an index is fixed by its build record: the corpus, the embedding model and the splitting rule. So the experiment's config differs from `baseline-001` in one parameter, `index`, from `wixqa-001` to `wixqa-002`, and the two build records show that the two indexes differ in their splitting rule and in nothing else that decides their passages or their vectors. The run record names `index` as the changed parameter; the build record of each index, kept in the repository, names its rule.

### User Story 1 - Build an index whose passages start with their article's title (Priority: P1)

The operator builds an index and names the splitting rule `title-line-pack-v1`. The passages are those that `line-pack-v1` makes, cut at the same places and numbered the same way; the first passage of each article stays as it is, and every later passage gets the article's title and a line break before its text. That text is what is embedded and stored, and what the generator later receives. A build that names no rule makes an index exactly as before.

**Why this priority**: Without the rule there is no index to compare. It needs no money and no key, on example data.

**Independent Test**: On example data with stand-ins and no key: build two indexes from the same data directory, one with each rule. Their build records agree in everything but the rule and the facts of the build itself; the second passage of the long article starts with its title in the second index and not in the first; a run with each index, the second naming the first as its baseline, is recorded with the changed parameter `index`, and their comparison gives the result determined by hand.

**Acceptance Scenarios**:

1. **Given** a data directory, **When** the operator builds an index naming `title-line-pack-v1`, **Then** every passage after the first of an article is the article's title, a line break, and the passage that `line-pack-v1` makes at the same place; the first passage of each article and the number of passages are those of `line-pack-v1`; the build record names the rule and its parameter.
2. **Given** a data directory, **When** the operator builds an index naming no rule, **Then** the index and its build record are those that the build made before this feature.
3. **Given** a rule name that does not exist, **When** the operator builds an index naming it, **Then** nothing is embedded, nothing is recorded, and the reason names the rule.
4. **Given** an index built with one rule, **When** the operator builds the same identifier naming the other rule, **Then** the build is refused because the index exists with other settings, as spec 1 refuses every change of settings.
5. **Given** two indexes of the same data, one with each rule, and a config for each that differs only in its index, **When** the operator makes a run with each, the second naming the first as its baseline, **Then** the second record names the parameter `index` with both identifiers, and its contexts show the passages with their titles.

---

### User Story 2 - The index `wixqa-002` is built, audited and kept (Priority: P2)

With the owner's go-ahead of 2026-11-30, the operator builds `wixqa-002` from the pinned dataset with `title-line-pack-v1`, on GitHub Actions, as `wixqa-001` was built: the whole corpus embedded again with the same embedding model and price. The index is audited, dumped and kept as `wixqa-001` is, and its build record, audit result and snapshot record are added to the branch.

**Why this priority**: The experiment run needs the index. It comes second because it needs User Story 1 and money.

**Independent Test**: After the build, `evals/indexes/wixqa-002/` holds a build record with 6,221 articles, 11,656 passages and the rule `title-line-pack-v1`, an audit result that passed, and a snapshot record whose dump can be restored; the two build records agree as FR-007 requires.

**Acceptance Scenarios**:

1. **Given** the go-ahead and the branch of this spec, **When** the build is started on GitHub, **Then** exactly one index is built, `wixqa-002`, with the rule `title-line-pack-v1` and `max_chars` 2000, and what it cost is recorded.
2. **Given** the built index, **When** it is audited against the corpus and every question of the question parts, **Then** the audit passes, and its result, the build record and the snapshot record are kept in the repository as for `wixqa-001`.
3. **Given** the index `wixqa-001`, **When** this feature is complete, **Then** it and its three records are as they were before.
4. **Given** a build that fails or is stopped, **When** the operator wants to build again, **Then** the owner is told before the next attempt.

---

### User Story 3 - The experiment run with `wixqa-002` on the golden set (Priority: P3)

With the owner's go-ahead of 2026-11-30, the operator makes the run of the config `exp-title`, which is `baseline-001` with the index `wixqa-002`, on `golden-001`, naming the baseline run, on GitHub Actions, in the way spec 004 makes its experiment run.

**Why this priority**: It is the measurement the feature exists for. It needs the index of User Story 2.

**Independent Test**: After the run, its record is in the registry: 200 entries, none with the status `not_asked`; it passes its check as an experiment run whose only changed parameter is `index`, from `wixqa-001` to `wixqa-002`; it spent no more than 1 US dollar.

**Acceptance Scenarios**:

1. **Given** the index `wixqa-002` and its records in the branch, **When** the operator starts the run on GitHub, **Then** exactly one run is made: `exp-title` on `golden-001`, with the budget of 1.00 US dollar and the baseline run that `PROJECT.md` names; the index that the config names is the one that is restored and audited.
2. **Given** a run that ended complete or stopped at its budget, **When** its record passes its check, **Then** it is added to the branch as spec 004 adds its runs; a run that stopped at its budget is incomplete and is not compared.
3. **Given** a run that is not complete, **When** the operator wants to make it again, **Then** the owner is told before the next attempt.

---

### User Story 4 - The result and the decision are recorded (Priority: P4)

After the run, the experiment document records the run, its pairwise comparison with the baseline run, both runs' numbers side by side, the measured difference between two runs of one config from spec 004, and the verdict of the decision rule fixed before the run. The owner then decides.

**Why this priority**: Every decision cites its run (constitution, Principle X). It needs the run.

**Independent Test**: The run identifier of the experiment document is the run in the registry; its numbers equal what the comparison and the reports print; it names the repeat run of spec 004 and that run's measured difference.

**Acceptance Scenarios**:

1. **Given** a complete experiment run, **When** its result is recorded, **Then** every number in the experiment document is copied from the records or from the comparison.
2. **Given** the comparison, **When** the verdict is written, **Then** it follows the decision rule as approved, and the measured difference of the repeat run of spec 004 stands next to it.
3. **Given** the verdict, **When** the owner decides, **Then** the decision, its day and the identifiers of the experiment run, the baseline run and the repeat run stand in the experiment document.

### Edge Cases

- What happens to an article with one passage? It has only its first passage, which already starts with its title; its passage is the same in both indexes.
- What happens when an article's first line is longer than 2,000 characters? `line-pack-v1` cuts it into pieces, and the title is the first piece. A passage after the first can then be up to 4,001 characters long; FR-008 makes the plan check that the longest passage still fits the provider's limit for one input.
- What happens when a later passage already starts with the same line as the title? The title is still put before it; the rule does not look at the text.
- What happens when titles make the passages of one article more alike, so that a question's five passages come from fewer articles? Gold articles can then be lost. The comparison reports every lost question, and the number of distinct articles in each list is reported next to the result (experiment document, section 4).
- What happens to an opening passage, whose text is the same in both indexes? It is embedded again, and the provider may not return exactly the same vector twice. No run has measured how often that happens for a passage, and the repeat run of spec 004 measures it only for the question vectors; the comparison reports whatever it causes as gained or lost.
- What happens when a question exceeds its time limit, or an answer reaches the limit on output tokens? As in the baseline run: the status `timeout`, or an answer counted as cut off.
- What happens when the run stops at its budget? It is recorded as incomplete and is not compared (constitution, Principle III).
- What happens when the repeat run of spec 004 is not recorded by the time this run is? The verdict can be written, and the owner's decision waits until the repeat run's measured difference is recorded in spec 004's experiment document.
- What happens when the plan finds articles whose first line is not their title? They are reported to the owner before the paid build, and the data stays as it is (FR-009).

## Requirements *(mandatory)*

### Functional Requirements

**The passage rule**

- **FR-001**: The splitting rule `title-line-pack-v1`, with the parameter `max_chars`, MUST give, for every article, the passages of `line-pack-v1` with the same `max_chars`, cut at the same places, in the same order and with the same numbers, changed as follows: the first passage (number 0) stays as it is; every later passage is the article's *title*, one line feed, and the text that `line-pack-v1` gives at that place. The title is the first line or piece that `line-pack-v1` packs into the first passage of the article: the first non-empty line of `contents` after line breaks are normalised and the line is stripped, or its first piece when that line is longer than `max_chars`. An article without a passage under `line-pack-v1` has none under this rule. The rule is chosen as a starting point, no run (constitution, Principle X).
- **FR-002**: The text of a passage under `title-line-pack-v1` MUST be what is embedded, what the index stores, and what the generator receives, with nothing else added: the config's `context.passage_text` stays `whole`, the text as the index stores it, so the generator sees the same title-led text that was embedded.
- **FR-003**: The output of `title-line-pack-v1` MUST be pinned on fixed inputs, as the output of `line-pack-v1` is, and the output of `line-pack-v1` MUST NOT change.
- **FR-004**: The command that builds an index MUST accept the name of the splitting rule. Without it, the rule is `line-pack-v1` and the build does exactly what it did before this feature. A name that is not a known rule MUST stop the build before anything is embedded, with a reason that names it, and nothing is recorded. The build record names the rule and its parameter, and the settings of spec 1 that decide whether an index is the same include the rule, as they do today.

**The index `wixqa-002`**

- **FR-005**: The index `wixqa-002` MUST be built from the pinned dataset with `title-line-pack-v1` and `max_chars` 2000, with the embedding model and the price of `wixqa-001`; every passage is embedded, the opening passages too. It is built on GitHub Actions under the conditions of spec 1 under which `wixqa-001` was built; its build record, the result of the audit made right after the build, and its snapshot record are kept under `evals/indexes/wixqa-002/`, and its dump is attached to a release, as for `wixqa-001`. The owner's go-ahead for this paid build was given on 2026-11-30. When a further attempt is needed, the owner is told before it is started.
- **FR-006**: The index `wixqa-001` and its three records MUST stay as they are.
- **FR-007**: The build records of `wixqa-001` and `wixqa-002` MUST be equal in every field that fixes the passages and their vectors except the rule: the dataset (name, revision, fingerprint of the corpus file), the embedding (provider, model requested, model reported, vector size), the price, `max_chars`, the number of articles, the articles without passages, and the number of passages. Their `splitting.rule` MUST be `line-pack-v1` and `title-line-pack-v1`. The fields that describe the build itself (the identifier, the tokens embedded, the cost, the start time, the commit, whether the checkout differed from it) are not settings and may differ. This equality is how the record shows that the one changed parameter, `index`, changes the passage rule and nothing else. The equality is checked once, by a check of this spec that compares the two build records (AC-008); the check of a run record stays as specs 2 and 004 define it (owner's answer of 2026-11-30).
- **FR-008**: Before the paid build, the plan MUST state, counted on the pinned corpus at no cost, the longest title and the longest passage under `title-line-pack-v1`, and MUST check, with source and day, that the longest passage fits the limit that the provider documents for one input of the embedding model. Spec 1's arithmetic, at most four tokens a character, proves this only for a passage of at most 2,048 characters, and a passage with its title can be longer.
- **FR-009**: Before the paid build, the plan MUST check on the whole pinned corpus, at no cost, that the first line of each article is its title, by comparing it with the last part of the article's url: how many first lines are exactly that part written out in words, how many share at least half of their words with it, and the list of the others. The others are reported to the owner before the build and are not edited; the rule takes the first line as written.
- **FR-010**: The plan MUST give an estimate of the cost of the build from the build record of `wixqa-001` and the title lengths of the corpus, written as an estimate. The estimate of the experiment document is the starting point.

**The experiment config and its run**

- **FR-011**: The pipeline config of this experiment MUST be named `exp-title` and MUST be `baseline-001` with two differences only: its name, and its index, `wixqa-002` in place of `wixqa-001`.
- **FR-012**: The experiment run MUST be the run of `exp-title` on `golden-001`, named `exp-title`, with the budget of 1.00 US dollar (`PROJECT.md`, "Decided") and the baseline run that the line `- Baseline run:` of `PROJECT.md` names, made with the option of spec 004 that names a baseline run, so that its record names the parameter `index`, the value `wixqa-001` in the baseline and `wixqa-002` in this run. It is made on GitHub Actions with the workflow of spec 004, under its conditions; that workflow MUST restore and use the index that the config names, from its snapshot record. The owner's go-ahead for this paid run was given on 2026-11-30. When a further attempt is needed, the owner is told before it is started.
- **FR-013**: The index `wixqa-002` and its records MUST be in the branch before the run is made: the run audits the index it uses (constitution, Principle I), and the workflow restores it from its snapshot.
- **FR-014**: The bound of a question and the largest request grow by at most five times the longest title plus one line feed, because the longest passage of the index grows by that much. The command computes the bound from the config, the index and the question set, as before, and the run records it. The plan MUST state both for `exp-title` before the paid run, with their arithmetic, and MUST check that the largest request fits the input limit of the generation model, as spec 004's plan does for its run.
- **FR-015**: No other value of the pipeline changes: k stays 5, the limit on output tokens 1,000, the time limit for one question 60 seconds, the limit on model calls 4, the concurrency 1, and the instructions and the layout of the request those of `baseline-001`, which still show the url of each passage's article on the line before it.
- **FR-016**: The records of the index and of the run MUST reach `main` through the pull request of this spec. The line `- Baseline run:` of `PROJECT.md` MUST stay as it is, and the config `baseline-001` keeps the index `wixqa-001`: an adopted change does not become the starting point of later experiments (constitution, Principle VI).

**The result**

- **FR-017**: The experiment run MUST be compared pairwise with the baseline run, the baseline first, on `all_found` of the generation list, with the command of spec 2. The experiment document MUST record gained and lost with the identifiers of their questions and the questions left out, overall and among the single-article and the multi-article questions, and, for both runs side by side and from their summaries, the numbers that spec 004 records for its run (FR-015 of spec 004).
- **FR-018**: The verdict MUST follow the decision rule of the experiment document, section 5, as approved before the run: the default rule of the experiment template, with the exact two-sided sign test at the level 0.05 (owner's answer of 2026-11-30, chosen as a starting point, no run).
- **FR-019**: The experiment document MUST name the repeat run of spec 004 and give its measured difference from the baseline run next to the verdict. This feature makes no repeat run of its own.
- **FR-020**: The decision MUST be the owner's and MUST be recorded in the experiment document with its day and the identifiers of the experiment run, the baseline run and the repeat run (constitution, Principle X). The decision is about retrieval and cost: no answer is judged. A run that is not complete MUST NOT be compared, and no decision MUST be taken on it (constitution, Principle III).

**Order of work**

- **FR-021**: No test and no implementation of this feature MUST be written before spec 004 has been merged into `main` and the branch of this spec starts from that `main`.

### Key Entities *(include if feature involves data)*

- **Title of an article**: the first line of its `contents`, as `line-pack-v1` reads it; the corpus has no field of its own for it.
- **Splitting rule `title-line-pack-v1`**: the passages of `line-pack-v1`, each after the first led by the title.
- **Index `wixqa-002`**: the passages of the pinned corpus under `title-line-pack-v1`, embedded with `text-embedding-3-small`; its build record, audit result and snapshot record are kept in the repository.
- **Experiment config `exp-title`**: `baseline-001` with the index `wixqa-002` and its own name.
- **Experiment run**: the run of `exp-title` on `golden-001`, recorded as an experiment on the baseline run with the changed parameter `index`.
- **Repeat run**: the run `baseline-repeat` of spec 004; it is read here, not made.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: On example data with stand-ins, two indexes built from one data directory, one with each rule, have build records that agree in every field that FR-007 lists and differ in the rule; the second passage of the long example article starts with its title in one index and not in the other, and every other passage is the same in both.
- **SC-002**: On the same example, the run with the second index, naming the run with the first as its baseline, is recorded with the parameter `index` and the two identifiers, passes its check, and its comparison with the baseline gives the values determined by hand: 2 questions compared, 0 left out, 1 gained, 0 lost.
- **SC-003**: Every acceptance check of specs 1, 2, 3 and 004 that needs no provider passes after this feature, with the same numbers as before.
- **SC-004**: `wixqa-002` is in the repository with a build record of 6,221 articles, 11,656 passages and the rule `title-line-pack-v1`, an audit result that passed, and a snapshot record; its build record and that of `wixqa-001` agree as FR-007 requires.
- **SC-005**: The experiment run is in the registry: 200 entries, none with the status `not_asked`; its record passes its check as an experiment run whose only changed parameter is `index`, from `wixqa-001` to `wixqa-002`; what it spent is not above 1 US dollar.
- **SC-006**: The experiment document names the run, the baseline run and the repeat run of spec 004, and its numbers equal those of the records and of the comparison command.
- **SC-007**: After the feature, the registry passes its check with no failed run and no run on a held-out set, `PROJECT.md` names the same baseline run as before, and the records of `wixqa-001` are unchanged.

## Acceptance Checks *(mandatory)*

Each check is one command and the result a reader can observe. Every check fails before the feature is implemented and passes once it is implemented. The testing agent turns each check into an automated acceptance test before any implementation is written (constitution, "Development Workflow"). This section alone names commands; the sections above stay technology-agnostic.

Exit codes and verdict lines are those of specs 1 to 3 and 004. The new option of `index build` is `--splitting RULE`; the line `splitting rule:` of its output names the rule that was used. Every check starts with the directories under `data/` that it names absent or empty, and with a store that holds no index of the names it builds.

**The example data.** Written by hand, not taken from `Wix/WixQA`. This feature adds:

| What | Content |
|---|---|
| `tests/data/titled/` | A data directory with a manifest, the corpus part `tt` and the question part `ttq`. `tt-001` has the first line `Move a site to another account`, and contents that `line-pack-v1` with `max_chars` 2000 cuts into exactly two passages, the second of which does not start with that line. `tt-002` has the first line `Delete a site` and makes one passage. `ttq-001` names `tt-001`; `ttq-002` names `tt-002` |
| `tests/data/sets/` | The question set `titled` (golden): both questions of `ttq` |
| `tests/data/stand-in/` | Entries for the three passages under each rule (four texts, since the opening passages are the same under both) and for the two questions, with vectors such that at k = 1 the nearest passage of `ttq-001` is the passage of `tt-002` in the index of `line-pack-v1` and the second passage of `tt-001` in the index of `title-line-pack-v1`, and the nearest passage of `ttq-002` is the passage of `tt-002` in both; and a reply for each question |
| `tests/data/configs/titled-a.json` | `harness.json` with `name` `titled-a`, `index` `titled-a` and k = 1 |
| `tests/data/configs/titled-b.json` | `titled-a.json` with `name` `titled-b` and `index` `titled-b` |

So with k = 1: `ttq-001` has `all_found` 0 with `titled-a` and 1 with `titled-b` (gained); `ttq-002` has 1 in both.

**Without a key, nothing spent**

- **AC-001** (covers US1, FR-001, FR-004, FR-007, SC-001): `env -u OPENAI_API_KEY python -m wixqa_rag index build --data-dir tests/data/titled --index titled-a --stand-in tests/data/stand-in && env -u OPENAI_API_KEY python -m wixqa_rag index build --data-dir tests/data/titled --index titled-b --splitting title-line-pack-v1 --stand-in tests/data/stand-in && python -c "import json, sys; a = json.load(open('data/indexes/titled-a/build.json')); b = json.load(open('data/indexes/titled-b/build.json')); assert a['splitting'] == {'rule': 'line-pack-v1', 'max_chars': 2000} and b['splitting'] == {'rule': 'title-line-pack-v1', 'max_chars': 2000}; same = ('dataset', 'embedding', 'price_usd_per_million_tokens', 'articles', 'articles_without_passages', 'passages'); sys.exit(0 if all(a[k] == b[k] for k in same) and a['passages'] == 3 else 1)"` → exit code 0; the output of the first build contains `splitting rule: line-pack-v1 (max_chars=2000)` and `passages: 3`, that of the second `splitting rule: title-line-pack-v1 (max_chars=2000)` and `passages: 3`; both end with `index build: done`
- **AC-002** (covers US1, FR-004): `{ env -u OPENAI_API_KEY python -m wixqa_rag index build --data-dir tests/data/titled --index titled-x --splitting no-such-rule --stand-in tests/data/stand-in; test $? -eq 2; } && env -u OPENAI_API_KEY python -m wixqa_rag index build --data-dir tests/data/titled --index titled-a --stand-in tests/data/stand-in && { env -u OPENAI_API_KEY python -m wixqa_rag index build --data-dir tests/data/titled --index titled-a --splitting title-line-pack-v1 --stand-in tests/data/stand-in; test $? -eq 2; }` → exit code 0; the first command prints a `reason:` line that names `no-such-rule` and `index build: not carried out`, and no line that starts with `tokens embedded:`, and `data/indexes/titled-x/` does not exist; the last command prints `reason: index titled-a exists with other settings` and `index build: refused`
- **AC-003** (covers US1, FR-001, FR-002, FR-012, SC-001, SC-002): the first two commands of AC-001, followed by `&& env -u OPENAI_API_KEY python -m wixqa_rag run make --config tests/data/configs/titled-a.json --data-dir tests/data/titled --sets-dir tests/data/sets --set titled --stand-in tests/data/stand-in --runs-dir data/runs --name ta && env -u OPENAI_API_KEY python -m wixqa_rag run make --config tests/data/configs/titled-b.json --data-dir tests/data/titled --sets-dir tests/data/sets --set titled --stand-in tests/data/stand-in --runs-dir data/runs --name tb --baseline "$(ls data/runs | grep -- '-ta$')" && python -m wixqa_rag run check --runs-dir data/runs --sets-dir tests/data/sets --run "$(ls data/runs | grep -- '-tb$')" && python -m wixqa_rag run compare --runs-dir data/runs --sets-dir tests/data/sets --first "$(ls data/runs | grep -- '-ta$')" --second "$(ls data/runs | grep -- '-tb$')"` → exit code 0; the output of the second run contains `index: titled-b`, `changed parameter: index, "titled-a" -> "titled-b"` and `run make: done`; in its `run.json`, `config.experiment` has `parameter` `index`, `baseline_value` `titled-a` and `value` `titled-b`; in its `results.jsonl` the entry of `ttq-001` has the retrieved item `tt-001` with `passage_no` 1, and its context holds, after the line with the url of `tt-001`, the line `Move a site to another account`, a line feed, and the second passage of `tt-001` under `line-pack-v1`, unchanged; the check prints `run check: passed`; the comparison prints `compared: 2`, `left out: 0`, `gained: 1` followed by `  ttq-001`, `lost: 0` and `run compare: done`
- **AC-004** (covers US3, FR-011): `python -c "import json, sys; a = json.load(open('evals/configs/baseline-001.json')); b = json.load(open('evals/configs/exp-title.json')); assert b['name'] == 'exp-title' and b['index'] == 'wixqa-002' and a['index'] == 'wixqa-001'; [d.pop(k) for d in (a, b) for k in ('name', 'index')]; sys.exit(0 if a == b else 1)"` → exit code 0
- **AC-005** (covers US1, FR-003, FR-006, SC-003): `python -m pytest -m "not real_data and not paid"` → exit code 0, with no test failed. The selection holds every acceptance test of specs 1, 2, 3 and 004 that needs no provider, unchanged, the test that pins the output of `title-line-pack-v1`, and the tests of this spec except those of AC-006 and AC-007. So the command passes only once the records of the index and of the run are in the branch, because the tests of AC-008 to AC-010 read them

**With the real providers.** These checks call the embedding provider or both providers and spend money. They run on GitHub Actions, started by a person from the pull request of this spec; the owner's go-ahead was given on 2026-11-30 (FR-005, FR-012). Neither has been made.

- **AC-006** (covers US2, FR-005, SC-004; spends about 0.060 US dollar, an estimate; embedded once: a later run of the test suite finds the index restored from its snapshot and spends nothing): `python -m wixqa_rag index build --index wixqa-002 --splitting title-line-pack-v1` → exit code 0; the output contains `index: wixqa-002`, `splitting rule: title-line-pack-v1 (max_chars=2000)`, `articles: 6221`, `passages: 11656`, `articles without passages: 0`, a line `cost_usd:` and `index build: done`; afterwards the workflow has added `evals/indexes/wixqa-002/build.json`, `audit.json` and `snapshot.json` to the branch in one commit, as for `wixqa-001`. When the index is already complete, as in every later run of the scope `full`, the command embeds nothing and the check is instead: exit code 0; the output contains `index: wixqa-002 (already complete)`, `articles: 6221`, `passages: 11656`, `tokens embedded: 0` and `index build: done`; and `evals/indexes/wixqa-002/build.json` names the rule `title-line-pack-v1` with `max_chars` 2000, lists no article without passages, and has a `cost_usd`
- **AC-007** (covers US3, FR-012, FR-013, FR-014, SC-005; spends at most 1 US dollar; made once, not repeated by a test suite): `` r=$(sed -n 's/^- Baseline run: `\([^`]*\)`, accepted by the owner on [0-9]\{4\}-[0-9]\{2\}-[0-9]\{2\}\.$/\1/p' PROJECT.md) && test -n "$r" && python -m wixqa_rag run make --config evals/configs/exp-title.json --set golden-001 --name exp-title --baseline "$r" `` → exit code 0; the output contains `question set: golden-001 (golden)`, `questions: 200`, `index: wixqa-002`, `baseline: 20261129T223523Z-baseline`, `changed parameter: index, "wixqa-001" -> "wixqa-002"`, `audit outcome: passed`, a line `bound of a question:`, a line that starts with `status, all questions: 200 questions,`, a line `spent_usd:` with a value that is not above `1.00000000`, `record check: passed` and `run make: done`. A run that ends with `run make: stopped` and exit code 3 leaves the record of an incomplete run and does not pass this check

**After the build and the run, nothing spent**

- **AC-008** (covers US2, FR-006, FR-007, SC-004, SC-007): `python -c "import json, sys; a = json.load(open('evals/indexes/wixqa-001/build.json')); b = json.load(open('evals/indexes/wixqa-002/build.json')); u = json.load(open('evals/indexes/wixqa-002/audit.json')); s = json.load(open('evals/indexes/wixqa-002/snapshot.json')); same = ('dataset', 'embedding', 'price_usd_per_million_tokens', 'articles', 'articles_without_passages', 'passages'); ok = all(a[k] == b[k] for k in same) and a['splitting'] == {'rule': 'line-pack-v1', 'max_chars': 2000} and b['splitting'] == {'rule': 'title-line-pack-v1', 'max_chars': 2000} and b['index'] == 'wixqa-002' and not b['uncommitted_changes'] and u['outcome'] == 'passed' and u['articles_in_index'] == 6221 and s['index'] == 'wixqa-002' and s['release_tag'] == 'index-wixqa-002'; sys.exit(0 if ok else 1)" && git diff --exit-code 67e2066 -- evals/indexes/wixqa-001` → exit code 0
- **AC-009** (covers US3, US4, FR-016, FR-017, FR-020, SC-005, SC-007): `` b=$(jq -r '.baselines[] | select(.accepted == "2026-11-30") | .run' evals/baseline.json) && e=$(sed -n 's/^- Experiment run: `\([^`]*\)`$/\1/p' specs/005-exp-title-in-passage/experiment.md) && test "$b" = 20261129T223523Z-baseline && test -n "$e" && python -m wixqa_rag run check && python -m wixqa_rag run check --run "$e" && python -m wixqa_rag run compare --first "$b" --second "$e" `` → exit code 0; `experiment.md` holds exactly one line that starts with `- Experiment run: `; the check of the registry prints `failed runs: 0`, `runs on held-out sets: 0` and `run check: passed`; the check of the run prints `question set: golden-001 (golden)`, `questions: 200`, `baseline: 20261129T223523Z-baseline` and `run check: passed`, and no line that starts with `incomplete run:`; `run.json` of the run names the pipeline config `exp-title`, the index `wixqa-002`, and `config.experiment` with the baseline `20261129T223523Z-baseline`, the parameter `index`, the baseline value `wixqa-001` and the value `wixqa-002`, and states that the code did not differ from its commit; the comparison prints `compared:`, `left out:`, `gained:`, `lost:` and `run compare: done` *(Changed on 2026-12-03 by spec 010, `specs/010-baseline-k10-judged`, FR-009: the check reads the line `- Former baseline run:` instead of `- Baseline run:`, which names the new baseline since the replacement of 2026-12-03.)* *(Changed on 2026-12-04, issue #37, by the owner's decision of 2026-12-04: the check finds the baseline accepted on 2026-11-30 in `evals/baseline.json` instead of the line `- Former baseline run:` of `PROJECT.md`; `python -m wixqa_rag baseline check` confirms that the two agree. It was: `` b=$(sed -n 's/^- Former baseline run: `\([^`]*\)`, accepted by the owner on 2026-11-30, replaced on [0-9]\{4\}-[0-9]\{2\}-[0-9]\{2\}\.$/\1/p' PROJECT.md) ``.)*
- **AC-010** (covers US4, FR-017, FR-019, SC-006): the commands of AC-009, followed by `` && q=$(sed -n 's/^- Repeat run: `\([^`]*\)`$/\1/p' specs/004-exp-more-passages/experiment.md) && test -n "$q" && grep -qx -- "- Repeat run (spec 004): \`$q\`" specs/005-exp-title-in-passage/experiment.md && python -m wixqa_rag run report --run "$b" && python -m wixqa_rag run report --run "$e" `` → exit code 0; in section 7 of `experiment.md`, the counts of compared, left out, gained and lost over all questions and the identifiers under gained and lost are those that the comparison printed; gained and lost among the single-article and the multi-article questions add up to those over all questions; for each run, the `all_found` and mean `share_found` of the generation list in the three breakdowns, the status counts, the total cost of answering and the median and 95th percentile of the latency are those of its report; and the measured difference that section 7 gives for the repeat run is the one recorded in spec 004's experiment document *(Changed on 2026-12-03 by spec 010, `specs/010-baseline-k10-judged`, FR-009: through the commands of the check it continues, it reads the line `- Former baseline run:`.)* *(Changed on 2026-12-04, issue #37, by the owner's decision of 2026-12-04: through the commands of the check it continues, it finds the baseline in `evals/baseline.json`, the baseline accepted on 2026-11-30, and no longer reads the line `- Former baseline run:`; the note of 2026-12-03 just before describes what it did until then.)*

## Evidence *(mandatory)*

| Decision or numeric target in this spec | Justified by run | Compared with run |
|---|---|---|
| FR-001: the rule `title-line-pack-v1`, the title taken from the first line | chosen as a starting point, no run | none |
| FR-005: `max_chars` 2000, the value of `wixqa-001` | chosen as a starting point, no run (spec 1) | none |
| FR-018 and experiment document, section 5: the decision rule, relative to the baseline's numbers | `20261129T223523Z-baseline` (its numbers are the reference) | none |
| FR-012: the budget of 1.00 US dollar | owner's decision of 2026-11-29, `PROJECT.md` | none |
| FR-019: the measured difference between two runs of one config | the repeat run of spec 004, not made yet | `20261129T223523Z-baseline` |
| Experiment document, section 2: the estimates of the cost, about 0.060 US dollar for the build and about 0.037 to 0.039 for the run | estimates from the build record of `wixqa-001` and the token counts of `20261129T223523Z-baseline`, not measurements | none |

The decision on the rule is taken after the run, in the experiment document, and the pull request names the run (`Run:`) and the baseline run (`Compared-With:`).

## Assumptions

- The constitution in force is version 1.4.0. The experiment changes one parameter of the run config, `index`, and is compared with the baseline run, as Principle VI requires; the build records of the two indexes show what the change of index consists of.
- Spec 004 is merged before this feature is implemented, with its option of a run that names a baseline, its workflow for a run of a named config, and its repeat run. If spec 004 is changed before it is merged, the requirements of this spec that rest on it are read against the merged version, and any difference is reported to the owner.
- The first line of `contents` is the article's title. This is seen in 509 of the 6,221 articles (412 exactly the words of the url, 496 sharing at least half of them); FR-009 makes the plan check all of them at no cost before money is spent.
- The baseline run is `20261129T223523Z-baseline`, as `PROJECT.md` names it today.
- The estimate of the cost assumes that a title is on average about 49 characters, the average over the 509 titles seen, and that it costs 8 to 20 tokens with its line feed; neither is measured over the whole corpus.
- The provider may not return exactly the same vector for the same text twice, for a question or for an opening passage that is embedded again. No run has measured how often that happens for a passage.
- Not part of this feature: a judge or any answer-quality number (spec 4); a repeat run of its own; the other experiments of row 5a; the combination run; a run on a held-out set; any change of the instructions, the layout, k or the embedding model; removing or replacing `wixqa-001`.
