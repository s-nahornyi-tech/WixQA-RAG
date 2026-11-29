# Contract: records

**Feature**: `003-end-to-end-skeleton` | **Date**: 2026-11-29 | **Plan**: [../plan.md](../plan.md)

The files that `run make` reads and writes: the pipeline config, the two files of a stand-in directory, and the three files of a run record as this feature fills them. The run record is the one of spec 2's [contracts/records.md](../../002-evaluation-harness/contracts/records.md); this file gives the keys that spec 2 left to this feature and the fields that this feature adds. The rules behind the fields are in [../data-model.md](../data-model.md).

Every file is UTF-8 text. A text in angle brackets stands for the value it describes. The values in the examples are illustrations or values that the spec fixes, not results. A later spec may add fields; it does not rename or remove one without amending this contract.

## Pipeline config

`evals/configs/<name>.json` for a config of the study, `tests/data/configs/<name>.json` for an example. One JSON document, written with an indentation of two spaces and a line feed at the end. Read by `run make --config`; never written by a command.

`evals/configs/baseline-001.json`:

```json
{
  "name": "baseline-001",
  "index": "wixqa-001",
  "models": {
    "embedding": "text-embedding-3-small",
    "generation": "gpt-6-luna"
  },
  "prompts": {
    "instructions": "You answer questions from users of Wix, a website builder. Use only the help-center passages given in the message. When the answer is a procedure, give the steps in order. Do not add anything that the passages do not say. If the passages do not contain what is needed to answer the question, reply with exactly this sentence and nothing else: I don't know.",
    "layout": "passages-question-v1",
    "no_answer": "I don't know."
  },
  "retrieval": {
    "similarity": "cosine",
    "search": "exact",
    "top_k": 5
  },
  "reranking": {
    "enabled": false
  },
  "context": {
    "passages": "all-retrieved",
    "passage_text": "whole"
  },
  "generation": {
    "reasoning_effort": "none",
    "max_output_tokens": 1000,
    "temperature": null,
    "prompt_cache": "off",
    "service_tier": "default"
  },
  "limits": {
    "timeout_seconds": 60,
    "max_calls": 4,
    "retry_wait_seconds": 2
  },
  "seeds": {},
  "concurrency": 1,
  "prices": [
    {
      "model": "text-embedding-3-small",
      "usd_per_million_input_tokens": 0.02,
      "usd_per_million_output_tokens": 0.0
    },
    {
      "model": "gpt-6-luna",
      "usd_per_million_input_tokens": 0.1,
      "usd_per_million_output_tokens": 0.5
    }
  ]
}
```

The two prices are those of research.md, section 3, read on 2026-11-29; the row "Not checked" there says what a person confirms before the first paid call. The fields, their types and their rules are in data-model.md, "Pipeline config".

## Stand-in directory

Two files, read by `run make --stand-in` and `index build --stand-in`; never written by a command. Their fields are in data-model.md, "Stand-in directory".

`embedding.json`, shortened:

```json
{
  "model": "stand-in-embedding",
  "dimensions": 6,
  "price_usd_per_million_tokens": 1.0,
  "texts": [
    {
      "text": "<the passage of hx-001>",
      "vector": [1, 0, 0, 0, 0, 0],
      "tokens": 50
    },
    {
      "text": "How do I connect a domain that I already own to my site?",
      "vector": [3, 2, 1, 0, 0, 0],
      "tokens": 10
    },
    {
      "text": "Can I move my domain from this account to the account of a colleague?",
      "fails": "for good"
    }
  ]
}
```

`generation.json`, shortened:

```json
{
  "model": "stand-in-generation",
  "questions": [
    {
      "question": "How do I connect a domain that I already own to my site?",
      "text": "Open Settings > Domains, select Connect a domain, enter the domain name, and enter the two name servers that are shown at the company where you bought the domain.",
      "input_tokens": 1000,
      "output_tokens": 100
    },
    {
      "question": "The certificate of my domain has been pending since yesterday. Would moving the domain to my other account help?",
      "text": "Turn Secure connection off, wait 5 minutes, and turn it on again.",
      "input_tokens": 500,
      "output_tokens": 50,
      "delay_seconds": 10
    },
    {
      "question": "How do I cancel my plan, and do I get my money back?",
      "fails": "temporarily"
    }
  ]
}
```

## Run record

### `run.json`

The five fields of spec 2 and eight more, after `uncommitted_changes` and before `config`. The record of the run of AC-002, shortened where `…` stands:

```json
{
  "run_id": "20261201T093000Z-harness",
  "started_at": "2026-12-01T09:30:00Z",
  "commit": "<the commit of the code>",
  "uncommitted_changes": false,
  "pipeline_config": "harness",
  "stand_ins": true,
  "budget_usd": 1.0,
  "spent_usd": "<a number>",
  "bound_of_a_question_usd": "<a number>",
  "calls_at_bound": 5,
  "calls_above_bound": 0,
  "replies_off_price": 0,
  "config": {
    "dataset": {
      "name": "harness",
      "revision": null
    },
    "question_set": {
      "version": "harness",
      "role": "golden",
      "fingerprint": "<the SHA-256 of tests/data/sets/harness.json>"
    },
    "index": "harness",
    "models": {
      "embedding": "stand-in-embedding",
      "generation": "stand-in-generation"
    },
    "prompts": {"instructions": "…", "layout": "passages-question-v1", "no_answer": "I don't know."},
    "retrieval": {"similarity": "cosine", "search": "exact", "top_k": 3},
    "reranking": {"enabled": false},
    "context": {"passages": "all-retrieved", "passage_text": "whole"},
    "generation": {"reasoning_effort": "none", "max_output_tokens": 300, "temperature": null, "prompt_cache": "off", "service_tier": "default"},
    "limits": {"timeout_seconds": 2, "max_calls": 4, "retry_wait_seconds": 0.1},
    "seeds": {},
    "concurrency": 1,
    "prices": [
      {"model": "stand-in-embedding", "usd_per_million_input_tokens": 1.0, "usd_per_million_output_tokens": 0.0},
      {"model": "stand-in-generation", "usd_per_million_input_tokens": 1.0, "usd_per_million_output_tokens": 2.0}
    ],
    "experiment": null
  }
}
```

| Field | Type | Meaning |
|---|---|---|
| `pipeline_config` | string | The `name` of the pipeline config that the run was made with |
| `stand_ins` | boolean | `true` for a run with stand-ins |
| `budget_usd` | number | The budget of the run |
| `spent_usd` | number | What the run spent: the cost of the reported tokens plus the bound of every call without token counts |
| `bound_of_a_question_usd` | number | The bound of a question |
| `calls_at_bound` | integer | Model calls that ended without token counts |
| `calls_above_bound` | integer | Model calls whose reported cost is above their bound |
| `replies_off_price` | integer | Replies with another service tier than the config's, or with cached or cache-write tokens |
| `config.*` | | The fields of the pipeline config without `name`, in the order of the example, between `question_set` and `experiment`; `dataset` from the manifest of the data directory; `question_set` from the record of the set; `experiment` is `null` |

The file is written with `json.dumps(document, indent=2, ensure_ascii=False)` and a line feed at the end; the example above is condensed for reading.

### `results.jsonl`

One line per question, in the order of the set (FR-023). The ten fields of spec 2 in their order, then the seven of this feature. The entry of `hxa-001` of the run of AC-002, on several lines for reading:

```json
{
  "question_id": "hxa-001",
  "status": "answered",
  "retrieved_list": ["hx-001", "hx-002", "hx-003"],
  "generation_list": ["hx-001", "hx-002", "hx-003"],
  "context": "Passages:\n\n[1] https://help.example.com/articles/hx-001\n<the passage of hx-001>\n\n[2] https://help.example.com/articles/hx-002\n<the passage of hx-002>\n\n[3] https://help.example.com/articles/hx-003\n<the passage of hx-003>",
  "answer": "Open Settings > Domains, select Connect a domain, enter the domain name, and enter the two name servers that are shown at the company where you bought the domain.",
  "answer_sha256": "<the SHA-256 of the UTF-8 bytes of the answer>",
  "tokens": [
    {"model": "stand-in-embedding", "input_tokens": 10, "output_tokens": 0},
    {"model": "stand-in-generation", "input_tokens": 1000, "output_tokens": 100}
  ],
  "cost_usd": 0.00121,
  "latency_seconds": "<a number>",
  "retrieved": [
    {"article_id": "hx-001", "passage_no": 0, "similarity": 0.8017837257372732},
    {"article_id": "hx-002", "passage_no": 0, "similarity": 0.5345224838248488},
    {"article_id": "hx-003", "passage_no": 0, "similarity": 0.2672612419124244}
  ],
  "sources": [
    {"article_id": "hx-001", "url": "https://help.example.com/articles/hx-001"},
    {"article_id": "hx-002", "url": "https://help.example.com/articles/hx-002"},
    {"article_id": "hx-003", "url": "https://help.example.com/articles/hx-003"}
  ],
  "model_reported": "stand-in-generation",
  "answer_cut_off": false,
  "model_calls": 2,
  "reason": null,
  "generation_usage": {"service_tier": "default", "cached_tokens": 0, "cache_write_tokens": 0, "reasoning_tokens": 0}
}
```

The similarities of the example are 3, 2 and 1 divided by √14, as the store returns them; a test compares them with a tolerance, because they pass through the store's arithmetic.

The entry of `hxb-001`, whose time limit passed while the generation model was working:

```json
{
  "question_id": "hxb-001",
  "status": "timeout",
  "retrieved_list": ["hx-004", "hx-005", "hx-001"],
  "generation_list": ["hx-004", "hx-005", "hx-001"],
  "context": "<the context of the three passages>",
  "answer": null,
  "answer_sha256": null,
  "tokens": [{"model": "stand-in-embedding", "input_tokens": 10, "output_tokens": 0}],
  "cost_usd": 0.00001,
  "latency_seconds": "<a number of at least 2 and below 10>",
  "retrieved": ["<three objects>"],
  "sources": null,
  "model_reported": null,
  "answer_cut_off": null,
  "model_calls": 2,
  "reason": "the time limit of 2 seconds passed during the call to the generation model",
  "generation_usage": null
}
```

The entry of a question that was not asked:

```json
{
  "question_id": "hxa-004",
  "status": "not_asked",
  "retrieved_list": null,
  "generation_list": null,
  "context": null,
  "answer": null,
  "answer_sha256": null,
  "tokens": [],
  "cost_usd": 0.0,
  "latency_seconds": null,
  "retrieved": null,
  "sources": null,
  "model_reported": null,
  "answer_cut_off": null,
  "model_calls": 0,
  "reason": null,
  "generation_usage": null
}
```

| Field | Type | Meaning |
|---|---|---|
| `retrieved[]` | list of objects, or `null` | `article_id` (string), `passage_no` (integer, from 0) and `similarity` (number) of each retrieved passage, in the order of `retrieved_list` |
| `sources[]` | list of objects, or `null` | `article_id` and `url`; for `answered` only |
| `model_reported` | string or `null` | The model name in the reply of the generation model |
| `answer_cut_off` | boolean or `null` | Whether the reply was cut off at the limit on output tokens |
| `model_calls` | integer | The model calls made for the question; 0 for `not_asked` |
| `reason` | string or `null` | For `error`, `timeout` and `call_limit`; one line; never the text of a library's error as it stands, and never a value of a setting |
| `generation_usage` | object or `null` | `service_tier` (string), `cached_tokens`, `cache_write_tokens`, `reasoning_tokens` (integers), as the reply reported them |

The wording of a `reason` is not fixed: it is one line that is not empty, and the reason in the entry of `hxb-001` above is one possible wording.

Which field is set for which status: data-model.md, "An entry of `results.jsonl`".

### `summary.json`

Exactly the document of spec 2's `runs.summary_document`, written as spec 2's contract says. This feature adds no field to it. For an incomplete run the status objects have the sixth key `not_asked`, by the change that this feature makes to spec 2's contract.

## Rejected record

`data/rejected-runs/<run id>/`, outside version control: the three files of a record that did not pass the run check, as they were written, and a file `differences.txt` with the lines of the check. No command reads it.

## Record of the baseline

Added on 2026-11-29 (spec.md, FR-026 and AC-034, as corrected on that day). One line of `PROJECT.md`, an item of the list under `### Decided`:

```text
- Baseline run: `<run id>`, accepted by the owner on <YYYY-MM-DD>.
```

With a run identifier and a day it reads, for example, ``- Baseline run: `20261201T093000Z-baseline`, accepted by the owner on 2026-12-01.``; the identifier and the day of this example are an illustration, and no run exists. At most one line of `PROJECT.md` starts with `- Baseline run: `, and none before the owner has accepted a run. The rules are in [../data-model.md](../data-model.md), "The record of the baseline in `PROJECT.md`". No command of the package reads or writes the line; AC-034 reads it with `sed`.
