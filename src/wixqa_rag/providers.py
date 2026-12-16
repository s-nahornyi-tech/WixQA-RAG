"""The seam to the two providers of the pipeline (specs/003-end-to-end-skeleton:
contracts/pipeline.md, "`wixqa_rag.providers`"; research.md, sections 1, 2, 4, 5, 6 and 12),
and to the judge (specs/009-judge-and-calibration: contracts/records.md, "The request to the
provider"; research.md, sections 1 to 4 and 8).

What an embedder of questions, a generator and a judge return and raise, the three real ones,
and the class of every failure. One call of `embed`, `generate` or `judge` is one request to
the provider: none waits and tries again, and each gives the request the time left of its
question, or of its request of a judging, as its timeout. The client is made at the first
call, and only then is `OPENAI_API_KEY` read.

A `reason` names the kind of a failure and its HTTP status. It never holds the text of a
library's error, which can carry a part of a key or of an address.
"""

from dataclasses import dataclass
from typing import Protocol

from wixqa_rag import judgeconfig, settings

# research.md, section 5: the error codes of a 429 that are about billing, not about a rate.
_BILLING_CODES = (
    "insufficient_quota",
    "credit_balance_exhausted",
    "organization_spend_limit_exceeded",
    "project_spend_limit_exceeded",
    "organization_usage_limit_exceeded",
)
_OVERLOADED = 503


@dataclass(frozen=True)
class EmbeddingReply:
    """The reply to the embedding of one question."""

    vector: list[float]
    input_tokens: int
    # The model name in the reply.
    model: str


@dataclass(frozen=True)
class EmbeddingsReply:
    """The reply to the embedding of several texts in one call: one vector per text, in the
    order of the texts (specs/017-exp-query-decomposition, FR-003)."""

    vectors: list[list[float]]
    input_tokens: int
    # The model name in the reply.
    model: str


@dataclass(frozen=True)
class GenerationReply:
    """The reply of the generation model, with what it reports besides the text."""

    text: str
    input_tokens: int
    output_tokens: int
    # The model name in the reply.
    model: str
    # Whether the reply was cut off at the limit on output tokens.
    cut_off: bool
    service_tier: str | None
    cached_tokens: int
    cache_write_tokens: int
    reasoning_tokens: int


class _WithReason:
    """A failure is made with its reason: one line without a secret."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


# The three are told apart by their class, so none is a kind of another.
class TemporaryFailure(_WithReason, Exception):
    """The call failed in a way that is tried again (FR-008)."""


class FailureForGood(_WithReason, Exception):
    """The call failed in a way that is not tried again: the question ends as `error`."""


class RunFailure(_WithReason, Exception):
    """The failure concerns the run as a whole (FR-007)."""


class QuestionEmbedder(Protocol):
    """Embeds one question per call."""

    model: str

    def embed(self, text: str, time_left: float) -> EmbeddingReply: ...

    # Several texts in one call (specs/017-exp-query-decomposition); only a run with the
    # setting `retrieval.queries` calls it.
    def embed_all(self, texts: list[str], time_left: float) -> EmbeddingsReply: ...


class Generator(Protocol):
    """Answers one request per call."""

    model: str

    def generate(self, instructions: str, message: str, time_left: float) -> GenerationReply: ...


def _is_a(error: BaseException, name: str) -> bool:
    """Whether an error is of a class of that name. The classes of the library are told by
    their names, so the library is imported only where its client is made."""
    return any(kind.__name__ == name for kind in type(error).__mro__)


def classify(error: BaseException) -> Exception:
    """The class of a library error, by the table of research.md, section 5: returns the
    exception to raise. An error that the table does not list is a failure for good."""
    status = getattr(error, "status_code", None)
    if not isinstance(status, int) or isinstance(status, bool):
        if _is_a(error, "APITimeoutError"):
            return TemporaryFailure("the call to the provider ran out of time")
        if _is_a(error, "APIConnectionError"):
            return TemporaryFailure("the connection to the provider broke")
        if _is_a(error, "APIResponseValidationError"):
            return FailureForGood("the provider sent a reply that cannot be read")
        return FailureForGood(f"the call to the provider failed ({type(error).__name__})")

    http = f"(HTTP {status})"
    if status == 429:
        if getattr(error, "code", None) in _BILLING_CODES:
            return RunFailure(f"the provider reported an exhausted quota {http}")
        return TemporaryFailure(f"the provider reported a rate limit {http}")
    if status == 401:
        return RunFailure(f"the provider rejected the key {http}")
    if status == 403:
        return RunFailure(f"the provider refused the permission {http}")
    if status == 404:
        return RunFailure(f"the provider does not know the model {http}")
    if status == _OVERLOADED:
        return TemporaryFailure(f"the provider reported an overload {http}")
    if status >= 500:
        return TemporaryFailure(f"the provider reported an error on its side {http}")
    if status == 408:
        return TemporaryFailure(f"the provider reported a request timeout {http}")
    if status == 409:
        return TemporaryFailure(f"the provider reported a conflict {http}")
    if status == 400:
        return FailureForGood(f"the provider rejected the request {http}")
    if status == 422:
        return FailureForGood(f"the provider could not process the request {http}")
    return FailureForGood(f"the call to the provider failed {http}")


class _OpenAI:
    """The client of the library, made at the first call, without retries of the library."""

    def __init__(self) -> None:
        self._client = None

    def _the_client(self):
        if self._client is None:
            api_key = settings.openai_api_key()
            import openai

            self._client = openai.OpenAI(api_key=api_key, max_retries=0)
        return self._client


class OpenAIQuestionEmbedder(_OpenAI):
    """The real embedder of questions: one request to the Embeddings endpoint per call."""

    def __init__(self, model: str) -> None:
        super().__init__()
        self.model = model

    def embed(self, text: str, time_left: float) -> EmbeddingReply:
        client = self._the_client()
        try:
            response = client.embeddings.create(model=self.model, input=text, timeout=time_left)
            (item,) = response.data
            return EmbeddingReply(
                vector=list(item.embedding),
                input_tokens=response.usage.prompt_tokens,
                model=response.model,
            )
        except Exception as error:
            raise classify(error) from None

    def embed_all(self, texts: list[str], time_left: float) -> EmbeddingsReply:
        """One request with the texts as a list; the vectors in the order of the texts, by
        the `index` of each item (specs/017-exp-query-decomposition, FR-003)."""
        client = self._the_client()
        try:
            response = client.embeddings.create(
                model=self.model, input=list(texts), timeout=time_left
            )
        except Exception as error:
            raise classify(error) from None
        try:
            items = sorted(response.data, key=lambda item: item.index)
            if [item.index for item in items] != list(range(len(texts))):
                raise ValueError("another number of vectors")
            return EmbeddingsReply(
                vectors=[list(item.embedding) for item in items],
                input_tokens=response.usage.prompt_tokens,
                model=response.model,
            )
        except Exception:
            raise FailureForGood("the provider sent a reply that cannot be read") from None


def _count(details: object, name: str) -> int:
    """A detail count of the usage of a reply; 0 when the reply does not report it."""
    value = getattr(details, name, None)
    return value if isinstance(value, int) else 0


class OpenAIGenerator(_OpenAI):
    """The real generator: one request to the Responses endpoint per call, with the settings
    of research.md, sections 2 and 4."""

    def __init__(
        self, model: str, reasoning_effort: str, max_output_tokens: int, service_tier: str
    ) -> None:
        super().__init__()
        self.model = model
        self._reasoning_effort = reasoning_effort
        self._max_output_tokens = max_output_tokens
        self._service_tier = service_tier

    def generate(self, instructions: str, message: str, time_left: float) -> GenerationReply:
        client = self._the_client()
        try:
            response = client.responses.create(
                model=self.model,
                instructions=instructions,
                input=message,
                reasoning={"effort": self._reasoning_effort},
                max_output_tokens=self._max_output_tokens,
                prompt_cache_options={"mode": "explicit"},
                service_tier=self._service_tier,
                timeout=time_left,
            )
        except Exception as error:
            raise classify(error) from None
        try:
            return self._reply_of(response)
        except FailureForGood:
            raise
        except Exception:
            raise FailureForGood("the provider sent a reply that cannot be read") from None

    @staticmethod
    def _reply_of(response) -> GenerationReply:
        """The reply, or the failure of an incomplete reply and of one without text
        (research.md, sections 2 and 5)."""
        status = response.status
        why = getattr(getattr(response, "incomplete_details", None), "reason", None)
        cut_off = status == "incomplete" and why == "max_output_tokens"
        if status == "incomplete" and why == "content_filter":
            raise FailureForGood("the reply was stopped by the content filter of the provider")
        if status != "completed" and not cut_off:
            raise FailureForGood("the provider sent a reply that is not complete")
        text = response.output_text
        if not isinstance(text, str) or not text:
            raise FailureForGood("the reply of the provider has no text")
        usage = response.usage
        of_input = getattr(usage, "input_tokens_details", None)
        of_output = getattr(usage, "output_tokens_details", None)
        return GenerationReply(
            text=text,
            input_tokens=usage.input_tokens,
            output_tokens=usage.output_tokens,
            model=response.model,
            cut_off=cut_off,
            service_tier=getattr(response, "service_tier", None),
            cached_tokens=_count(of_input, "cached_tokens"),
            cache_write_tokens=_count(of_input, "cache_write_tokens"),
            reasoning_tokens=_count(of_output, "reasoning_tokens"),
        )


# --- The judge (specs/009-judge-and-calibration) -------------------------------------------------


@dataclass(frozen=True)
class JudgeReply:
    """The reply of the judge to one request: its text as returned, and what the provider
    reports with it (contracts/records.md, "Signatures fixed by the tests")."""

    text: str
    input_tokens: int
    output_tokens: int
    # The model name in the reply.
    model: str
    service_tier: str | None
    cached_tokens: int
    cache_write_tokens: int
    reasoning_tokens: int


class Judge(Protocol):
    """Gives one verdict per call: one request of the layout `judge-v1`."""

    model: str

    def judge(self, instructions: str, message: str, time_left: float) -> JudgeReply: ...


class OpenAIJudge(_OpenAI):
    """The real judge: one request to the Responses endpoint per call, with the settings of
    specs/009-judge-and-calibration/research.md, section 3, and contracts/records.md, "The
    request to the provider"."""

    def __init__(
        self, model: str, reasoning_effort: str, max_output_tokens: int, service_tier: str
    ) -> None:
        super().__init__()
        self.model = model
        self._reasoning_effort = reasoning_effort
        self._max_output_tokens = max_output_tokens
        self._service_tier = service_tier

    def judge(self, instructions: str, message: str, time_left: float) -> JudgeReply:
        client = self._the_client()
        try:
            response = client.responses.create(
                model=self.model,
                instructions=instructions,
                input=message,
                reasoning={"effort": self._reasoning_effort},
                max_output_tokens=self._max_output_tokens,
                prompt_cache_options={"mode": "explicit"},
                service_tier=self._service_tier,
                text={
                    "format": {
                        "type": "json_schema",
                        "name": "verdict",
                        "schema": judgeconfig.SCHEMA,
                        "strict": True,
                    }
                },
                timeout=time_left,
            )
        except Exception as error:
            raise classify(error) from None
        try:
            return self._reply_of(response)
        except FailureForGood:
            raise
        except Exception:
            raise FailureForGood("the provider sent a reply that cannot be read") from None

    @staticmethod
    def _reply_of(response) -> JudgeReply:
        """The reply, or the failure of a reply that is not complete, cut off at the output
        limit included, and of one without text (research.md, section 4)."""
        status = response.status
        why = getattr(getattr(response, "incomplete_details", None), "reason", None)
        if status == "incomplete" and why == "content_filter":
            raise FailureForGood("the reply was stopped by the content filter of the provider")
        if status == "incomplete" and why == "max_output_tokens":
            raise FailureForGood("the reply was cut off at the limit on output tokens")
        if status != "completed":
            raise FailureForGood("the provider sent a reply that is not complete")
        text = response.output_text
        if not isinstance(text, str) or not text:
            raise FailureForGood("the reply of the provider has no text")
        usage = response.usage
        of_input = getattr(usage, "input_tokens_details", None)
        of_output = getattr(usage, "output_tokens_details", None)
        return JudgeReply(
            text=text,
            input_tokens=usage.input_tokens,
            output_tokens=usage.output_tokens,
            model=response.model,
            service_tier=getattr(response, "service_tier", None),
            cached_tokens=_count(of_input, "cached_tokens"),
            cache_write_tokens=_count(of_input, "cache_write_tokens"),
            reasoning_tokens=_count(of_output, "reasoning_tokens"),
        )
