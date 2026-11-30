# Contract: command line

**Feature**: `006-exp-hybrid-search` | **Date**: 2026-11-30 | **Plan**: [../plan.md](../plan.md)

What this feature adds to `run make` of spec 3's and spec 004's contracts, and the new command `retrieval depth`. Every other rule of those contracts holds unchanged: the exit codes 0, 2 and 3, the verdict lines, the order of the steps, the result lines of a run without `retrieval.method`.

## `run make` with the method `hybrid-rrf-v1`

No new option. The method comes from the config. Step 10h stands after step 10 and before step 10a of spec 004 ([../data-model.md](../data-model.md), "The keyword side").

Output of the hybrid run of AC-001, the lines up to the bounds (identifiers are illustrations):

```text
run: 20261205T093005Z-hybrid
config: harness-hybrid
stand-ins: tests/data/stand-in
question set: harness (golden)
questions: 8
index: harness
audit outcome: passed
keyword side: hybrid-rrf-v1, 6 passages, configuration english
baseline: 20261205T093000Z-dense
changed parameter: retrieval.method, null -> "hybrid-rrf-v1"
bound of an embedding call: …
```

| Situation | Lines, then verdict | Exit |
|---|---|---|
| `retrieval.method` is `"dense"`, another value, or `"hybrid-rrf-v1"` while *N* is not set | `reason: retrieval.method: …` (the wording of data-model.md, "The setting `retrieval.method`"), `run make: refused` | 2 |
| The keyword side cannot be made (the store does not answer) | `reason: the vector store …`, `run make: not carried out` | 2 |
| The keyword side does not hold exactly the passages of the index | `reason: the keyword side of the index <index> does not hold exactly its passages: <m> missing, <e> extra`, `run make: not carried out` | 2 |

A run without `retrieval.method` prints no line `keyword side:`.

## `retrieval depth`

```sh
python -m wixqa_rag retrieval depth --set V --index I --name NAME [--budget-usd X] [--stand-in DIR] [--data-dir DIR] [--sets-dir DIR] [--out-dir DIR]
```

| Option | Meaning |
|---|---|
| `--set V` | The question set; for the study `golden-001` |
| `--index I` | The index; for the study `wixqa-001` |
| `--name NAME` | The name in the identifier, of the form of a name of a run |
| `--budget-usd X` | The budget; default 1.00, and not above 1.00 (step 1a) |
| `--stand-in DIR` | The stand-in embedder of spec 3; no key needed |
| `--data-dir`, `--sets-dir` | As for `run make` |
| `--out-dir DIR` | The directory of results; default `evals/diagnostics` |

Steps, in this order; each reason line is followed by the verdict and the exit code 2, and nothing is written:

1. The name and the budget have their form.
1a. The limits of the spec (FR-026, FR-028; constitution, Principle III); verdict `depth check: refused`. The first that does not hold prints its one line, in this order:
    - The budget is not above 1.00 (FR-026: the budget of a run), whatever the directory of results: `reason: the budget <X> is above the limit 1.00`.
    - `--stand-in` is not given together with the directory of results `evals/diagnostics`: `reason: a depth check with stand-ins is not written to evals/diagnostics`.
    - `--data-dir` is not given together with `evals/diagnostics`: `reason: a depth check on other data than the pinned dataset is not written to evals/diagnostics`.

    `<X>` is the budget as it was typed. When `--stand-in` and `--data-dir` are both given together with `evals/diagnostics`, the one line is that of the stand-ins. `evals/diagnostics` is the directory of results of the study when `--out-dir` is absent or names that directory by any path that, read from the root of the repository with symbolic links followed, leads to it, by the rule of spec 3's step 2 for `evals/runs` (spec 3, data-model.md, "The steps before a run"); step 3 uses the same rule. A directory inside `evals/diagnostics` is another directory of results.
2. The settings are present (`DATABASE_URL`; the key unless `--stand-in`).
3. The commit can be read; with the default `--out-dir`, the checkout does not differ from it.
4. The directory of results holds no result with this identifier.
5. The data directory passes the dataset check, the question set its check.
5a. With the directory of results `evals/diagnostics`, the question set has the role golden (FR-028: no held-out set is used for the choice of *N*); otherwise `reason: a depth check on the held-out set <V> is not written to evals/diagnostics`, verdict `depth check: refused`. The store is not yet reached and nothing is spent.
6. The audit gate of the index with the question set (lines `index:`, `audit outcome:`).
7. The embedding model of the build record of the index is the embedder's model.
8. The keyword side (step 10h): line `keyword side: hybrid-rrf-v1, <n> passages, configuration english`.
9. The bound of a question, 4 × the embedding bound, is covered by the budget.
10. The questions, in the order of the set: before each, what was spent plus the bound of a question is within the budget; otherwise the check stops, exit code 3, `depth check: stopped`, nothing written.

Steps 1a and 5a were added on 2026-11-30 after the code review of `f9cd878`: a result in `evals/diagnostics` is the one the owner chooses *N* from (FR-027), so it comes only from the real providers, the pinned dataset and a golden set, as a record in `evals/runs` does from the first two (spec 3, step 2), and with the budget limit of a run (FR-026).

Output of AC-010 (identifiers are illustrations):

```text
depth: 20261205T094000Z-depth
stand-ins: tests/data/stand-in
question set: harness (golden)
questions: 8
index: harness
audit outcome: passed
keyword side: hybrid-rrf-v1, 6 passages, configuration english
maximum place: 200
candidates per list: 20, 50, 100
bound of a question: …
left out: 1
  hxa-005
dense, first 5, all found: <count> of 7
by candidates, all questions: 20: dense <a>, keyword <b>, either <c>, both <d>, fused first 5 <e> of <f> gold articles; 50: …; 100: …
spent_usd: …
result: data/diagnostics/20261205T094000Z-depth
depth check: done
```

The line `by candidates, …` is printed for `all`, `single` and `multi`, each with its number of questions. No line names a generation model.

| Verdict | Exit |
|---|---|
| `depth check: done` | 0 |
| `depth check: refused`, `depth check: not carried out` | 2 |
| `depth check: stopped` | 3 |

## Commands for reading the result

No new command for runs: `run check`, `run compare`, `run report` as spec 2 fixes them. The result of a depth check is read from its three files; `depth.summary_of` recomputes its summary.
