"""The bounds of a model call and of a question (task T057 of spec 3): `src/wixqa_rag/bounds.py`.

Covers:

- spec.md, FR-019: the bound of a model call is an upper limit of its input tokens multiplied
  by the model's input price, plus the limit on output tokens multiplied by its output price;
  for an embedding call the second part is zero. The bound of a question is the largest sum
  of the bounds of the calls that the limit on model calls allows;
- data-model.md, "The bounds", and research.md, section 7: the two input limits, the two
  bounds and the bound of a question, and the two columns of the table for `baseline-001`;
- data-model.md, "`tests/data/configs/`": the bounds of `harness-budget.json`, 0, 0.003 and
  0.009;
- contracts/pipeline.md, "`wixqa_rag.bounds`": the names below, pure functions with exact
  arithmetic.

    LAYOUT_BYTES, PER_PASSAGE_BYTES, EMBEDDING_ALLOWANCE, GENERATION_ALLOWANCE   # 32, 16, 16, 256
    embedding_input_limit(longest_question_bytes) -> int
    generation_input_limit(instructions_bytes, top_k, longest_passage_bytes,
                           longest_url_bytes, longest_question_bytes) -> int
    call_bound(input_limit, output_limit, price) -> Fraction      # price: one object of prices
    question_bound(embedding_bound, generation_bound, max_calls) -> Fraction

Every expected number is computed by hand here, as a fraction of whole numbers. The documents
named are in specs/003-end-to-end-skeleton/.
"""

import importlib
import json
from fractions import Fraction
from pathlib import Path

import pytest

CONFIGS = Path(__file__).resolve().parents[1] / "data" / "configs"

# research.md, section 3: the prices of `baseline-001`, as objects of `config.prices`.
LUNA = {
    "model": "gpt-6-luna",
    "usd_per_million_input_tokens": 0.1,
    "usd_per_million_output_tokens": 0.5,
}
SMALL = {
    "model": "text-embedding-3-small",
    "usd_per_million_input_tokens": 0.02,
    "usd_per_million_output_tokens": 0.0,
}
INSTRUCTIONS_BYTES = 356


def load_bounds():
    """Import the module; it fails while `src/wixqa_rag/bounds.py` does not exist."""
    return importlib.import_module("wixqa_rag.bounds")


def prices_of(name: str) -> dict[str, dict]:
    config = json.loads((CONFIGS / f"{name}.json").read_text(encoding="utf-8"))
    return {
        "embedding": next(
            p for p in config["prices"] if p["model"] == config["models"]["embedding"]
        ),
        "generation": next(
            p for p in config["prices"] if p["model"] == config["models"]["generation"]
        ),
    }


def test_the_four_allowances_are_those_of_the_data_model():
    """contracts/pipeline.md: "32, 16, 16 and 256 (data-model.md, "The bounds")": the fixed
    words of the layout, what is added per passage, and what a provider adds around the text
    of an embedding and of a generation request."""
    bounds = load_bounds()

    assert (
        bounds.LAYOUT_BYTES,
        bounds.PER_PASSAGE_BYTES,
        bounds.EMBEDDING_ALLOWANCE,
        bounds.GENERATION_ALLOWANCE,
    ) == (32, 16, 16, 256)


def test_the_instructions_of_baseline_001_have_356_bytes():
    """research.md, section 7: "The instructions are 356 bytes." Counted here on the config
    `example-provider.json`, which has the instructions of `baseline-001`."""
    config = json.loads((CONFIGS / "example-provider.json").read_text(encoding="utf-8"))
    assert len(config["prompts"]["instructions"].encode("utf-8")) == INSTRUCTIONS_BYTES
    load_bounds()


@pytest.mark.parametrize(("question", "limit"), [(1500, 1516), (0, 16), (97, 113)])
def test_the_input_limit_of_an_embedding_call(question, limit):
    """data-model.md: "*B*(the longest question of the run's question set) + 16"."""
    found = load_bounds().embedding_input_limit(question)

    assert found == limit and type(found) is int


@pytest.mark.parametrize(
    ("top_k", "passage", "url", "question", "limit"),
    [
        # research.md, section 7, the two columns of the table.
        (5, 2000, 150, 1500, 12974),
        (5, 8000, 150, 1500, 42974),
        # No passage is retrieved: the instructions, the layout, the question, the allowance.
        (0, 2000, 150, 1500, 356 + 32 + 1500 + 256),
        # One passage: 356 + 32 + (300 + 40 + 16) + 100 + 256.
        (1, 300, 40, 100, 1100),
        # k = 3: 356 + 32 + 3 x (300 + 40 + 16) + 100 + 256.
        (3, 300, 40, 100, 1812),
    ],
)
def test_the_input_limit_of_a_generation_call(top_k, passage, url, question, limit):
    """data-model.md: "*B*(instructions) + 32 + `top_k` × (*B*(the longest passage of the
    index) + *B*(the longest article url of the corpus) + 16) + *B*(the longest question of
    the set) + 256"."""
    found = load_bounds().generation_input_limit(INSTRUCTIONS_BYTES, top_k, passage, url, question)

    assert found == limit and type(found) is int


@pytest.mark.parametrize(
    ("input_limit", "bound"),
    [(12974, Fraction(17974, 10**7)), (42974, Fraction(47974, 10**7))],
)
def test_the_bound_of_a_generation_call_of_baseline_001(input_limit, bound):
    """research.md, section 7: 12,974 × 0.10 ÷ 10⁶ + 1,000 × 0.50 ÷ 10⁶ = 0.0017974, and
    0.0047974 for the longer passage. The result is an exact fraction (FR-019)."""
    found = load_bounds().call_bound(input_limit, 1000, LUNA)

    assert found == bound
    assert isinstance(found, Fraction)


def test_the_bound_of_an_embedding_call_of_baseline_001():
    """research.md, section 7: (1,500 + 16) × 0.02 ÷ 10⁶ = 0.00003032; "for an embedding call
    the second part is zero": the output limit is 0."""
    found = load_bounds().call_bound(1516, 0, SMALL)

    assert found == Fraction(3032, 10**8)
    assert isinstance(found, Fraction)


def test_a_bound_is_exact_where_floating_point_numbers_are_not():
    """contracts/pipeline.md: "exact arithmetic with `fractions.Fraction`, as `metrics`": a
    price is the decimal number that its JSON text states, so 3 tokens at 0.1 per million are
    exactly 3/10,000,000, which `3 * 0.1 / 1_000_000` in floating point is not."""
    price = {
        "model": "m",
        "usd_per_million_input_tokens": 0.1,
        "usd_per_million_output_tokens": 0.7,
    }

    assert load_bounds().call_bound(3, 0, price) == Fraction(3, 10**7)
    assert load_bounds().call_bound(0, 3, price) == Fraction(21, 10**7)
    assert load_bounds().call_bound(0, 0, price) == 0


@pytest.mark.parametrize(
    ("generation", "question"),
    [
        (Fraction(17974, 10**7), Fraction(542252, 10**8)),
        (Fraction(47974, 10**7), Fraction(1442252, 10**8)),
    ],
)
def test_the_bound_of_a_question_of_baseline_001(generation, question):
    """research.md, section 7, "Bound of a question, 4 calls": 0.00003032 + 3 × 0.0017974 =
    0.00542252, and 0.01442252 for the longer passage."""
    found = load_bounds().question_bound(Fraction(3032, 10**8), generation, 4)

    assert found == question
    assert isinstance(found, Fraction)


def test_the_bound_of_a_question_is_the_larger_of_the_two_sums():
    """data-model.md: "The larger of: one embedding bound + (`max_calls` − 1) generation
    bounds; `max_calls` embedding bounds". When an embedding call has the higher bound, the
    most expensive question is the one whose embedding fails temporarily every time."""
    bounds = load_bounds()
    cheap, dear = Fraction(1, 1000), Fraction(5, 1000)

    assert bounds.question_bound(cheap, dear, 4) == Fraction(16, 1000)
    assert bounds.question_bound(dear, cheap, 4) == Fraction(20, 1000)
    assert bounds.question_bound(dear, dear, 4) == Fraction(20, 1000)
    assert bounds.question_bound(cheap, dear, 2) == Fraction(6, 1000)
    assert bounds.question_bound(Fraction(0), Fraction(0), 4) == 0


def test_the_bounds_of_harness_budget_are_0_and_0_003_and_0_009():
    """tasks.md, T057, and data-model.md, "`tests/data/configs/`": with `harness-budget.json`
    "the bound of a generation call is 300 × 10.0 ÷ 1,000,000 = 0.003 whatever the input
    limit is, the bound of an embedding call is 0, and the bound of a question is 0 + 3 ×
    0.003 = 0.009"."""
    bounds, prices = load_bounds(), prices_of("harness-budget")

    embedding = bounds.call_bound(bounds.embedding_input_limit(113), 0, prices["embedding"])
    for input_limit in (1, 2500, 10**6):
        assert bounds.call_bound(input_limit, 300, prices["generation"]) == Fraction(3, 1000)
    generation = bounds.call_bound(2500, 300, prices["generation"])

    assert embedding == 0
    assert generation == Fraction(3, 1000)
    assert bounds.question_bound(embedding, generation, 4) == Fraction(9, 1000)


def test_the_bounds_of_harness_json_follow_from_its_prices():
    """data-model.md, "`tests/data/configs/`": `harness.json` prices `stand-in-embedding` at
    1.0 per million input tokens and `stand-in-generation` at 1.0 and 2.0. With an input
    limit of 2,000 and the 300 output tokens of the config: 2,000 × 1.0 ÷ 10⁶ + 300 × 2.0 ÷
    10⁶ = 0.0026; an embedding call of 129 tokens: 0.000129; a question with 4 calls:
    0.000129 + 3 × 0.0026 = 0.007929."""
    bounds, prices = load_bounds(), prices_of("harness")

    embedding = bounds.call_bound(129, 0, prices["embedding"])
    generation = bounds.call_bound(2000, 300, prices["generation"])

    assert embedding == Fraction(129, 10**6)
    assert generation == Fraction(26, 10**4)
    assert bounds.question_bound(embedding, generation, 4) == Fraction(7929, 10**6)
