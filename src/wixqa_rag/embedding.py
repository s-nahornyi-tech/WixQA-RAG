"""Calls to the embedding provider, the token count and the price (research.md, section 13).

The model, the vector size and the price are attributes of the class, so that a build can
compare them with an existing index before a client or a key is needed. The client is made at
the first request, and only then is `OPENAI_API_KEY` read.
"""

from collections.abc import Iterator, Sequence
from dataclasses import dataclass

from wixqa_rag import settings

# The limits of one request. By the bound of research.md, section 12, 75,000 characters are at
# most 300,000 tokens, the provider's limit for one request.
MAX_TEXTS = 96
MAX_CHARACTERS = 75_000

# The library waits and tries again after a rate-limit answer or a temporary error.
_RETRIES = 8


@dataclass(frozen=True)
class Embedded:
    """The answer for a list of texts."""

    # One vector for each text, in the order of the texts.
    vectors: list[list[float]]
    # The sum of the usage that the provider reported.
    tokens: int
    # The model name in the provider's responses.
    model: str


def cost_usd(tokens: int, price_usd_per_million_tokens: float) -> float:
    """data-model.md, "Build record": tokens × price per million tokens ÷ 1,000,000."""
    return tokens * price_usd_per_million_tokens / 1_000_000


def _requests(texts: Sequence[str]) -> Iterator[list[str]]:
    """The texts in order, in requests of at most 96 texts and at most 75,000 characters."""
    request: list[str] = []
    characters = 0
    for text in texts:
        if len(text) > MAX_CHARACTERS:
            raise ValueError(f"a text of {len(text)} characters is too long for one request")
        if request and (len(request) == MAX_TEXTS or characters + len(text) > MAX_CHARACTERS):
            yield request
            request, characters = [], 0
        request.append(text)
        characters += len(text)
    if request:
        yield request


# The embedding models a build may name, each with its full vector size and its price in US
# dollars per million tokens (specs/018-exp-embedding-large, FR-001). The small model's price was
# read from the provider's model page on 2026-11-24, the large model's from the provider's pricing
# page, https://developers.openai.com/api/docs/pricing, on 2026-12-15.
MODELS = {
    "text-embedding-3-small": {"dimensions": 1536, "price_usd_per_million_tokens": 0.02},
    "text-embedding-3-large": {"dimensions": 3072, "price_usd_per_million_tokens": 0.13},
}
# The model of a build that names none: that of spec 1.
MODEL = "text-embedding-3-small"


class Embedder:
    """Embeds texts with an OpenAI model of `MODELS`, one request after another; without a
    model, `text-embedding-3-small`. The vectors have the model's full size."""

    provider = "openai"
    # The values of the model of a build that names none, also read from the class (the depth
    # check of spec 006 embeds its questions with the model of `wixqa-001`).
    model = MODEL
    dimensions = MODELS[MODEL]["dimensions"]
    price_usd_per_million_tokens = MODELS[MODEL]["price_usd_per_million_tokens"]

    def __init__(self, client=None, model: str = MODEL) -> None:
        if model not in MODELS:
            raise ValueError(f"{model} is not one of the embedding models {', '.join(MODELS)}")
        self.model = model
        self.dimensions = MODELS[model]["dimensions"]
        self.price_usd_per_million_tokens = MODELS[model]["price_usd_per_million_tokens"]
        self._client = client

    def _the_client(self):
        if self._client is None:
            api_key = settings.openai_api_key()
            import openai

            self._client = openai.OpenAI(api_key=api_key, max_retries=_RETRIES)
        return self._client

    def embed(self, texts: Sequence[str]) -> Embedded:
        """Embed the texts, each as one input and unchanged. An error of the provider that
        the retries do not cure reaches the caller."""
        vectors: list[list[float]] = []
        tokens = 0
        reported = self.model
        for request in _requests(texts):
            response = self._the_client().embeddings.create(model=self.model, input=request)
            data = sorted(response.data, key=lambda item: item.index)
            if len(data) != len(request):
                raise RuntimeError(
                    f"the provider returned {len(data)} vectors for {len(request)} texts"
                )
            for item in data:
                if len(item.embedding) != self.dimensions:
                    raise RuntimeError(
                        f"the provider returned a vector of {len(item.embedding)} numbers for "
                        f"{self.model}, whose vectors have {self.dimensions}"
                    )
                vectors.append(list(item.embedding))
            tokens += response.usage.total_tokens
            reported = response.model
        return Embedded(vectors=vectors, tokens=tokens, model=reported)
