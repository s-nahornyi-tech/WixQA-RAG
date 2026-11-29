# Contract: files

**Feature**: `005-exp-title-in-passage` | **Date**: 2026-11-30 | **Plan**: [../plan.md](../plan.md)

## `evals/indexes/wixqa-002/build.json`

Spec 1's build record, with no field added. The fields fixed in advance:

```json
{
  "index": "wixqa-002",
  "dataset": {"name": "Wix/WixQA", "revision": "d662dc42479c14e202eccd832f8c4b66a035c4cc", "corpus_sha256": "46b852c60b85fb1828e7c6118bb56ba796eba99120a6b69c6b984c06e1c5e1fe"},
  "embedding": {"provider": "openai", "model_requested": "text-embedding-3-small", "model_reported": "text-embedding-3-small", "dimensions": 1536},
  "splitting": {"rule": "title-line-pack-v1", "max_chars": 2000},
  "articles": 6221,
  "passages": 11656,
  "articles_without_passages": [],
  "price_usd_per_million_tokens": 0.02,
  "uncommitted_changes": false
}
```

`tokens_embedded`, `cost_usd`, `started_at` and `commit` are those of the build. `model_reported` is what the provider reports; FR-007 requires it to equal that of `wixqa-001`.

## `evals/indexes/wixqa-002/audit.json` and `snapshot.json`

Written by the workflow as for `wixqa-001`: the audit against every question of the question parts (`outcome` `passed`, `articles_in_index` 6221); the snapshot record with `index` `wixqa-002`, `file` `wixqa-002.dump`, `format` `pg_dump custom format, schema idx_wixqa_002`, `release_tag` `index-wixqa-002`.

## `evals/configs/exp-title.json`

`evals/configs/baseline-001.json` with two values changed and nothing else:

```diff
-  "name": "baseline-001",
-  "index": "wixqa-001",
+  "name": "exp-title",
+  "index": "wixqa-002",
```

## `run.json` of the experiment run

As specs 2, 3 and 004 fix it; `pipeline_config` `exp-title`, `config.index` `wixqa-002`, and:

```json
"experiment": {
  "baseline": "20261129T223523Z-baseline",
  "parameter": "index",
  "baseline_value": "wixqa-001",
  "value": "wixqa-002"
}
```

## `specs/005-exp-title-in-passage/runs.json`

```json
{
  "runs": [
    {"name": "exp-title", "config": "exp-title", "baseline": true}
  ]
}
```

## `experiment.md`, the lines that the checks read

``- Experiment run: `<run id>` `` and ``- Repeat run (spec 004): `<run id>` ``; data-model.md, "The lines of `experiment.md` that the checks read".
