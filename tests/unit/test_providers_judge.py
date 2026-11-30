"""The real judge (task T027 of specs/009-judge-and-calibration/tasks.md): `Judge`,
`JudgeReply` and `OpenAIJudge` of `src/wixqa_rag/providers.py`, with a client double in place
of the library's client. No request leaves the test, and the key is an invented text.

Covers:

- contracts/records.md, "The request to the provider": exactly `model`, `instructions`,
  `input`, `reasoning={"effort": ...}`, `max_output_tokens`, `prompt_cache_options={"mode":
  "explicit"}`, `service_tier`, `text={"format": {"type": "json_schema", "name": "verdict",
  "schema": <the schema of research.md, section 4>, "strict": True}}` and `timeout`, with the
  client of spec 3 (`max_retries=0`); no other argument;
- research.md, section 4: a reply with the status `completed` gives a `JudgeReply` with its
  text, its tokens, the reported model, the tier and the usage; a reply cut off at the output
  limit, one stopped by the content filter, and one without text are each a failure for good;
- research.md, section 8: the classes of `providers.classify` for the provider's errors,
  unchanged; one call is one request, not tried again by the library;
- spec 3's rule: the client is made at the first call, and only then is `OPENAI_API_KEY` read.

**Readings that these tests rest on.** contracts/records.md names `Judge` (a protocol),
`JudgeReply` and `OpenAIJudge` and leaves the signatures to the coding agent. These tests read
them as spec 3's generator is made and called (contracts/pipeline.md of spec 3), the plainest
form for one request with one instruction text and one message:

    OpenAIJudge(model, reasoning_effort, max_output_tokens, service_tier)
        .model
        .judge(instructions, message, time_left) -> JudgeReply
    JudgeReply: text, input_tokens, output_tokens, model, service_tier, cached_tokens,
                cache_write_tokens, reasoning_tokens

What fails before the feature is implemented: `providers` has no `OpenAIJudge`, `JudgeReply`
or `Judge`.
"""

import importlib
import json
from types import SimpleNamespace

import pytest

INVENTED_KEY = "sk-invented-judge-key-that-is-never-sent-41c7"
INSTRUCTIONS = "Judge whether the answer resolves the question as the reference answer does."
MESSAGE = (
    "Question:\nHow do I connect a domain?\n\nReference answer:\n1. Open Settings.\n\n"
    "Answer to check:\nOpen Settings."
)
REPLY = '{"reason": "The answer opens Settings as the reference does.", "verdict": "accept"}'
SCHEMA = {
    "type": "object",
    "properties": {
        "reason": {"type": "string"},
        "verdict": {"type": "string", "enum": ["accept", "reject"]},
    },
    "required": ["reason", "verdict"],
    "additionalProperties": False,
}


def load():
    return importlib.import_module("wixqa_rag.providers")


def judge(effort="none", output_tokens=400, tier="default"):
    return load().OpenAIJudge("gpt-6.1-terra", effort, output_tokens, tier)


def reply(
    text=REPLY,
    *,
    status="completed",
    why=None,
    model="gpt-6.1-terra-reported",
    tier="default",
    tokens=(812, 64),
    details=(0, 0, 0),
):
    return SimpleNamespace(
        id="resp_invented",
        model=model,
        status=status,
        incomplete_details=None if why is None else SimpleNamespace(reason=why),
        error=None,
        output=[
            SimpleNamespace(
                type="message",
                role="assistant",
                content=[SimpleNamespace(type="output_text", text=text)] if text else [],
            )
        ],
        output_text=text,
        service_tier=tier,
        usage=SimpleNamespace(
            input_tokens=tokens[0],
            output_tokens=tokens[1],
            total_tokens=sum(tokens),
            input_tokens_details=SimpleNamespace(
                cached_tokens=details[0], cache_write_tokens=details[1]
            ),
            output_tokens_details=SimpleNamespace(reasoning_tokens=details[2]),
        ),
    )


class Recorder:
    def __init__(self) -> None:
        self.clients_made: list[dict] = []
        self.requests: list[dict] = []
        self.replies: list = [reply()]


@pytest.fixture
def recorder(monkeypatch) -> Recorder:
    """Replace `openai.OpenAI` by a double that records the client's options and every
    request, and set an invented key."""
    import openai

    found = Recorder()

    class Double:
        def __init__(self, options: dict) -> None:
            self.options = options
            self.responses = SimpleNamespace(create=self.create)

        def with_options(self, **options):
            return Double(self.options | options)

        def create(self, **request):
            found.requests.append({"request": request, "options": dict(self.options)})
            answer = found.replies[min(len(found.requests), len(found.replies)) - 1]
            if isinstance(answer, Exception):
                raise answer
            return answer

    def make(**options):
        found.clients_made.append(options)
        return Double(options)

    monkeypatch.setattr(openai, "OpenAI", make)
    monkeypatch.setenv("OPENAI_API_KEY", INVENTED_KEY)
    return found


# --- The request ---------------------------------------------------------------------------------


def test_the_request_has_exactly_the_arguments_of_the_contract(recorder):
    """contracts/records.md, "The request to the provider": "No other argument"."""
    judge().judge(INSTRUCTIONS, MESSAGE, 42.5)

    assert len(recorder.requests) == 1
    request = recorder.requests[0]["request"]
    assert set(request) == {
        "model",
        "instructions",
        "input",
        "reasoning",
        "max_output_tokens",
        "prompt_cache_options",
        "service_tier",
        "text",
        "timeout",
    }
    assert request["model"] == "gpt-6.1-terra"
    assert request["instructions"] == INSTRUCTIONS
    assert request["input"] == MESSAGE
    assert request["reasoning"] == {"effort": "none"}
    assert request["max_output_tokens"] == 400
    assert request["prompt_cache_options"] == {"mode": "explicit"}
    assert request["service_tier"] == "default"
    assert request["timeout"] == 42.5
    text_format = request["text"]["format"]
    assert set(text_format) == {"type", "name", "schema", "strict"}
    assert text_format["type"] == "json_schema" and text_format["name"] == "verdict"
    assert text_format["strict"] is True
    schema = text_format["schema"]
    schema = json.loads(schema) if isinstance(schema, str) else schema
    assert schema == SCHEMA


def test_the_request_carries_the_values_the_judge_was_made_with(recorder):
    judge(effort="low", output_tokens=123, tier="priority").judge(INSTRUCTIONS, MESSAGE, 7.0)
    request = recorder.requests[0]["request"]
    assert request["reasoning"] == {"effort": "low"}
    assert request["max_output_tokens"] == 123
    assert request["service_tier"] == "priority"
    assert "temperature" not in request and "seed" not in request


def test_the_client_has_no_retries_of_the_library(recorder):
    """Spec 3's client: `max_retries=0`."""
    judge().judge(INSTRUCTIONS, MESSAGE, 30.0)
    retries = recorder.requests[0]["options"].get("max_retries")
    assert retries == 0, f"the client tries nothing again by itself; got {retries}"


# --- The reply ------------------------------------------------------------------------------------


def test_a_completed_reply_gives_its_text_tokens_model_tier_and_usage(recorder):
    recorder.replies = [reply(tokens=(812, 64), details=(3, 5, 7), tier="default")]
    found = judge().judge(INSTRUCTIONS, MESSAGE, 30.0)
    assert isinstance(found, load().JudgeReply)
    assert found.text == REPLY
    assert (found.input_tokens, found.output_tokens) == (812, 64)
    assert found.model == "gpt-6.1-terra-reported"
    assert found.service_tier == "default"
    assert (found.cached_tokens, found.cache_write_tokens, found.reasoning_tokens) == (3, 5, 7)


def test_the_reply_is_returned_as_the_model_returned_it(recorder):
    """FR-016: "the judge's reply as returned"; reading it is `judgeconfig.read_reply`'s."""
    text = '{"reason": "  spaced  ", "verdict": "reject"}'
    recorder.replies = [reply(text)]
    assert judge().judge(INSTRUCTIONS, MESSAGE, 30.0).text == text


@pytest.mark.parametrize(
    ("case", "made"),
    [
        ("cut-off", dict(status="incomplete", why="max_output_tokens")),
        ("content-filter", dict(status="incomplete", why="content_filter")),
        ("no-text", dict(text="")),
        ("failed", dict(status="failed")),
    ],
)
def test_a_reply_that_cannot_give_a_verdict_is_a_failure_for_good(recorder, case, made):
    """research.md, section 4: "Anything else, a reply cut off at the output limit included,
    ends the request as `error`"; tasks.md, T027: "a reply cut off at the output limit, one
    stopped by the content filter, one without text, each a failure for good"."""
    recorder.replies = [reply(**made)]
    with pytest.raises(load().FailureForGood):
        judge().judge(INSTRUCTIONS, MESSAGE, 30.0)
    assert len(recorder.requests) == 1, "not tried again"


# --- Failures and the key -------------------------------------------------------------------------


def library_error(name: str, status: int, code: str | None = None):
    import httpx2
    import openai

    request = httpx2.Request("POST", "https://api.openai.com/v1/responses")
    body = {"message": "the text of the provider", "type": "error", "code": code}
    return getattr(openai, name)(
        "the text of the provider", response=httpx2.Response(status, request=request), body=body
    )


@pytest.mark.parametrize(
    ("error", "kind"),
    [
        (("RateLimitError", 429, "rate_limit_exceeded"), "TemporaryFailure"),
        (("InternalServerError", 503, "server_is_overloaded"), "TemporaryFailure"),
        (("AuthenticationError", 401, "invalid_api_key"), "RunFailure"),
        (("NotFoundError", 404, "model_not_found"), "RunFailure"),
        (("RateLimitError", 429, "insufficient_quota"), "RunFailure"),
        (("BadRequestError", 400, None), "FailureForGood"),
    ],
)
def test_a_failed_call_raises_the_class_of_classify_and_is_not_tried_again(recorder, error, kind):
    """research.md, section 8: "the classes of spec 3, research.md, section 5, unchanged";
    the reason holds neither the text of the provider nor the key."""
    module = load()
    recorder.replies = [library_error(*error)]
    with pytest.raises(getattr(module, kind)) as failed:
        judge().judge(INSTRUCTIONS, MESSAGE, 30.0)
    assert type(failed.value) is getattr(module, kind)
    assert "the text of the provider" not in failed.value.reason
    assert INVENTED_KEY not in failed.value.reason
    assert len(recorder.requests) == 1


def test_a_call_that_ran_out_of_time_is_a_temporary_failure(recorder):
    import httpx2
    import openai

    recorder.replies = [
        openai.APITimeoutError(request=httpx2.Request("POST", "https://api.openai.com/v1"))
    ]
    with pytest.raises(load().TemporaryFailure):
        judge().judge(INSTRUCTIONS, MESSAGE, 0.5)


def test_no_key_is_read_before_the_first_call_and_then_it_is(recorder, monkeypatch):
    """Spec 3: "The client is made at the first call, and only then is `OPENAI_API_KEY`
    read"; without the key the first call names the missing setting."""
    settings = importlib.import_module("wixqa_rag.settings")
    monkeypatch.delenv("OPENAI_API_KEY")
    made = judge()
    assert made.model == "gpt-6.1-terra"
    assert recorder.clients_made == []
    with pytest.raises(settings.MissingSetting) as missing:
        made.judge(INSTRUCTIONS, MESSAGE, 30.0)
    assert missing.value.name == "OPENAI_API_KEY"
    assert recorder.clients_made == []
    monkeypatch.setenv("OPENAI_API_KEY", INVENTED_KEY)
    made.judge(INSTRUCTIONS, MESSAGE, 30.0)
    made.judge(INSTRUCTIONS, MESSAGE, 30.0)
    assert [c.get("api_key") for c in recorder.clients_made] == [INVENTED_KEY], "one client"


def test_judge_is_a_protocol_that_the_real_judge_meets():
    """contracts/records.md: `Judge` (protocol); plan.md: a `Judge` comes in as the
    pipeline's generator does, so the stand-in and the provider are the same to `judging`."""
    module = load()
    assert hasattr(module, "Judge")
    assert callable(getattr(module.OpenAIJudge, "judge", None))
