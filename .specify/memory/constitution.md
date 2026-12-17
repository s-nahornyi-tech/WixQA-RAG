# WixQA-RAG Constitution

The binding rules of the study. `PROJECT.md` records the project's facts and decisions and states
each measurement rule with its reason; this file gives the exact definitions. The terms *gold
article*, *golden set*, *held-out set*, *run*, *run registry*, *baseline*, *judge*, *rubric*,
*judging*, *calibration*, *calibration set*, *calibration threshold* and *slice* are defined in
the glossary of `PROJECT.md`.

## Core Principles

Principles I–IX are the nine measurement invariants of `PROJECT.md`, in the same order.

### I. Index Audit

Before a run retrieves anything, the index MUST be audited against the dataset:

- the article ids held in the index MUST be exactly the `id` values of `wix_kb_corpus`: none
  missing, none extra;
- every `article_ids` value of every question of the question set that the run is made on MUST
  be among them.

The audit queries the index that retrieval uses; a check of files on disk does not satisfy it. Any
difference stops the run, and the audit result is part of the run record.

Rationale: an article that is absent from the index looks exactly like a retrieval miss. Without
the audit the two cannot be told apart.

### II. Article-Level Retrieval Metrics on the Actual Lists

Retrieval metrics MUST be computed on article ids and on the lists the pipeline produced:

- every retrieved item is mapped to the `id` of the article it comes from;
- the metrics are computed on the *generation list*, the ordered list passed to generation
  exactly as passed, and separately on the *retrieved list*, the ordered list as it stood before
  reranking;
- no metric is computed on a cut-off or a list that the pipeline did not use.

For each question the run reports the share of gold articles found and an "all found" flag, as
defined under "Metric Definitions".

Rationale: an answer can draw only on what the generator received. A metric on any other list
describes a pipeline that did not run.

### III. Fixed Golden Set

The golden set MUST live in `evals/golden/` as the list of question identifiers together with the
selection rule and the seed that produce that list from the dataset at a recorded revision. Every
pipeline version MUST be evaluated on the same golden set. Two versions are compared pairwise: the
number of questions that became correct and the number that became incorrect are both reported.

The golden set changes only by an amendment that the owner approves and that gives it a new
version.

Besides the golden set the study may keep *held-out sets*. A *question set* is the golden set or
a held-out set. A held-out set is recorded in the repository as the golden set is: the list of
question identifiers together with the selection rule and, where the rule draws at random, the
seed, under a version; it changes only as the golden set does.

- A held-out set MUST NOT be used to choose a setting of the pipeline.
- A held-out set is run only at the baseline and at milestones that the owner names.
- An experiment run and its baseline run MUST be on the golden set.
- Runs on different question sets, or on different versions of one question set, MUST NOT be
  compared.
- An incomplete run (Principle VII) MUST NOT be compared with another run and MUST NOT be the
  baseline.

Rationale: an average can stay flat while single questions flip in both directions. Only a fixed
set shows which ones. A pipeline whose every setting was chosen on one set of questions can
become fitted to that set; questions that took part in no decision show whether it also works on
others.

### IV. A Label Belongs to One Text

A label MUST store the hash of the text it is about. The known label of a calibration item stores
the hash of the item's answer and, for groundedness, of its context; calibration MUST count a
verdict on an item only when the judge was shown exactly those texts. A human label, if a later
spec adds one, also stores the run identifier, and calibration accepts it only for that run's
answer with the same hash. Every other label is rejected and reported.

Rationale: a label describes one text. Applied to another, it would score a text that nobody
checked.

### V. Judge Calibrated in Every Judging

The judge is calibrated on the *calibration set*: a fixed, versioned set of answers made from the
golden set by a fixed rule with a recorded seed, whose right verdict is known by how they were
made: gold answers (to be accepted) and gold answers damaged on purpose or set against unrelated
articles (to be rejected). `PROJECT.md` names the calibration set in use.

- Every judging of a run MUST also judge, with the same judge config, every item of that
  calibration set that belongs to a criterion its judge config judges.
- The rubric has two criteria, *correct* and *grounded*, each a verdict of its own. A judge config
  judges both criteria or one of them, and names the ones it judges; a criterion that a judging
  does not judge has no verdict, no rate and no score in that judging, and its report says that
  it was not judged.
- For every judging the report MUST carry TPR and TNR on the calibration set of each criterion it
  judges.
- Judge scores of a criterion MUST NOT be reported unless its TPR and TNR are reported next to
  them and both reach the calibration threshold.
- Wherever TPR, TNR or a judge score appears, it MUST be stated that the calibration set's errors
  are made on purpose and are easier to find than real ones, so that TPR and TNR are likely higher
  than on the run's answers.
- The calibration threshold is 0.90 for TPR and 0.90 for TNR, the same for both criteria, applied to
  the rates over all items of the calibration set; below it, or without a complete judging, the
  judge's score of that criterion is withheld. The owner set it on 2026-12-02 after the judging
  `20261201T161935Z-judge-001`; it is recorded in `evals/calibration/threshold.json`, which the
  report reads.
- The judge MUST check groundedness against the context the generator received in that run, taken
  from the run record.

Rationale: the judge is a measuring instrument and its error rate has to be known; with no hand
labels it is measured on answers whose right verdict is known in advance, which shows the errors
the judge makes on clear cases and not the error on the run's own answers, and the rule that the
weakness is stated keeps a reader from taking it for more.

### VI. One Change, One Run

The config of a run MUST be stored next to its results. An experiment run MUST differ from its
baseline run in exactly one config parameter, and its record names that parameter with the old
and the new value. The baseline run of an experiment MUST be a complete run (Principle VII).

The baseline run of every experiment is the run that `PROJECT.md` names as the baseline. A change
that an experiment adopts does not become the starting point of later experiments (owner's
decision of 2026-11-30), except by a replacement of the baseline under the next paragraph.

**Replacing the baseline.** Only the owner replaces the baseline, by a spec that the owner
approves; the replacement takes effect when the owner accepts the new baseline run in
`PROJECT.md`. The new baseline run MUST be a complete run (Principle VII) on the golden set that
passes its run check and names no experiment and no combination. Its config MUST differ from the
config of the former baseline run only in its name and in parameters whose change the owner has
adopted by a decision that cites the experiment run that measured it against the former baseline
(Principle X). The former baseline run, every other recorded run and every recorded comparison
stay as they are. An experiment run or a combination run keeps the baseline that it names, is
compared only with that run, and its decision stands against it. A run made after the replacement
names the new baseline, and no decision cites a comparison between runs that have different
baselines. `PROJECT.md` names the new baseline and the former baseline.

A *combination run* is a run whose config differs from the baseline run in two or more
parameters, each of which has been measured alone by a complete experiment run against the same
baseline run on the same question set. Its record names the baseline run and, for each parameter,
the old value, the new value and the experiment run that measured it. A combination run is
compared pairwise with the baseline run. It justifies a decision about the changes taken together
and no decision about any one of them; each of those rests on its own experiment run. A run that
differs in two or more parameters, not all of them measured alone, is neither an experiment run
nor a combination run, and no decision cites it.

Rationale: when two parameters change together, the effect of each cannot be separated. A
combination run does not try to separate them: each was separated in its own experiment, and the
combination shows whether the changes still help when used together.

### VII. Failures Are Separate Categories

Every question of a run's question set ends in exactly one status: answered, no answer ("I don't
know"), error, timeout, call limit exhausted, or not asked. The count of each status MUST be
reported for every run. A failure that kept retrieval from completing is never counted as a
retrieval miss.

A question is *not asked* when the run stopped at its budget (Principle IX) before the pipeline
received the question. A run with at least one such question is *incomplete*; every other run is
*complete*. A question that was not asked is never counted as a retrieval miss or as a failure of
the pipeline.

Rationale: a timeout and a wrong document call for different fixes. One number for both hides
which of them happened. A question that was never asked says nothing about the pipeline, and a
run that asked only the first part of its question set is not a measurement of the whole set.

### VIII. Breakdowns

Every metric MUST be reported for all questions, for single-article questions, and for
multi-article questions, each with the number of questions it is computed on.

Rationale: an overall average can look steady while the questions that need several articles fail.

### IX. Cost and Latency Belong to the Result

Every run MUST report its cost and its latency next to its quality metrics. A run record without
them is invalid.

Every run has a budget in US dollars. The owner sets the budget of one full evaluation run, and
`PROJECT.md` records it. A run that would spend more than its budget stops; the questions it did
not ask have the status `not_asked` (Principle VII), and its record is still written.

Every judging has a budget in US dollars, set by the owner and recorded in `PROJECT.md`. A judging
that would spend more stops, and an incomplete judging is never reported.

Rationale: a change that improves answers at several times the cost or the delay is a different
decision from one that improves them at no cost.

### X. Evidence Before Decisions

- Every decision to adopt or reject a change to the pipeline (a model, a retrieval method, a
  reranker, chunking, a prompt, a parameter value) MUST cite the identifiers of the runs that
  justify it.
- A decision cites only runs on the golden set. A run on a held-out set justifies no decision
  about the pipeline (Principle III).
- The configuration that produces the baseline is a starting point. It is recorded as chosen, not
  as found; the changes of a baseline that replaced a former baseline are recorded with the runs
  that justified them.
- No spec states a numeric quality target before the baseline run exists. From then on, targets
  are stated relative to the baseline's numbers.

Rationale: the study's claim is that each decision can be traced to a measurement that anyone can
repeat.

## Scope and Non-Goals

The study answers one question on one dataset: what makes a support knowledge-base assistant
answer better, measured on `Wix/WixQA`.

Out of scope:

- **Operating a service.** The study has no users, no customers and no availability targets, and
  no spec assumes them.
- **Claims beyond WixQA.** Findings are stated for this dataset and its corpus snapshot. Nothing
  is claimed about other knowledge bases.
- **Training models.** Models are used as their providers offer them; fine-tuning is not part of
  the study.
- **Editing the dataset.** Questions, reference answers and articles are used as published. A
  defect found in the data is recorded in the repository; the data stays as it is.
- **A general-purpose framework.** Code is written for this pipeline and this dataset. Support
  for other datasets, providers or plug-ins is added only when a spec requires it.

## Stack

Decided (recorded under "Decided" in `PROJECT.md`):

- Implementation language: Python.
- Dataset: `Wix/WixQA` from Hugging Face, MIT license.
- Embedding model: OpenAI `text-embedding-3-small`.
- Generation model of the baseline: OpenAI `gpt-6-luna`. Other generation models are compared
  with the baseline in experiments.
- Vector store: PostgreSQL with the pgvector extension.
- Process: GitHub Spec Kit 1.4.2, initialised for Claude Code with shell scripts.
- Source code on GitHub; work items in a GitHub Project.
- Language of specs, README and UI: English.

Judge model of `judge-001` and `judge-002`: OpenAI `gpt-6.1-terra` (owner's decision of 2026-11-30). The judge
model of a judging is never the generation model of the run it judges.

Rules for every feature:

- The dataset is loaded at a pinned revision, and every run records that revision.
- A run config names each model by the most specific identifier its provider offers.
- Dependencies are pinned by a lock file committed to the repository.
- Secrets such as API keys and database passwords are read from the environment and are never
  committed.
- Python tooling: Python 3.14; uv manages the environment and the dependencies, and `uv.lock` is
  the lock file; tests run with pytest; CI runs on GitHub Actions.

## Metric Definitions

For a question, *G* is the set of its gold articles (its `article_ids`). For a list, *A* is the
set of distinct article ids of its items.

**Retrieval** (Principle II), computed for the generation list and for the retrieved list:

- `share_found` = the number of gold articles that are in *A*, divided by the number of gold
  articles;
- `all_found` = 1 when every gold article is in *A*, otherwise 0;
- for a run: the mean of `share_found` and the share of questions with `all_found` = 1, over the
  questions that have a gold article and for which the list exists; that number of questions is
  reported with them;
- a *retrieval miss* is a question whose generation list exists and has `all_found` = 0.

When nothing reorders or cuts the list between retrieval and generation, the two lists are the
same list, and both sets of numbers are still reported.

**Status** (Principle VII). Each question of a run's question set has exactly one:

| Status | Meaning |
|---|---|
| `answered` | The pipeline returned an answer |
| `no_answer` | The pipeline stated that it cannot answer ("I don't know") |
| `error` | The pipeline raised an error or returned output that cannot be read |
| `timeout` | The time limit for one question was exceeded |
| `call_limit` | The limit on model or tool calls for one question was exhausted |
| `not_asked` | The run stopped at its budget before the pipeline received the question |

The limits are parameters of the run config. The status counts add up to the size of the run's
question set. A question with the status `not_asked` has no list, no context, no answer, no
token count and no latency, and its cost is zero. A run is *incomplete* when at least one of its
questions has the status `not_asked`. A report of a complete run may leave the count of `not_asked`
out; the count is then zero.

**Answer quality** (Principle V). `correct` = 1 when the judge accepts the answer under the
criterion *correct* of spec 4 (`specs/009-judge-and-calibration`), otherwise 0; a question whose
status is not `answered` has `correct` = 0. For a run: the share of the questions of the run's
question set with `correct` = 1. `grounded` = 1 when the judge accepts the answer under the
criterion *grounded*. For a run: the share of the answered questions with `grounded` = 1.

**Calibration** (Principle V), for each criterion, on the calibration set judged in one judging:

- TPR = known-good items of the criterion that the judge accepted, divided by the known-good items
  of the criterion;
- TNR = known-bad items of the criterion that the judge rejected, divided by the known-bad items
  of the criterion.

Each rate is reported with its numerator and denominator. A rate with a zero denominator is
reported as undefined.

**Pairwise comparison** (Principle III), for two runs on the same version of the same question
set and one 0/1 outcome per question (`all_found` on the generation list, or `correct`):

- `gained` = the number of questions with outcome 0 in the first run and 1 in the second;
- `lost` = the number of questions with outcome 1 in the first run and 0 in the second.

Both numbers are reported together with the identifiers of the questions behind them; their
difference alone is never reported. For `all_found`, a question that lacks a generation list in
either run is left out, and the number left out is reported. An incomplete run is not compared:
the questions it asked are the first of its question set in order, not a fair part of it.

**Breakdown** (Principle VIII). A question is *single-article* when it has exactly one gold
article and *multi-article* when it has two or more.

**Cost** (Principle IX). In US dollars: token counts multiplied by the prices recorded in the run
config, summed over the model calls of the run. Cost is reported for answering (retrieval,
reranking, generation) and for judging separately, each as a run total and per question: the total
divided by the number of questions that were asked, which in a complete run is every question of
the question set. The cost of judging the calibration set is reported apart from the cost of
judging the run's answers, as a total and per item. Building an index is recorded with its own
cost; a run names the index it used.

**Latency** (Principle IX). For each question: wall-clock seconds from the moment the pipeline
receives the question until it returns an answer or fails. For a run: the median and the 95th
percentile over the questions that were asked, which in a complete run are all questions of the
run's question set. The concurrency setting is part of the
run config; latencies measured under different settings are not compared.

## Run Record Format

The run registry is `evals/runs/`. One run is one directory, `evals/runs/<run-id>/`, of UTF-8 text
files in JSON or JSON Lines. A run record MUST contain:

- **Identity:** the run id, the start time in UTC, the commit of the code that produced it, and
  the budget of the run.
- **Config:** everything needed to repeat the run: the dataset revision, the question set with
  its version and whether it is the golden set or a held-out set, the index used, each model's
  identifier, the prompts, the retrieval and reranking settings, the context size, the limits,
  the seeds, the concurrency setting, and the price list used for cost. An experiment run also
  names the baseline run and the one parameter that differs; a combination run names the
  baseline run and, for each parameter that differs, its two values and the experiment run that
  measured it.
- **Results, one entry per question of the run's question set:** the question identifier; the
  status; the retrieved list and the generation list as ordered article ids; the context passed
  to the generator in a form from which its exact text can be restored; the answer and its hash
  (SHA-256 of the answer's UTF-8 text); token counts, cost and latency. The entry of a question
  that was not asked holds the question identifier, the status and a cost of zero, and records
  everything else as absent.
- **Summary:** the audit result of Principle I, the status counts, and every metric of "Metric
  Definitions" in the three breakdowns with its denominators.

Rules:

- A run id is unique and is never reused.
- Recorded files are written once and never edited. A correction is a new run. Later steps such
  as judging add files to the run's directory; they do not change the files already there.
- The summary is derived from the other files and can be recomputed at any time; recomputing it
  MUST give the same numbers.
- A calibration set lives in `evals/calibration/` under its name. A judging lives in the
  directory of the run it judges and names its calibration set.
- The evaluation-harness spec (spec 2) fixes the file names, the field names, the form of a run
  id and the form of a question identifier, and provides the test that checks a run record
  against this section.

## Development Workflow

**Order of work.** Specs are implemented in the order of the "Spec order" table in `PROJECT.md`:
measurement first, then the pipeline, then improvements. Each row is one Spec Kit feature, and
each experiment is its own feature. No experiment starts before the baseline run exists.

**Cycle for one spec.**

1. The owner approves the spec and its acceptance criteria. No test and no implementation is
   written for a spec that is not approved.
2. The testing agent writes the acceptance tests before the implementation exists, and the tests
   MUST fail at that point. Task lists place test tasks before the implementation tasks they
   cover.
3. The coding agent writes the implementation until the acceptance tests pass. The coding agent
   MUST NOT change an acceptance test; a test that is wrong goes back to the testing agent.
4. For a spec that changes what the pipeline retrieves or answers, an evaluation run is recorded
   in the run registry and compared pairwise with the previous run; an experiment run and a
   combination run are compared with the baseline run (Principle VI).
5. The code review agent checks the diff against the spec and this constitution. A gap in the
   spec is closed by amending the spec with the owner's approval, never by departing from it.

The DevOps agent owns CI/CD. Judge scores wait for calibration (Principle V); the owner sets the
calibration threshold. The owner makes the decisions listed under "Open" in
`PROJECT.md`; an agent that needs one of them stops and asks.

**Task tracking and commits.**

- Work items are GitHub issues in the project's GitHub Project. One issue stands for one spec;
  the tasks of a spec stay as the checklist in its `tasks.md`.
- `main` changes only through pull requests, and the owner merges them. The commit that starts
  the repository's history is the only exception.
- A pull request is merged only when the automated checks pass and the code review agent has
  checked the diff.
- Pull requests are squash-merged: each lands on `main` as one commit. Its first line is the pull
  request's title followed by its number, and its body is the pull request's description.
  Commits inside a branch are working notes, and their messages are free-form.
- A pull-request title follows Conventional Commits 1.0.0, `type(scope): summary`. The types are
  `feat`, `fix`, `docs`, `test`, `refactor`, `ci`, `chore`, and `exp` for an experiment: a run
  together with the decision it supports. The scope is optional, one word without spaces, and
  names the area, for example `corpus`, `evals`, `pipeline`, `judge` or `app`. A pull request
  whose changed files all lie under `.claude/agents/` has the title `chore(agents): ...`; one
  whose changed files all lie under `.claude/skills/` has the title `chore(skills): ...`.
- Branches have one of two forms (owner's decision of 2026-12-04). A short name is lowercase
  letters and digits, in groups joined by single hyphens.
  - A spec has one branch, named like the spec's directory (`NNN-short-name`), and reaches `main`
    through one pull request; a large spec may use one pull request per slice. The title of a
    pull request from a spec branch has the type `feat`, `fix`, `exp`, `refactor` or `test`.
  - A change outside any spec has a branch `<type>/<short-name>`, whose `<type>` is the type of
    the pull request's title: for example `ci/pr-convention-check` for a title `ci(checks): ...`,
    or `docs/readme-results-section` for a title `docs(readme): ...`.
- A pull-request description is a short note for a reader of the history: it becomes the body of
  a commit on `main`, which `git log` shows as plain text. Above its closing lines it has, in
  this order, each part a paragraph of its own:
  1. what the pull request changes, in one to three sentences, without a label;
  2. `Why:`, in one to three sentences;
  3. `Result:`, only when the pull request cites a run or a judging: one or two sentences with
     the key numbers and the decision;
  4. `Details:`, the paths of the files that hold the full story, such as the spec,
     `experiment.md` or the run's folder.

  That text has at most 200 words and at most 30 non-empty lines, and holds no markdown table,
  no heading, no line `🤖 Generated with ...` and no list of the branch's commits. A full report
  goes into a file of the repository, never into the description. The skill
  `.claude/skills/pr-description/SKILL.md` gives these rules with an example, and
  `.github/pull_request_template.md` gives the empty form.
- A pull-request description ends with its closing lines, in this order:
  1. `Spec: specs/<NNN-short-name>`, or `Spec: none` for a change outside any spec. On a spec
     branch it names the directory of that branch.
  2. `Closes #<number>`, one line for every issue the pull request completes.
  3. `Run: <run-id>` for the run that justifies the change, or `Run: none` when the change cannot
     alter what the pipeline retrieves or answers.
  4. `Compared-With: <run-id>`, the run that the run of `Run:` is compared with, or
     `Compared-With: none` for the first run, which has nothing to compare with. It follows a
     run id only; after `Run: none` it is left out.
  5. `Judge-Run: <judging-id>`, one line for every judging of the judge (a calibration,
     Principle V) that the pull request cites. A judging is not a run and never goes on the line
     `Run:`; its identifier has the form of a run id, for example `20261201T161935Z-judge-001`
     (spec 4, `specs/009-judge-and-calibration`).

  `Spec:`, `Run:` and `Compared-With:` appear at most once each.
- Which closing lines a description needs depends on the type of its title (owner's decision of
  2026-12-04):

  | Type | `Spec:` | `Run:` and `Compared-With:` |
  |---|---|---|
  | `exp` | required, naming a spec directory; `Spec: none` is not enough | required, `Run:` naming a run id; `Run: none` is not enough |
  | `feat`, `fix` | required | required; `Run: none` when the change cannot alter what the pipeline retrieves or answers |
  | `refactor`, `test` | required | not required |
  | `docs`, `ci`, `chore` | not required | not required |

  `Closes` and `Judge-Run:` are never required. A line that is not required may still be
  written, and it then has its correct form.
- A pull request that changes `uv.lock` has `Run: <run-id>` with `Compared-With:`, whatever the
  type of its title: new versions of the libraries can change what the pipeline retrieves or
  answers.
- Nothing follows the closing lines except the footer that the agents' tool appends to every
  description, a line `---` and then the line
  `_Generated by [Claude Code](https://claude.ai/code)_`; it links to no agent session. A line in
  the form of `Spec:`, `Run:`, `Compared-With:` or `Judge-Run:` that stands above other text is
  an error: in the history it would be read as a closing line, and it is not one.
- A commit written by an agent keeps the authorship line that the agent adds, for example
  `Co-Authored-By:`.
- Commit messages and pull-request descriptions contain no link to a private agent session;
  readers of the repository cannot open it.

**Public texts.** The README, the specs, pull requests, commit messages and the repository's
pages on GitHub state what was measured, how to re-run it, and what was found, or that it has not
been measured yet. A public text claims only what the repository contains at that commit.

## Governance

- This constitution binds every spec, plan, task list, test and agent in the repository. Where a
  spec or a template conflicts with it, the constitution prevails until it is amended.
- `PROJECT.md` records facts and decisions and is the working reference for agents; this file
  records the rules and the exact definitions. A contradiction between the two is an error: work
  on the affected spec stops until the owner resolves it.
- **Amendments.** Only the owner approves an amendment. An amendment is a pull request that
  changes this file, states the reason, updates the version and the "Last Amended" date, and
  updates `PROJECT.md` in the same pull request when a fact or decision recorded there changes.
- **Versioning.** Semantic versioning. MAJOR: a principle or a metric definition is removed or
  redefined. MINOR: a principle or a section is added or materially expanded. PATCH: wording is
  clarified without changing a rule.
- **Comparability.** An amendment that changes a metric definition or the run record format
  states which recorded runs remain comparable. Where the recorded results allow it, the metrics
  of earlier runs are recomputed under the new definition. Numbers computed under different
  definitions are never placed in one comparison.
- **Compliance.** Every plan passes a constitution check before tasks are generated. The code
  review agent checks every pull request against the principles. A violation blocks the merge
  until the change is corrected or the constitution is amended.

**Version**: 2.4.0 | **Ratified**: 2026-11-23 | **Last Amended**: 2026-12-17
