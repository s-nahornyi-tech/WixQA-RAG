# Research: Experiment 4, a reranker over a wider set of candidates

**Feature**: `007-exp-reranker` | **Date**: 2026-11-30 | **Plan**: [plan.md](plan.md)

Each section gives a decision, its reasons and the alternatives considered. Facts about tools and services are listed at the end with their source and the day of the check; what could not be checked is listed apart, with the step that confirms it. Numbers about the baseline are read from `evals/runs/20261129T223523Z-baseline/` and `evals/indexes/wixqa-001/`; every estimate is called one.

The choice of the reranker itself is the owner's answer of 2026-11-30 (spec, Clarifications; FR-003): `cross-encoder/ms-marco-MiniLM-L6-v2` at revision `233902d25c440f23af6f7d6e94d2946bac0bee0a`, N = 50, k = 5, recipe `ce-minilm-l6-n50`. This plan does not reopen it.

## 1. The runtime that executes the model on the CPU

**Decision**: `onnxruntime` 1.32.0 with its CPU execution provider runs the file `onnx/model.onnx` of the pinned revision; the Hugging Face `tokenizers` library 0.23.3 reads `tokenizer.json` of the same revision and makes the input; `numpy` passes the arrays. No PyTorch, no `transformers`, no `sentence-transformers`.

**Rationale**:

- Size. The `onnxruntime` wheel for Python 3.14 on Linux x86-64 is 27,780,528 bytes; `tokenizers` 3,396,193 (an abi3 wheel, built for 3.10 and later); `numpy` 2.5.5 15,718,051. The `torch` 2.15.0 wheel of PyPI for the same platform is 539,172,352 bytes, and it is the build with GPU support. A CPU-only `torch` comes from the PyTorch project's own package index, which would be a second index in `pyproject.toml`; its size could not be read from the agents' workspace ("Not checked").
- The revision ships the model as an ONNX file, `onnx/model.onnx`, 91,011,230 bytes, next to `model.safetensors`, 90,870,598 bytes. The ONNX file is the full-precision graph; the other ONNX files of the revision are optimised or quantised variants per processor family (`model_qint8_avx512.onnx` and others), which give different scores on different processors and are not used.
- Nothing is lost for this recipe: the model is a BERT classifier with 6 layers, 384 hidden units, 512 positions and a single output label (`config.json` of the revision). Scoring a pair is one forward pass; neither training nor a model hub client is needed.
- The `tokenizers` library gives the exact tokenizer of the model from its `tokenizer.json`, and it can cut a pair by shortening the second text only (`enable_truncation(max_length, strategy="only_second")`), which is the input rule of the recipe (FR-003).

**Settings of the runtime, part of the recipe** (they are written into the recipe record, data-model.md):

| Setting | Value | Why |
|---|---|---|
| Execution provider | `CPUExecutionProvider` | The runner has no GPU |
| Intra-op threads | 4 | The runner of a public repository has 4 CPUs; a fixed number keeps the order of the sums inside an operation the same from run to run |
| Inter-op threads | 1, sequential execution | One operation at a time |
| Graph optimisation | the default of the runtime, `ORT_ENABLE_ALL`, recorded by name | Recorded so that a later reader knows it; changing it is a new recipe |
| Batch | One pair per forward pass, no padding | A score then depends on its pair alone, never on the other candidates of the question or on the length of the longest of them; it also lets the work stop between two pairs when the time limit passes (section 5) |
| Tokenizer | `tokenizer.json` of the revision; padding off; truncation at 512 tokens, `only_second` | The input rule of FR-003; the question is kept whole |
| Score | The single number of the output `logits`, as a 32-bit float, recorded as the JSON number of that value | Higher means more relevant; equal floats are ordered by the earlier candidate (FR-003) |

**Alternatives considered**:

- `torch` with `sentence-transformers` 6.3.0 (`CrossEncoder`): the reference implementation of the model card, but about 20 times the download of `onnxruntime` for the PyPI build, and a second package index for a CPU-only build. It would read `model.safetensors`; its scores may differ in the last digits from those of the ONNX file. Rejected for size; nothing in this recipe needs it.
- `transformers` 5.24.1 with `torch`: the same weight of `torch`, plus 13,556,588 bytes.
- `fastembed` 0.9.1, which wraps `onnxruntime` and offers rerankers: it downloads its own copy of a model by its own naming, not pinned to a revision of this repository, and it would hide the settings above. Rejected for reproducibility.
- A quantised ONNX file: faster, but its scores depend on the processor's instruction set, and the runner's processor is not fixed.

## 2. How the dependency is added without making the other commands heavier

**Decision**: an optional dependency of the package, `[project.optional-dependencies] rerank = ["onnxruntime>=1.32,<1.33", "tokenizers>=0.23.3,<0.24", "numpy>=2.5,<3"]` in `pyproject.toml`, locked in `uv.lock` by `uv lock`. Every command installs with `uv sync --locked` as today, which leaves the extra out; the job that makes a run with a recipe and the job of the timing check install with `uv sync --locked --extra rerank`. The modules that need the runtime import it only when a recipe that is not a stand-in is made ready, so `run make` without a recipe, `run check`, `run report`, `run compare` and every test with stand-ins run without the extra.

**Rationale**: `uv` installs extras only when they are named; the lock file still pins their versions, so the run is repeatable from the commit. `numpy` is listed because the code imports it, though `onnxruntime` requires it too. The runtime's own requirements (`flatbuffers`, `packaging`, `protobuf`) and those of `tokenizers` (`huggingface-hub` and the packages it requires) come into the lock as well; nothing of this feature uses `huggingface-hub`.

When the extra is not installed and a run names a real recipe, `run make` ends as not carried out at step 10b with `the runtime of the reranker is not installed: uv sync --extra rerank` (data-model.md, "Step 10b").

**Alternatives considered**: a required dependency: every job and every agent's workspace would install about 47 MB more for one experiment. A dependency group (`[dependency-groups]`): groups are for development tools and are not part of the package's metadata; an extra says that the package itself can use the runtime.

## 3. Where the model files come from, and their digests

**Decision**:

- The files are fetched on the runner, in the job that uses them, from `https://huggingface.co/cross-encoder/ms-marco-MiniLM-L6-v2/resolve/233902d25c440f23af6f7d6e94d2946bac0bee0a/<path>`, for the two paths `onnx/model.onnx` and `tokenizer.json`, into `data/models/ce-minilm-l6-n50/` (outside version control, as every file under `data/`). A new command, `rerank fetch`, does it with the standard library of Python and checks each file's size and SHA-256 against the recipe record before it keeps it (contracts/cli.md).
- **Not cached between runs.** About 91.7 MB are fetched for each job that needs them: twice for this feature (the timing check and the paid run). Every fetch is checked against the recorded digests, so a cache would add a moving part without making the files more certain.
- **The digests.** The agents' workspaces cannot reach `huggingface.co` (the proxy refuses it). So the first step on GitHub Actions is free and needs no code of the package: a job started by the label `rerank:digests` downloads the two files at the revision with `curl`, prints the bytes and the SHA-256 of each, reads the Hugging Face API for the same revision (`/api/models/<repository>/revision/<revision>?blobs=true`), and prints, for `onnx/model.onnx`, the SHA-256 that the API gives for its stored object, and for `tokenizer.json`, which is stored without such an object, the git blob identifier of the API next to the one computed with `git hash-object` from the download. Task T005 runs it, and task T006 writes the bytes and the SHA-256 of both files into `evals/rerankers/ce-minilm-l6-n50.json` after confirming that both comparisons agree; if one does not, the work stops and the owner is told.

**Rationale**: The spec fixes the revision and requires the digests to be taken from a download before any run (FR-003, FR-016). Two independent statements of the same content, the download and the API, make an error of either visible. Fetching on the runner keeps the files out of the repository and out of the record; the record names the revision and the digests, which is enough to repeat the run.

**Alternatives considered**:

- `huggingface_hub.hf_hub_download(..., revision=...)`: it caches under the home directory and follows its own layout; the standard library does the same work in a few lines, with the check in the same place.
- A cache of the GitHub runner (`actions/cache`): rejected above.
- A copy of the files as an asset of a GitHub release, as the dump of `wixqa-001` is kept: it would protect the run against the files disappearing from Hugging Face. Not part of this feature; listed under Risks in plan.md. The licence of the model, Apache 2.0, allows it.
- Committing the files: 91 MB in version control.

## 4. Where the recipe is written

**Decision**: one file per recipe, `evals/rerankers/<name>.json`, read by the code; the name in `reranking.enabled` of a config is the name of such a file. With `--stand-in`, the recipes are those of the stand-in file `tests/data/stand-in/rerank.json` and no others; without it, those of `evals/rerankers/` and no others. The run copies the whole recipe into `run.json` as `reranking_recipe`, with the installed versions of the runtime as `reranking_runtime`.

**Rationale**: The constitution wants a config that repeats the run; the record then holds the recipe itself, not only its name, and a reader finds the model, the revision and the digests in the run record (FR-002). A recipe file is reviewed like a config file. Keeping stand-in recipes and real ones apart means that a test can never fetch a model and a paid run can never use a stand-in.

A recipe file is never changed once a run has used it (FR-002). The check of a run record compares the recorded `reranking_recipe` with nothing outside the record, so a changed file would not make an old record fail; the rule is kept by review, and the test of AC-009 compares the file with the recipe recorded in the experiment run.

**Alternatives considered**: recipes as a table in the code: the digests of a model would change with a code change, and a reader would have to read code to find them. Recipe fields in the config: each field is a parameter (spec 2), so the experiment would change five parameters.

## 5. What a question does with a recipe, and the time limit

**Decision**: In `pipeline._answer`, after the search, which now asks for N passages when the config names a recipe and k otherwise, a new step "the reranking of the candidates" scores the candidates one by one, in the order of the retrieved list. Before each pair it calls `partial._go_on()`, so an abandoned question stops within one pair, and it compares the time left: when none is left, the question ends as `timeout`, with its retrieved list and without a generation list (FR-010). A failure of the runtime for one pair ends the question as `error` with the reason `the reranking of the candidates failed (<type of the error>)` (FR-011). Then the candidates are put in order (score descending, earlier candidate first on equal scores), the first k become the passages of the request, and generation goes on as in the baseline. The reranker is not a model call: `model_calls`, the limit of 4 calls and the bound of a question are those of the baseline (FR-011 to FR-013).

**Rationale**: The question runs in a thread that `making._ask` waits for until the time limit, and then abandons. A thread that went on scoring after it was abandoned would take the CPUs from the next question and lengthen its latency; checking between pairs bounds that to one pair, about 0.04 to 0.12 seconds by the estimate of section 7.

**Alternatives considered**: all 50 pairs in one batch: faster on the CPU, but the score of a pair would depend on the padding to the longest pair of the batch, and an abandoned question would go on for its whole batch. A fallback to the order of the search when the reranker fails: excluded by the spec (edge cases).

## 6. The record of a run with a recipe, and its check

**Decision** (fields in data-model.md and contracts/records.md):

- Each item of `retrieved` gains `score`; the entry gains `reranked`, one object per passage of the generation list: `article_id`, `passage_no`, `score`, `retrieved_position` (counted from 1). An entry of a run without a recipe has neither, so its bytes are those of today (FR-007, FR-008).
- `run.json` gains `reranking_recipe` and `reranking_runtime` for a run with a recipe, and nothing for a run without.
- The check of a run record gains difference 21: for a run whose `config.reranking.enabled` is a text, `run.json` has a `reranking_recipe` of that name; every retrieved list has at most N items; every entry with a generation list has a score for each retrieved item and a `reranked` list; and the generation list is the article ids of the first k of the order restored from the scores, with `reranked` naming those passages. The difference names the question.

**Rationale**: The record format of spec 2 already keeps the two lists apart, places no rule on their lengths, and its summary computes the numbers of both (spec 2, data-model.md, rules 1 and 2 and "Summary"); only the evidence of the order is new. A check that restores the order from the record makes FR-009 something a reader can recompute, as every number of a summary is.

## 7. Estimates of cost and time

This section is an estimate, not a measurement.

**Cost.** The reranker costs nothing. The embedding of the questions is that of the baseline, 3,596 tokens, 0.0000719 US dollar. Generation receives five passages, as in the baseline, but not always the same five; the baseline's generation requests had 286,543 input tokens and 16,232 output tokens, 0.0367703 US dollar. If the reranked passages are as long on average as those of the baseline, the run costs about 0.037 US dollar, about 0.00018 per question. The index's passages average 252.8 tokens; even if every request held five passages 50 % longer than the baseline's, input would rise by about 126,000 tokens (200 × 5 × 126.4), about 0.013 US dollar. The bound of a question is that of the baseline run, 0.00527526 US dollar, because the config, the index and the question set give the same longest passage, url and question, and k is 5.

**Time per question.** A pair has about 280 tokens: about 18 for the question (3,596 tokens for 200 questions), 252.8 for an average passage, and the special tokens. The model has about 10.6 million parameters outside its embedding tables (6 layers × (4 × 384² + 2 × 384 × 1,536)); a forward pass costs about 2 × 10.6 million × 280 ≈ 5.9 GFLOP, so 50 pairs cost about 0.3 TFLOP. At an assumed 50 to 150 GFLOP per second on the 4 CPUs of the runner, that is 2 to 6 seconds per question, and 7 to 20 more minutes for the run of 200 questions, which then lasts about 12 to 25 minutes; the job's limit is 240 minutes. A pair cut at 512 tokens costs about twice an average pair; the timing check (section 8) measures exactly that worst case.

**The record.** Each candidate adds about 230 bytes to `results.jsonl` (an article id has 64 characters); 45 more candidates for 200 questions add about 2.1 MB to the baseline's 1,888,188 bytes: about 4 MB.

## 8. The free timing check on the runner

**Decision**: A new command, `rerank check --config FILE --set V`, makes the reranker of the config ready (the runtime installed, the files matched), reads the longest question of the question set from the dataset, reads from the index the N passages with the most bytes (ties by article id, then passage number), scores the N pairs one by one twice, and prints the time of each round, whether the two rounds gave equal scores, and, when a round took more than half the time limit of the config, `above half the time limit: yes` (FR-019; AC-007; contracts/cli.md). It calls no provider and needs no key. On GitHub Actions it is started by the label `rerank:check` on the pull request, set by a person or an agent that can set labels; the job fetches the dataset, restores `wixqa-001` from its snapshot, fetches the model files and runs the command with `OPENAI_API_KEY` absent (contracts/workflow.md). It records nothing in the repository; its outcome is written into section 6 of `experiment.md` with the identifier of the workflow run (task T044).

**Rationale**: The longest passages are cut at 512 tokens, so their pairs are the most expensive a question can have; one round of 50 of them bounds the reranking time of any question from above. Two rounds show whether the scores repeat on the same machine.

**Alternatives considered**: timing on the real questions: needs their vectors, so a paid embedding call, and the search; the worst case says more about the limit. A timing in an agent's workspace: another machine, and no model files there.

## 9. The workflow: one run, by the mechanism of spec 004

**Decision**: The paid run is made by the label `run:exp-rerank-n50` and the entry of `specs/007-exp-reranker/runs.json`, by the job that spec 004 adds (spec 004, contracts/workflow.md). The job gains two things, both derived from the config it is about to run and from nothing else: when `reranking.enabled` of the config is a text, it installs with `--extra rerank` and runs `rerank fetch --recipe <that text>` before the step that makes the run, with no key in that step. `run:baseline` and a run without a recipe stay byte for byte what they are. Two free labels are added: `rerank:digests` (section 3) and `rerank:check` (section 8).

**Rationale**: `runs.json` of spec 004 allows no other field (spec 004, data-model.md), and a config already says whether it reranks; reading it keeps the request in one place. The free jobs never receive the key.

**Alternatives considered**: a field `extras` in `runs.json`: a change of spec 004's contract for a fact the config states already. Installing the extra in every run job: `run:baseline` would install more than it does today.

## 10. Tests and markers

**Decision**: One acceptance test per check, `tests/acceptance/test_s7_ac_NNN_<words>.py`, except AC-005, which is the selection itself (as AC-007 of spec 004), and AC-007 and AC-008, which are commands of workflow steps, made once. The tests of AC-009 and AC-010 carry the marker `experiment` of spec 004 and are left out by `checks` and the scopes until the record and section 7 are on the branch. The unit tests of the real runtime (that `onnxruntime` and `tokenizers` give the input and the score as the recipe says) need the model files and the extra: they carry a new marker `reranker`, run in the job of `rerank:check` after the command, and are skipped where the extra or the files are absent. The command of AC-005 does not leave the marker out, so without the skip it would fail in every workspace; the job sets `WIXQA_RERANKER_REQUIRED=1`, under which an absence fails them instead, so the job cannot pass without running them.

| Checks | Needs | Marker | Runs in |
|---|---|---|---|
| AC-001 to AC-004 | PostgreSQL | `store` | `checks`, `acceptance`, a workspace with a PostgreSQL |
| AC-005 | Everything of the selection | none (no test runs the selection) | `acceptance`, scope `example` |
| AC-006 | The checkout | none | Everywhere |
| AC-007 | The runner, the index, the dataset, the model files | none: a step of the workflow | `acceptance`, label `rerank:check` |
| AC-008 | The key, the dataset, the snapshot, the model files | none: a step of the workflow | `acceptance`, label `run:exp-rerank-n50` |
| AC-009, AC-010 | The recorded run and `experiment.md` | `experiment` | Everywhere, once they are on the branch |
| Runtime unit tests | The model files, the extra | `reranker` | `acceptance`, label `rerank:check`; skipped elsewhere |

## 11. Points of the spec that this plan reads

- **A real recipe with `--stand-in`.** The spec says only that a stand-in recipe is used with `--stand-in`. The plan reads the converse as well: with `--stand-in` only stand-in recipes are known, so a real recipe name is refused as naming no recipe. A test can therefore never fetch a model.
- **The question's text for the stand-in reranker.** The spec gives the stand-in scores by question identifier; the stand-in, like the stand-in generator, receives the text of the question, so `rerank.json` names each question by its text, which the example data maps one to one to its identifier.
- **"At most N" in the check.** An index with fewer than N passages gives a shorter list (spec, edge cases); the check cannot know the index's size, so it requires at most N items, and AC-009 requires exactly 50 for the experiment run.
- **The changes of FR-005 in the texts of specs 3 and 004** are made by the spec agent after this branch is rebased onto `main` with spec 004 in it (task T003), so that they are made on the merged texts.

## Facts checked on 2026-11-30

| Fact | Source |
|---|---|
| The revision `233902d25c440f23af6f7d6e94d2946bac0bee0a` of `cross-encoder/ms-marco-MiniLM-L6-v2`; 22,714,113 parameters; Apache 2.0; files `onnx/model.onnx` (91,011,230 bytes), `model.safetensors` (90,870,598 bytes), `tokenizer.json` (711,396 bytes), and the quantised ONNX variants | `https://huggingface.co/api/models/cross-encoder/ms-marco-MiniLM-L6-v2` and `.../revision/233902d25c440f23af6f7d6e94d2946bac0bee0a?blobs=true` |
| The model: `BertForSequenceClassification`, 6 hidden layers, hidden size 384, intermediate size 1,536, 512 positions, one label | `https://huggingface.co/cross-encoder/ms-marco-MiniLM-L6-v2/raw/233902d25c440f23af6f7d6e94d2946bac0bee0a/config.json` |
| `tokenizers`: `Tokenizer.from_file`, `encode(sequence, pair)`, `enable_truncation(max_length, stride, strategy)` with `only_second`, `no_padding()` | `https://huggingface.co/docs/tokenizers/api/tokenizer` |
| Wheels for Python 3.14, Linux x86-64: `onnxruntime` 1.32.0 (27,780,528 bytes; requires `flatbuffers`, `numpy>=1.21.6`, `packaging`, `protobuf>=4.25.8`); `tokenizers` 0.23.3 abi3 (3,396,193 bytes; requires `huggingface-hub`); `numpy` 2.5.5 (15,718,051 bytes); `torch` 2.15.0 (539,172,352 bytes); `transformers` 5.24.1 (13,556,588 bytes); `sentence-transformers` 6.3.0; `fastembed` 0.9.1 | `https://pypi.org/pypi/<name>/json` for each |
| The runner of a public repository: 4 CPUs, 16 GB of memory, 14 GB of storage; this repository is public | `https://docs.github.com/en/actions/reference/runners/github-hosted-runners`; `gh api repos/<owner>/<repo>` |
| The paid-run job of the workflow runs on `ubuntu-24.04` with a limit of 240 minutes, and installs with `uv sync --locked` | `.github/workflows/acceptance.yml` |
| `data/` is outside version control | `.gitignore` |
| The question runs in a thread awaited for the time limit; `Partial._go_on` raises when the question was abandoned | `src/wixqa_rag/making.py`, `_ask`; `src/wixqa_rag/pipeline.py` |
| `reranking.enabled` is accepted only as `false` today | `src/wixqa_rag/pipelineconfig.py` |

## Not checked here, and what confirms it

| Point | Confirmed by |
|---|---|
| The SHA-256 of `onnx/model.onnx` and `tokenizer.json` at the revision | Done in T005: workflow run 46366349832 on commit `282f6ec` printed the revision `233902d25c440f23af6f7d6e94d2946bac0bee0a`, `onnx/model.onnx` 91,011,230 bytes, SHA-256 `5d3e70fd0c9ff14b9b5169a51e957b7a9c74897afd0a35ce4bd318150c1d4d4a`, `tokenizer.json` 711,396 bytes, SHA-256 `d241a60d5e8f04cc1b2b3e9ef7a4921b27bf526d9f6050ab90f9267a1f9e5c66`, and agreement with the Hugging Face API for both; T006 writes them into the recipe file |
| The names of the inputs and the output of `onnx/model.onnx` (expected `input_ids`, `attention_mask`, `token_type_ids`; `logits`) | The runtime unit tests in the job of `rerank:check` (T043) |
| The time of 50 pairs on the runner, and whether two rounds give equal scores | AC-007 (T043) |
| Whether `onnxruntime` gives the same scores on two runners with different processors | Not measured by this feature |
| The size of a CPU-only `torch` build | Not needed: `torch` is not used |
| The documentation of `onnxruntime`'s session options | The page did not open in the planning workspace; the settings are confirmed by the runtime unit tests, which read them back from the session |
