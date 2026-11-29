"""Acceptance test of check AC-008 (specs/003-end-to-end-skeleton/spec.md, "Acceptance
Checks").

    env -u OPENAI_API_KEY python -m wixqa_rag index build --data-dir tests/data/harness
      --index harness --stand-in tests/data/stand-in
    && env -u OPENAI_API_KEY python -m wixqa_rag run make --config
      tests/data/configs/harness.json --data-dir tests/data/harness --sets-dir tests/data/sets
      --set harness --stand-in tests/data/stand-in --runs-dir data/runs --name harness

(one line: the command of AC-002)

→ in `results.jsonl` of the run: the entry of `hxa-004` has the answer `I don't know.`, both
lists and a context, and no sources; the entry of `hxa-005` has both lists, the context and
the answer absent, no token counts, one model call and a reason; the entry of `hxb-001` has
both lists `hx-004`, `hx-005`, `hx-001`, a context, no answer and a latency of at least 2 and
below 10 seconds; the entry of `hxb-002` has both lists, no answer and four model calls. The
entries stand in the order of the set.

Covers US2, FR-006, FR-007, FR-008, FR-009 and FR-010.

What the stand-ins do (spec.md, "The example data"), and what exists in the entry for each
status (FR-010; data-model.md, "An entry of `results.jsonl`"):

- `hxa-004`, `no_answer`: generation returns the sentence for "cannot answer". The lists, the
  context and that sentence with its hash are recorded; nothing was answered from the
  passages, so there are no sources (FR-006).
- `hxa-005`, `error`: the embedding of the question fails for good, without token counts. The
  search was never made: every list is absent, one model call was made.
- `hxb-001`, `timeout`: generation does not answer for 10 seconds, and the time limit of one
  question is 2 seconds. The search had returned and the request had been sent, so both lists
  and the context exist; the latency is about the limit and not the 10 seconds of the
  stand-in (FR-009).
- `hxb-002`, `call_limit`: generation fails temporarily on every attempt. One embedding call
  and three attempts at generation reach the limit of four model calls (FR-008).

The lists are compared with the "Nearest passages" of the table, and the contexts byte for
byte with the layout of FR-005. A reason is one line; its wording is not fixed by the spec.

The test needs the store, carries the marker `store` and runs in the tier `checks`;
`data/runs/` is removed before and after the test by the fixture `made_runs`.
"""

import hashlib
import os

import pytest

pytestmark = pytest.mark.store

COMMAND = (
    "env -u OPENAI_API_KEY python -m wixqa_rag index build --data-dir tests/data/harness"
    " --index harness --stand-in tests/data/stand-in"
    " && env -u OPENAI_API_KEY python -m wixqa_rag run make --config"
    " tests/data/configs/harness.json --data-dir tests/data/harness --sets-dir tests/data/sets"
    " --set harness --stand-in tests/data/stand-in --runs-dir data/runs --name harness"
)

ORDER_OF_THE_SET = [
    "hxa-001",
    "hxa-002",
    "hxa-003",
    "hxa-004",
    "hxa-005",
    "hxb-001",
    "hxb-002",
    "hxb-003",
]

NO_ANSWER = "I don't know."

EMBEDDING_TOKENS = [{"model": "stand-in-embedding", "input_tokens": 10, "output_tokens": 0}]

# The fields that exist only when the generation model returned a reply (FR-010).
OF_A_REPLY = ("model_reported", "answer_cut_off", "generation_usage")


@pytest.fixture
def entries(run_command, made_runs) -> dict[str, dict]:
    """The entries of the run of AC-002, by question, after their order was looked at."""
    result = run_command(COMMAND)
    assert result.exit_code == 0, (
        f"AC-008: the command of AC-002 ends with exit code 0; got {result.exit_code}. "
        f"Standard output:\n{result.stdout}\nStandard error:\n{result.stderr}"
    )
    run = made_runs.only_run()
    listed = made_runs.entries(run)
    assert [entry["question_id"] for entry in listed] == ORDER_OF_THE_SET, (
        "AC-008: the entries stand in the order of the set"
    )
    address = os.environ.get("DATABASE_URL", "")
    assert not address or address not in made_runs.text(run, "results.jsonl"), (
        "FR-030: the connection string of the store appears in no entry"
    )
    return {entry["question_id"]: entry for entry in listed}


def assert_a_reason(entry: dict) -> None:
    reason = entry["reason"]
    assert isinstance(reason, str) and reason.strip(), (
        f"AC-008, FR-010: the entry of {entry['question_id']} has a reason; got {reason!r}"
    )
    assert "\n" not in reason, "contracts/records.md: a reason is one line"


def assert_no_answer_recorded(entry: dict) -> None:
    assert entry["answer"] is None, f"AC-008: the entry of {entry['question_id']} has no answer"
    assert entry["answer_sha256"] is None
    assert entry["sources"] is None, "FR-006: only an answered question has sources"
    for field in OF_A_REPLY:
        assert entry[field] is None, (
            f"FR-010: `{field}` exists only when the generation model returned a reply"
        )


def test_ac_008_no_answer_records_the_sentence_the_lists_and_the_context(entries, harness_example):
    """AC-008: the entry of `hxa-004` has the answer `I don't know.`, both lists and a
    context, and no sources."""
    entry = entries["hxa-004"]
    lists = ["hx-002", "hx-003", "hx-005"]

    assert entry["status"] == "no_answer"
    assert entry["answer"] == NO_ANSWER
    assert entry["answer_sha256"] == hashlib.sha256(NO_ANSWER.encode("utf-8")).hexdigest()
    assert entry["retrieved_list"] == lists
    assert entry["generation_list"] == lists
    assert entry["context"] == harness_example.context(lists)
    assert entry["sources"] is None, (
        "AC-008, FR-006: a `no_answer` entry records no sources: nothing was answered from "
        "the passages"
    )
    assert [item["article_id"] for item in entry["retrieved"]] == lists
    assert entry["reason"] is None
    assert entry["model_reported"] == "stand-in-generation"
    assert entry["answer_cut_off"] is False
    assert entry["tokens"] == [
        *EMBEDDING_TOKENS,
        {"model": "stand-in-generation", "input_tokens": 2000, "output_tokens": 5},
    ]
    assert entry["model_calls"] == 2


def test_ac_008_an_error_before_the_search_records_no_list(entries):
    """AC-008: the entry of `hxa-005` has both lists, the context and the answer absent, no
    token counts, one model call and a reason."""
    entry = entries["hxa-005"]

    assert entry["status"] == "error"
    assert entry["retrieved_list"] is None, "AC-008: the retrieved list is absent"
    assert entry["generation_list"] is None, "AC-008: the generation list is absent"
    assert entry["context"] is None, "AC-008: the context is absent"
    assert entry["retrieved"] is None, (
        "FR-010: the details of the retrieved items exist exactly when the retrieved list does"
    )
    assert_no_answer_recorded(entry)
    assert entry["tokens"] == [], "AC-008: the entry has no token counts"
    assert entry["cost_usd"] == 0
    assert entry["model_calls"] == 1, "AC-008: one model call, the embedding that failed"
    assert_a_reason(entry)
    assert isinstance(entry["latency_seconds"], (int, float)), (
        "a question that the pipeline received has a latency, whatever its status"
    )


def test_ac_008_a_timeout_records_what_existed_when_the_limit_passed(entries, harness_example):
    """AC-008: the entry of `hxb-001` has both lists `hx-004`, `hx-005`, `hx-001`, a context,
    no answer and a latency of at least 2 and below 10 seconds."""
    entry = entries["hxb-001"]
    lists = ["hx-004", "hx-005", "hx-001"]

    assert entry["status"] == "timeout"
    assert entry["retrieved_list"] == lists
    assert entry["generation_list"] == lists
    assert entry["context"] == harness_example.context(lists)
    assert [item["article_id"] for item in entry["retrieved"]] == lists
    assert_no_answer_recorded(entry)
    latency = entry["latency_seconds"]
    assert isinstance(latency, (int, float)) and 2 <= latency < 10, (
        "AC-008, FR-009: the latency is at least the time limit of 2 seconds and below the "
        f"10 seconds for which the stand-in does not answer; got {latency}"
    )
    assert entry["tokens"] == EMBEDDING_TOKENS, (
        "the embedding call reported 10 tokens; the generation call was abandoned and reported none"
    )
    assert entry["cost_usd"] == pytest.approx(0.00001, abs=1e-12)
    assert entry["model_calls"] == 2
    assert_a_reason(entry)


def test_ac_008_the_call_limit_is_reached_after_four_model_calls(entries, harness_example):
    """AC-008: the entry of `hxb-002` has both lists, no answer and four model calls."""
    entry = entries["hxb-002"]
    lists = ["hx-003", "hx-002", "hx-001"]

    assert entry["status"] == "call_limit"
    assert entry["retrieved_list"] == lists
    assert entry["generation_list"] == lists
    assert entry["context"] == harness_example.context(lists), (
        "FR-010: the generation list and the context are recorded when a request to the "
        "generation model had been sent"
    )
    assert_no_answer_recorded(entry)
    assert entry["model_calls"] == 4, (
        "AC-008, FR-008: one embedding call and three attempts at generation"
    )
    assert entry["tokens"] == EMBEDDING_TOKENS
    assert entry["cost_usd"] == pytest.approx(0.00001, abs=1e-12)
    assert_a_reason(entry)
    assert entry["latency_seconds"] < 2, (
        "FR-008: three attempts with a wait of 0.1 seconds end before the time limit of 2 "
        f"seconds; got {entry['latency_seconds']}"
    )
