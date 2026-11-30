"""The stand-ins of the two providers and their directory (specs/003-end-to-end-skeleton:
data-model.md, "Stand-in directory"; contracts/pipeline.md, "`wixqa_rag.standin`";
research.md, section 12; FR-025).

A stand-in returns what two JSON files written by hand prescribe: a vector for a text, a
reply for a question, their token counts, a delay and a failure. It finds its prescription
by the exact text. The stand-ins follow the rules of `providers`: one call is one model
call. They never read `OPENAI_API_KEY` and never open a network connection.
"""

import json
import math
import time
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from wixqa_rag import providers

EMBEDDING_FILE = "embedding.json"
GENERATION_FILE = "generation.json"
# The stand-in reranker of spec 7, optional in a stand-in directory (specs/007-exp-reranker,
# data-model.md, "The stand-in reranker").
RERANK_FILE = "rerank.json"
# A pair that the stand-in reranker does not name gets this number minus its position.
_UNNAMED_PAIR = 6

# The provider that a build record names for a build with stand-ins.
PROVIDER = "stand-in"

_FOR_GOOD = "for good"
_TEMPORARILY = "temporarily"
# The words after which the question stands in a message of the layout.
_QUESTION = "Question: "
_SHOWN = 60


class StandInError(Exception):
    """The directory cannot be read, or a file does not have the form of data-model.md,
    "Stand-in directory". The message names the file."""


def _nothing_prescribed(text: str) -> providers.FailureForGood:
    return providers.FailureForGood(f"the stand-in prescribes nothing for {text[:_SHOWN]}")


def _failure(way: str, what: str) -> Exception:
    if way == _TEMPORARILY:
        return providers.TemporaryFailure(f"the stand-in prescribes a temporary failure of {what}")
    return providers.FailureForGood(f"the stand-in prescribes a failure for good of {what}")


class _QuestionEmbedder:
    """The stand-in for the embedder of questions."""

    def __init__(self, model: str, texts: dict[str, dict]) -> None:
        self.model = model
        self._texts = texts

    def embed(self, text: str, time_left: float) -> providers.EmbeddingReply:
        prescribed = self._texts.get(text)
        if prescribed is None:
            raise _nothing_prescribed(text)
        if "fails" in prescribed:
            raise _failure(prescribed["fails"], "the embedding")
        return providers.EmbeddingReply(
            vector=list(prescribed["vector"]),
            input_tokens=prescribed["tokens"],
            model=self.model,
        )


class _Generator:
    """The stand-in for the generator. It reports the service tier it was made with and no
    cached, cache-write or reasoning tokens."""

    def __init__(self, model: str, questions: dict[str, dict], service_tier: str) -> None:
        self.model = model
        self._questions = questions
        self._service_tier = service_tier

    def generate(
        self, instructions: str, message: str, time_left: float
    ) -> providers.GenerationReply:
        question = message.rpartition(_QUESTION)[2]
        prescribed = self._questions.get(question)
        if prescribed is None:
            raise _nothing_prescribed(question)
        delay = prescribed.get("delay_seconds", 0)
        if delay > time_left:
            # As a real call that ran out of time: the time left is waited, and no more.
            time.sleep(max(time_left, 0))
            raise providers.TemporaryFailure("the call to the stand-in ran out of time")
        if delay > 0:
            time.sleep(delay)
        if "fails" in prescribed:
            raise _failure(prescribed["fails"], "the generation")
        return providers.GenerationReply(
            text=prescribed["text"],
            input_tokens=prescribed["input_tokens"],
            output_tokens=prescribed["output_tokens"],
            model=self.model,
            cut_off=prescribed.get("cut_off", False),
            service_tier=self._service_tier,
            cached_tokens=0,
            cache_write_tokens=0,
            reasoning_tokens=0,
        )


class _Reranker:
    """The stand-in reranker (specs/007-exp-reranker, data-model.md, "The stand-in
    reranker"). It scores a pair from the table of `rerank.json`, by the text of the question
    and the article id of the candidate; a pair that the table does not name, or that comes
    without an article id, gets 6 minus its position, counted from 0. It is not a model call
    and costs nothing."""

    def __init__(self, scores: dict[str, dict[str, float]]) -> None:
        self._scores = scores

    def score(
        self, question: str, text: str, *, article_id: str | None = None, position: int = 0
    ) -> float:
        named = self._scores.get(question, {})
        if article_id is not None and article_id in named:
            return float(named[article_id])
        return float(_UNNAMED_PAIR - position)


@dataclass(frozen=True)
class _Embedded:
    """The answer of the index embedder, as `embedding.Embedded`."""

    vectors: list[list[float]]
    tokens: int
    model: str


class _IndexEmbedder:
    """The stand-in for `embedding.Embedder`, for `index.build`."""

    provider = PROVIDER

    def __init__(self, model: str, dimensions: int, price: float, texts: dict[str, dict]) -> None:
        self.model = model
        self.dimensions = dimensions
        self.price_usd_per_million_tokens = price
        self._texts = texts

    def embed(self, texts: Sequence[str]) -> _Embedded:
        vectors, tokens = [], 0
        for text in texts:
            prescribed = self._texts.get(text)
            if prescribed is None:
                raise RuntimeError(f"the stand-in prescribes nothing for {text[:_SHOWN]}")
            if "fails" in prescribed:
                raise RuntimeError(
                    f"the stand-in prescribes a failure of the embedding of {text[:_SHOWN]}"
                )
            vectors.append(list(prescribed["vector"]))
            tokens += prescribed["tokens"]
        return _Embedded(vectors=vectors, tokens=tokens, model=self.model)


class StandIns:
    """The stand-ins of one directory."""

    def __init__(self, embedding: dict, generation: dict, rerank: dict | None = None) -> None:
        rerank = {"recipes": [], "questions": []} if rerank is None else rerank
        # The stand-in recipes by name: the object of each row of `rerank.json`.
        self.rerank_recipes = {row["name"]: dict(row) for row in rerank["recipes"]}
        self._rerank_scores = {entry["question"]: entry["scores"] for entry in rerank["questions"]}
        self._texts = {entry["text"]: entry for entry in embedding["texts"]}
        self._questions = {entry["question"]: entry for entry in generation["questions"]}
        self._generation_model = generation["model"]
        self.question_embedder = _QuestionEmbedder(embedding["model"], self._texts)
        self.index_embedder = _IndexEmbedder(
            embedding["model"],
            embedding["dimensions"],
            embedding["price_usd_per_million_tokens"],
            self._texts,
        )

    def generator(self, service_tier: str) -> _Generator:
        """The stand-in generator, which reports the service tier of the config."""
        return _Generator(self._generation_model, self._questions, service_tier)

    def reranker(self) -> _Reranker:
        """The stand-in reranker of the directory."""
        return _Reranker(self._rerank_scores)


def _is_whole(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _is_number(value: object) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _read_object(file: Path) -> dict:
    try:
        document = json.loads(file.read_bytes().decode("utf-8"))
    except OSError, ValueError:
        raise StandInError(f"{file.as_posix()} cannot be read as JSON") from None
    if not isinstance(document, dict):
        raise StandInError(f"{file.as_posix()} is not a JSON object")
    return document


def _entries(file: Path, document: dict, key: str, named_by: str) -> list[dict]:
    """The list of a file, whose entries are objects named by a text that occurs once."""
    entries = document.get(key)
    if not isinstance(entries, list):
        raise StandInError(f"{file.as_posix()}: {key} is not a list")
    seen = set()
    for number, entry in enumerate(entries, start=1):
        where = f"{file.as_posix()}: entry {number} of {key}"
        if not isinstance(entry, dict):
            raise StandInError(f"{where} is not an object")
        if not isinstance(entry.get(named_by), str):
            raise StandInError(f"{where} has no {named_by} that is a text")
        if entry[named_by] in seen:
            raise StandInError(f"{where} repeats a {named_by}")
        seen.add(entry[named_by])
        if "fails" in entry and entry["fails"] not in (_FOR_GOOD, _TEMPORARILY):
            raise StandInError(f"{where} has a fails that is neither for good nor temporarily")
    return entries


def _check_embedding(file: Path, document: dict) -> None:
    if not isinstance(document.get("model"), str) or not document["model"]:
        raise StandInError(f"{file.as_posix()}: model is not a text")
    dimensions = document.get("dimensions")
    if not _is_whole(dimensions) or dimensions < 1:
        raise StandInError(f"{file.as_posix()}: dimensions is not a whole number of 1 or more")
    price = document.get("price_usd_per_million_tokens")
    if not _is_number(price) or price < 0:
        raise StandInError(
            f"{file.as_posix()}: price_usd_per_million_tokens is not a number of 0 or more"
        )
    for number, entry in enumerate(_entries(file, document, "texts", "text"), start=1):
        if "fails" in entry:
            continue
        where = f"{file.as_posix()}: entry {number} of texts"
        vector = entry.get("vector")
        if not (
            isinstance(vector, list)
            and len(vector) == dimensions
            and all(_is_number(value) for value in vector)
        ):
            raise StandInError(f"{where} has no vector of {dimensions} numbers")
        if not _is_whole(entry.get("tokens")) or entry["tokens"] < 0:
            raise StandInError(f"{where} has no tokens that are a whole number of 0 or more")


def _check_generation(file: Path, document: dict) -> None:
    if not isinstance(document.get("model"), str) or not document["model"]:
        raise StandInError(f"{file.as_posix()}: model is not a text")
    for number, entry in enumerate(_entries(file, document, "questions", "question"), start=1):
        where = f"{file.as_posix()}: entry {number} of questions"
        if "delay_seconds" in entry and not (
            _is_number(entry["delay_seconds"]) and entry["delay_seconds"] >= 0
        ):
            raise StandInError(f"{where} has a delay_seconds that is not a number of 0 or more")
        if "cut_off" in entry and not isinstance(entry["cut_off"], bool):
            raise StandInError(f"{where} has a cut_off that is neither true nor false")
        if "fails" in entry:
            continue
        if not isinstance(entry.get("text"), str):
            raise StandInError(f"{where} has no text that is a text")
        for field in ("input_tokens", "output_tokens"):
            if not _is_whole(entry.get(field)) or entry[field] < 0:
                raise StandInError(f"{where} has no {field} that is a whole number of 0 or more")


def _check_rerank(file: Path, document: dict) -> None:
    for number, entry in enumerate(_entries(file, document, "recipes", "name"), start=1):
        where = f"{file.as_posix()}: entry {number} of recipes"
        if not _is_whole(entry.get("candidates")) or entry["candidates"] < 1:
            raise StandInError(f"{where} has no candidates that are a whole number of 1 or more")
        if set(entry) != {"name", "candidates"}:
            raise StandInError(f"{where} has fields other than name and candidates")
    for number, entry in enumerate(_entries(file, document, "questions", "question"), start=1):
        scores = entry.get("scores")
        if not (
            isinstance(scores, dict)
            and all(isinstance(key, str) and _is_number(value) for key, value in scores.items())
        ):
            raise StandInError(
                f"{file.as_posix()}: entry {number} of questions has no scores that are an "
                "object of numbers"
            )


def read(directory: Path | str) -> StandIns:
    """Read the files of a stand-in directory: both files of the providers, and the file of
    the stand-in reranker when the directory holds one. Raises `StandInError`."""
    directory = Path(directory)
    if not directory.is_dir():
        raise StandInError(
            f"{directory.as_posix()} is not a directory with {EMBEDDING_FILE} and {GENERATION_FILE}"
        )
    embedding = _read_object(directory / EMBEDDING_FILE)
    _check_embedding(directory / EMBEDDING_FILE, embedding)
    generation = _read_object(directory / GENERATION_FILE)
    _check_generation(directory / GENERATION_FILE, generation)
    rerank = None
    if (directory / RERANK_FILE).exists():
        rerank = _read_object(directory / RERANK_FILE)
        _check_rerank(directory / RERANK_FILE, rerank)
    return StandIns(embedding, generation, rerank)
