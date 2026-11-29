"""Which failures of a model call are temporary, about the run, or for good (task T051 of
spec 3): `classify` of `src/wixqa_rag/providers.py`, and what the generator makes of an
incomplete reply.

Covers:

- spec.md, FR-007 (a failure that concerns the run as a whole is not a status of a question),
  FR-008 (a call that fails temporarily: "the provider reports a rate limit, an overload or
  an error on its side, or the connection breaks"; every other failure is not tried again)
  and FR-030 (no secret in the reason of a failed question);
- research.md, section 5: every row of the table of the three classes;
- contracts/pipeline.md, "`wixqa_rag.providers`": `TemporaryFailure`, `FailureForGood`,
  `RunFailure`, each with a `reason`, and `classify(error)`, which "returns the exception to
  raise"; rules 2, 4 and 5.

The errors are those of the `openai` library at the pinned version, built here with the
status and the error code that the provider would send; no request leaves the test. An
incomplete reply is not an error of the library, and the contract does not say in which form
`classify` would take one, so the three cases of a reply (`max_output_tokens` with text and
without, and `content_filter`) are shown on `OpenAIGenerator.generate` with a client double,
which is where rule 4 of the contract places them. The documents named are in
specs/003-end-to-end-skeleton/.
"""

import importlib
from types import SimpleNamespace

import pytest

# A text that stands for what a library's error can carry: the message of the provider, with
# a part of a key and of an address. No reason may repeat it (FR-030; rule 5).
SECRET_TEXT = "Incorrect API key provided: sk-invented-0123456789abcdef at https://user:pass@host"
INVENTED_KEY = "sk-invented-key-that-is-never-recorded-6f1d2c"

BILLING_CODES = (
    "insufficient_quota",
    "credit_balance_exhausted",
    "organization_spend_limit_exceeded",
    "project_spend_limit_exceeded",
    "organization_usage_limit_exceeded",
)


def load():
    """Import the module; it fails while `src/wixqa_rag/providers.py` does not exist."""
    return importlib.import_module("wixqa_rag.providers")


def request():
    import httpx2

    return httpx2.Request("POST", "https://api.openai.com/v1/responses")


def status_error(name: str, status: int, code: str | None = None):
    """An error of the library for an HTTP status, with the error code of the provider."""
    import httpx2
    import openai

    kind = getattr(openai, name)
    body = {"message": SECRET_TEXT, "type": "invalid_request_error", "code": code}
    return kind(SECRET_TEXT, response=httpx2.Response(status, request=request()), body=body)


def connection_error():
    import openai

    return openai.APIConnectionError(message=SECRET_TEXT, request=request())


def timeout_error():
    import openai

    return openai.APITimeoutError(request=request())


def unreadable_reply():
    import httpx2
    import openai

    return openai.APIResponseValidationError(
        response=httpx2.Response(200, request=request()), body=None, message=SECRET_TEXT
    )


# research.md, section 5, the table: the row "Temporary".
TEMPORARY = {
    "a rate limit (429)": lambda: status_error("RateLimitError", 429, "rate_limit_exceeded"),
    "a rate limit without a code (429)": lambda: status_error("RateLimitError", 429),
    "an error of the provider (500)": lambda: status_error("InternalServerError", 500),
    "a bad gateway (502)": lambda: status_error("InternalServerError", 502),
    "an overload (503)": lambda: status_error("InternalServerError", 503, "server_is_overloaded"),
    "a gateway timeout (504)": lambda: status_error("InternalServerError", 504),
    "a request timeout (408)": lambda: status_error("APIStatusError", 408),
    "a conflict (409)": lambda: status_error("ConflictError", 409),
    "a broken connection": connection_error,
}
# The row "About the run".
ABOUT_THE_RUN = {
    "a rejected key (401)": lambda: status_error("AuthenticationError", 401, "invalid_api_key"),
    "no permission (403)": lambda: status_error("PermissionDeniedError", 403),
    "an unknown model (404)": lambda: status_error("NotFoundError", 404, "model_not_found"),
} | {
    f"429 with {code}": (lambda code=code: status_error("RateLimitError", 429, code))
    for code in BILLING_CODES
}
# The row "For good", as far as the library raises an error for it.
FOR_GOOD = {
    "a bad request (400)": lambda: status_error("BadRequestError", 400, "invalid_request_error"),
    "an unprocessable request (422)": lambda: status_error("UnprocessableEntityError", 422),
    "a reply the library cannot read": unreadable_reply,
}
STATUS_OF = {
    "a rate limit (429)": 429,
    "an error of the provider (500)": 500,
    "an overload (503)": 503,
    "a request timeout (408)": 408,
    "a conflict (409)": 409,
    "a rejected key (401)": 401,
    "no permission (403)": 403,
    "an unknown model (404)": 404,
    "429 with insufficient_quota": 429,
    "a bad request (400)": 400,
    "an unprocessable request (422)": 422,
}
EVERY_ERROR = TEMPORARY | ABOUT_THE_RUN | FOR_GOOD | {"a call that ran out of time": timeout_error}


def assert_reason(failure) -> None:
    """contracts/pipeline.md: "`reason` is one line without a secret"; rule 5: it "never
    holds the text of a library's error as it stands"."""
    reason = failure.reason
    assert isinstance(reason, str) and reason.strip(), "a reason is a text"
    assert "\n" not in reason and "\r" not in reason, "one line"
    assert SECRET_TEXT not in reason
    for part in ("sk-invented", "user:pass", "Incorrect API key"):
        assert part not in reason, f"the reason repeats the text of the library's error: {reason}"


# --- The three exceptions -----------------------------------------------------------------------


def test_the_three_failures_are_three_kinds_of_exception():
    """contracts/pipeline.md: `TemporaryFailure`, `FailureForGood` and `RunFailure`. The
    pipeline tells them apart by their class, so none is a kind of another."""
    module = load()
    kinds = (module.TemporaryFailure, module.FailureForGood, module.RunFailure)

    for kind in kinds:
        assert issubclass(kind, Exception)
        for other in kinds:
            assert kind is other or not issubclass(kind, other)


@pytest.mark.parametrize("name", ["TemporaryFailure", "FailureForGood", "RunFailure"])
def test_a_failure_is_made_with_its_reason(name):
    """contracts/pipeline.md: each of the three has `reason`, "one line without a secret". A
    stand-in and a test make one with the reason as its one argument."""
    failure = getattr(load(), name)("the provider reported a rate limit (HTTP 429)")

    assert failure.reason == "the provider reported a rate limit (HTTP 429)"


# --- `classify`: the table of research.md, section 5 --------------------------------------------


@pytest.mark.parametrize("case", TEMPORARY)
def test_a_temporary_failure_is_classified_as_one(case):
    """research.md, section 5, "Temporary": "`RateLimitError` (HTTP 429) whose error code is
    not about billing; `InternalServerError` (HTTP 500 and above, with 503
    `server_is_overloaded`); HTTP 408 and 409; `APIConnectionError` that is not a timeout"
    (FR-008)."""
    module = load()

    failure = module.classify(TEMPORARY[case]())

    assert type(failure) is module.TemporaryFailure, f"{case}: {failure!r}"
    assert_reason(failure)


@pytest.mark.parametrize("case", ABOUT_THE_RUN)
def test_a_failure_about_the_run_is_classified_as_one(case):
    """research.md, section 5, "About the run": "`AuthenticationError` (401),
    `PermissionDeniedError` (403), `NotFoundError` (404, the model is not known), and a 429
    whose code is `insufficient_quota`, `credit_balance_exhausted`,
    `organization_spend_limit_exceeded`, `project_spend_limit_exceeded` or
    `organization_usage_limit_exceeded`" (FR-007)."""
    module = load()

    failure = module.classify(ABOUT_THE_RUN[case]())

    assert type(failure) is module.RunFailure, f"{case}: {failure!r}"
    assert_reason(failure)


@pytest.mark.parametrize("case", FOR_GOOD)
def test_a_failure_for_good_is_classified_as_one(case):
    """research.md, section 5, "For good": "`BadRequestError` (400),
    `UnprocessableEntityError` (422), a reply the library cannot read". The question ends as
    `error`."""
    module = load()

    failure = module.classify(FOR_GOOD[case]())

    assert type(failure) is module.FailureForGood, f"{case}: {failure!r}"
    assert_reason(failure)


def test_a_call_that_ran_out_of_time_is_a_temporary_failure():
    """contracts/pipeline.md, rule 2: "A call that ran out of time raises `TemporaryFailure`;
    the caller sees that the time of the question is over." The library raises
    `APITimeoutError`, a kind of `APIConnectionError`, for it."""
    module = load()

    failure = module.classify(timeout_error())

    assert type(failure) is module.TemporaryFailure
    assert_reason(failure)


def test_an_error_that_the_table_does_not_list_is_for_good():
    """FR-008: "Every other failure is not tried again." An error that is none of the
    library's listed ones, here a `ValueError` and a status that no row names, ends the
    question as `error`, and its text is not repeated."""
    module = load()

    for error in (ValueError(SECRET_TEXT), status_error("APIStatusError", 418)):
        failure = module.classify(error)
        assert type(failure) is module.FailureForGood, repr(failure)
        assert_reason(failure)


@pytest.mark.parametrize("case", STATUS_OF)
def test_the_reason_names_the_http_status(case):
    """contracts/pipeline.md, rule 5: the reason "names the kind of failure and the HTTP
    status, for example `the provider reported a rate limit (HTTP 429)`"."""
    failure = load().classify(EVERY_ERROR[case]())

    assert f"HTTP {STATUS_OF[case]}" in failure.reason, failure.reason


def test_the_reason_of_a_rate_limit_is_the_example_of_the_contract():
    """contracts/pipeline.md, rule 5, the example."""
    failure = load().classify(status_error("RateLimitError", 429, "rate_limit_exceeded"))

    assert failure.reason == "the provider reported a rate limit (HTTP 429)"


@pytest.mark.parametrize("case", EVERY_ERROR)
def test_no_reason_holds_the_text_of_the_error_or_the_value_of_a_setting(case, monkeypatch):
    """tasks.md, T051: "`reason` never holds the text of the library's error or a value of a
    setting" (FR-030; contracts/pipeline.md, rule 5). The key and the connection string are
    set to invented values while the error is classified."""
    monkeypatch.setenv("OPENAI_API_KEY", INVENTED_KEY)
    monkeypatch.setenv("DATABASE_URL", "postgresql://invented-user:invented-word@store.invalid/db")

    failure = load().classify(EVERY_ERROR[case]())

    assert_reason(failure)
    assert INVENTED_KEY not in failure.reason
    assert "invented-word" not in failure.reason and "store.invalid" not in failure.reason
    assert INVENTED_KEY not in str(failure) and SECRET_TEXT not in str(failure)


def test_classify_returns_the_failure_and_does_not_raise_it():
    """contracts/pipeline.md, `classify(error)`: "returns the exception to raise"."""
    module = load()

    failure = module.classify(status_error("InternalServerError", 500))

    assert isinstance(failure, Exception)
    with pytest.raises(module.TemporaryFailure):
        raise failure


# --- An incomplete reply (research.md, sections 2 and 5; contracts/pipeline.md, rule 4) ---------


def reply(text: str | None, status: str = "completed", why: str | None = None):
    """What `client.responses.create` returns, as far as the generator reads it: the text
    (as `output_text` and as the one message of `output`), the status with its reason, the
    model, the tier and the usage."""
    content = [] if text is None else [SimpleNamespace(type="output_text", text=text)]
    return SimpleNamespace(
        id="resp_invented",
        model="gpt-6-luna",
        status=status,
        incomplete_details=None if why is None else SimpleNamespace(reason=why),
        error=None,
        output=[SimpleNamespace(type="message", role="assistant", content=content)],
        output_text="" if text is None else text,
        service_tier="default",
        usage=SimpleNamespace(
            input_tokens=900,
            output_tokens=300,
            total_tokens=1200,
            input_tokens_details=SimpleNamespace(cached_tokens=0, cache_write_tokens=0),
            output_tokens_details=SimpleNamespace(reasoning_tokens=0),
        ),
    )


def generate_with(monkeypatch, returned):
    """Call the real generator once, with a client double that returns the reply."""
    import openai

    monkeypatch.setenv("OPENAI_API_KEY", INVENTED_KEY)

    class Client:
        def __init__(self, **options):
            self.responses = SimpleNamespace(create=lambda **request: returned)

        def with_options(self, **options):
            return self

    monkeypatch.setattr(openai, "OpenAI", Client)
    generator = load().OpenAIGenerator("gpt-6-luna", "none", 300, "default")
    return generator.generate("Instructions.", "Passages:\n\nQuestion: Why?", 30.0)


def test_a_reply_cut_off_at_the_limit_with_text_is_an_answer_that_was_cut_off(monkeypatch):
    """tasks.md, T051: "an incomplete reply for `max_output_tokens` with text"; research.md,
    section 2: "Such a reply with text is an answer that was cut off"; contracts/pipeline.md,
    rule 4: it "is returned with `cut_off` set"."""
    found = generate_with(
        monkeypatch, reply("Open Settings and", "incomplete", "max_output_tokens")
    )

    assert found.text == "Open Settings and"
    assert found.cut_off
    assert (found.input_tokens, found.output_tokens) == (900, 300)


def test_a_reply_cut_off_at_the_limit_without_text_fails_for_good(monkeypatch):
    """tasks.md, T051: "and without"; research.md, section 2: "without text it is an
    `error`"; rule 4: "A reply without text raises `FailureForGood`." """
    with pytest.raises(load().FailureForGood) as failed:
        generate_with(monkeypatch, reply(None, "incomplete", "max_output_tokens"))

    assert_reason(failed.value)


def test_a_reply_stopped_by_the_content_filter_fails_for_good(monkeypatch):
    """tasks.md, T051: "and for `content_filter`"; research.md, section 5, "For good": "a
    reply with the status `incomplete` for `content_filter`", also when it holds a text."""
    with pytest.raises(load().FailureForGood) as failed:
        generate_with(monkeypatch, reply("A part of an answer", "incomplete", "content_filter"))

    assert_reason(failed.value)


def test_a_complete_reply_without_text_fails_for_good(monkeypatch):
    """research.md, section 5, "For good": "a reply without text"; spec.md, edge cases: "The
    output cannot be read: the status is `error`." """
    with pytest.raises(load().FailureForGood) as failed:
        generate_with(monkeypatch, reply(None))

    assert_reason(failed.value)


def test_a_complete_reply_with_text_is_not_cut_off(monkeypatch):
    """The counterpart: a reply with the status `completed` is returned whole."""
    found = generate_with(monkeypatch, reply("Open Settings > Domains."))

    assert found.text == "Open Settings > Domains."
    assert not found.cut_off
