"""The bounds of a model call and of a question (specs/003-end-to-end-skeleton:
data-model.md, "The bounds"; research.md, section 7; contracts/pipeline.md,
"`wixqa_rag.bounds`").

Pure functions on numbers. A text has no more tokens than UTF-8 bytes, so the number of its
bytes is the upper limit of its input tokens. Money is computed exactly, with fractions, as
`metrics` does; a price is read as the decimal number that its shortest text states. The
module imports nothing of the project.
"""

from fractions import Fraction

# The fixed words of the layout, and what is added for the number of each passage.
LAYOUT_BYTES = 32
PER_PASSAGE_BYTES = 16
# What a provider adds around the text of a request. Chosen, not read from a source: every
# reply is compared with its bound.
EMBEDDING_ALLOWANCE = 16
GENERATION_ALLOWANCE = 256

_MILLION = 1_000_000


def _exact(number: int | float) -> Fraction:
    """The decimal number that the shortest text of a number states."""
    return Fraction(number) if isinstance(number, int) else Fraction(repr(number))


def embedding_input_limit(longest_question_bytes: int) -> int:
    """The input limit of an embedding call, in tokens."""
    return longest_question_bytes + EMBEDDING_ALLOWANCE


def generation_input_limit(
    instructions_bytes: int,
    top_k: int,
    longest_passage_bytes: int,
    longest_url_bytes: int,
    longest_question_bytes: int,
) -> int:
    """The input limit of a generation call, in tokens: the instructions, the longest message
    that the layout can produce, and the allowance."""
    return (
        instructions_bytes
        + LAYOUT_BYTES
        + top_k * (longest_passage_bytes + longest_url_bytes + PER_PASSAGE_BYTES)
        + longest_question_bytes
        + GENERATION_ALLOWANCE
    )


def call_bound(input_limit: int, output_limit: int, price: dict) -> Fraction:
    """The bound of one call: `price` is one object of `config.prices`; `output_limit` is 0
    for an embedding call."""
    return (
        input_limit * _exact(price["usd_per_million_input_tokens"])
        + output_limit * _exact(price["usd_per_million_output_tokens"])
    ) / _MILLION


def question_bound(
    embedding_bound: Fraction, generation_bound: Fraction, max_calls: int
) -> Fraction:
    """The bound of a question: the largest sum of bounds over the calls that the limit on
    model calls allows."""
    return Fraction(
        max(embedding_bound + (max_calls - 1) * generation_bound, max_calls * embedding_bound)
    )
