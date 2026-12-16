"""The command `run make`: one run of the pipeline on a question set, and its record
(specs/003-end-to-end-skeleton: spec.md, FR-011 to FR-021 and FR-025 to FR-030;
data-model.md, "The steps before a run", "The bounds", "The budget of a run" and "Run
record"; contracts/cli.md, "`run make`"; contracts/pipeline.md, "`wixqa_rag.making`" and "How
`making.command` records a run"; research.md, sections 7, 9 and 13).

The command works through the steps before a run and ends at the first that does not hold.
Then it computes the bounds, asks the questions in the order of the set, each in a thread
that it awaits for the time limit, and compares the budget before each. The record is
written next to the runs directory, checked there with the run check of spec 2, and moved
into the registry only when it passes.

A config that names a reranking recipe (specs/007-exp-reranker) adds step 4b, the recipe,
after step 4 and the stand-in directory, and step 10b, the reranker made ready, after step 10a;
a config without one passes both without a line or a check.

A config with the selection `articles-v1` (specs/014-exp-article-selection) reads the
`article_type` of every article from the corpus file, as it reads the urls, prints the line
`selection:`, and records the recipe in `run.json` as `selection`.

A config with the setting `retrieval.queries` (specs/017-exp-query-decomposition) prints the
lines `queries:` and `bound of a decomposition call:`, bounds an embedding call by the longest
question or the queries of one reply, whichever is longer, counts every call to the generation
model at the larger of the bounds of a generation call and of a decomposition call, adds the
cost of the decomposition to `queries` of each entry, and records the recipe with the totals
of the run in `run.json` as `queries`.

`command` is the only function of this feature that writes a file, and it writes new files
only. It reaches the store through `store.connect`, `store.state_of`, `store.search`,
`store.longest_passage_bytes` and the audit gate, and, for a config of the method
`hybrid-rrf-v1`, through `store.make_keyword_side`, `store.keyword_search` and
`store.drop_keyword_side` (specs/006-exp-hybrid-search: data-model.md, "The keyword side";
research.md, section 9), and through nothing else.
"""

import dataclasses
import json
import os
import re
import shutil
import threading
import time
from datetime import UTC, datetime
from fractions import Fraction
from pathlib import Path

from wixqa_rag import (
    audit,
    bounds,
    cli,
    dataset,
    hybrid,
    index,
    metrics,
    pipeline,
    pipelineconfig,
    providers,
    queries,
    questionsets,
    reranking,
    runs,
    selection,
    settings,
    standin,
    store,
)

NAME = "run make"

# FR-018: the budget of a run without `--budget-usd`, and the largest budget of a run.
DEFAULT_BUDGET_USD = 1.00
LARGEST_BUDGET_USD = 1.00

# Where a record that did not pass the run check is kept, outside version control.
REJECTED_RUNS_DIR = Path("data", "rejected-runs")

# A budget as it is typed: a decimal number.
_BUDGET = re.compile(r"[0-9]+(\.[0-9]+)?")


def _usd(amount: Fraction | float | int) -> str:
    """A cost, a budget and a bound: eight digits after the decimal point."""
    return f"{float(amount):.8f}"


class Budget:
    """The state of data-model.md, "The budget of a run": what the run spent, exactly, and
    the two counters of its model calls."""

    def __init__(self, budget: Fraction, question_bound: Fraction, prices: list[dict]) -> None:
        self.budget = budget
        self.question_bound = question_bound
        self._prices = prices
        self.spent = Fraction(0)
        self.calls_at_bound = 0
        self.calls_above_bound = 0

    def covers_a_question(self) -> bool:
        """Rule 1: whether what was spent and the bound of a question are within the budget."""
        return self.spent + self.question_bound <= self.budget

    def count(self, call: pipeline.Call, bound: Fraction) -> None:
        """Rules 2 and 3: count one model call, whose bound is `bound`."""
        if call.input_tokens is None:
            self.spent += bound
            self.calls_at_bound += 1
            return
        tokens = [
            {
                "model": call.model,
                "input_tokens": call.input_tokens,
                "output_tokens": call.output_tokens or 0,
            }
        ]
        cost = metrics.exact_entry_cost(tokens, self._prices)
        self.spent += cost
        if cost > bound:
            self.calls_above_bound += 1


def _stop(reason: str, outcome: str) -> int:
    cli.reason(reason)
    return cli.verdict(NAME, outcome)


def _rows(file: Path) -> list[dict]:
    """The rows of a part file that passed the dataset check."""
    return [json.loads(line) for line in file.read_bytes().split(b"\n") if line.strip()]


def _bytes(text: str) -> int:
    return len(text.encode("utf-8"))


def question_texts(directory: Path, manifest: dataset.Manifest) -> dict[str, str]:
    """The text of every question of the question parts of a data directory, as published,
    under its question identifier."""
    texts = {}
    for part in manifest.parts:
        if part.role == "questions":
            for number, row in enumerate(_rows(directory / part.path), start=1):
                texts[questionsets.question_id(part.name, number)] = row["question"]
    return texts


def _not_asked(question: str, with_candidates: bool = False) -> dict:
    """The entry of a question that was not asked (contracts/records.md). The entry of a run
    of the method `hybrid-rrf-v1` also has `candidates`, `null` as `retrieved` is."""
    entry = {
        "question_id": question,
        "status": metrics.NOT_ASKED,
        "retrieved_list": None,
        "generation_list": None,
        "context": None,
        "answer": None,
        "answer_sha256": None,
        "tokens": [],
        "cost_usd": 0.0,
        "latency_seconds": None,
        "retrieved": None,
        "sources": None,
        "model_reported": None,
        "answer_cut_off": None,
        "model_calls": 0,
        "reason": None,
        "generation_usage": None,
    }
    if not with_candidates:
        return entry
    with_null = {}
    for key, value in entry.items():
        with_null[key] = value
        if key == "retrieved":
            with_null["candidates"] = None
    return with_null


def keyword_side_step(connection, index_name: str, articles_in_index: int):
    """Step 10h (specs/006-exp-hybrid-search, research.md, section 9): make the keyword side
    of the session from the passages of the audited index and check it. Returns the
    `store.KeywordSide`, or None with the reason line when it does not hold exactly the
    passages of the index: none missing, none extra, and as many article ids as the audit
    found. Raises `store.Unreachable`."""
    side = store.make_keyword_side(connection, index_name)
    if side.missing or side.extra or side.articles != articles_in_index:
        return None, (
            f"the keyword side of the index {index_name} does not hold exactly its passages: "
            f"{side.missing} missing, {side.extra} extra"
        )
    return side, None


def keyword_side_line(side) -> str:
    """The value of the result line `keyword side:`."""
    return (
        f"{hybrid.METHOD}, {side.passages} passages, "
        f"configuration {hybrid.TEXT_SEARCH_CONFIGURATION}"
    )


def keyword_side_document(index_name: str, side, candidates_per_list=None) -> dict:
    """The facts of the keyword side (spec 006, FR-007; data-model.md, "`run.json`"), in the
    order of the contract; without `candidates_per_list` when it is None."""
    document = {
        "method": hybrid.METHOD,
        "index": index_name,
        "text_search_configuration": hybrid.TEXT_SEARCH_CONFIGURATION,
        "passages": side.passages,
        "passages_without_stems": side.without_stems,
    }
    if candidates_per_list is not None:
        document["candidates_per_list"] = candidates_per_list
    document["postgresql"] = side.postgresql
    return document


def _not_asked_with(question: str, config) -> dict:
    """The entry of a question that was not asked, with `candidates` for a run of the method
    `hybrid-rrf-v1` and `reranked` for a run with a recipe (specs/007-exp-reranker,
    data-model.md, "An entry of `results.jsonl`")."""
    entry = _not_asked(question, with_candidates=config.method == hybrid.METHOD)
    if config.reranking is not None:
        entry["reranked"] = None
    if config.selection is not None:
        entry["selected"] = None
    if config.queries is not None:
        entry["queries"] = None
    return entry


def _with_cost(entry: dict, prices: list[dict]) -> dict:
    """The entry with its `cost_usd`, after `tokens`: the order of the contract."""
    with_cost = {}
    for key, value in entry.items():
        with_cost[key] = value
        if key == "tokens":
            with_cost["cost_usd"] = metrics.entry_cost(value, prices)
    return with_cost


def _with_queries_cost(entry: dict, prices: list[dict], model: str) -> dict:
    """The entry with `cost_usd` of its decomposition, last in `queries`, when the call
    reported tokens, else `null` (specs/017-exp-query-decomposition, FR-006)."""
    found = entry.get("queries")
    if found is None:
        return entry
    cost = None
    if found["input_tokens"] is not None:
        cost = metrics.entry_cost([_decomposition_tokens(found, model)], prices)
    return entry | {"queries": found | {"cost_usd": cost}}


def _decomposition_tokens(found: dict, model: str) -> dict:
    return {
        "model": model,
        "input_tokens": found["input_tokens"],
        "output_tokens": found["output_tokens"],
    }


def queries_document(config, candidates: int, entries: list[dict]) -> dict:
    """`queries` of `run.json`: the recipe, then the totals of the run over the entries with
    `queries` (specs/017-exp-query-decomposition, FR-006)."""
    recorded = [entry["queries"] for entry in entries if entry.get("queries") is not None]
    reported = [found for found in recorded if found["input_tokens"] is not None]
    tokens = {
        "model": config.generation_model,
        "input_tokens": sum(found["input_tokens"] for found in reported),
        "output_tokens": sum(found["output_tokens"] for found in reported),
    }
    return queries.document(candidates, config.generation_model, config.reasoning_effort) | {
        "decomposed": sum(1 for found in recorded if found["decomposed"]),
        "fallbacks": sum(1 for found in recorded if not found["decomposed"]),
        "input_tokens": tokens["input_tokens"],
        "output_tokens": tokens["output_tokens"],
        "cost_usd": float(metrics.exact_entry_cost([tokens], config.prices)),
    }


def _ask(question_id: str, question: str, of_the_run: pipeline.Settings):
    """Work on one question in a thread of its own and wait for it for the time limit of the
    config (research.md, section 9). Returns the entry without its cost, the model calls,
    and the failure about the run, if there was one."""
    config = of_the_run.config
    partial = pipeline.Partial()
    partial.begin(config, of_the_run.clock)
    partial.hybrid = of_the_run.retrieve is not None
    of_the_question = dataclasses.replace(of_the_run, partial=partial)
    returned: dict = {}

    def work() -> None:
        try:
            returned["outcome"] = pipeline.answer(question_id, question, of_the_question)
        except BaseException as error:
            returned["error"] = error

    thread = threading.Thread(target=work, name=f"question {question_id}", daemon=True)
    thread.start()
    thread.join(config.timeout_seconds)
    if thread.is_alive():
        # The limit passed: what the thread still returns is discarded.
        partial.abandon()
        return pipeline.timed_out_entry(question_id, partial), list(partial.calls), None
    if "outcome" in returned:
        return returned["outcome"].entry, returned["outcome"].calls, None
    error = returned["error"]
    if isinstance(error, providers.RunFailure):
        return None, list(partial.abandon().calls), error
    raise error


def examined_data(name: str, question_set: str, data_dir: Path | None, sets_dir: Path | None):
    """Step 8 of the steps before a run: the data directory passes the dataset check, and the
    question set its check. Returns the data directory, its manifest and the question set, or,
    when a check does not hold, prints the differences, the reason and the verdict line of the
    command `name` and returns its exit code. `rerank check` uses it too."""

    def stop(reason: str) -> int:
        cli.reason(reason)
        return cli.verdict(name, "not carried out")

    try:
        if data_dir is None:
            pinned = dataset.read_pinned()
            directory = settings.data_dir_of_revision(pinned.revision)
            examination = dataset.examine(directory, pinned)
        else:
            directory = Path(data_dir)
            examination = dataset.examine(directory)
    except dataset.DatasetError:
        place = Path(data_dir).as_posix() if data_dir is not None else "the pinned dataset"
        return stop(f"the dataset check failed for {place}")
    if examination.differences:
        for text in examination.differences:
            cli.difference(text)
        return stop(f"the dataset check failed for {directory.as_posix()}")
    manifest = examination.manifest
    sets = settings.SETS_DIR if sets_dir is None else Path(sets_dir)
    check_failed = f"the check of question set {question_set} failed"
    try:
        checked = questionsets.examine_with_complemented(question_set, directory, sets)
    except questionsets.SetNotFound as error:
        return stop(error.reason)
    except questionsets.SetError as error:
        cli.difference(str(error))
        return stop(check_failed)
    except questionsets.ComplementedSetFailed as error:
        for text in error.differences:
            cli.difference(text)
        cli.difference(str(error))
        return stop(check_failed)
    if checked.differences:
        for text in checked.differences:
            cli.difference(text)
        return stop(check_failed)
    return directory, manifest, checked.question_set


def _write_json(file: Path, document: dict) -> None:
    file.write_text(json.dumps(document, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def command(
    config_file: Path,
    question_set: str,
    name: str,
    budget_usd: str | None = None,
    stand_in: Path | None = None,
    data_dir: Path | None = None,
    sets_dir: Path | None = None,
    runs_dir: Path | None = None,
    baseline: str | None = None,
    models_dir: Path | None = None,
) -> int:
    """The command `run make`: prints the lines and the verdict and returns the exit code 0,
    2 or 3. `budget_usd` is the budget as it was typed, or None for the default. `baseline`
    is the identifier given with `--baseline`, or None for a run that names no baseline
    (specs/004-exp-more-passages, contracts/records.md, "Python names"). `models_dir` is the
    directory given with `--models-dir`, or None for `data/models`; it is read only for a
    recipe that is not a stand-in (specs/007-exp-reranker, contracts/cli.md)."""
    # The start time, and with it the run identifier, is taken once, before step 1.
    started = datetime.now(UTC).replace(microsecond=0)
    config_file = Path(config_file)
    registry = settings.RUNS_DIR if runs_dir is None else Path(runs_dir)
    for_the_study = _is_the_study_registry(registry)

    # Step 1: the name and the budget have their form.
    try:
        run_id = runs.run_id(started, name)
    except ValueError:
        return _stop(f"{name} is not a name of a run", "not carried out")
    typed = None if budget_usd is None else str(budget_usd)
    if typed is None:
        budget = Fraction(repr(DEFAULT_BUDGET_USD))
    else:
        budget = Fraction(typed) if _BUDGET.fullmatch(typed) else Fraction(0)
        if budget <= 0:
            return _stop(f"{typed} is not a budget", "not carried out")

    # Step 2: the limits of the spec.
    if budget > Fraction(repr(LARGEST_BUDGET_USD)):
        return _stop(f"the budget {typed} is above the limit {LARGEST_BUDGET_USD:.2f}", "refused")
    if for_the_study and stand_in is not None:
        return _stop(
            f"a run with stand-ins is not written to {settings.RUNS_DIR.as_posix()}", "refused"
        )
    if for_the_study and data_dir is not None:
        return _stop(
            "a run on other data than the pinned dataset is not written to "
            f"{settings.RUNS_DIR.as_posix()}",
            "refused",
        )

    # Steps 3 and 4: the config can be read, and it is sound.
    try:
        config = pipelineconfig.read(config_file)
    except pipelineconfig.ConfigError:
        return _stop(f"the config {config_file.as_posix()} cannot be read", "not carried out")
    except pipelineconfig.NotSound as error:
        return _stop(error.reason, "refused")

    cli.result("run", run_id)
    cli.result("config", config.name)
    if stand_in is not None:
        cli.result("stand-ins", Path(stand_in).as_posix())

    # Between steps 4 and 5: the stand-in directory.
    if stand_in is None:
        embedder = providers.OpenAIQuestionEmbedder(config.embedding_model)
        generator = providers.OpenAIGenerator(
            config.generation_model,
            config.reasoning_effort,
            config.max_output_tokens,
            config.service_tier,
        )
    else:
        try:
            stand_ins = standin.read(stand_in)
        except standin.StandInError as error:
            return _stop(
                f"the stand-in directory {Path(stand_in).as_posix()} cannot be read: {error}",
                "not carried out",
            )
        embedder = stand_ins.question_embedder
        generator = stand_ins.generator(config.service_tier)

    # Step 4b: the recipe that `reranking.enabled` names is known and sound, and it has at
    # least k candidates (specs/007-exp-reranker, data-model.md, "The steps before a run").
    recipe = None
    if config.reranking is not None:
        try:
            recipe = reranking.read_recipe(
                config.reranking,
                reranking.RERANKERS_DIR,
                None if stand_in is None else stand_ins,
            )
        except reranking.UnknownRecipe:
            return _stop(
                f"the config {config_file.as_posix()} has a reranking.enabled that names no "
                f"reranking recipe: {config.reranking}",
                "refused",
            )
        except reranking.NotSound as error:
            return _stop(error.reason, "refused")
        if config.top_k > recipe.candidates:
            return _stop(
                f"the config {config_file.as_posix()} has a reranking.enabled whose recipe "
                f"{recipe.name} has {recipe.candidates} candidates, fewer than k = {config.top_k}",
                "refused",
            )

    # Step 5: the settings are present. No value of a setting is printed or recorded.
    needed = ["DATABASE_URL"] if stand_in is not None else ["DATABASE_URL", "OPENAI_API_KEY"]
    missing = [setting for setting in needed if not os.environ.get(setting, "")]
    if missing:
        for setting in missing:
            cli.reason(str(settings.MissingSetting(setting)))
        return cli.verdict(NAME, "not carried out")

    # Step 6: the commit of the code can be read, for every registry: the record names it.
    # For the registry of the study, the code does not differ from that commit.
    code = index._code_commit()
    if code is None:
        return _stop("the commit of the code cannot be read", "not carried out")
    commit, uncommitted_changes = code
    if for_the_study and uncommitted_changes:
        return _stop(f"the code differs from its commit {commit}", "refused")

    # Step 7: the registry holds no run with this identifier.
    if (registry / run_id).exists():
        return _stop(f"run {run_id} exists in {registry.as_posix()}", "refused")

    # Step 8: the data directory passes the dataset check, and the question set its check.
    examined = examined_data(NAME, question_set, data_dir, sets_dir)
    if isinstance(examined, int):
        return examined
    directory, manifest, the_set = examined
    sets = settings.SETS_DIR if sets_dir is None else Path(sets_dir)
    cli.result("question set", f"{the_set.version} ({the_set.role})")
    if the_set.role == "held-out":
        cli.result("held-out set", "its questions are not used to choose a setting")
    cli.result("questions", len(the_set.questions))

    # Step 9: the audit of the index with the question set of the run, through the gate.
    cli.result("index", config.index)
    try:
        audited = audit.require_passed_audit(
            config.index, data_dir, question_set=question_set, sets_dir=sets_dir
        )
    except audit.AuditNotPassed as error:
        result = error.result
        if result.outcome is audit.AuditOutcome.NOT_CARRIED_OUT:
            return _stop(
                f"the audit of the index {config.index} was not carried out: {result.reason}",
                "not carried out",
            )
        for label, items in (
            ("missing from index", result.missing_from_index),
            ("not in corpus", result.not_in_corpus),
            (
                "unknown question references",
                [f"{question} -> {article}" for question, article in result.unknown_references],
            ),
        ):
            cli.result(label, len(items))
            for item in items:
                print(f"  {item}")
        cli.result("audit outcome", "failed")
        return _stop(f"the audit of the index {config.index} failed", "not carried out")
    cli.result("audit outcome", "passed")

    try:
        connection = store.connect()
    except store.Unreachable as error:
        return _stop(str(error), "not carried out")
    with connection:
        # Step 10: the embedding model of the config is the one the index was built with.
        try:
            _, build_record = store.state_of(connection, config.index)
            longest_passage = store.longest_passage_bytes(connection, config.index)
            connection.rollback()
        except store.Unreachable as error:
            return _stop(str(error), "not carried out")
        built_with = ((build_record or {}).get("embedding") or {}).get("model_requested")
        if built_with != config.embedding_model:
            return _stop(
                f"the config names the embedding model {config.embedding_model}, "
                f"the index {config.index} was built with {built_with}",
                "refused",
            )

        # Step 10h: the keyword side of the method `hybrid-rrf-v1`, made from the passages
        # of the audited index and checked against them (spec 006, FR-005).
        is_hybrid = config.method == hybrid.METHOD
        keyword_side = None
        if is_hybrid:
            try:
                keyword_side, refusal = keyword_side_step(
                    connection, config.index, audited.articles_in_index
                )
            except store.Unreachable as error:
                return _stop(str(error), "not carried out")
            if keyword_side is None:
                return _stop(refusal, "not carried out")
            cli.result("keyword side", keyword_side_line(keyword_side))

        # The `config` of the record (spec 3, contracts/records.md).
        recorded_config = {
            "dataset": {"name": manifest.name, "revision": manifest.revision},
            "question_set": {
                "version": the_set.version,
                "role": the_set.role,
                "fingerprint": the_set.fingerprint,
            },
            **config.document,
            "experiment": None,
        }

        # Step 10a: the baseline of an experiment run or of a combination run, only when one
        # is named (specs/004-exp-more-passages, data-model.md, "Step 10a";
        # specs/008-exp-combination, data-model.md, "Step 10a, row g").
        if baseline is not None:
            experiment, combination, refusals = runs.against_baseline(
                recorded_config, baseline, registry, sets
            )
            if refusals:
                for text in refusals:
                    cli.reason(text)
                return cli.verdict(NAME, "refused")
            if experiment is not None:
                cli.result("baseline", experiment["baseline"])
                cli.result(
                    "changed parameter",
                    f"{experiment['parameter']}, {json.dumps(experiment['baseline_value'])} -> "
                    f"{json.dumps(experiment['value'])}",
                )
                recorded_config["experiment"] = experiment
            else:
                cli.result("baseline", combination["baseline"])
                cli.result("combination", f"{len(combination['changes'])} parameters")
                for change in combination["changes"]:
                    cli.result(
                        "changed parameter",
                        f"{change['parameter']}, {json.dumps(change['baseline_value'])} -> "
                        f"{json.dumps(change['value'])}, measured by {change['experiment_run']}",
                    )
                # The last key of `config`, after `experiment`, which stays null.
                recorded_config["combination"] = combination

        # Step 10b: the reranker of the recipe is ready (specs/007-exp-reranker).
        reranker, runtime = None, None
        if recipe is not None:
            try:
                reranker = reranking.ready(recipe, models_dir)
            except reranking.NotReady as error:
                return _stop(error.reason, "not carried out")
            if not recipe.stand_in:
                runtime = reranking.installed_versions()
            # The fused order of specs/015-exp-fused-rerank is named; the line of spec 7 stays.
            fused = " of the fused order" if recipe.to_generation == reranking.RRF_C60 else ""
            cli.result(
                "reranking",
                f"{recipe.name}, {recipe.candidates} candidates, first {config.top_k}{fused} to "
                "generation",
            )

        # The bounds, from the config, the index, the corpus file and the question set.
        prices = {price["model"]: price for price in config.prices}
        corpus = next(part for part in manifest.parts if part.role == "corpus")
        corpus_rows = _rows(directory / corpus.path)
        urls = {row["id"]: row["url"] for row in corpus_rows}
        article_types = None
        selection_document = None
        if config.selection is not None:
            article_types = {row["id"]: row["article_type"] for row in corpus_rows}
            selection_document = selection.document(
                selection.CANDIDATES if recipe is None else recipe.candidates
            )
            cli.result(
                "selection",
                f"{config.selection}, {selection_document['candidates']} candidates, "
                f"dropped article types {', '.join(selection.DROPPED_ARTICLE_TYPES)}, "
                f"first passage of each article, first {config.top_k} to generation",
            )
        texts = question_texts(directory, manifest)
        asked = [(question, texts[question]) for question, _ in the_set.questions]
        longest_question = max((_bytes(text) for _, text in asked), default=0)
        longest_url = max((_bytes(url) for url in urls.values()), default=0)
        # With the setting `retrieval.queries`, an embedding call may carry the queries of
        # one reply, at most `queries.MAX_BYTES` together (spec 017, FR-008).
        longest_embedded = longest_question
        queries_candidates = None
        if config.queries is not None:
            longest_embedded = max(longest_question, queries.MAX_BYTES)
            if recipe is not None:
                queries_candidates = recipe.candidates
            elif config.selection is not None:
                queries_candidates = selection.CANDIDATES
            else:
                queries_candidates = config.top_k
            cli.result(
                "queries",
                f"{config.queries}, at most {queries.MAX_QUERIES} queries by "
                f"{config.generation_model}, {queries_candidates} candidates per query, merged "
                f"by {queries.MERGE}, the question on a failure",
            )
        embedding_bound = bounds.call_bound(
            bounds.embedding_input_limit(longest_embedded), 0, prices[config.embedding_model]
        )
        generation_bound = bounds.call_bound(
            bounds.generation_input_limit(
                _bytes(config.instructions),
                config.top_k,
                longest_passage,
                longest_url,
                longest_question,
            ),
            config.max_output_tokens,
            prices[config.generation_model],
        )
        # The decomposition call is a call to the generation model: its instructions, the
        # question and the allowance, and the output limit of the config. Every call to that
        # model is counted at the larger bound, so the bound of a question holds (spec 017,
        # FR-008).
        decomposition_bound = None
        if config.queries is not None:
            decomposition_bound = bounds.call_bound(
                _bytes(queries.INSTRUCTIONS) + longest_question + bounds.GENERATION_ALLOWANCE,
                config.max_output_tokens,
                prices[config.generation_model],
            )
            generation_bound = max(generation_bound, decomposition_bound)
        question_bound = bounds.question_bound(embedding_bound, generation_bound, config.max_calls)

        # Step 11: the budget covers the bound of one question.
        if budget < question_bound:
            return _stop(
                f"the budget {_usd(budget)} does not cover one question, "
                f"whose bound is {_usd(question_bound)}",
                "refused",
            )

        # Step 12: the bounds.
        cli.result("bound of an embedding call", _usd(embedding_bound))
        cli.result("bound of a generation call", _usd(generation_bound))
        if decomposition_bound is not None:
            cli.result("bound of a decomposition call", _usd(decomposition_bound))
        cli.result("bound of a question", _usd(question_bound))

        # Step 13: the questions, in the order of the set, the budget before each.
        def search(vector, top_k: int, time_left: float) -> list[pipeline.Passage]:
            found = store.search(connection, config.index, vector, top_k, time_left)
            return [
                pipeline.Passage(
                    article_id=article_id,
                    passage_no=passage_no,
                    text=text,
                    similarity=similarity,
                    url=urls[article_id],
                )
                for article_id, passage_no, text, similarity in found
            ]

        candidates_per_list = hybrid.CANDIDATES_PER_LIST

        def retrieve(question: str, vector, top_k: int, time_left: float) -> pipeline.Retrieval:
            """Steps 1 to 5 of the recipe `hybrid-rrf-v1` (data-model.md, "The recipe")."""
            deadline = time.monotonic() + time_left
            dense = store.search(connection, config.index, vector, candidates_per_list, time_left)
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise store.Unreachable(time_left)
            keyword = store.keyword_search(
                connection, config.index, question, vector, candidates_per_list, remaining
            )
            return retrieval_of(dense, keyword, top_k, urls)

        of_the_run = pipeline.Settings(
            config=config,
            embedder=embedder,
            generator=generator,
            search=search,
            sleep=time.sleep,
            clock=time.monotonic,
            retrieve=retrieve if is_hybrid else None,
            reranker=reranker,
            article_types=article_types,
        )
        budget_of_the_run = Budget(budget, question_bound, config.prices)
        entries: list[dict] = []
        stopped_before = None
        for number, (question, text) in enumerate(asked, start=1):
            if stopped_before is None and not budget_of_the_run.covers_a_question():
                stopped_before = question
            if stopped_before is not None:
                entries.append(_not_asked_with(question, config))
            else:
                entry, calls, failure = _ask(question, text, of_the_run)
                for call in calls:
                    of_embedding = call.model == config.embedding_model
                    budget_of_the_run.count(
                        call, embedding_bound if of_embedding else generation_bound
                    )
                if failure is not None:
                    # A failure about the run: no record (FR-007).
                    cli.result("spent_usd", _usd(budget_of_the_run.spent))
                    return _stop(failure.reason, "not carried out")
                entry = _with_cost(entry, config.prices)
                if config.queries is not None:
                    entry = _with_queries_cost(entry, config.prices, config.generation_model)
                entries.append(entry)
            cli.progress(f"{number} of {len(asked)}: {question} {entries[-1]['status']}")
        if is_hybrid:
            try:
                store.drop_keyword_side(connection)
            except store.Unreachable:
                # The session ends right after; the store drops a temporary table at the
                # end of its session in any case (research.md, section 1).
                pass

    # Step 14: the record, written next to the runs directory, checked, and moved into it.
    replies_off_price = sum(
        1
        for entry in entries
        if entry["generation_usage"] is not None
        and (
            entry["generation_usage"]["service_tier"] != config.service_tier
            or entry["generation_usage"]["cached_tokens"]
            or entry["generation_usage"]["cache_write_tokens"]
        )
    )
    run_document = {
        "run_id": run_id,
        "started_at": started.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "commit": commit,
        "uncommitted_changes": uncommitted_changes,
        "pipeline_config": config.name,
        "stand_ins": stand_in is not None,
        # Only for a config with a recipe (specs/007-exp-reranker, contracts/records.md).
        **(
            {}
            if recipe is None
            else {"reranking_recipe": recipe.record, "reranking_runtime": runtime}
        ),
        # Only for a config with the selection (specs/014-exp-article-selection, FR-005).
        **({} if selection_document is None else {"selection": selection_document}),
        # Only for a config with the setting `retrieval.queries` (spec 017, FR-006).
        **(
            {}
            if config.queries is None
            else {"queries": queries_document(config, queries_candidates, entries)}
        ),
        "budget_usd": float(budget),
        "spent_usd": float(budget_of_the_run.spent),
        "bound_of_a_question_usd": float(question_bound),
        "calls_at_bound": budget_of_the_run.calls_at_bound,
        "calls_above_bound": budget_of_the_run.calls_above_bound,
        "replies_off_price": replies_off_price,
        "config": recorded_config,
    }
    if keyword_side is not None:
        run_document["keyword_side"] = keyword_side_document(
            config.index, keyword_side, candidates_per_list
        )
    summary = runs.summary_document(run_document, the_set, entries, audited.to_document())

    writing = registry.with_name(registry.name + ".writing")
    written = writing / run_id
    written.mkdir(parents=True)
    _write_json(written / runs.RUN_FILE, run_document)
    (written / runs.RESULTS_FILE).write_text(
        "".join(json.dumps(entry, ensure_ascii=False) + "\n" for entry in entries),
        encoding="utf-8",
    )
    _write_json(written / runs.SUMMARY_FILE, summary)
    # The baseline of an experiment run, and the baseline and the measuring runs of a
    # combination run, stand in the registry, not next to it.
    if baseline is None:
        of_the_record = runs.examine(run_id, writing, sets)
    else:
        of_the_record = runs.examine(run_id, writing, sets, baselines_dir=registry)
    differences = list(of_the_record.differences)

    # Step 15: the result lines and the verdict.
    of_status = summary["breakdowns"]["all"]["status"]
    counts = ", ".join(f"{status} {count}" for status, count in of_status.items())
    not_asked = sum(1 for entry in entries if entry["status"] == metrics.NOT_ASKED)
    cli.result("status, all questions", f"{len(entries)} questions, {counts}")
    cli.result("questions asked", len(entries) - not_asked)
    cli.result("questions not asked", not_asked)
    cli.result("answers cut off", sum(1 for entry in entries if entry["answer_cut_off"]))
    cli.result("calls counted at their bound", budget_of_the_run.calls_at_bound)
    cli.result("calls above their bound", budget_of_the_run.calls_above_bound)
    cli.result("replies off price", replies_off_price)
    cli.result("budget_usd", _usd(budget))
    cli.result("spent_usd", _usd(budget_of_the_run.spent))

    if differences:
        rejected = REJECTED_RUNS_DIR / run_id
        rejected.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(written), str(rejected))
        (rejected / "differences.txt").write_text(
            "".join(f"{text}\n" for text in differences), encoding="utf-8"
        )
        _remove_if_empty(writing)
        cli.result("record check", "failed")
        for text in differences:
            cli.difference(text)
        return _stop(
            f"the record did not pass the run check; it is kept in {rejected.as_posix()}",
            "not carried out",
        )

    registry.mkdir(parents=True, exist_ok=True)
    os.rename(written, registry / run_id)
    _remove_if_empty(writing)
    cli.result("record", (registry / run_id).as_posix())
    cli.result("record check", "passed")
    if stopped_before is not None:
        cli.reason(
            f"the run stopped at its budget of {_usd(budget)} before {stopped_before}: "
            f"{_usd(budget_of_the_run.spent)} spent, and one question can cost "
            f"{_usd(question_bound)}"
        )
        return cli.verdict(NAME, "stopped")
    return cli.verdict(NAME, "done")


def retrieval_of(dense, keyword, top_k: int, urls: dict[str, str]) -> pipeline.Retrieval:
    """The retrieval of a question by the recipe `hybrid-rrf-v1`, from the rows of
    `store.search` and `store.keyword_search`: the first `top_k` passages of the fused list,
    each with its text, similarity, places and score, and the two lists before fusion in the
    form of the entry (spec 006, FR-008 and FR-009)."""
    found = {}
    for article_id, passage_no, text, similarity in dense:
        found[(article_id, passage_no)] = (text, similarity)
    for article_id, passage_no, text, _, similarity in keyword:
        found.setdefault((article_id, passage_no), (text, similarity))
    fused = hybrid.fuse([(row[0], row[1]) for row in dense], [(row[0], row[1]) for row in keyword])
    passages = []
    for item in fused[:top_k]:
        text, similarity = found[(item.article_id, item.passage_no)]
        passages.append(
            pipeline.Passage(
                article_id=item.article_id,
                passage_no=item.passage_no,
                text=text,
                similarity=similarity,
                url=urls[item.article_id],
                dense_place=item.dense_place,
                keyword_place=item.keyword_place,
                fused_score=item.score,
            )
        )
    candidates = {
        "dense": [
            {"article_id": row[0], "passage_no": row[1], "similarity": row[3]} for row in dense
        ],
        "keyword": [
            {"article_id": row[0], "passage_no": row[1], "keyword_rank_value": row[3]}
            for row in keyword
        ],
    }
    return pipeline.Retrieval(passages=passages, candidates=candidates)


def _is_the_study_registry(registry: Path) -> bool:
    """Whether a runs directory is the registry of the study, `evals/runs`, under any
    spelling: both paths are read from the repository root, the current directory, with
    symbolic links followed. A path that does not exist yet is resolved as far as it exists
    (data-model.md, "The steps before a run"; steps 2 and 6)."""
    return registry.resolve() == settings.RUNS_DIR.resolve()


def _remove_if_empty(directory: Path) -> None:
    """Remove the working place next to a registry when no other run is being written."""
    try:
        directory.rmdir()
    except OSError:
        pass
