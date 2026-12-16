"""One question, from its text to its entry (specs/003-end-to-end-skeleton: spec.md, FR-001
to FR-010; data-model.md, "The layout `passages-question-v1`", "How a question ends" and "An
entry of `results.jsonl`"; contracts/pipeline.md, "`wixqa_rag.pipeline`").

The pipeline embeds the question, searches the index, composes the context, sends one
request to the generation model and classifies the reply. It makes every further attempt
itself, gives every call the time that is left of the question, and returns an entry for
every way out but one: a failure about the run is raised.

With a reranker of spec 7 in `Settings`, the search asks for the candidates of its recipe,
the reranker scores them one by one, and the first k of the reranked order are placed in the
request (specs/007-exp-reranker: spec.md, FR-006 to FR-011; data-model.md, "What a question
does" and "Additions to the run record"; research.md, section 5). The reranker is not a model
call.

With `retrieve` in `Settings`, a run of the method `hybrid-rrf-v1` retrieves the passages
through it in place of the search (specs/006-exp-hybrid-search, FR-002 and FR-009). With
both, `retrieve` is asked for the candidates of the recipe, the first N of the fused list,
which the reranker then scores (specs/008-exp-combination, FR-009 and FR-010).

With the selection `articles-v1` in the config, the search (or `retrieve`) is asked for the
50 candidates of the selection, or for the reranker's candidates with a reranker; the
selection is made on the candidates in their order, or on the full reranked order, and the
first k that remain are placed in the request (specs/014-exp-article-selection, FR-002 to
FR-005). The article types come in through `Settings`.

With the setting `retrieval.queries` in the config, one call to the generation model first
rewrites the question into 1 to 3 search queries; the queries are embedded in one call, each
is searched for the candidates, and the merged list of `queries.merge` takes the place of the
search's list; a reply that cannot be read and a failed call fall back to the question itself
(specs/017-exp-query-decomposition, FR-002 to FR-007). The reranker and the message to the
generation model keep the question as published.

The module reads no file and prints nothing. The search, the retrieval, the wait, the clock
and the reranker come in through `Settings`.
"""

import dataclasses
import hashlib
import threading
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from fractions import Fraction

from wixqa_rag import providers, queries, reranking, selection, store

LAYOUT = "passages-question-v1"

_FIRST_LINE = "Passages:"
_QUESTION = "\n\nQuestion: "


@dataclass(frozen=True)
class Passage:
    """One retrieved passage: its place in the index, its text, its similarity to the
    question, and the url of its article in the corpus file. A passage of the recipe
    `hybrid-rrf-v1` also has its place in the dense list and in the keyword list (from 1, or
    None when it is not in that list) and its exact fused score; all three are None for
    dense search (specs/006-exp-hybrid-search, contracts/records.md, "Python names")."""

    article_id: str
    passage_no: int
    text: str
    similarity: float
    url: str
    dense_place: int | None = None
    keyword_place: int | None = None
    fused_score: Fraction | None = None
    # With the setting `retrieval.queries`: the place of the passage in each query's list
    # (from 1, or None when it is not in that list); None without the setting
    # (specs/017-exp-query-decomposition, FR-004).
    query_places: tuple | None = None


@dataclass(frozen=True)
class Retrieval:
    """What `Settings.retrieve` returns: the passages of the retrieved list, in order, and
    the two lists before fusion in the form the entry records them (`{"dense": [...],
    "keyword": [...]}`)."""

    passages: Sequence[Passage]
    candidates: dict


def compose_context(passages: Sequence[Passage]) -> str:
    """The context of the layout: the line `Passages:`, and for each passage, in the order
    given, the line `[i] <url>` and its text. It ends with the last character of the last
    passage."""
    blocks = [
        f"[{number}] {passage.url}\n{passage.text}" for number, passage in enumerate(passages, 1)
    ]
    return "\n\n".join([_FIRST_LINE, *blocks])


def compose_message(context: str, question: str) -> str:
    """The message of the request: the context, an empty line, and the question as
    published."""
    return context + _QUESTION + question


def status_of(text: str, no_answer: str) -> str:
    """`"no_answer"` when the text without the white space at its two ends is the sentence
    for "cannot answer", otherwise `"answered"`."""
    return "no_answer" if text.strip() == no_answer else "answered"


def sources_of(passages: Sequence[Passage]) -> list[dict]:
    """The sources of an answer: the articles of the passages, each once, in the order of
    their first passage, with id and url."""
    urls: dict[str, str] = {}
    for passage in passages:
        urls.setdefault(passage.article_id, passage.url)
    return [{"article_id": article_id, "url": url} for article_id, url in urls.items()]


@dataclass(frozen=True)
class Call:
    """One model call that was made. Both counts are None when the call ended without token
    counts: by an error, or by being abandoned."""

    model: str
    input_tokens: int | None
    output_tokens: int | None


@dataclass(frozen=True)
class Outcome:
    """How a question ended."""

    # The document of the line of `results.jsonl`, without `cost_usd`.
    entry: dict
    # The model calls of the question, in order.
    calls: list[Call]


class _Abandoned(Exception):
    """The question was abandoned: no further call is sent for it. `answer` catches it."""


class Partial:
    """What the work on one question has reached. `answer` keeps it up to date; a caller
    that stops waiting for `answer` reads it with `abandon` (research.md, section 9).

    Once abandoned, a `Partial` changes no more, and it refuses to send a call: whether it
    was abandoned and the registration of a call in flight are one step under its lock, so
    no call can be sent that is counted neither with its tokens nor at its bound.
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.calls: list[Call] = []
        # The model of a call that was sent and has not ended.
        self.in_flight: str | None = None
        # The step that is being worked on, in the words of a reason.
        self.step = "the embedding of the question"
        self.retrieved: list[Passage] | None = None
        self.placed: list[Passage] | None = None
        self.context: str | None = None
        # Whether the question is retrieved by `Settings.retrieve`, and the two lists before
        # fusion that it returned (spec 006, FR-009).
        self.hybrid = False
        self.candidates: dict | None = None
        # With a reranker: the score of every candidate, once all were scored, and the
        # passages of the generation list with their scores and positions, once it exists.
        self.scores: list[float] | None = None
        self.reranked: list[dict] | None = None
        # With the selection: the passages of the generation list with their positions.
        self.selected: list[dict] | None = None
        # With the setting `retrieval.queries`: what the decomposition gave, once it ended.
        self.queries: dict | None = None
        self.abandoned = False
        # The config and the clock of the question, and the moment it was received.
        self.config = None
        self.clock: Callable[[], float] | None = None
        self.started: float | None = None

    def begin(self, config, clock: Callable[[], float]) -> float:
        """Note the moment the question was received, once, and return it."""
        with self._lock:
            if self.started is None:
                self.config, self.clock, self.started = config, clock, clock()
            return self.started

    def _set(self, **values) -> None:
        with self._lock:
            if not self.abandoned:
                for name, value in values.items():
                    setattr(self, name, value)

    def _go_on(self) -> None:
        """Raise `_Abandoned` when the question was abandoned."""
        with self._lock:
            if self.abandoned:
                raise _Abandoned()

    def _send(self, model: str, step: str, **values) -> None:
        """Register a call as in flight, with what comes into being when it is sent, or
        raise `_Abandoned`, in one step: the caller sends the call only after this returns."""
        with self._lock:
            if self.abandoned:
                raise _Abandoned()
            for name, value in values.items():
                setattr(self, name, value)
            self.in_flight, self.step = model, step

    def _ended(self, call: Call) -> None:
        with self._lock:
            if not self.abandoned:
                self.calls = [*self.calls, call]
                self.in_flight = None

    def abandon(self) -> Partial:
        """Stop following the work, and return what it had reached. A call that was in
        flight is a call that ended without token counts."""
        with self._lock:
            self.abandoned = True
            if self.in_flight is not None:
                self.calls = [*self.calls, Call(self.in_flight, None, None)]
                self.in_flight = None
        return self


@dataclass(frozen=True)
class Settings:
    """What one question needs."""

    # The `pipelineconfig.PipelineConfig` of the run.
    config: object
    embedder: providers.QuestionEmbedder
    generator: providers.Generator
    # `search(vector, top_k, time_left)` returns `Passage` values.
    search: Callable[[Sequence[float], int, float], Sequence[Passage]]
    # `sleep(seconds)` waits.
    sleep: Callable[[float], None]
    # A function without arguments that returns seconds.
    clock: Callable[[], float]
    # Where `answer` notes what it has reached, for a caller that may stop waiting.
    partial: Partial | None = None
    # `retrieve(question, vector, top_k, time_left)` returns a `Retrieval`. A run of the
    # method `hybrid-rrf-v1` sets it, and the pipeline then calls it in place of `search`;
    # a run of the method `dense` leaves it None (spec 006, contracts/records.md).
    retrieve: Callable[[str, Sequence[float], int, float], Retrieval] | None = None
    # The `reranking.Reranker` of the run, or None without a recipe (specs/007-exp-reranker).
    reranker: object = None
    # Article id -> `article_type` of the corpus file, for a run with the selection
    # (specs/014-exp-article-selection, FR-003); None without it.
    article_types: Mapping[str, str] | None = None


def _tokens(calls: Sequence[Call], models: Sequence[str]) -> list[dict]:
    """One object for each model of which at least one call reported tokens; the counts of
    several calls to one model are added."""
    found = []
    for model in dict.fromkeys(models):
        reported = [call for call in calls if call.model == model and call.input_tokens is not None]
        if reported:
            found.append(
                {
                    "model": model,
                    "input_tokens": sum(call.input_tokens for call in reported),
                    "output_tokens": sum(call.output_tokens or 0 for call in reported),
                }
            )
    return found


def _entry(
    question_id: str,
    status: str,
    partial: Partial,
    models: Sequence[str],
    latency: float,
    *,
    reason: str | None = None,
    reply: providers.GenerationReply | None = None,
) -> dict:
    """The entry of a question that was asked, by the table of data-model.md, "An entry of
    `results.jsonl`"."""
    retrieved, placed, scores = partial.retrieved, partial.placed, partial.scores
    entry = {
        "question_id": question_id,
        "status": status,
        "retrieved_list": None
        if retrieved is None
        else [passage.article_id for passage in retrieved],
        "generation_list": None if placed is None else [passage.article_id for passage in placed],
        "context": partial.context,
        "answer": None if reply is None else reply.text,
        "answer_sha256": None
        if reply is None
        else hashlib.sha256(reply.text.encode("utf-8")).hexdigest(),
        "tokens": _tokens(partial.calls, models),
        "latency_seconds": latency,
        "retrieved": None
        if retrieved is None
        else [
            _retrieved_item(passage, None if scores is None else scores[position])
            for position, passage in enumerate(retrieved)
        ],
        "sources": sources_of(placed) if status == "answered" else None,
        "model_reported": None if reply is None else reply.model,
        "answer_cut_off": None if reply is None else bool(reply.cut_off),
        "model_calls": len(partial.calls),
        "reason": reason,
        "generation_usage": None
        if reply is None
        else {
            "service_tier": reply.service_tier,
            "cached_tokens": reply.cached_tokens,
            "cache_write_tokens": reply.cache_write_tokens,
            "reasoning_tokens": reply.reasoning_tokens,
        },
    }
    if partial.hybrid:
        # A question retrieved by `Settings.retrieve`: the two lists before fusion stand after
        # `retrieved`, `null` exactly when `retrieved` is `null` (spec 006, data-model.md).
        with_candidates = {}
        for key, value in entry.items():
            with_candidates[key] = value
            if key == "retrieved":
                with_candidates["candidates"] = None if retrieved is None else partial.candidates
        entry = with_candidates
    # An entry of a run with a recipe has `reranked`; one without has neither it nor a score
    # (specs/007-exp-reranker, FR-007).
    if getattr(partial.config, "reranking", None) is not None:
        entry["reranked"] = partial.reranked
    # An entry of a run with the selection has `selected`, last; one without has no such key
    # (specs/014-exp-article-selection, FR-005).
    if getattr(partial.config, "selection", None) is not None:
        entry["selected"] = partial.selected
    # An entry of a run with the setting `retrieval.queries` has `queries`, last; one without
    # has no such key (specs/017-exp-query-decomposition, FR-006).
    if getattr(partial.config, "queries", None) is not None:
        entry["queries"] = partial.queries
    return entry


def _retrieved_item(passage: Passage, score: float | None = None) -> dict:
    """An item of `retrieved`: spec 3's three fields; for a passage of the recipe
    `hybrid-rrf-v1` its two places and the float of its exact fused score; and with a
    reranker, the `score` of the passage (specs/007-exp-reranker)."""
    item = {
        "article_id": passage.article_id,
        "passage_no": passage.passage_no,
        "similarity": passage.similarity,
    }
    if passage.fused_score is not None:
        item["dense_place"] = passage.dense_place
        item["keyword_place"] = passage.keyword_place
        item["fused_score"] = float(passage.fused_score)
    if passage.query_places is not None:
        item["query_places"] = list(passage.query_places)
    if score is not None:
        item["score"] = score
    return item


def _time_limit_passed(config, step: str) -> str:
    return f"the time limit of {config.timeout_seconds} seconds passed during {step}"


def timed_out_entry(question_id: str, partial: Partial) -> dict:
    """The `timeout` entry for a question whose thread did not return in time, from what the
    thread had reached: `partial` is the `Partial` of its `Settings`, begun by the caller
    and abandoned. The latency is the time since the question was received."""
    config = partial.config
    return _entry(
        question_id,
        "timeout",
        partial,
        (config.embedding_model, config.generation_model),
        max(partial.clock() - partial.started, config.timeout_seconds),
        reason=_time_limit_passed(config, partial.step),
    )


def answer(question_id: str, question: str, settings: Settings) -> Outcome:
    """Work on one question to its end, by the table "How a question ends" of
    data-model.md, and return its entry and its model calls. Raises `providers.RunFailure`
    and nothing else. Every call gets the time that is left of the question; when none is
    left, the question ends as `timeout`."""
    config, clock = settings.config, settings.clock
    partial = Partial() if settings.partial is None else settings.partial
    models = (config.embedding_model, config.generation_model)
    started = partial.begin(config, clock)
    partial._set(hybrid=settings.retrieve is not None)

    def left() -> float:
        return started + config.timeout_seconds - clock()

    def abandoned() -> Outcome:
        """The way out of a question that its caller abandoned: the `timeout` entry of what
        it had reached, which the caller makes as well."""
        partial.abandon()
        return Outcome(entry=timed_out_entry(question_id, partial), calls=list(partial.calls))

    def ended(status: str, reason: str | None = None, reply=None) -> Outcome:
        if partial.abandoned:
            return abandoned()
        latency = clock() - started
        if status == "timeout":
            # The limit passed: the latency is not below it by the rounding of the clock.
            latency = max(latency, config.timeout_seconds)
        entry = _entry(question_id, status, partial, models, latency, reason=reason, reply=reply)
        return Outcome(entry=entry, calls=list(partial.calls))

    def timed_out() -> Outcome:
        return ended("timeout", _time_limit_passed(config, partial.step))

    def attempts(
        model: str, step: str, call: Callable[[float], object], counts, **placing
    ) -> object:
        """Make a model call until it returns, by the rules of FR-008. Returns the reply, or
        the `Outcome` of the way out. `placing` is what comes into being when the first call
        is sent, or when it would have been sent and no call is left for it."""
        while True:
            time_left = left()
            if time_left <= 0:
                return timed_out()
            if len(partial.calls) >= config.max_calls:
                # No call is sent when calls = `max_calls` (data-model.md, "How a question
                # ends").
                partial._set(**placing)
                return ended(
                    "call_limit",
                    f"the limit of {config.max_calls} model calls was reached before {step}",
                )
            partial._send(model, step, **placing)
            try:
                reply = call(time_left)
            except providers.RunFailure:
                partial._ended(Call(model, None, None))
                raise
            except providers.TemporaryFailure as failure:
                partial._ended(Call(model, None, None))
                if left() <= 0:
                    return timed_out()
                if len(partial.calls) >= config.max_calls:
                    return ended(
                        "call_limit",
                        f"the limit of {config.max_calls} model calls was reached; "
                        f"the last call failed: {failure.reason}",
                    )
                partial._set(step="the wait before a further attempt")
                settings.sleep(min(config.retry_wait_seconds, left()))
                continue
            except providers.FailureForGood as failure:
                partial._ended(Call(model, None, None))
                return ended("error", failure.reason)
            except Exception as error:
                partial._ended(Call(model, None, None))
                return ended("error", f"the call to {model} failed ({type(error).__name__})")
            if left() <= 0:
                # A reply that arrives after the time limit is ignored: the call was
                # abandoned when the limit passed, and counts without its token counts.
                partial._ended(Call(model, None, None))
                return timed_out()
            partial._ended(Call(model, *counts(reply)))
            return reply

    try:
        if getattr(config, "queries", None) is not None:
            decomposed = _decompose(question, settings, partial, timed_out, left)
            if isinstance(decomposed, Outcome):
                return decomposed
        return _answer(question, settings, partial, attempts, ended, timed_out, left)
    except _Abandoned:
        return abandoned()


def _decompose(question, settings, partial, timed_out, left) -> dict | Outcome:
    """The decomposition of the question (specs/017-exp-query-decomposition, FR-002 and
    FR-007): one call to the generation model, never tried again, within its own time limit
    and the time left of the question. Returns what `queries` of the entry records, also
    noted in `partial`, or the `Outcome` of a question whose time ended. A reply that cannot
    be read and a failed call give the question itself as the one query; a failure about the
    run is raised."""
    config = settings.config
    model = config.generation_model
    time_left = left()
    if time_left <= 0:
        return timed_out()
    partial._send(model, "the decomposition of the question")
    tokens = (None, None)
    try:
        reply = settings.generator.generate(
            queries.INSTRUCTIONS, question, min(time_left, queries.TIME_LIMIT_SECONDS)
        )
    except providers.RunFailure:
        partial._ended(Call(model, None, None))
        raise
    except (providers.TemporaryFailure, providers.FailureForGood) as failure:
        partial._ended(Call(model, None, None))
        fallback = f"the call failed: {failure.reason}"
    except Exception as error:
        partial._ended(Call(model, None, None))
        fallback = f"the call failed ({type(error).__name__})"
    else:
        if left() <= 0:
            # A reply after the time limit of the question is ignored, as in `answer`.
            partial._ended(Call(model, None, None))
            return timed_out()
        tokens = (reply.input_tokens, reply.output_tokens)
        partial._ended(Call(model, *tokens))
        fallback = None
        if reply.cut_off:
            fallback = "the reply was cut off at the limit on output tokens"
        elif not isinstance(reply.text, str):
            fallback = "the reply has no text"
        else:
            try:
                found = queries.parse(reply.text)
            except queries.NotQueries as refused:
                fallback = refused.reason
    if left() <= 0:
        return timed_out()
    record = {
        "queries": [question] if fallback is not None else found,
        "decomposed": fallback is None,
        "fallback": fallback,
        "input_tokens": tokens[0],
        "output_tokens": tokens[1],
    }
    partial._set(queries=record)
    return record


def _answer(question, settings, partial, attempts, ended, timed_out, left) -> Outcome:
    """The steps of one question; `answer` gives the ways out."""
    config = settings.config

    # Embed the question; with the setting `retrieval.queries`, its queries, several in one
    # call (specs/017-exp-query-decomposition, FR-003).
    texts = [question] if partial.queries is None else partial.queries["queries"]
    if len(texts) == 1:
        embedded = attempts(
            config.embedding_model,
            "the embedding of the question",
            lambda time_left: settings.embedder.embed(texts[0], time_left),
            lambda reply: (reply.input_tokens, 0),
        )
        vectors = None if isinstance(embedded, Outcome) else [embedded.vector]
    else:
        embedded = attempts(
            config.embedding_model,
            "the embedding of the queries",
            lambda time_left: settings.embedder.embed_all(texts, time_left),
            lambda reply: (reply.input_tokens, 0),
        )
        vectors = None if isinstance(embedded, Outcome) else list(embedded.vectors)
    if isinstance(embedded, Outcome):
        return embedded

    # Search the index. The search is not a model call.
    partial._go_on()
    time_left = left()
    partial._set(step="the search of the index")
    if time_left <= 0:
        return timed_out()
    candidates = None
    chosen = getattr(config, "selection", None)
    if settings.reranker is not None:
        wanted = settings.reranker.candidates
    elif chosen is not None:
        wanted = selection.CANDIDATES
    else:
        wanted = config.top_k
    try:
        if partial.queries is not None:
            # Each query searched for the candidates; the merged list in place of the
            # search's (specs/017-exp-query-decomposition, FR-004).
            lists = []
            for vector in vectors:
                time_left = left()
                if time_left <= 0:
                    return timed_out()
                lists.append(list(settings.search(vector, wanted, time_left)))
            passages = [
                dataclasses.replace(item.passage, query_places=item.places)
                for item in queries.merge(lists, wanted)
            ]
        elif settings.retrieve is None:
            passages = list(settings.search(vectors[0], wanted, time_left))
        else:
            retrieval = settings.retrieve(question, vectors[0], wanted, time_left)
            passages, candidates = list(retrieval.passages), retrieval.candidates
    except providers.RunFailure:
        raise
    except Exception as error:
        if left() <= 0:
            return timed_out()
        if isinstance(error, store.Unreachable):
            return ended("error", f"the search of the index failed: {error}")
        return ended("error", f"the search of the index failed ({type(error).__name__})")
    if left() <= 0:
        return timed_out()
    partial._set(retrieved=passages, candidates=candidates)

    # Rerank the candidates (specs/007-exp-reranker): pair by pair, in the order of the search,
    # each with the time that is left; the first k of the order of the recipe's rule go to
    # generation: the reranked order, or the fused order (specs/015-exp-fused-rerank); with the
    # selection, the first k that the selection keeps of that full order.
    placing = {}
    positions = {id(passage): position for position, passage in enumerate(passages)}
    if settings.reranker is not None:
        partial._set(step="the reranking of the candidates")
        scores = []
        for position, passage in enumerate(passages):
            partial._go_on()
            if left() <= 0:
                return timed_out()
            try:
                scores.append(
                    float(
                        settings.reranker.score(
                            question,
                            passage.text,
                            article_id=passage.article_id,
                            position=position,
                        )
                    )
                )
            except Exception as error:
                return ended(
                    "error", f"the reranking of the candidates failed ({type(error).__name__})"
                )
        partial._go_on()
        if left() <= 0:
            return timed_out()
        # The rule of the recipe (specs/015-exp-fused-rerank); a reranker without a recipe has
        # the rule of spec 7.
        recipe = getattr(settings.reranker, "recipe", None)
        rule = getattr(recipe, "to_generation", reranking.FIRST_TOP_K)
        order, passages = reranking.reranked(passages, scores, config.top_k, rule)
        if chosen is not None:
            passages = selection.select(order, settings.article_types, config.top_k)
        partial._set(scores=scores)
        placing["reranked"] = [
            {
                "article_id": passage.article_id,
                "passage_no": passage.passage_no,
                "score": scores[positions[id(passage)]],
                "retrieved_position": positions[id(passage)] + 1,
            }
            for passage in passages
        ]
    elif chosen is not None:
        passages = selection.select(passages, settings.article_types, config.top_k)
    if chosen is not None:
        placing["selected"] = [
            {
                "article_id": passage.article_id,
                "passage_no": passage.passage_no,
                "retrieved_position": positions[id(passage)] + 1,
            }
            for passage in passages
        ]

    # Compose the context and send the request. The generation list and the context come
    # into being when the first request is sent, from the passages placed in it, or when it
    # would have been sent and no call is left for it.
    context = compose_context(passages)
    message = compose_message(context, question)
    reply = attempts(
        config.generation_model,
        "the call to the generation model",
        lambda time_left: settings.generator.generate(config.instructions, message, time_left),
        lambda reply: (reply.input_tokens, reply.output_tokens),
        placed=passages,
        context=context,
        **placing,
    )
    if isinstance(reply, Outcome):
        return reply

    # Read the reply.
    if not isinstance(reply.text, str) or not reply.text:
        return ended("error", "the reply of the generation model has no text")
    return ended(status_of(reply.text, config.no_answer), reply=reply)
