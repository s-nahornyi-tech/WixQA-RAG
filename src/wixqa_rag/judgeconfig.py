"""The judge config, the layout `judge-v1`, the reply format `verdict-reason-v1` and the bounds
of a request (specs/009-judge-and-calibration: spec.md, FR-001, FR-002, FR-007 and FR-017;
data-model.md, "Judge config" and "The layout `judge-v1` and the reply format
`verdict-reason-v1`"; research.md, sections 3 to 6; contracts/records.md,
"`evals/judges/judge-001.json`").

A judge config is read before anything else of a judging, and copied as read into its record.
Money is computed exactly, with fractions, as `bounds` does; a price is read as the decimal
number that its shortest text states.
"""

import json
import math
import re
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path

LAYOUT = "judge-v1"
REPLY_FORMAT = "verdict-reason-v1"
CRITERIA = ("correct", "grounded")
VERDICTS = ("accept", "reject")

# research.md, section 4: the schema of the reply, sent as this compact text (175 bytes).
SCHEMA_TEXT = (
    '{"type":"object","properties":{"reason":{"type":"string"},"verdict":{"type":"string",'
    '"enum":["accept","reject"]}},"required":["reason","verdict"],"additionalProperties":false}'
)
SCHEMA = json.loads(SCHEMA_TEXT)

# What the provider adds around a request: chosen as `GENERATION_ALLOWANCE` of spec 3.
ALLOWANCE = 256
# research.md, section 2: above this input, a request is billed at other prices.
LONGEST_INPUT = 272_000

_MILLION = 1_000_000
_NAME = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
_LONGEST_NAME = 40
_EFFORTS = ("none", "low", "medium", "high", "xhigh", "max")
_HEADING = {"correct": "Reference answer:", "grounded": "Context:"}

# The fields of a judge config in the order of the table of data-model.md; `prices` and its
# elements last.
_FIELDS = (
    "name",
    "model",
    "layout",
    "rubric.correct",
    "rubric.grounded",
    "reply_format",
    "request.reasoning_effort",
    "request.max_output_tokens",
    "request.temperature",
    "request.prompt_cache",
    "request.service_tier",
    "limits.timeout_seconds",
    "limits.max_calls",
    "limits.retry_wait_seconds",
    "concurrency",
    "prices",
)
_PRICE_FIELDS = ("model", "usd_per_million_input_tokens", "usd_per_million_output_tokens")
_OBJECTS = ("rubric", "request", "limits")


class ConfigError(Exception):
    """A judge config that cannot be read or breaks a rule. `reason` is the line of
    data-model.md, "Judge config", naming the file and the field."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


@dataclass(frozen=True)
class Config:
    """A judge config as read: the document as it is, and what a judging uses of it."""

    file: str
    document: dict

    @property
    def name(self) -> str:
        return self.document["name"]

    @property
    def model(self) -> str:
        return self.document["model"]

    def rubric(self, criterion: str) -> str:
        return self.document["rubric"][criterion]

    @property
    def criteria(self) -> tuple[str, ...]:
        """The criteria that the config judges, in the order of `CRITERIA`
        (specs/022-judge-correct-j-vs-k20, FR-003)."""
        return criteria_of(self.document)

    @property
    def request(self) -> dict:
        return self.document["request"]

    @property
    def limits(self) -> dict:
        return self.document["limits"]

    @property
    def prices(self) -> list[dict]:
        return self.document["prices"]

    @property
    def price(self) -> dict:
        return self.document["prices"][0]


def criteria_of(document: dict) -> tuple[str, ...]:
    """The criteria whose rubric a judge config document holds, in the order of `CRITERIA`.
    A document of spec 009 holds both; `judge-002` holds *correct* alone (specs/022-judge-
    correct-j-vs-k20, FR-002 and FR-003)."""
    rubric = document.get("rubric")
    if not isinstance(rubric, dict):
        return ()
    return tuple(criterion for criterion in CRITERIA if criterion in rubric)


def _is_whole(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _is_number(value: object) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _is_text(value: object) -> bool:
    return isinstance(value, str) and value != ""


def exact(number: int | float) -> Fraction:
    """The decimal number that the shortest text of a number states."""
    return Fraction(number) if isinstance(number, int) else Fraction(repr(number))


# data-model.md, "Judge config": the rule of each field and its words.
_RULES = {
    "model": (_is_text, "a text that is not empty"),
    "layout": (lambda value: value == LAYOUT, LAYOUT),
    "rubric.correct": (_is_text, "a text that is not empty"),
    "rubric.grounded": (_is_text, "a text that is not empty"),
    "reply_format": (lambda value: value == REPLY_FORMAT, REPLY_FORMAT),
    "request.reasoning_effort": (
        lambda value: isinstance(value, str) and value in _EFFORTS,
        "one of none, low, medium, high, xhigh, max",
    ),
    "request.max_output_tokens": (
        lambda value: _is_whole(value) and value >= 1,
        "a whole number from 1",
    ),
    "request.temperature": (lambda value: value is None, "null"),
    "request.prompt_cache": (lambda value: value == "off", "off"),
    "request.service_tier": (lambda value: value == "default", "default"),
    "limits.timeout_seconds": (lambda value: _is_number(value) and value > 0, "a number above 0"),
    "limits.max_calls": (lambda value: _is_whole(value) and value >= 1, "a whole number from 1"),
    "limits.retry_wait_seconds": (
        lambda value: _is_number(value) and value >= 0,
        "a number from 0",
    ),
    "concurrency": (lambda value: _is_whole(value) and value == 1, "1"),
    "prices[0].usd_per_million_input_tokens": (
        lambda value: _is_number(value) and value >= 0,
        "a number from 0",
    ),
    "prices[0].usd_per_million_output_tokens": (
        lambda value: _is_number(value) and value >= 0,
        "a number from 0",
    ),
}


def _value(document: dict, field: str) -> tuple[bool, object]:
    """Whether a dotted field is present, and its value."""
    target: object = document
    for key in field.split("."):
        if not isinstance(target, dict) or key not in target:
            return False, None
        target = target[key]
    return True, target


def _one_price(document: dict) -> bool:
    prices = document.get("prices")
    return isinstance(prices, list) and len(prices) == 1 and isinstance(prices[0], dict)


def why_not(document: object, file: str) -> str | None:
    """The `reason:` of the first rule of data-model.md, "Judge config", that a document
    breaks, naming the file as given; None when it keeps every rule. A file name `file` whose
    stem is not the config's name breaks the rule of `name`."""
    of = f"the judge config {file}"
    if not isinstance(document, dict):
        return f"{of} cannot be read"

    # A field is missing. A rubric holds one criterion or both (specs/022-judge-correct-j-vs-k20,
    # FR-003); with neither, the field missing is named as before.
    rubric = document.get("rubric")
    some_criterion = isinstance(rubric, dict) and any(c in rubric for c in CRITERIA)
    for field in _FIELDS:
        if field.startswith("rubric.") and some_criterion:
            continue
        present, _ = _value(document, field)
        if not present:
            return f"{of} lacks {field}"
    if _one_price(document):
        for field in _PRICE_FIELDS:
            if field not in document["prices"][0]:
                return f"{of} lacks prices[0].{field}"

    # A field that the table does not have.
    tops = {field.split(".")[0] for field in _FIELDS}
    for key in document:
        if key not in tops:
            return f"{of} has the field {key}, which is not a field of a judge config"
    for parent in _OBJECTS:
        if isinstance(document[parent], dict):
            for key in document[parent]:
                if f"{parent}.{key}" not in _FIELDS:
                    return (
                        f"{of} has the field {parent}.{key}, which is not a field of a judge config"
                    )
    if _one_price(document):
        for key in document["prices"][0]:
            if key not in _PRICE_FIELDS:
                return f"{of} has the field prices[0].{key}, which is not a field of a judge config"

    # Every field in the order of the table, `prices` and its elements last; for each field
    # the first of its rules that it breaks.
    for field in _FIELDS:
        if field == "name":
            name = document["name"]
            stem = Path(file).name.removesuffix(".json")
            if not (
                isinstance(name, str)
                and len(name) <= _LONGEST_NAME
                and _NAME.fullmatch(name)
                and name == stem
            ):
                return f"{of} has a name {name} that is not the name of its file"
        elif field == "prices":
            if not _one_price(document):
                return f"{of} has a prices that is not a list with exactly one price"
            if document["prices"][0]["model"] != document["model"]:
                return f"{of} has no price for the model {document['model']}"
            for name in _PRICE_FIELDS[1:]:
                keeps, rule = _RULES[f"prices[0].{name}"]
                if not keeps(document["prices"][0][name]):
                    return f"{of} has a prices[0].{name} that is not {rule}"
        else:
            present, value = _value(document, field)
            if field.startswith("rubric.") and not present:
                continue
            keeps, rule = _RULES[field]
            if not keeps(value):
                return f"{of} has a {field} that is not {rule}"
    return None


def read(path) -> Config:
    """Read a judge config (data-model.md, "Judge config"). Raises `ConfigError`, whose text
    names the file as given and the field."""
    file = str(path)
    try:
        document = json.loads(Path(file).read_bytes().decode("utf-8"))
    except OSError, ValueError:
        raise ConfigError(f"the judge config {file} cannot be read") from None
    reason = why_not(document, file)
    if reason is not None:
        raise ConfigError(reason)
    return Config(file=file, document=document)


def message(criterion: str, question: str, reference: str, answer: str) -> str:
    """The message of the layout `judge-v1`: `reference` is the gold answer for *correct*
    and the context for *grounded*; the texts are put in as they are."""
    return (
        f"Question:\n{question}\n\n{_HEADING[criterion]}\n{reference}\n\nAnswer to check:\n{answer}"
    )


def input_limit(instructions: str, request_message: str) -> int:
    """The input limit of a request, in tokens: the UTF-8 bytes of the instruction text and of
    the message, the schema text, and the allowance."""
    return (
        len(instructions.encode("utf-8"))
        + len(request_message.encode("utf-8"))
        + len(SCHEMA_TEXT.encode("utf-8"))
        + ALLOWANCE
    )


def request_bound(limit: int, config: Config) -> Fraction:
    """The bound of one call of a request: its input limit at the input price and
    `max_output_tokens` at the output price, exact."""
    price = config.price
    return (
        limit * exact(price["usd_per_million_input_tokens"])
        + config.request["max_output_tokens"] * exact(price["usd_per_million_output_tokens"])
    ) / _MILLION


def cost(tokens: list[dict], config: Config) -> Fraction:
    """The exact cost of the token counts of the calls of an entry, at the prices of the
    config. Raises `ValueError` for a model without a price."""
    by_model = {price["model"]: price for price in config.prices}
    total = Fraction(0)
    for count in tokens:
        if count["model"] not in by_model:
            raise ValueError(f"the model {count['model']} has no price")
        price = by_model[count["model"]]
        total += count["input_tokens"] * exact(price["usd_per_million_input_tokens"]) / _MILLION
        total += count["output_tokens"] * exact(price["usd_per_million_output_tokens"]) / _MILLION
    return total


class ReplyError(ValueError):
    """A reply that cannot be read as a verdict (research.md, section 4)."""


@dataclass(frozen=True)
class Verdict:
    """A reply read as a verdict."""

    verdict: str
    reason: str


def read_reply(text: str) -> Verdict:
    """Read the reply of the judge: one JSON object with exactly the keys `reason` and
    `verdict`, a reason that is not empty after its white space is removed, and the verdict
    `accept` or `reject`. Raises `ReplyError` otherwise."""
    cannot = "the reply of the judge cannot be read as a verdict"
    if not isinstance(text, str):
        raise ReplyError(cannot)
    try:
        document = json.loads(text)
    except ValueError:
        raise ReplyError(cannot) from None
    if not isinstance(document, dict) or set(document) != {"reason", "verdict"}:
        raise ReplyError(cannot)
    reason, verdict = document["reason"], document["verdict"]
    if not isinstance(reason, str) or not reason.strip():
        raise ReplyError(cannot)
    if verdict not in VERDICTS:
        raise ReplyError(cannot)
    return Verdict(verdict=verdict, reason=reason)
