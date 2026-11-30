# Contract: the workflow

**Feature**: `007-exp-reranker` | **Date**: 2026-11-30 | **Plan**: [../plan.md](../plan.md)

Changes to `.github/workflows/acceptance.yml`, on top of spec 004's `contracts/workflow.md`, which stays in force. The DevOps agent builds them; research.md, sections 3, 8 and 9, gives the reasons.

## Labels

| Label | What it does | Key | Records |
|---|---|---|---|
| `run:exp-rerank-n50` | The paid run of the entry `exp-rerank-n50` of `specs/007-exp-reranker/runs.json`, by spec 004's job | Only in the step that makes the run | The run record, as spec 004 |
| `rerank:digests` | Free. Downloads `onnx/model.onnx` and `tokenizer.json` at revision `233902d25c440f23af6f7d6e94d2946bac0bee0a` with `curl`; prints for each the bytes, the SHA-256 (`sha256sum`) and the git blob id (`git hash-object`); fetches `https://huggingface.co/api/models/cross-encoder/ms-marco-MiniLM-L6-v2/revision/233902d25c440f23af6f7d6e94d2946bac0bee0a?blobs=true` and prints, for each of the two paths, its `size`, its `blobId` and its `lfs.sha256` when present, and whether they agree with the download. Needs no code of the package | Never | Nothing |
| `rerank:check` | Free. Fetches the dataset and restores `wixqa-001` as the paid-run job does; installs with `uv sync --locked --extra rerank`; runs `rerank fetch --recipe ce-minilm-l6-n50`, then `env -u OPENAI_API_KEY python -m wixqa_rag rerank check --config evals/configs/exp-rerank-n50.json --set golden-001` (AC-007), then the tests marked `reranker` with `WIXQA_RERANKER_REQUIRED=1` | Never | Nothing; the output is in the job log |

Each label is removed when its job has ended, as the existing labels are.

## The paid-run job of spec 004, for a config with a recipe

After the step that reads the request and before anything is installed, a step reads `reranking.enabled` of `evals/configs/<config>.json` and sets one output, the recipe name or nothing. When it is set:

1. the install step runs `uv sync --locked --extra rerank` instead of `uv sync --locked`;
2. a step `rerank fetch --recipe <name>` runs after the install and before the step that makes the run, with no key in its environment; its failure ends the job before the run;
3. the step that makes the run is unchanged and types the command of spec 004.

When it is not set, every step is what spec 004 makes it; for `run:baseline` the job is byte for byte today's.

## What stays as it is

For every label: never for `main` or a pull request from another repository; the key only where spec 004 gives it; the clean checkout before a run (the model files are under `data/`, outside version control, so they do not make the checkout differ); the search of every file for the key before anything is published or saved; the exit codes; the one recording commit; the job's limit of 240 minutes; the concurrency group of the branch.

## The marker `reranker`

`pyproject.toml` adds `reranker: needs the runtime of the reranker and the model files of a recipe; runs only in the job of rerank:check`. `checks.yml` and the scopes `example` and `full` add `and not reranker` to their selection, and keep it.
