"""The judge config, the layout `judge-v1`, the reply format and the bounds (task T026 of
specs/009-judge-and-calibration/tasks.md): the module `wixqa_rag.judgeconfig`, and step 6 and
step 12 of `judge make`.

Covers:

- data-model.md, "Judge config": `read` accepts `tests/data/judges/harness.json` and
  `evals/judges/judge-001.json`; a config that breaks a rule is refused at step 6 of `judge
  make`, naming the file and the field (FR-001, FR-002), with the `reason:` line of the table
  of that section settled on 2026-11-30 (the file that cannot be read, a field missing, a field
  that is not one of a judge config, the name, the prices, and every other rule);
- contracts/records.md, "`evals/judges/judge-001.json`": its values and its two texts, in the
  canonical form and the key order; neither rubric text holds `calibration`, `gold` or `known`
  in any case (SC-006); research.md, sections 1 to 3 and 8 (FR-018);
- data-model.md, "The layout `judge-v1`": `message` for both criteria; `LAYOUT`,
  `REPLY_FORMAT`; `SCHEMA_TEXT`, the 175 bytes of research.md, section 4;
- data-model.md, "The input limit of a request" and "The bound of a request": `input_limit` and
  `request_bound` give the bounds of "What the example judging gives" for the 16 items and the 8
  requests of the example, exactly; an input limit above 272,000 ends `judge make` as `not
  carried out` at step 12 (research.md, section 2);
- research.md, section 4: `read_reply` accepts exactly a JSON object with the keys `reason` and
  `verdict`, a reason that is not empty after its white space is removed, and the verdict
  `accept` or `reject`; it refuses everything else.

**Readings that these tests rest on.** contracts/records.md fixes the names and leaves the
signatures to the coding agent. These tests read them in the plainest form the definitions of
data-model.md allow, and the coding agent follows these readings or sends the test back:

    read(path)                              -> the config; raises an exception naming the field
    message(criterion, question, reference, answer) -> str
                                               (reference: the gold answer for "correct",
                                                the context for "grounded")
    input_limit(instructions, message)      -> int
    request_bound(input_limit, config)      -> fractions.Fraction, config as `read` returns it
    read_reply(text)                        -> (verdict, reason), or an object with the
                                               attributes `verdict` and `reason`; raises on a
                                               reply that cannot be read as a verdict

Where a behaviour can be read through the command `judge make` (the refusals of step 6, the
limit of step 12), it is tested there, in a temporary repository root (`JudgeWorld` of
tests/unit/_judge_helpers.py), so that it rests on the contract of the command only.

What fails before the feature is implemented: `wixqa_rag.judgeconfig` does not exist,
`evals/judges/judge-001.json` does not exist, and the command group `judge` is unknown.
"""

import importlib
import json
from fractions import Fraction
from pathlib import Path

import pytest
from _judge_helpers import (
    ANSWERED,
    ITEM_IDS,
    JUDGES,
    REPOSITORY,
    SCHEMA_TEXT,
    JudgeWorld,
    canonical,
    item_request,
    question_request,
    read_json,
)

JUDGE_001 = REPOSITORY / "evals" / "judges" / "judge-001.json"

RUBRIC_CORRECT = (
    "You check one answer of a support assistant for Wix, a website builder, against a "
    "reference answer written by a Wix expert. The message gives the user's question, "
    "the reference answer and the answer to check.\n"
    "\n"
    "Accept the answer only when both of these hold:\n"
    "1. Nothing in the answer contradicts the reference answer: no wrong place in the "
    "product, setting, limit, price, condition or availability, and no order of steps "
    "that would not work.\n"
    "2. The answer contains every essential part of the reference answer: for a "
    "procedure, every step without which the user could not complete the task, in an "
    "order that works; for a fact, the fact.\n"
    "\n"
    "These are not required: the same wording, the same number of steps, optional tips, "
    "links, and parts of the reference answer that concern another situation than the "
    "question's. A statement that the reference answer does not contain is not a reason "
    "to reject unless it contradicts the reference answer. An answer that is right in "
    "part and misses an essential part is rejected; so is an answer that stops before "
    "its essential steps.\n"
    "\n"
    "When the reference answer gives several ways for different situations, accept an "
    "answer that gives the way that fits the situation the question describes. When the "
    "question does not say, accept an answer that gives one of the ways and states which "
    "situation it is for, and reject one that presents it as the only way when another "
    "way of the reference answer applies.\n"
    "\n"
    "Give a reason of a few sentences that names what decided the verdict; for a reject, "
    "name the missing or contradicting part. Then give the verdict: accept or reject."
)
RUBRIC_GROUNDED = (
    "You check one answer of a support assistant for Wix, a website builder, against the "
    "context that the assistant was given: passages of the Wix help center. The message "
    "gives the user's question, the context and the answer to check.\n"
    "\n"
    "Accept the answer only when every statement in it that says what the user should do "
    "or what is true of the product is supported by the context: it is said there, or it "
    "follows from what is said there without outside knowledge. Joining what two "
    "passages say and rewording are allowed. Greetings, transitions and an offer of "
    "further help are not statements in this sense.\n"
    "\n"
    "Reject the answer when even one such statement is not supported by the context or "
    "contradicts it, also when the statement is true. Judge only whether the context "
    "supports the answer, not whether the answer is complete.\n"
    "\n"
    "Give a reason of a few sentences that names what decided the verdict; for a reject, "
    "name the statements that the context does not support. Then give the verdict: "
    "accept or reject."
)

# data-model.md, "What the example judging gives": the bounds with 2 calls, of the items of the
# calibration set `example` under `known-labels-v2` (task T076).
ITEM_BOUNDS = [
    "0.002874",
    "0.002874",
    "0.003158",
    "0.003444",
    "0.003404",
    "0.003404",
    "0.004312",
    "0.003464",
    "0.002884",
    "0.002840",
    "0.003240",
    "0.003482",
    "0.002916",
    "0.002960",
    "0.003844",
    "0.004038",
]
ANSWER_BOUNDS = {
    "hxa-001": "0.006836",
    "hxa-002": "0.006410",
    "hxa-003": "0.007358",
    "hxb-003": "0.007012",
}


def judgeconfig():
    """Import the module; it fails while `src/wixqa_rag/judgeconfig.py` does not exist."""
    return importlib.import_module("wixqa_rag.judgeconfig")


def pair(reply) -> tuple[str, str]:
    if hasattr(reply, "verdict"):
        return reply.verdict, reply.reason
    verdict, reason = reply
    return verdict, reason


def output(result) -> str:
    return f"{result.stdout}\n{result.stderr}"


# --- The judge config ---------------------------------------------------------------------------


@pytest.mark.parametrize("path", [JUDGES / "harness.json", JUDGE_001], ids=["harness", "judge-001"])
def test_read_accepts_the_two_configs(path):
    """FR-001; data-model.md, "Judge config"."""
    assert path.is_file(), f"{path} exists"
    judgeconfig().read(path)


def test_judge_001_has_the_values_and_the_texts_of_the_contract():
    """contracts/records.md, "`evals/judges/judge-001.json`": the key order and the values;
    `rubric.correct` of 1,600 bytes and `rubric.grounded` of 1,002 bytes, with LF and no LF at
    the end; the canonical form (contracts/records.md, the first paragraph)."""
    assert JUDGE_001.is_file(), f"{JUDGE_001} exists (task T036)"
    document = read_json(JUDGE_001)
    assert JUDGE_001.read_bytes() == canonical(document), "the canonical form of spec 2"
    assert document == {
        "name": "judge-001",
        "model": "gpt-6.1-terra",
        "layout": "judge-v1",
        "rubric": {"correct": RUBRIC_CORRECT, "grounded": RUBRIC_GROUNDED},
        "reply_format": "verdict-reason-v1",
        "request": {
            "reasoning_effort": "none",
            "max_output_tokens": 400,
            "temperature": None,
            "prompt_cache": "off",
            "service_tier": "default",
        },
        "limits": {"timeout_seconds": 60, "max_calls": 3, "retry_wait_seconds": 2},
        "concurrency": 1,
        "prices": [
            {
                "model": "gpt-6.1-terra",
                "usd_per_million_input_tokens": 1.0,
                "usd_per_million_output_tokens": 5.0,
            }
        ],
    }
    assert list(document) == [
        "name",
        "model",
        "layout",
        "rubric",
        "reply_format",
        "request",
        "limits",
        "concurrency",
        "prices",
    ]
    assert list(document["request"]) == [
        "reasoning_effort",
        "max_output_tokens",
        "temperature",
        "prompt_cache",
        "service_tier",
    ]
    assert list(document["limits"]) == ["timeout_seconds", "max_calls", "retry_wait_seconds"]
    assert len(RUBRIC_CORRECT.encode()) == 1600 and len(RUBRIC_GROUNDED.encode()) == 1002


def test_neither_rubric_of_judge_001_holds_calibration_gold_or_known():
    """contracts/records.md: "Neither text holds the words `calibration`, `gold` or `known`, in
    any case (SC-006)"."""
    assert JUDGE_001.is_file(), f"{JUDGE_001} exists (task T036)"
    for text in read_json(JUDGE_001)["rubric"].values():
        for word in ("calibration", "gold", "known"):
            assert word not in text.lower(), word


def broken(field: str, value) -> dict:
    """`harness.json` with the dotted field set to the value; `...` removes it."""
    document = read_json(JUDGES / "harness.json")
    *path, last = field.split(".")
    target = document
    for key in path:
        target = target[int(key)] if isinstance(target, list) else target[key]
    if value is ...:
        del target[last]
    else:
        target[last] = value
    return document


# data-model.md, "Judge config": the reasons of step 6. `<FILE>` is the path as typed; the
# tests type `data/judges/harness.json`.
FILE = "the judge config data/judges/harness.json"

# (dotted field to change, its new value or `...` to remove it, the `reason:` of data-model.md)
BROKEN = [
    ("name", "Harness", f"{FILE} has a name Harness that is not the name of its file"),
    ("name", "other-name", f"{FILE} has a name other-name that is not the name of its file"),
    ("model", "", f"{FILE} has a model that is not a text that is not empty"),
    ("layout", "judge-v2", f"{FILE} has a layout that is not judge-v1"),
    ("rubric.correct", "", f"{FILE} has a rubric.correct that is not a text that is not empty"),
    # specs/022-judge-correct-j-vs-k20, FR-003: a rubric with no criterion is refused.
    ("rubric", {}, f"{FILE} lacks rubric.correct"),
    (
        "rubric.style",
        "a text",
        f"{FILE} has the field rubric.style, which is not a field of a judge config",
    ),
    ("reply_format", "free-text", f"{FILE} has a reply_format that is not verdict-reason-v1"),
    (
        "request.reasoning_effort",
        "huge",
        f"{FILE} has a request.reasoning_effort that is not one of none, low, medium, high,"
        " xhigh, max",
    ),
    (
        "request.max_output_tokens",
        0,
        f"{FILE} has a request.max_output_tokens that is not a whole number from 1",
    ),
    (
        "request.max_output_tokens",
        2.5,
        f"{FILE} has a request.max_output_tokens that is not a whole number from 1",
    ),
    ("request.temperature", 0.5, f"{FILE} has a request.temperature that is not null"),
    ("request.prompt_cache", "on", f"{FILE} has a request.prompt_cache that is not off"),
    ("request.service_tier", "flex", f"{FILE} has a request.service_tier that is not default"),
    (
        "limits.timeout_seconds",
        0,
        f"{FILE} has a limits.timeout_seconds that is not a number above 0",
    ),
    ("limits.max_calls", 0, f"{FILE} has a limits.max_calls that is not a whole number from 1"),
    (
        "limits.retry_wait_seconds",
        -1,
        f"{FILE} has a limits.retry_wait_seconds that is not a number from 0",
    ),
    ("concurrency", 2, f"{FILE} has a concurrency that is not 1"),
    ("prices", [], f"{FILE} has a prices that is not a list with exactly one price"),
    ("prices.0.model", "another-model", f"{FILE} has no price for the model stand-in-judge"),
    (
        "prices.0.usd_per_million_input_tokens",
        -1.0,
        f"{FILE} has a prices[0].usd_per_million_input_tokens that is not a number from 0",
    ),
    (
        "prices.0.usd_per_million_output_tokens",
        ...,
        f"{FILE} lacks prices[0].usd_per_million_output_tokens",
    ),
    ("extra", "a field", f"{FILE} has the field extra, which is not a field of a judge config"),
    (
        "request.seed",
        7,
        f"{FILE} has the field request.seed, which is not a field of a judge config",
    ),
]


def refused_at_step_6(run_command, world: JudgeWorld) -> str:
    """`judge make` with the config of the world: refused, one reason, nothing written."""
    before = world.files()
    result = run_command(world.judge_make(), cwd=world.root)
    assert result.exit_code == 2, output(result)
    assert result.last_line == "judge make: refused", output(result)
    assert len(result.reasons) == 1, output(result)
    assert result.lines[-2] == f"reason: {result.reasons[0]}", output(result)
    assert world.files() == before, "nothing is written"
    return result.reasons[0]


@pytest.mark.parametrize(
    ("field", "value", "reason"), BROKEN, ids=[f"{f}={v!r}" for f, v, _ in BROKEN]
)
def test_a_config_that_breaks_a_rule_is_refused_at_step_6_naming_the_field(
    run_command, tmp_path, field, value, reason
):
    """data-model.md, "Judge config": "A config that breaks a rule is refused at step 6 of
    `judge make` (below), naming the file and the field, with one `reason:` line, the first of
    these that applies"; `<FILE>` is the path as typed, `<field>` the dotted path of the table,
    a list element written `prices[0]`; `<rule>` as the table writes it. Nothing is written.
    `<model>` in "has no price for the model <model>" is read as the value of `model`, as
    `<name>` is the value of `name`."""
    world = JudgeWorld(tmp_path)
    world.write_config(broken(field, value))
    got = refused_at_step_6(run_command, world)
    assert "harness.json" in got, f"the reason names the file: {got!r}"
    assert field.split(".")[-1] in got, f"the reason names the field {field}: {got!r}"
    assert got == reason


def test_a_two_price_list_is_refused(run_command, tmp_path):
    """`prices`: "A list with exactly one object, for `model`"."""
    document = read_json(JUDGES / "harness.json")
    document["prices"].append(dict(document["prices"][0], model="other-model"))
    world = JudgeWorld(tmp_path)
    world.write_config(document)
    assert refused_at_step_6(run_command, world) == (
        f"{FILE} has a prices that is not a list with exactly one price"
    )


@pytest.mark.parametrize(
    "text", ["{not json\n", "[]\n", '"harness"\n', ""], ids=["not-json", "list", "text", "empty"]
)
def test_a_config_that_is_not_one_json_object_cannot_be_read(run_command, tmp_path, text):
    """data-model.md, "Judge config": "The file cannot be read, or is not one JSON object |
    `the judge config <FILE> cannot be read`"."""
    world = JudgeWorld(tmp_path)
    (world.root / world.JUDGE_CONFIG).write_text(text, encoding="utf-8")
    assert refused_at_step_6(run_command, world) == f"{FILE} cannot be read"


def test_a_config_that_does_not_exist_cannot_be_read(run_command, tmp_path):
    world = JudgeWorld(tmp_path)
    (world.root / world.JUDGE_CONFIG).unlink()
    assert refused_at_step_6(run_command, world) == f"{FILE} cannot be read"


def test_the_first_field_of_the_table_that_breaks_its_rule_is_named(run_command, tmp_path):
    """data-model.md: "The fields are examined in the order of the table above (`prices` and
    its elements last)": `layout` before `request.service_tier` before `prices[0]`, three
    fields of the same case, "Any other field breaks its rule"."""
    world = JudgeWorld(tmp_path)
    document = broken("request.service_tier", "flex")
    document["layout"] = "judge-v2"
    document["prices"][0]["usd_per_million_input_tokens"] = -1.0
    world.write_config(document)
    assert refused_at_step_6(run_command, world) == f"{FILE} has a layout that is not judge-v1"


# --- The layout and the reply format ------------------------------------------------------------


def test_the_names_of_the_layout_and_of_the_reply_format():
    module = judgeconfig()
    assert module.LAYOUT == "judge-v1"
    assert module.REPLY_FORMAT == "verdict-reason-v1"


def test_the_schema_text_is_the_175_bytes_of_research():
    """research.md, section 4: the schema "sent as its compact text (the bytes below, 175
    bytes)"."""
    assert judgeconfig().SCHEMA_TEXT == SCHEMA_TEXT
    assert len(SCHEMA_TEXT.encode()) == 175


@pytest.mark.parametrize(
    ("criterion", "heading"), [("correct", "Reference answer:"), ("grounded", "Context:")]
)
def test_message_gives_the_layout_judge_v1(criterion, heading):
    """data-model.md, "The layout `judge-v1`": `Question:` LF question LF LF `Reference
    answer:` (or `Context:`) LF reference LF LF `Answer to check:` LF answer. The texts are
    put in as they are, white space and line feeds included."""
    question = "How do I connect a domain?  "
    reference = "1. Open **Settings**.\n2. Select **Connect**.\n"
    answer = "Open Settings,\nthen select Connect."
    expected = f"Question:\n{question}\n\n{heading}\n{reference}\n\nAnswer to check:\n{answer}"
    assert judgeconfig().message(criterion, question, reference, answer) == expected


# --- The bounds ---------------------------------------------------------------------------------


def test_input_limit_is_the_bytes_of_both_texts_and_the_schema_and_256():
    """data-model.md: "the UTF-8 bytes of the instruction text + those of the message + 175
    (the schema text) + 256"."""
    module = judgeconfig()
    assert module.input_limit("abc", "défg") == 3 + 5 + 175 + 256
    assert module.input_limit("", "") == 431


def test_request_bound_gives_the_bounds_of_the_example_judging():
    """data-model.md, "What the example judging gives": with `harness.json` (prices 1.00 and
    2.00, 200 output tokens, 2 calls), the bound of each of the 16 items and of each of the 4
    answers; computed exactly, with fractions."""
    module = judgeconfig()
    config = module.read(JUDGES / "harness.json")

    def bound(instructions: str, request_message: str) -> Fraction:
        value = module.request_bound(module.input_limit(instructions, request_message), config)
        assert isinstance(value, Fraction), "exact, with fractions, as `bounds.py`"
        return value

    items = [2 * bound(*item_request(i)) for i in ITEM_IDS]
    assert items == [Fraction(b) for b in ITEM_BOUNDS]
    answers = {
        q: 2 * sum(bound(*question_request(q, c)) for c in ("correct", "grounded"))
        for q in ANSWERED
    }
    assert answers == {q: Fraction(b) for q, b in ANSWER_BOUNDS.items()}
    assert max(bound(*item_request(i)) for i in ITEM_IDS) == Fraction("0.002156")


def test_an_input_limit_above_272000_ends_judge_make_as_not_carried_out(run_command, tmp_path):
    """data-model.md, step 12: "no input limit is above 272,000", otherwise `not carried
    out`; research.md, section 2. A rubric of 272,000 bytes puts every request above it.
    Nothing is written and no call is made."""
    world = JudgeWorld(tmp_path)
    world.change_config(lambda d: d["rubric"].update(correct="x" * 272_000))
    before = world.files()
    result = run_command(world.judge_make(), cwd=tmp_path)
    assert result.exit_code == 2, output(result)
    assert result.last_line == "judge make: not carried out", output(result)
    assert result.reasons and "272" in result.reasons[0].replace(",", ""), result.reasons
    assert world.files() == before
    assert not (tmp_path / "data" / "stand-in-requests").exists(), "no request was sent"


# --- The reply ----------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        (
            '{"reason": "All steps are there.", "verdict": "accept"}',
            ("accept", "All steps are there."),
        ),
        ('{"reason": "A step is missing.", "verdict": "reject"}', ("reject", "A step is missing.")),
        (
            '{"verdict": "reject", "reason": "Keys in the other order."}',
            ("reject", "Keys in the other order."),
        ),
        ('{"reason":"Compact.","verdict":"accept"}', ("accept", "Compact.")),
    ],
)
def test_read_reply_reads_a_verdict_and_its_reason(text, expected):
    """research.md, section 4: "its text is one JSON object with exactly the keys `reason`
    and `verdict`, `reason` is a text that is not empty after its white space is removed, and
    `verdict` is `accept` or `reject`"."""
    assert pair(judgeconfig().read_reply(text)) == expected


@pytest.mark.parametrize(
    "text",
    [
        '{"reason": "No verdict."}',
        '{"verdict": "accept"}',
        '{"reason": "One more key.", "verdict": "accept", "score": 1}',
        '{"reason": "   ", "verdict": "accept"}',
        '{"reason": "", "verdict": "reject"}',
        '{"reason": "Another verdict.", "verdict": "maybe"}',
        '{"reason": "Upper case.", "verdict": "Accept"}',
        '{"reason": 5, "verdict": "accept"}',
        '["accept", "a reason"]',
        "accept",
        "verdict: accept",
        "",
        '{"reason": "Cut off at the limit", "verd',
    ],
)
def test_read_reply_refuses_what_cannot_be_read_as_a_verdict(text):
    """research.md, section 4: "Anything else, a reply cut off at the output limit included,
    ends the request as `error`"."""
    with pytest.raises(Exception) as refused:
        judgeconfig().read_reply(text)
    assert not isinstance(refused.value, (AssertionError, ImportError))


def test_the_example_config_reads_with_the_prices_of_its_model():
    """`read` gives the config with which `request_bound` prices a request; the example
    config prices the stand-in at 1.00 and 2.00 (data-model.md, "Judge configs")."""
    module = judgeconfig()
    config = module.read(JUDGES / "harness.json")
    assert module.request_bound(0, config) == Fraction(200 * 2, 10**6)
    assert module.request_bound(10**6, config) == Fraction(1) + Fraction(400, 10**6)
    assert json.loads(SCHEMA_TEXT)["properties"]["verdict"]["enum"] == ["accept", "reject"]
    assert isinstance(Path(JUDGES / "harness.json"), Path)


# specs/022-judge-correct-j-vs-k20, FR-002 and FR-003: a judge config of one criterion.


def test_a_config_of_correct_alone_is_accepted_and_judges_correct_alone():
    from wixqa_rag import judgeconfig

    document = read_json(JUDGES / "harness-correct.json")
    assert judgeconfig.why_not(document, "data/judges/harness-correct.json") is None
    assert judgeconfig.criteria_of(document) == ("correct",)
    assert judgeconfig.criteria_of(read_json(JUDGES / "harness.json")) == ("correct", "grounded")


def test_judge_002_is_judge_001_without_grounded():
    one = read_json(JUDGE_001)
    two = read_json(JUDGE_001.parent / "judge-002.json")
    assert two["name"] == "judge-002"
    assert list(two["rubric"]) == ["correct"]
    one.pop("name")
    two.pop("name")
    one["rubric"].pop("grounded")
    assert one == two
