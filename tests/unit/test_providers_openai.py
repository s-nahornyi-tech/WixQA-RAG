"""The two real providers (task T052 of spec 3): `OpenAIQuestionEmbedder` and
`OpenAIGenerator` of `src/wixqa_rag/providers.py`, with a client double in place of the
library's client.

Covers:

- spec.md, FR-005: the request to the generation model consists of the instructions and of
  one message; it carries the limit on output tokens and the reasoning effort of the config,
  no temperature, no other randomness setting and no seed; prompt caching is switched off,
  and the provider's standard service tier is named;
- research.md, sections 1 (the Responses endpoint), 2 (`reasoning: {"effort": ...}`,
  `max_output_tokens`), 4 (`prompt_cache_options: {"mode": "explicit"}`, `service_tier`) and
  6 (the token counts that are read from a reply);
- contracts/pipeline.md, "`wixqa_rag.providers`": `EmbeddingReply`, `GenerationReply`, the
  two classes, and rules 1 to 3: one call is one request, no retry of the library; the
  client's timeout is `time_left`; "The client is made at the first call, and only then is
  `OPENAI_API_KEY` read".

    OpenAIQuestionEmbedder(model)             # .model, .embed(text, time_left)
    OpenAIGenerator(model, reasoning_effort, max_output_tokens, service_tier)
                                              # .model, .generate(instructions, message, time_left)

**The client double.** The contract gives the two classes no argument for a client, and it
says that the library is imported inside the function that makes the client. So the tests
replace `openai.OpenAI` itself: the double records the options it was made with and every
request. It reads a setting of the client where the library allows it: an option of the
constructor, an option of `with_options(...)`, or the option `timeout` of one request. A
test reads the timeout and the retries that are in force for a request, wherever they were
set. No request leaves the test, and the key is an invented text. The documents named are in
specs/003-end-to-end-skeleton/.
"""

import importlib
from types import SimpleNamespace

import pytest

INVENTED_KEY = "sk-invented-key-that-is-never-sent-9a3e7b"
QUESTION = "How do I connect a domain that I already own to my site?"
INSTRUCTIONS = "You answer questions from users of Wix, a website builder."
MESSAGE = (
    "Passages:\n\n[1] https://help.example.com/articles/hx-001\nConnect a domain you already "
    f"own\n1. Open Settings and go to Domains.\n\nQuestion: {QUESTION}"
)
VECTOR = [0.25, -0.5, 0.125, 0.0, 1.0, 0.75]
ANSWER = "Open Settings > Domains and select Connect a domain."


def load():
    """Import the module; it fails while `src/wixqa_rag/providers.py` does not exist."""
    return importlib.import_module("wixqa_rag.providers")


class Recorder:
    """Everything that the code under test did with the library's client."""

    def __init__(self) -> None:
        self.clients_made: list[dict] = []
        self.embedding_requests: list[dict] = []
        self.generation_requests: list[dict] = []
        # What the next requests return or raise, in order; the last one is repeated.
        self.embedding_replies: list = [embedding_reply()]
        self.generation_replies: list = [generation_reply()]

    def next_of(self, replies: list, made: int):
        found = replies[min(made, len(replies)) - 1]
        if isinstance(found, Exception):
            raise found
        return found


class ClientDouble:
    """Stands for `openai.OpenAI`."""

    def __init__(self, recorder: Recorder, options: dict) -> None:
        self._recorder = recorder
        self._options = options
        self.embeddings = SimpleNamespace(create=self._embed)
        self.responses = SimpleNamespace(create=self._respond)

    def with_options(self, **options):
        return ClientDouble(self._recorder, self._options | options)

    def _in_force(self, request: dict) -> dict:
        """A request with the timeout and the retries that hold for it."""
        request = dict(request)
        request.setdefault("timeout", self._options.get("timeout"))
        return {"request": request, "max_retries": self._options.get("max_retries")}

    def _embed(self, **request):
        self._recorder.embedding_requests.append(self._in_force(request))
        made = len(self._recorder.embedding_requests)
        return self._recorder.next_of(self._recorder.embedding_replies, made)

    def _respond(self, **request):
        self._recorder.generation_requests.append(self._in_force(request))
        made = len(self._recorder.generation_requests)
        return self._recorder.next_of(self._recorder.generation_replies, made)


def embedding_reply(prompt_tokens: int = 13, model: str = "text-embedding-3-small-reported"):
    """A reply of the Embeddings endpoint, as far as research.md, section 6, reads it. The
    total differs from the prompt tokens here, so that a test sees which field was read."""
    return SimpleNamespace(
        model=model,
        data=[SimpleNamespace(index=0, embedding=list(VECTOR), object="embedding")],
        usage=SimpleNamespace(prompt_tokens=prompt_tokens, total_tokens=prompt_tokens + 100),
    )


def generation_reply(
    text: str = ANSWER,
    *,
    model: str = "gpt-6-luna-reported",
    tier: str = "default",
    tokens: tuple[int, int] = (1535, 300),
    details: tuple[int, int, int] = (0, 0, 0),
):
    """A reply of the Responses endpoint, as far as research.md, section 6, reads it: the
    text, as `output_text` and as the one message of `output`; the model; the tier; and the
    usage with its three detail counts (cached, cache-write, reasoning)."""
    return SimpleNamespace(
        id="resp_invented",
        model=model,
        status="completed",
        incomplete_details=None,
        error=None,
        output=[
            SimpleNamespace(
                type="message",
                role="assistant",
                content=[SimpleNamespace(type="output_text", text=text)],
            )
        ],
        output_text=text,
        service_tier=tier,
        usage=SimpleNamespace(
            input_tokens=tokens[0],
            output_tokens=tokens[1],
            total_tokens=tokens[0] + tokens[1],
            input_tokens_details=SimpleNamespace(
                cached_tokens=details[0], cache_write_tokens=details[1]
            ),
            output_tokens_details=SimpleNamespace(reasoning_tokens=details[2]),
        ),
    )


@pytest.fixture
def recorder(monkeypatch) -> Recorder:
    """Replace `openai.OpenAI` by the double and set an invented key."""
    import openai

    found = Recorder()

    def make(**options):
        found.clients_made.append(options)
        return ClientDouble(found, options)

    monkeypatch.setattr(openai, "OpenAI", make)
    monkeypatch.setenv("OPENAI_API_KEY", INVENTED_KEY)
    return found


def embedder():
    return load().OpenAIQuestionEmbedder("text-embedding-3-small")


def generator(effort: str = "none", output_tokens: int = 1000, tier: str = "default"):
    return load().OpenAIGenerator("gpt-6-luna", effort, output_tokens, tier)


def the_one_message(request: dict) -> str:
    """The text of the one message of a request to the Responses endpoint. The library takes
    `input` as a text, or as a list of messages whose content is a text or a list of parts."""
    given = request["input"]
    if isinstance(given, str):
        return given
    assert isinstance(given, list) and len(given) == 1, f"one message, got {given!r}"
    (message,) = given
    assert message.get("role") == "user", f"the message is the user's: {message!r}"
    content = message["content"]
    if isinstance(content, str):
        return content
    assert isinstance(content, list) and len(content) == 1, f"one part, got {content!r}"
    assert content[0].get("type") == "input_text"
    return content[0]["text"]


# --- The embedder of questions ------------------------------------------------------------------


def test_embed_sends_one_request_with_the_model_and_the_text(recorder):
    """tasks.md, T052: "`OpenAIQuestionEmbedder.embed` sends one request with the model and
    the text"; FR-003: the text of the question, as published; FR-001: the question is
    embedded once."""
    embedder().embed(QUESTION, 58.0)

    assert len(recorder.embedding_requests) == 1
    assert recorder.generation_requests == []
    request = recorder.embedding_requests[0]["request"]
    assert request["model"] == "text-embedding-3-small"
    assert request["input"] in (QUESTION, [QUESTION])


def test_embed_returns_the_vector_the_prompt_tokens_and_the_reported_model(recorder):
    """tasks.md, T052: "returns the vector, `usage.prompt_tokens` and the reported model";
    research.md, section 6; contracts/pipeline.md, `EmbeddingReply`."""
    recorder.embedding_replies = [embedding_reply(prompt_tokens=13)]

    reply = embedder().embed(QUESTION, 58.0)

    assert isinstance(reply, load().EmbeddingReply)
    assert list(reply.vector) == VECTOR
    assert reply.input_tokens == 13
    assert reply.model == "text-embedding-3-small-reported"


def test_the_embedder_names_its_model():
    """contracts/pipeline.md, `QuestionEmbedder`: `model` (text), the name that is sent."""
    assert embedder().model == "text-embedding-3-small"
    assert load().OpenAIQuestionEmbedder("another-model").model == "another-model"


def test_the_text_of_a_question_is_sent_as_published(recorder):
    """FR-003: "the text of the question, as published": nothing is stripped or joined."""
    text = "  A question\nof two lines — für 96 €?  "

    embedder().embed(text, 58.0)

    assert recorder.embedding_requests[0]["request"]["input"] in (text, [text])


# --- The generator: the request -----------------------------------------------------------------


def test_generate_sends_one_request_to_the_responses_endpoint(recorder):
    """research.md, section 1: the Responses endpoint; contracts/pipeline.md, rule 1: "One
    call of `embed` or `generate` is one request to the provider"."""
    generator().generate(INSTRUCTIONS, MESSAGE, 57.2)

    assert len(recorder.generation_requests) == 1
    assert recorder.embedding_requests == []


def test_generate_sends_the_instructions_and_one_message(recorder):
    """tasks.md, T052: "`OpenAIGenerator.generate` sends the instructions, one message";
    FR-005: "MUST consist of the instructions and of one message, and of nothing else". The
    message is sent as it was composed."""
    generator().generate(INSTRUCTIONS, MESSAGE, 57.2)

    request = recorder.generation_requests[0]["request"]
    assert request["model"] == "gpt-6-luna"
    assert request["instructions"] == INSTRUCTIONS
    assert the_one_message(request) == MESSAGE


def test_generate_sends_the_settings_of_the_config(recorder):
    """tasks.md, T052: "`reasoning.effort`, `max_output_tokens`, `prompt_cache_options` with
    the mode `explicit`, `service_tier`"; research.md, sections 2 and 4."""
    generator("none", 1000, "default").generate(INSTRUCTIONS, MESSAGE, 57.2)

    request = recorder.generation_requests[0]["request"]
    assert dict(request["reasoning"]) == {"effort": "none"}
    assert request["max_output_tokens"] == 1000
    assert dict(request["prompt_cache_options"]) == {"mode": "explicit"}
    assert request["service_tier"] == "default"


def test_generate_sends_the_values_it_was_made_with(recorder):
    """data-model.md, `generation.reasoning_effort`: "Sent as it stands"; the limit on output
    tokens and the tier are those of the config, not fixed texts of the code."""
    generator("low", 300, "another-tier").generate(INSTRUCTIONS, MESSAGE, 57.2)

    request = recorder.generation_requests[0]["request"]
    assert dict(request["reasoning"]) == {"effort": "low"}
    assert request["max_output_tokens"] == 300
    assert request["service_tier"] == "another-tier"


def test_generate_sends_no_temperature_no_seed_and_nothing_else(recorder):
    """tasks.md, T052: "no temperature and no seed"; FR-005: "it carries no temperature, no
    other randomness setting and no seed", and the request consists "of nothing else": no
    tool, no earlier turn, no cache key or breakpoint (research.md, section 4: "with no cache
    breakpoint anywhere in the request"), and no stream."""
    generator().generate(INSTRUCTIONS, MESSAGE, 57.2)

    request = recorder.generation_requests[0]["request"]
    assert set(request) <= {
        "model",
        "instructions",
        "input",
        "reasoning",
        "max_output_tokens",
        "prompt_cache_options",
        "service_tier",
        "timeout",
    }, sorted(request)
    for name in ("temperature", "top_p", "seed", "tools", "previous_response_id", "stream"):
        assert name not in request


def test_the_generator_names_its_model():
    """contracts/pipeline.md, `Generator`: `model` (text)."""
    assert generator().model == "gpt-6-luna"


# --- The generator: the reply -------------------------------------------------------------------


def test_generate_returns_the_text_the_token_counts_the_model_and_the_tier(recorder):
    """tasks.md, T052: "returns the text, the two token counts, the model, the tier and the
    three detail counts"; research.md, section 6: `usage.input_tokens`,
    `usage.output_tokens`; contracts/pipeline.md, `GenerationReply`."""
    recorder.generation_replies = [generation_reply(tokens=(1535, 300))]

    reply = generator().generate(INSTRUCTIONS, MESSAGE, 57.2)

    assert isinstance(reply, load().GenerationReply)
    assert reply.text == ANSWER
    assert (reply.input_tokens, reply.output_tokens) == (1535, 300)
    assert reply.model == "gpt-6-luna-reported"
    assert reply.service_tier == "default"
    assert not reply.cut_off
    assert (reply.cached_tokens, reply.cache_write_tokens, reply.reasoning_tokens) == (0, 0, 0)


def test_generate_returns_what_the_reply_reports_and_not_what_was_asked_for(recorder):
    """research.md, section 4: "An entry records what the reply reports: the service tier,
    the cached tokens and the cache-write tokens"; section 6: the reasoning tokens. A reply
    with another tier and with detail counts above zero is returned as it is, so that the
    command can count it as a reply off price."""
    recorder.generation_replies = [
        generation_reply(tier="priority", tokens=(2000, 450), details=(1024, 512, 64))
    ]

    reply = generator("none", 1000, "default").generate(INSTRUCTIONS, MESSAGE, 57.2)

    assert reply.service_tier == "priority"
    assert (reply.cached_tokens, reply.cache_write_tokens, reply.reasoning_tokens) == (
        1024,
        512,
        64,
    )
    assert (reply.input_tokens, reply.output_tokens) == (2000, 450)


def test_the_answer_is_returned_as_the_model_returned_it(recorder):
    """FR-006: "The answer is the text that the generation model returned, recorded as
    returned": white space at its two ends stays."""
    text = "\n 1. Open Settings.\n 2. Select Connect a domain. — 96 €\n\n"
    recorder.generation_replies = [generation_reply(text)]

    assert generator().generate(INSTRUCTIONS, MESSAGE, 57.2).text == text


# --- The client: no retries, the time left, the key ---------------------------------------------


def test_the_client_is_made_with_no_retries_of_the_library(recorder):
    """tasks.md, T052: "the client is made with no retries of the library"; research.md,
    section 5: "the library's own retries are switched off (`max_retries=0`), so that every
    request is one model call that FR-008 counts"."""
    embedder().embed(QUESTION, 58.0)
    generator().generate(INSTRUCTIONS, MESSAGE, 57.2)

    assert recorder.embedding_requests[0]["max_retries"] == 0
    assert recorder.generation_requests[0]["max_retries"] == 0


@pytest.mark.parametrize("time_left", [58.0, 0.75, 2])
def test_the_time_left_is_the_timeout_of_the_request(recorder, time_left):
    """tasks.md, T052: "and with `time_left` as its timeout"; contracts/pipeline.md, rule 2:
    "the client's timeout is `time_left`"; research.md, section 9: "every call gets the time
    left of its question as its own limit"."""
    embedder().embed(QUESTION, time_left)
    generator().generate(INSTRUCTIONS, MESSAGE, time_left)

    assert recorder.embedding_requests[0]["request"]["timeout"] == time_left
    assert recorder.generation_requests[0]["request"]["timeout"] == time_left


def test_each_call_has_its_own_time_left(recorder):
    """The time left shrinks from one call of a question to the next: the second request has
    the second limit, although the client was made at the first call."""
    one = generator()

    one.generate(INSTRUCTIONS, MESSAGE, 57.2)
    one.generate(INSTRUCTIONS, MESSAGE, 12.5)

    timeouts = [found["request"]["timeout"] for found in recorder.generation_requests]
    assert timeouts == [57.2, 12.5]
    assert [found["max_retries"] for found in recorder.generation_requests] == [0, 0]


def test_the_key_is_read_from_the_environment_and_given_to_the_client(recorder):
    """FR-030: "The provider key ... MUST be read from the environment"; the client gets it
    as its key."""
    embedder().embed(QUESTION, 58.0)

    assert [made.get("api_key") for made in recorder.clients_made] == [INVENTED_KEY]


def test_no_client_is_made_and_no_key_is_read_before_the_first_call(recorder, monkeypatch):
    """tasks.md, T052: "the key is read at the first call only"; contracts/pipeline.md, rule
    3: "The client is made at the first call, and only then is `OPENAI_API_KEY` read". Making
    the two objects and reading their model needs no key."""
    monkeypatch.delenv("OPENAI_API_KEY")

    one, other = embedder(), generator()

    assert (one.model, other.model) == ("text-embedding-3-small", "gpt-6-luna")
    assert recorder.clients_made == []


@pytest.mark.parametrize("which", ["embedder", "generator"])
def test_the_first_call_without_a_key_names_the_missing_setting(recorder, monkeypatch, which):
    """Rule 3, as in `embedding.Embedder`: without the key the first call raises
    `settings.MissingSetting`, which names the variable, and no client is made."""
    settings = importlib.import_module("wixqa_rag.settings")
    one, other = embedder(), generator()
    monkeypatch.delenv("OPENAI_API_KEY")

    with pytest.raises(settings.MissingSetting) as missing:
        if which == "embedder":
            one.embed(QUESTION, 58.0)
        else:
            other.generate(INSTRUCTIONS, MESSAGE, 57.2)

    assert missing.value.name == "OPENAI_API_KEY"
    assert recorder.clients_made == []


def test_the_client_is_made_once_for_all_calls_of_one_object(recorder):
    """Rule 3: "The client is made at the first call": the second call makes no second
    client."""
    one, other = embedder(), generator()

    for _ in range(3):
        one.embed(QUESTION, 58.0)
        other.generate(INSTRUCTIONS, MESSAGE, 57.2)

    assert len(recorder.clients_made) == 2, "one client for the embedder, one for the generator"
    assert len(recorder.embedding_requests) == len(recorder.generation_requests) == 3


# --- A failed call: one request, and the failure of the contract --------------------------------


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
@pytest.mark.parametrize("which", ["embedder", "generator"])
def test_a_failed_call_raises_one_of_the_three_and_is_not_tried_again(recorder, which, error, kind):
    """contracts/pipeline.md, `QuestionEmbedder` and `Generator`: each "returns ... or raises
    one of the three"; rule 1: "Neither waits and tries again": after a failure there is
    still one request. The reason is not the text of the library's error (rule 5)."""
    module = load()
    raised = library_error(*error)
    recorder.embedding_replies = [raised]
    recorder.generation_replies = [raised]

    with pytest.raises(getattr(module, kind)) as failed:
        if which == "embedder":
            embedder().embed(QUESTION, 58.0)
        else:
            generator().generate(INSTRUCTIONS, MESSAGE, 57.2)

    assert type(failed.value) is getattr(module, kind)
    assert "the text of the provider" not in failed.value.reason
    assert INVENTED_KEY not in failed.value.reason
    requests = recorder.embedding_requests if which == "embedder" else recorder.generation_requests
    assert len(requests) == 1


@pytest.mark.parametrize("which", ["embedder", "generator"])
def test_a_call_that_ran_out_of_time_raises_a_temporary_failure(recorder, which):
    """contracts/pipeline.md, rule 2: "A call that ran out of time raises
    `TemporaryFailure`"."""
    import httpx2
    import openai

    raised = openai.APITimeoutError(
        request=httpx2.Request("POST", "https://api.openai.com/v1/responses")
    )
    recorder.embedding_replies = [raised]
    recorder.generation_replies = [raised]

    with pytest.raises(load().TemporaryFailure):
        if which == "embedder":
            embedder().embed(QUESTION, 0.5)
        else:
            generator().generate(INSTRUCTIONS, MESSAGE, 0.5)


def test_a_call_after_a_failed_call_is_a_new_request(recorder):
    """FR-008: the pipeline makes a further attempt itself; the generator answers it with a
    new request and its reply."""
    recorder.generation_replies = [library_error("InternalServerError", 500), generation_reply()]
    one = generator()

    with pytest.raises(load().TemporaryFailure):
        one.generate(INSTRUCTIONS, MESSAGE, 57.2)
    reply = one.generate(INSTRUCTIONS, MESSAGE, 55.0)

    assert reply.text == ANSWER
    assert len(recorder.generation_requests) == 2
