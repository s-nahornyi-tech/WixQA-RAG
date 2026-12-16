"""Reading and checking a pipeline config (specs/003-end-to-end-skeleton: data-model.md,
"Pipeline config" and "The steps before a run", steps 3 and 4; contracts/records.md,
"Pipeline config"; contracts/pipeline.md, "`wixqa_rag.pipelineconfig`").

A pipeline config is one JSON file that fixes everything the pipeline does with a question.
Every field of the table of data-model.md is required, each has its rule, and a further
field is not sound: a field that the command does not know would be recorded as if it
mattered.

One field is optional: `retrieval.method` (specs/006-exp-hybrid-search: spec.md, FR-001;
data-model.md, "The setting `retrieval.method`"). Absent, the method is `dense`, and the
config is read exactly as before; its one written value is `hybrid-rrf-v1`. The module
imports nothing of the project but the recipe's constants of `wixqa_rag.hybrid` and
`wixqa_rag.selection`.

A second optional field is `retrieval.selection` (specs/014-exp-article-selection: spec.md,
FR-001). Absent, every retrieved passage goes to generation as before; its one written value
is `articles-v1`.

A third optional field is `retrieval.keyword_candidates` (specs/019-exp-keyword-candidates:
spec.md, FR-001). Absent, the candidates are those of the dense search as before; its one
written value is `fts-top10-v1`, and it needs a reranking recipe.
"""

import json
import math
import re
from dataclasses import dataclass
from pathlib import Path

from wixqa_rag import hybrid, keywordcandidates, selection

# The method of a config without the setting `retrieval.method`.
DENSE = "dense"

_NAME = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")
# An index identifier of spec 1: the same form, at most 40 characters.
_LONGEST_INDEX = 40
# The fields of an object that a config may leave out.
_OPTIONAL = (
    ("retrieval", "method"),
    ("retrieval", "selection"),
    ("retrieval", "keyword_candidates"),
)
_PRICE_FIELDS = ("model", "usd_per_million_input_tokens", "usd_per_million_output_tokens")


class ConfigError(Exception):
    """The file cannot be read as one JSON object (step 3 of the steps before a run)."""


class NotSound(Exception):
    """The config breaks a rule of data-model.md, "Pipeline config" (step 4). `reason` is
    the reason line of the step: it names the file and the field."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


@dataclass(frozen=True)
class PipelineConfig:
    """A sound pipeline config."""

    name: str
    # The fields of the file without `name`, in the order of the contract: what goes into
    # `config` of `run.json`.
    document: dict
    index: str
    embedding_model: str
    generation_model: str
    instructions: str
    no_answer: str
    top_k: int
    reasoning_effort: str
    max_output_tokens: int
    service_tier: str
    timeout_seconds: int | float
    max_calls: int
    retry_wait_seconds: int | float
    prices: list[dict]
    # `dense` when the config has no `retrieval.method`, else the method it names.
    method: str = DENSE
    # The name of the reranking recipe of `reranking.enabled`, or None for `false`
    # (specs/007-exp-reranker, FR-001).
    reranking: str | None = None
    # The selection of `retrieval.selection`, or None without the setting
    # (specs/014-exp-article-selection, FR-001).
    selection: str | None = None
    # The keyword candidates of `retrieval.keyword_candidates`, or None without the setting
    # (specs/019-exp-keyword-candidates, FR-001).
    keyword_candidates: str | None = None


def _is_text(value: object) -> bool:
    return isinstance(value, str)


def _is_filled_text(value: object) -> bool:
    return isinstance(value, str) and value != ""


def _is_whole(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _is_number(value: object) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _is_index(value: object) -> bool:
    return (
        isinstance(value, str)
        and len(value) <= _LONGEST_INDEX
        and _NAME.fullmatch(value) is not None
    )


def _is_reranking(value: object) -> bool:
    """`false`, or the name of a reranking recipe: lower-case letters, digits and single
    hyphens, and neither `false` nor `true`, so that a boolean written as text is not sound
    (specs/007-exp-reranker, data-model.md, "The setting `reranking.enabled`"). Which names
    are known is decided at step 4b, not here."""
    if value is False:
        return True
    return (
        isinstance(value, str)
        and _NAME.fullmatch(value) is not None
        and value not in ("false", "true")
    )


def _the_text(wanted: str):
    return lambda value: isinstance(value, str) and value == wanted


# Every field of the file but `name` and `prices`, in the order of the contract: its dotted
# path, the rule as a function, and the rule in the words of a reason.
_FIELDS = (
    ("index", _is_index, "an index identifier"),
    ("models.embedding", _is_filled_text, "a text"),
    ("models.generation", _is_filled_text, "a text"),
    ("prompts.instructions", _is_filled_text, "a text that is not empty"),
    ("prompts.layout", _the_text("passages-question-v1"), "passages-question-v1"),
    ("prompts.no_answer", _is_filled_text, "a text that is not empty"),
    ("retrieval.similarity", _the_text("cosine"), "cosine"),
    ("retrieval.search", _the_text("exact"), "exact"),
    (
        "retrieval.top_k",
        lambda value: _is_whole(value) and value >= 1,
        "a whole number of 1 or more",
    ),
    (
        "reranking.enabled",
        _is_reranking,
        "false or the name of a reranking recipe of lower-case letters, digits and single hyphens",
    ),
    ("context.passages", _the_text("all-retrieved"), "all-retrieved"),
    ("context.passage_text", _the_text("whole"), "whole"),
    ("generation.reasoning_effort", _is_filled_text, "a text"),
    (
        "generation.max_output_tokens",
        lambda value: _is_whole(value) and value >= 1,
        "a whole number of 1 or more",
    ),
    ("generation.temperature", lambda value: value is None, "null"),
    ("generation.prompt_cache", _the_text("off"), "off"),
    ("generation.service_tier", _the_text("default"), "default"),
    ("limits.timeout_seconds", lambda value: _is_number(value) and value > 0, "a number above 0"),
    (
        "limits.max_calls",
        lambda value: _is_whole(value) and value >= 2,
        "a whole number of 2 or more",
    ),
    (
        "limits.retry_wait_seconds",
        lambda value: _is_number(value) and value >= 0,
        "a number of 0 or more",
    ),
    ("seeds", lambda value: value == {} and isinstance(value, dict), "an empty object"),
    ("concurrency", lambda value: _is_whole(value) and value == 1, "1"),
)
# The fields that hold other fields, with their keys in the order of the contract.
_OBJECTS: dict[str, list[str]] = {}
for _path, _, _ in _FIELDS:
    if "." in _path:
        _parent, _key = _path.split(".")
        _OBJECTS.setdefault(_parent, []).append(_key)
_TOP = ["name", *dict.fromkeys(path.split(".")[0] for path, _, _ in _FIELDS), "prices"]
del _path, _parent, _key


def _is_price(price: object) -> bool:
    return (
        isinstance(price, dict)
        and set(price) == set(_PRICE_FIELDS)
        and _is_filled_text(price["model"])
        and all(_is_number(price[key]) and price[key] >= 0 for key in _PRICE_FIELDS[1:])
    )


def read(file: Path) -> PipelineConfig:
    """Read the pipeline config of a file. Raises `ConfigError` for a file that is not one
    JSON object, and `NotSound` for a config that breaks a rule."""
    file = Path(file)
    try:
        document = json.loads(file.read_bytes().decode("utf-8"))
    except (OSError, ValueError) as error:
        raise ConfigError(f"the config {file.as_posix()} cannot be read") from error
    if not isinstance(document, dict):
        raise ConfigError(f"the config {file.as_posix()} cannot be read")

    def not_sound(what: str) -> NotSound:
        return NotSound(f"the config {file.as_posix()} {what}")

    def not_of_rule(field: str, rule: str) -> NotSound:
        return not_sound(f"has a {field} that is not {rule}")

    # Rule 1: the name, and every field with its rule.
    if "name" not in document:
        raise not_sound("lacks name")
    name = document["name"]
    if not isinstance(name, str) or _NAME.fullmatch(name) is None:
        raise not_of_rule("name", "of lower-case letters, digits and single hyphens")
    if file.name != f"{name}.json":
        raise not_of_rule("name", "the name of its file without .json")
    for parent in _OBJECTS:
        if parent in document and not isinstance(document[parent], dict):
            raise not_of_rule(parent, "an object")
    values = {}
    for path, holds, rule in _FIELDS:
        value = document
        for key in path.split("."):
            if key not in value:
                raise not_sound(f"lacks {path}")
            value = value[key]
        if not holds(value):
            raise not_of_rule(path, rule)
        values[path] = value

    # Rule 2: no further field; `retrieval.method`, `retrieval.selection` and
    # `retrieval.keyword_candidates` are the optional fields.
    for key in document:
        if key not in _TOP:
            raise not_sound(f"has the field {key}, which is not a field of a pipeline config")
    for parent, keys in _OBJECTS.items():
        for key in document[parent]:
            if key not in keys and (parent, key) not in _OPTIONAL:
                raise not_sound(
                    f"has the field {parent}.{key}, which is not a field of a pipeline config"
                )

    # The setting `retrieval.method` (spec 006, FR-001 and FR-027).
    method = DENSE
    if "method" in document["retrieval"]:
        method = _method(document["retrieval"]["method"])

    # The setting `retrieval.selection` (spec 014, FR-001).
    chosen = None
    if "selection" in document["retrieval"]:
        chosen = _selection(document["retrieval"]["selection"], values["retrieval.top_k"])

    # The setting `retrieval.keyword_candidates` (spec 019, FR-001).
    keyword = None
    if "keyword_candidates" in document["retrieval"]:
        keyword = _keyword_candidates(
            document["retrieval"]["keyword_candidates"], values["reranking.enabled"], method
        )

    # The prices: one for each of the two models, none twice.
    if "prices" not in document:
        raise not_sound("lacks prices")
    prices = document["prices"]
    if not isinstance(prices, list) or not all(_is_price(price) for price in prices):
        raise not_of_rule(
            "prices",
            "a list of objects with model, usd_per_million_input_tokens and "
            "usd_per_million_output_tokens, each price a number of 0 or more",
        )
    priced = [price["model"] for price in prices]
    for model in priced:
        if priced.count(model) > 1:
            raise not_of_rule("prices", f"a list that prices the model {model} once")
    models = (values["models.embedding"], values["models.generation"])
    for model in models:
        if model not in priced:
            raise not_sound(f"has no price for the model {model}")
    for model in priced:
        if model not in models:
            raise not_of_rule(
                "prices", f"a list of the prices of its two models: it prices the model {model}"
            )

    ordered = {
        key: (
            {inner: document[key][inner] for inner in _OBJECTS[key]}
            if key in _OBJECTS
            else document[key]
        )
        for key in _TOP
        if key != "name"
    }
    if method != DENSE:
        ordered["retrieval"]["method"] = method
    if chosen is not None:
        ordered["retrieval"]["selection"] = chosen
    if keyword is not None:
        ordered["retrieval"]["keyword_candidates"] = keyword
    ordered["prices"] = [{key: price[key] for key in _PRICE_FIELDS} for price in prices]
    return PipelineConfig(
        name=name,
        document=ordered,
        index=values["index"],
        embedding_model=values["models.embedding"],
        generation_model=values["models.generation"],
        instructions=values["prompts.instructions"],
        no_answer=values["prompts.no_answer"],
        top_k=values["retrieval.top_k"],
        reasoning_effort=values["generation.reasoning_effort"],
        max_output_tokens=values["generation.max_output_tokens"],
        service_tier=values["generation.service_tier"],
        timeout_seconds=values["limits.timeout_seconds"],
        max_calls=values["limits.max_calls"],
        retry_wait_seconds=values["limits.retry_wait_seconds"],
        prices=ordered["prices"],
        method=method,
        reranking=None if values["reranking.enabled"] is False else values["reranking.enabled"],
        selection=chosen,
        keyword_candidates=keyword,
    )


def _method(value: object) -> str:
    """The method a config writes in `retrieval.method`, or `NotSound` with the reason of
    data-model.md, "The setting `retrieval.method`"."""
    if isinstance(value, str) and value == DENSE:
        raise NotSound(
            f"retrieval.method: {DENSE} is the method of a config without this setting; "
            "write no setting for it"
        )
    if not (isinstance(value, str) and value == hybrid.METHOD):
        raise NotSound(
            f"retrieval.method: {json.dumps(value)} is not a method; "
            f"the one method that is written is {hybrid.METHOD}"
        )
    if hybrid.CANDIDATES_PER_LIST is None:
        raise NotSound(
            f"retrieval.method: the recipe {hybrid.METHOD} has no number of candidates per "
            "list yet (spec 006, FR-027)"
        )
    return value


def _selection(value: object, top_k: int) -> str:
    """The selection a config writes in `retrieval.selection`, or `NotSound` with the reason
    of spec 014, FR-001."""
    if not (isinstance(value, str) and value == selection.SELECTION):
        raise NotSound(
            f"retrieval.selection: {json.dumps(value)} is not a selection; "
            f"the one selection that is written is {selection.SELECTION}"
        )
    if top_k > selection.CANDIDATES:
        raise NotSound(
            f"retrieval.selection: the selection {selection.SELECTION} has "
            f"{selection.CANDIDATES} candidates, fewer than k = {top_k}"
        )
    return value


def _keyword_candidates(value: object, reranking: object, method: str) -> str:
    """The keyword candidates a config writes in `retrieval.keyword_candidates`, or `NotSound`
    with the reason of spec 019, FR-001: the added candidates are scored by a reranker, and
    the method `hybrid-rrf-v1` has a keyword list of its own."""
    name = keywordcandidates.NAME
    if not (isinstance(value, str) and value == name):
        raise NotSound(
            f"retrieval.keyword_candidates: {json.dumps(value)} is not a setting of keyword "
            f"candidates; the one value that is written is {name}"
        )
    if reranking is False:
        raise NotSound(
            f"retrieval.keyword_candidates: {name} needs a reranking recipe in reranking.enabled"
        )
    if method == hybrid.METHOD:
        raise NotSound(
            f"retrieval.keyword_candidates: {name} is not written with retrieval.method "
            f"{hybrid.METHOD}"
        )
    return value
