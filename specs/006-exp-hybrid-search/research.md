# Research: Experiment 3, hybrid retrieval

**Feature**: `006-exp-hybrid-search` | **Date**: 2026-11-30 | **Plan**: [plan.md](plan.md)

Each section gives a decision, its reasons and the alternatives considered. Facts about PostgreSQL are listed at the end with their source and the day of the check. Numbers about the baseline are read from `evals/runs/20261129T223523Z-baseline/`; every estimate is called one.

## 1. The form of the keyword side

**Decision**: A temporary table of the run's own database session, made in one statement from the `passages` table of the index that the run audited:

```sql
CREATE TEMPORARY TABLE keyword_side ON COMMIT PRESERVE ROWS AS
SELECT article_id, passage_no, to_tsvector('english'::regconfig, text) AS stems
FROM idx_wixqa_001.passages;
```

in a transaction of its own, which is committed. No index is made on it. The session is the one connection of `run make` (spec 3: one connection from step 10 to the end of step 13), and of the depth check likewise. The table is dropped by the run at the end of step 13, and PostgreSQL drops it in any case at the end of the session.

**Rationale**:

- FR-004 and FR-005 require that nothing of `wixqa-001` changes and that the keyword side is not kept after the run. A temporary table lives in a schema of its own for the session, is invisible to every other session, and is dropped at the end of the session (Facts, F1). The schema `idx_wixqa_001` gets no table, column or index; a later `pg_dump` of it is the same as before; the snapshot and its restore stay as they are (FR-006).
- `to_tsvector` with the configuration named as its first argument does not depend on the setting `default_text_search_config` (F4), so the stems do not change with the server's settings.
- Made once per run, the stems of the 11,656 passages are computed once, not once per question.
- No index on the table: a GIN index changes how rows are found, not which rows match or their rank (F4: the index is a means of speed). Without it there is nothing to choose between an index scan and a sequential scan, and the result cannot depend on that choice, as dense search turns index scans off for the same reason (spec 3, research.md, section 10). At about 12,000 rows the scan per question is expected to take milliseconds to tens of milliseconds; this is an estimate, and the latency of the run is reported.
- No `ANALYZE` is needed: the planner has one table and no index to choose from (F1 notes that autovacuum does not analyze temporary tables).

**Alternatives considered**:

- A stored generated column `GENERATED ALWAYS AS (to_tsvector('english', text)) STORED` on `passages`: changes the table that the audit reads and that the snapshot holds; the snapshot would no longer be the index the run uses, and a later dump would differ (spec, FR-004). Rejected. (A virtual generated column, the default in PostgreSQL 18 (F5), changes the table definition just as much.)
- An expression index `USING GIN (to_tsvector('english', text))` on `passages`: also a change of the schema of the index. Rejected.
- A permanent table in a schema of its own, such as `kw_wixqa_001`, made by a workflow step after the restore: a second thing to restore, record and keep in step with the index, and a stale table would look like a valid one. The spec chose a keyword side made by the run (FR-005). Rejected.
- Computing `to_tsvector` of every passage in each keyword query: the same results, but about 12,000 conversions per question, which would add to the latency of every question. Rejected.
- A BM25 extension: excluded by the owner's decision of 2026-11-30 (built-in ranking, no extension).

## 2. The query of the keyword list

**Decision**: For the question *q* (its text as published) and the number of candidates *n*:

```sql
WITH q AS (
  SELECT string_agg(
           '''' || replace(replace(lexeme, '\', '\\'), '''', '''''') || '''',
           ' | ' ORDER BY lexeme
         )::tsquery AS query
  FROM unnest(tsvector_to_array(to_tsvector('english'::regconfig, %(question)s))) AS lexeme
)
SELECT k.article_id, k.passage_no, p.text,
       ts_rank(k.stems, q.query, 1) AS keyword_rank_value,
       1 - (p.embedding <=> %(vector)s::vector) AS similarity
FROM pg_temp.keyword_side AS k
JOIN idx_wixqa_001.passages AS p USING (article_id, passage_no)
CROSS JOIN q
WHERE q.query IS NOT NULL AND k.stems @@ q.query
ORDER BY keyword_rank_value DESC, k.article_id, k.passage_no
LIMIT %(n)s;
```

run as dense search is run: in a transaction of its own with the time left for the question as its statement limit (spec 3, `store.search`). The schema name is formed by `store.schema_name`, as everywhere.

What each part does, against the spec's FR-002, step 2:

| Part | Effect |
|---|---|
| `to_tsvector('english'::regconfig, question)` | The question reduced to stems by the configuration `english`, stop words removed (F3, F4) |
| `tsvector_to_array(...)` | The distinct stems of the question, sorted (F3): each stem once, however often the question repeats it |
| `'''' \|\| replace(replace(lexeme, '\', '\\'), '''', '''''') \|\| ''''` | Each stem written as a quoted `tsquery` lexeme: embedded quotes and backslashes doubled (F2). A cast of text to `tsquery` does not normalize again (F2), so the lexeme is matched as the configuration produced it. The parser of `english` splits text at quotes and backslashes, so no lexeme made from a text is known to hold either: the doubling is a guard that keeps the query correct for any lexeme, not a path that a test can reach through text. The tests check what can be reached: texts that hold quotes, backslashes, urls and e-mail addresses are matched by the stems the configuration makes of them |
| `string_agg(..., ' \| ' ...)::tsquery` | The stems joined by OR (F2): a passage is found when it holds at least one of them. No stem: `string_agg` of no rows is `NULL`, and the `WHERE` finds nothing, so the keyword list is empty |
| `k.stems @@ q.query` | The match (F3) |
| `ts_rank(k.stems, q.query, 1)` | The built-in frequency ranking with its default weights; normalization 1 "divides the rank by 1 + the logarithm of the document length" (F6). Its type is `real` (F3) |
| `ORDER BY keyword_rank_value DESC, article_id, passage_no LIMIT n` | Highest rank first; equal ranks by article id, then passage number; the first *n* |
| `similarity` | One minus the cosine distance, the expression of dense search, so that each passage of the retrieved list has its similarity in the record (FR-009) whichever list brought it |
| `p.text` | The passage text, for the context of the request |

Checked on 2026-11-30 on the spec agent's scratch server, which `version()` reported as `PostgreSQL 16.15 (Ubuntu 16.15-0ubuntu0.24.04.1)` (the testing agent's own scratch server is another installation and reports 16.2), with the six passages of the example and with texts that hold quotes, backslashes, urls and e-mail addresses: the query parses, matches what the spec's table says for `hxb-002` and `hxa-004`, gives an empty list for a question of stop words, and quotes lexemes such as `www.wix.com/my-site/a?b=c,` and `me@wix.com` correctly. The workflows run PostgreSQL 18; the tests of the example run there (research step "Not confirmed here").

**Rationale**: `plainto_tsquery` joins the stems with AND (F3): for a question of ten stems, it would find almost nothing, and the keyword side would rarely change the list. The spec requires "at least one stem" (FR-002, step 2). Building the OR query from the stems that the configuration produced is the one way with built-in functions that keeps the reduction of the question and of the passages identical. Distinct stems keep a repeated word of the question from counting twice in the rank; the spec speaks of "the stems of the question", a set.

**Alternatives considered**:

- `websearch_to_tsquery` with the words joined by `or`: the words would pass through the parser twice, and a word such as `or` in a question changes the query. Rejected.
- `replace(plainto_tsquery('english', q)::text, ' & ', ' | ')::tsquery`: relies on the text form of `tsquery` output; it keeps repeated stems. Rejected for the explicit form.
- `ts_rank_cd` (cover density): it takes the distance between matching words into account (F6); the spec fixed the frequency ranking. Not this recipe.
- Normalization 0 (no length correction): ties between passages of different length are frequent and a long passage gains by its length; on the example, normalization 0 gave two passages of `hxb-001` the same rank. The spec fixed normalization 1.

## 3. The dense list

**Decision**: `store.search` of spec 3, unchanged, called with *n* in place of k: `ORDER BY embedding <=> v, article_id, passage_no LIMIT n`, with index scans off. Its first k places are the baseline's list for the same question vector.

## 4. Fusion

**Decision**: A pure function `hybrid.fuse(dense, keyword)` in a new module `src/wixqa_rag/hybrid.py`, on lists of `(article_id, passage_no)` in their order: the score of each passage is the sum of `Fraction(1, 60 + place)` over the lists that hold it; the fused list is sorted by the key `(-score, dense place or infinity, keyword place or infinity)`. The scores stay `Fraction` until they are written: `fused_score` is written as `float(score)`.

**Rationale**: Exact fractions make equal scores equal (spec, FR-002, step 3); with floating-point numbers, 1/62 + 1/64 and 1/64 + 1/62 can differ in the last bit and decide an order that the recipe decides otherwise. On the example, three of the seven questions with lists have such ties in their first three places. The two tie keys of step 4 separate every pair of distinct passages: two passages in the dense list have different dense places, and two passages outside it have, if their scores are equal, different keyword places only (spec, FR-002, step 4). `hybrid.py` reads no file and imports neither the store nor a provider, so the depth check, the run and the tests use the same function.

## 5. The number of candidates *N*

**Decision**: `hybrid.CANDIDATES_PER_LIST` is `None` until the owner's choice is recorded in FR-002, step 1 (FR-027). While it is `None`, a config with `retrieval.method` `hybrid-rrf-v1` is not sound, with the reason `retrieval.method: the recipe hybrid-rrf-v1 has no number of candidates per list yet (spec 006, FR-027)`, so no hybrid run can be made and recorded under the name before the value is fixed. The depth check passes each *N* explicitly to the functions and does not read the constant. A unit test compares the constant with the value written in FR-002, step 1, and in section 2 of `experiment.md`; it fails until both exist and agree.

**Rationale**: The spec forbids a run of `hybrid-rrf-v1` before *N* is recorded (FR-027), and a value that the code chose would be a choice nobody approved. The examples of the checks have six passages, so every value of *N* of 6 or more gives them the same lists; the tests of US1 can be written now and pass the day the value is set.

**Alternatives considered**: a provisional value such as 50 in the code: a run could be recorded under `hybrid-rrf-v1` with a value the owner did not choose. *N* in the config: a second parameter (spec, FR-001).

## 6. The ambiguity of `baseline_value` `null`

**The point.** Spec 2's record contract says that `config.experiment.baseline_value` is "the value of that parameter in the baseline's config; `null` when the baseline does not have it" (spec 2, contracts/records.md). The baseline's config has leaves whose value is `null` (`generation.temperature`). So `baseline_value: null` alone does not tell whether the baseline lacked the leaf or had it with the value `null`.

**What the code does today** (`src/wixqa_rag/runs.py`, read on 2026-11-30):

- `config_differences` counts a parameter as different "when its value differs or when only one config has it". It reads the leaves of both configs, so it tells an absent leaf from a leaf with `null`: `retrieval.method` absent in the baseline and `"hybrid-rrf-v1"` in the run is one difference; `generation.temperature` `null` in both is none.
- Difference 16 compares the recorded `baseline_value` with `_leaves(baseline config).get(parameter)`, which is `None` both for an absent leaf and for a leaf with `null`. Both pass with `baseline_value: null`.

**Decision for this feature**: the record and the check stay as they are. For `retrieval.method`:

- the record of the experiment run has `"parameter": "retrieval.method", "baseline_value": null, "value": "hybrid-rrf-v1"`, and the run check passes it;
- the leaf `retrieval.method` can never hold `null` in a sound config: the field is optional, and when present its value must be the text `hybrid-rrf-v1` (data-model.md, "The setting `retrieval.method`"); `null`, `"dense"` and every other value are refused. So, for this path, `baseline_value: null` can only mean "absent", and the baseline's own `run.json`, which the check reads, confirms it: its `config.retrieval` has the keys `similarity`, `search` and `top_k` and no `method`;
- the line `changed parameter: retrieval.method, null -> "hybrid-rrf-v1"` is that of the spec's checks.

The ambiguity is still real for a future experiment that changes a leaf which exists with `null` (such as `generation.temperature`). It does not lead to a wrong verdict of the check, since `config_differences` reads the configs themselves, but a reader of the experiment block alone cannot tell the two cases apart. A note is added to spec 2's data model and record contract, marked "Added on 2026-11-30 by spec 006", which says so and says where to read the difference: in the baseline's `config`. No rule of spec 2 changes; no recorded run is affected.

**Alternatives considered**: a marker value such as `"<absent>"` in `baseline_value`: changes the record format of spec 2 and the check, and every experiment block written so far (`tests/data/runs/`) would need a review; out of scope for this experiment. A config `baseline-001` with `"method": "dense"` added: the baseline's record cannot change (records are written once), and every later run of `baseline-001` would then differ from the baseline run in a parameter.

## 7. The depth check

**Decision**: A command `python -m wixqa_rag retrieval depth` in a new module `src/wixqa_rag/depth.py` (contract: [contracts/cli.md](contracts/cli.md); result: [data-model.md](data-model.md), "The result of a depth check").

- It takes no pipeline config: the spec's checks call it without one. The embedding model and its price come from the build record of the index (`embedding.model_requested`) and from the embedder, as `index build` takes them (spec 1: `embedding.OpenAIEmbedder.price_usd_per_million_tokens`, 0.02 for `text-embedding-3-small`; the stand-in's file for the example); this is the model the vectors of the index were made with, which is also what spec 3's step 10 requires of a run. The limits of one question are those of `baseline-001`, fixed in the module and written into the result: 60 seconds, at most 4 calls, a wait of 2 seconds before a further attempt.
- Its steps are those of `run make` up to the keyword side, with the same reasons and verdicts: the name and the budget, the settings, the commit, a result directory that holds no result of the same identifier, the dataset and the question set, the audit gate, the embedding model of the index, the keyword side; then the bound of a question (the embedding bound times 4) against the budget; then the questions.
- For each question: one embedding with the retries of spec 3; the dense list and the keyword list down to 200 places each; the places of the gold articles; `hybrid.fuse` of the first *N* places of the two lists for *N* = 20, 50 and 100.
- No generation model is called; the command has no generator.
- The result is written to `evals/diagnostics/<id>/` (or `--out-dir`) under a temporary name, its summary recomputed from its entries and compared, and only then moved into place, as a run record is. It is not written when the check stops before the end.
- The default result directory is the study's (`evals/diagnostics/`); a result for it is refused when the checkout differs from its commit, as a run for the study's registry is (spec 3, FR-014).

**Rationale**: The check needs the same audit, the same keyword side, the same searches and the same fusion as the run; built from the same functions, it measures what the run will do. Writing it apart from `evals/runs/` keeps the run check, `run compare` and `run report` from ever reading it (FR-024).

**Alternatives considered**: a pipeline run with a setting that skips generation: it would be a run record with a parameter that no other run has, in the registry, and the spec says the result is not a run (FR-024). A script outside the package: no tests, no audit gate.

## 8. How the workflow makes the depth check

**Decision**: The request file of spec 004, `specs/<branch>/runs.json`, gets one optional field per entry, `kind`, with the values `run` (the default, the entry of spec 004) and `depth`. An entry of kind `depth` has a `name` and no `config` and no `baseline`. The label `run:<name>` of such an entry makes, in the same job as a paid run:

```sh
python -m wixqa_rag retrieval depth --set golden-001 --index wixqa-001 --name <name>
```

and the recording job adds the three files of `evals/diagnostics/<id>/` to the branch in one commit. Everything else of the job of spec 004 stays: never `main`, the key only in the one step, the clean checkout, the snapshot restored, the dataset fetched, the search for the key in every file, one commit (contract: [contracts/workflow.md](contracts/workflow.md)).

**Rationale**: The smallest change to spec 004's mechanism: one field in a file that is reviewed with the spec, read in the job's first step; the label, the guarantees and the recording stay those of a run. The command typed is fixed in the workflow; the entry chooses only its name.

**Alternatives considered**: a second label family such as `depth:<name>`: a second set of steps to keep the guarantees in. A scope of `acceptance` such as `depth`: the scopes run test suites and record nothing.

## 9. Where the new steps stand in `run make`

**Decision**: A step 10h, after step 10 (the embedding model of the index) and before step 10a of spec 004 (the baseline), only for the method `hybrid-rrf-v1`: the keyword side is made, checked against the `passages` table, and the line `keyword side: hybrid-rrf-v1, <n> passages, configuration english` is printed. The check of the keyword side:

```sql
SELECT
  (SELECT count(*) FROM idx_wixqa_001.passages)                      AS passages,
  (SELECT count(*) FROM pg_temp.keyword_side)                        AS in_keyword_side,
  (SELECT count(*) FROM (SELECT article_id, passage_no FROM idx_wixqa_001.passages
                         EXCEPT SELECT article_id, passage_no FROM pg_temp.keyword_side) AS m) AS missing,
  (SELECT count(*) FROM (SELECT article_id, passage_no FROM pg_temp.keyword_side
                         EXCEPT SELECT article_id, passage_no FROM idx_wixqa_001.passages) AS e) AS extra,
  (SELECT count(*) FROM pg_temp.keyword_side WHERE stems = ''::tsvector) AS without_stems,
  current_setting('server_version')                                  AS postgresql;
```

The keyword side holds exactly the passages of the index when `missing` and `extra` are 0 and `in_keyword_side` equals `passages`; the number of distinct article ids of the keyword side must also equal `articles_in_index` of the audit that the run passed. Otherwise the run ends as `not carried out`, with the reason `the keyword side of the index <index> does not hold exactly its passages: <m> missing, <e> extra`, before anything is spent and with no record (FR-005).

**Rationale**: The spec puts the line `keyword side:` after `audit outcome:`, and the keyword side needs the session that steps 10 to 13 use. Before step 10a, the order of the lines is `audit outcome`, `keyword side`, `baseline`, `changed parameter`, as AC-001 and AC-007 list them. The count of article ids ties the keyword side to the audit result itself, not only to the table (constitution, Principle I: the audit queries what retrieval uses).

## 10. Tests and markers

**Decision**: One acceptance test per check, `tests/acceptance/test_s6_ac_NNN_<words>.py`, except AC-005 (the selection itself), AC-007 and AC-011 (the commands of a workflow step, made once), as in spec 004. AC-001 to AC-004 and AC-010 are marked `store`. AC-008, AC-009 and AC-012 read the recorded results and are marked `experiment`, spec 004's marker; on this branch, `checks.yml` and the scopes of `acceptance.yml` leave `experiment` out again until the records of this feature and section 7 are on the branch. The tests of spec 004 marked `experiment` are then not run on this branch for that time; they keep running on `main`.

**Rationale**: As spec 004: the tests are written before the runs and are red without making `checks` red. One marker for every experiment was spec 004's choice; a second marker for the same purpose would be the alternative it rejected.

## 11. The estimate of the cost

This section is an estimate, not a measurement.

| Part | Depth check | `exp-hybrid`, low | `exp-hybrid`, high |
|---|---|---|---|
| Embedding, 3,596 tokens × 0.02 ÷ 10⁶ | 0.0000719 | 0.0000719 | 0.0000719 |
| Generation input | none | 286,543 × 0.10 ÷ 10⁶ = 0.0286543 | 457,000 × 0.10 ÷ 10⁶ = 0.0457000 |
| Generation output, 16,232 × 0.50 ÷ 10⁶ | none | 0.0081160 | 0.0081160 |
| Keyword side and fusion | nothing | nothing | nothing |
| Total | about 0.00007 | about 0.037 | about 0.054 |

"Low": the passages chosen are on average as long as the baseline's. "High": every passage as long as the longest of the index; each request then holds about 2,285 input tokens, the largest request of the baseline (experiment.md, section 2). Together: about 0.037 to 0.054 US dollar. The bound of a question of `exp-hybrid` is that of the baseline, 0.00527526, because k, the longest passage, the longest url, the longest question and the prices are the same; the depth check's bound is 4 × the embedding bound, far below 0.01.

## Facts checked on 2026-11-30 (the owner's local date; 2026-11-29 to 30 UTC)

| # | Fact | Source |
|---|---|---|
| F1 | "Temporary tables are automatically dropped at the end of a session, or optionally at the end of the current transaction"; each session issues its own `CREATE TEMPORARY TABLE`; temporary tables "exist in a special schema"; `ON COMMIT PRESERVE ROWS` is the default; "The autovacuum daemon cannot access and therefore cannot vacuum or analyze temporary tables" | PostgreSQL 18, CREATE TABLE, https://www.postgresql.org/docs/18/sql-createtable.html |
| F2 | "A `tsquery` value stores lexemes ... combine them using the Boolean operators `&` (AND), `\|` (OR), and `!` (NOT)"; "any required normalization of words must be done before converting to the `tsquery` type"; quoting of lexemes as for `tsvector`: "Embedded quotes and backslashes must be doubled" | PostgreSQL 18, Text Search Types, https://www.postgresql.org/docs/18/datatype-textsearch.html |
| F3 | `to_tsvector([config regconfig,] document text) → tsvector` "normalizing words according to the specified or default configuration"; `tsvector_to_array(tsvector) → text[]`, example `{cat,fat,rat}`; `plainto_tsquery` "matches documents containing all non-stopwords"; `ts_rank(...) → real`; `tsvector @@ tsquery → boolean` | PostgreSQL 18, Text Search Functions and Operators, https://www.postgresql.org/docs/18/functions-textsearch.html |
| F4 | "Only text search functions that specify a configuration name can be used in expression indexes ... the index contents must be unaffected by default_text_search_config"; queries "will work without an index" | PostgreSQL 18, Tables and Indexes, https://www.postgresql.org/docs/18/textsearch-tables.html |
| F5 | "A generated column is by default of the virtual kind" | PostgreSQL 18, Generated Columns, https://www.postgresql.org/docs/18/ddl-generated-columns.html |
| F6 | `ts_rank` "Ranks vectors based on the frequency of their matching lexemes"; `ts_rank_cd` takes "the proximity of matching lexemes to each other" into account; normalization 1 "divides the rank by 1 + the logarithm of the document length" | PostgreSQL 18, Controlling Text Search, https://www.postgresql.org/docs/18/textsearch-controls.html |
| F7 | The RRF score Σ 1/(k + r(d)); "k = 60 was fixed during a pilot investigation and not altered during subsequent validation"; "near-optimal, but that the choice was not critical" | Cormack, Clarke, Büttcher, SIGIR 2009, https://cormack.uwaterloo.ca/cormacksigir09-rrf.pdf |
| F8 | The workflows' database is the image `pgvector/pgvector:0.8.7-pg18` pinned by digest; the snapshot of `wixqa-001` was made with PostgreSQL 18.7 and pgvector 0.8.7 | `.github/workflows/acceptance.yml`; `evals/indexes/wixqa-001/snapshot.json` |
| F9 | `run make` uses one connection from step 10 to the end of step 13; the audit gate uses a connection of its own | `src/wixqa_rag/making.py` |
| F10 | `config_differences` counts a leaf present in one config only as a difference; difference 16 reads `baseline_value` against `_leaves(...).get(parameter)` | `src/wixqa_rag/runs.py` |

## Not confirmed here, and the run that confirms it

| Point | Confirmed by |
|---|---|
| The stems and matches of `hxb-002` and `hxa-004` on PostgreSQL 18 (computed on 16.15) | The testing agent's check before T012, then AC-001 in `checks` |
| The time to make the keyword side of 11,656 passages, and the latency of a keyword query | The depth check (its time) and the experiment run (its latency) |
| How many passages of `wixqa-001` hold no stem | The line of the keyword side in the depth check and in the run |
| Where the gold articles stand in each list | The depth check |
| The cost and the latency of the experiment run | Its record |
