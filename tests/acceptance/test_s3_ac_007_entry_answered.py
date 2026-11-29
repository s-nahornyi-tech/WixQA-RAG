"""Acceptance test of check AC-007 (specs/003-end-to-end-skeleton/spec.md, "Acceptance
Checks").

    env -u OPENAI_API_KEY python -m wixqa_rag index build --data-dir tests/data/harness
      --index harness --stand-in tests/data/stand-in
    && env -u OPENAI_API_KEY python -m wixqa_rag run make --config
      tests/data/configs/harness.json --data-dir tests/data/harness --sets-dir tests/data/sets
      --set harness --stand-in tests/data/stand-in --runs-dir data/runs --name harness

(one line: the command of AC-002)

→ in `results.jsonl` of the run, the entry of `hxa-001` has the status `answered`; both lists
are `hx-001`, `hx-002`, `hx-003`; the context starts with `Passages:` and holds the urls and
the full texts of the three passages in that order, numbered `[1]` to `[3]`; the answer is the
text prescribed for `hxa-001`, and its hash is the SHA-256 of that text; the sources are the
three articles in that order, each with its id and its url; the token counts are 10 input
tokens for `stand-in-embedding` and 1000 input and 100 output tokens for
`stand-in-generation`; the cost is 0.00121; the number of model calls is 2.

Covers US1, FR-004, FR-005, FR-006 and FR-010.

The context is compared byte for byte with the layout `passages-question-v1` (FR-005;
data-model.md, "The layout"), put together here by hand from the corpus file of
`tests/data/harness`: the line `Passages:`, an empty line, and for each passage the line
`[i] <url>` followed by its text, with an empty line between two passages and no line feed at
the end. The cost is 10 + 1000 input tokens at 1.00 US dollar per million and 100 output
tokens at 2.00 per million.

The second test reads the seven fields that this feature adds to an entry
(contracts/records.md, "`results.jsonl`"). The similarities are 3, 2 and 1 divided by √14 and
are compared with a tolerance, because they pass through the store's arithmetic (tasks.md,
T040).

The test needs the store, carries the marker `store` and runs in the tier `checks`;
`data/runs/` is removed before and after the test by the fixture `made_runs`.
"""

import hashlib
import math

import pytest

pytestmark = pytest.mark.store

COMMAND = (
    "env -u OPENAI_API_KEY python -m wixqa_rag index build --data-dir tests/data/harness"
    " --index harness --stand-in tests/data/stand-in"
    " && env -u OPENAI_API_KEY python -m wixqa_rag run make --config"
    " tests/data/configs/harness.json --data-dir tests/data/harness --sets-dir tests/data/sets"
    " --set harness --stand-in tests/data/stand-in --runs-dir data/runs --name harness"
)

LISTS = ["hx-001", "hx-002", "hx-003"]

# The text that `tests/data/stand-in/generation.json` prescribes for the question of
# `hxa-001` (data-model.md, "`tests/data/stand-in/`").
ANSWER = (
    "Open Settings > Domains, select Connect a domain, enter the domain name, and enter the "
    "two name servers that are shown at the company where you bought the domain."
)

TOKENS = [
    {"model": "stand-in-embedding", "input_tokens": 10, "output_tokens": 0},
    {"model": "stand-in-generation", "input_tokens": 1000, "output_tokens": 100},
]

# contracts/records.md, "`results.jsonl`": the ten fields of spec 2 in their order, then the
# seven of this feature.
FIELDS = [
    "question_id",
    "status",
    "retrieved_list",
    "generation_list",
    "context",
    "answer",
    "answer_sha256",
    "tokens",
    "cost_usd",
    "latency_seconds",
    "retrieved",
    "sources",
    "model_reported",
    "answer_cut_off",
    "model_calls",
    "reason",
    "generation_usage",
]


def entry_of_hxa_001(run_command, made_runs) -> dict:
    result = run_command(COMMAND)
    assert result.exit_code == 0, (
        f"AC-007: the command of AC-002 ends with exit code 0; got {result.exit_code}. "
        f"Standard output:\n{result.stdout}\nStandard error:\n{result.stderr}"
    )
    return made_runs.entry(made_runs.only_run(), "hxa-001")


def test_ac_007_the_entry_of_an_answered_question_holds_what_the_pipeline_used(
    run_command, made_runs, harness_example
):
    """AC-007: the entry of `hxa-001` holds the two lists, the context exactly as it was
    passed, the answer with its hash, the sources, the token counts of both models, the cost
    and the number of model calls."""
    entry = entry_of_hxa_001(run_command, made_runs)

    assert entry["status"] == "answered"
    assert entry["retrieved_list"] == LISTS
    assert entry["generation_list"] == LISTS

    context = entry["context"]
    assert isinstance(context, str) and context.startswith("Passages:"), (
        "AC-007: the context starts with `Passages:`"
    )
    places = []
    for number, article in enumerate(LISTS, 1):
        heading = f"[{number}] {harness_example.url(article)}\n"
        assert heading in context, f"AC-007: the context holds the line `{heading.strip()}`"
        passage = harness_example.passage(article)
        assert heading + passage in context, (
            f"AC-007: the context holds the full text of the passage of {article} after its url"
        )
        places.append(context.index(heading))
    assert places == sorted(places), "AC-007: the three passages stand in the order retrieved"
    assert "[4]" not in context, "AC-007: the context holds three passages, `[1]` to `[3]`"
    assert context == harness_example.context(LISTS), (
        'FR-005 and data-model.md, "The layout `passages-question-v1`": the context is '
        "`Passages:`, an empty line, and the three passages, each as `[i] <url>` and its "
        "text, with an empty line between two and no line feed at the end"
    )

    assert entry["answer"] == ANSWER, "AC-007: the answer is the text prescribed for hxa-001"
    assert entry["answer_sha256"] == hashlib.sha256(ANSWER.encode("utf-8")).hexdigest(), (
        "AC-007: the hash is the SHA-256 of the answer"
    )
    assert entry["sources"] == harness_example.sources(LISTS), (
        "AC-007: the sources are the three articles in that order, each with its id and url"
    )
    assert entry["tokens"] == TOKENS, (
        "AC-007: 10 input tokens for `stand-in-embedding`, 1000 input and 100 output tokens "
        f"for `stand-in-generation`; got {entry['tokens']}"
    )
    assert entry["cost_usd"] == pytest.approx(0.00121, abs=1e-12), "AC-007: the cost is 0.00121"
    assert entry["model_calls"] == 2, "AC-007: the number of model calls is 2"


def test_ac_007_the_entry_has_the_fields_of_the_contract(run_command, made_runs):
    """contracts/records.md, "`results.jsonl`", and FR-010: the seventeen fields in their
    order; for each item of the retrieved list the position of the passage in its article and
    its similarity; the model as the stand-in reported it; the answer was not cut off; no
    reason; a latency."""
    entry = entry_of_hxa_001(run_command, made_runs)

    assert list(entry) == FIELDS
    assert entry["question_id"] == "hxa-001"

    retrieved = entry["retrieved"]
    assert [list(item) for item in retrieved] == [["article_id", "passage_no", "similarity"]] * 3
    assert [item["article_id"] for item in retrieved] == LISTS, (
        "FR-010: the details of the retrieved items stand in the order of `retrieved_list`"
    )
    assert [item["passage_no"] for item in retrieved] == [0, 0, 0], (
        "every article of the example is one passage, counted from 0"
    )
    for item, weight in zip(retrieved, (3, 2, 1), strict=True):
        assert item["similarity"] == pytest.approx(weight / math.sqrt(14), abs=1e-6), (
            f"the similarity of {item['article_id']} is {weight} divided by √14: one minus "
            "the cosine distance"
        )

    assert entry["model_reported"] == "stand-in-generation"
    assert entry["answer_cut_off"] is False
    assert entry["reason"] is None, "FR-010: only a question that failed has a reason"
    assert entry["generation_usage"] == {
        "service_tier": "default",
        "cached_tokens": 0,
        "cache_write_tokens": 0,
        "reasoning_tokens": 0,
    }, (
        'data-model.md, "Stand-in directory": the stand-in generator reports the service tier '
        "of the config and no cached, cache-write or reasoning tokens"
    )
    latency = entry["latency_seconds"]
    assert isinstance(latency, (int, float)) and not isinstance(latency, bool)
    assert 0 <= latency < 2, (
        "FR-009: the latency is the wall-clock time of the question; the stand-ins answer "
        f"hxa-001 at once, well within its time limit of 2 seconds; got {latency}"
    )
