"""The run records: the run identifier, the summary of a run, the check of a record and of
the registry, and the commands `run check`, `run report` and `run compare`
(specs/002-evaluation-harness: data-model.md, "Run identifier", "Run record", "Check of a run
record" and "Pairwise comparison"; contracts/harness.md, "`wixqa_rag.runs`"; contracts/cli.md,
"`run report`", "`run check`" and "`run compare`").

Writing a run record is the task of spec 3. This module fixes the summary that spec 3 writes
(`summary_document`) and reads and checks what was written. Every number comes from
`wixqa_rag.metrics`, the one computation (FR-017).

The module reads run records and question-set records and nothing else: no data directory,
no store, no provider and no setting (FR-031). The one exception is the rule of a change of the
embedding model (specs/018-exp-embedding-large, plan.md, "The owner's decision", option A),
which also reads the build records of two indexes (`evals/indexes/<index>/build.json`). No
function changes a file.
"""

import hashlib
import json
import math
import re
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from wixqa_rag import cli, metrics, queries, questionsets, reranking, settings

RUN_FILE = "run.json"
RESULTS_FILE = "results.jsonl"
SUMMARY_FILE = "summary.json"

# data-model.md, "Run identifier": the start time in UTC, a hyphen and a name.
_NAME = r"[a-z0-9]+(?:-[a-z0-9]+)*"
_LONGEST_NAME = 40
_TIME_PART = 16
_RUN_ID = re.compile(rf"[0-9]{{8}}T[0-9]{{6}}Z-({_NAME})")
_STARTED_AT = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z")
_COMMIT = re.compile(r"[0-9a-f]{40}")

# The fields of the three files (data-model.md, "Run record").
_RUN_FIELDS = ("run_id", "started_at", "commit", "uncommitted_changes", "config")
_CONFIG_FIELDS = (
    "dataset",
    "question_set",
    "index",
    "models",
    "prompts",
    "retrieval",
    "reranking",
    "context",
    "limits",
    "seeds",
    "concurrency",
    "prices",
    "experiment",
)
_FREE_OBJECTS = ("models", "prompts", "retrieval", "reranking", "context", "seeds")
_ENTRY_FIELDS = (
    "status",
    "retrieved_list",
    "generation_list",
    "context",
    "answer",
    "answer_sha256",
    "tokens",
    "cost_usd",
    "latency_seconds",
)
_SUMMARY_FIELDS = (
    "run_id",
    "question_set",
    "questions",
    "audit",
    "breakdowns",
    "retrieval_misses",
    "questions_without_gold_articles",
)
_EXPERIMENT_FIELDS = ("baseline", "parameter", "baseline_value", "value")
# The combination entry of a combination run (specs/008-exp-combination, data-model.md, "The
# combination entry").
_COMBINATION_FIELDS = ("baseline", "changes")
_CHANGE_FIELDS = ("parameter", "baseline_value", "value", "experiment_run")
# The keys of `config` that are not parameters.
_NOT_PARAMETERS = ("experiment", "combination")
_AUDIT_FIELDS = (
    "index",
    "dataset",
    "question_set",
    "articles_in_corpus",
    "articles_in_index",
    "missing_from_index",
    "not_in_corpus",
    "unknown_references",
    "questions_without_article_ids",
    "outcome",
    "audited_at",
)

# How a breakdown and a list are written in a line (contracts/cli.md).
_BREAKDOWN = {
    "all": "all questions",
    "single_article": "single-article",
    "multi_article": "multi-article",
}
_LIST = {"generation_list": "generation list", "retrieved_list": "retrieved list"}
_LIST_NUMBERS = ("questions", "mean_share_found", "all_found", "share_all_found")
# The numbers of a breakdown that are counts: whole numbers.
_COUNTS = ("questions", "all_found")


# --- The run identifier -------------------------------------------------------------------------


def is_valid_run_id(text: object) -> bool:
    """Whether a text has the form of a run identifier."""
    if not isinstance(text, str):
        return False
    found = _RUN_ID.fullmatch(text)
    return found is not None and len(found.group(1)) <= _LONGEST_NAME


def run_id(started_at: datetime, name: str) -> str:
    """The run identifier for a start time with a time zone and a name: the time in UTC to
    the second, a hyphen and the name. Raises `ValueError` for a name of another form or a
    time without a time zone."""
    if started_at.tzinfo is None or started_at.utcoffset() is None:
        raise ValueError("the start time of a run has no time zone")
    identifier = f"{started_at.astimezone(UTC).strftime('%Y%m%dT%H%M%SZ')}-{name}"
    if not isinstance(name, str) or not is_valid_run_id(identifier):
        raise ValueError(f"{name!r} does not have the form of the name of a run")
    return identifier


def _runs_directory(runs_dir: Path | None) -> Path:
    return settings.RUNS_DIR if runs_dir is None else Path(runs_dir)


def _sets_directory(sets_dir: Path | None) -> Path:
    return settings.SETS_DIR if sets_dir is None else Path(sets_dir)


def _indexes_directory(indexes_dir: Path | None) -> Path:
    return settings.INDEXES_DIR if indexes_dir is None else Path(indexes_dir)


def run_ids(runs_dir: Path | None = None) -> list[str]:
    """The names of the directories of a registry, sorted. A file directly in the runs
    directory is not a run."""
    return sorted(entry.name for entry in _runs_directory(runs_dir).iterdir() if entry.is_dir())


# --- The summary and the config -----------------------------------------------------------------


def summary_document(
    run_document: dict,
    question_set: questionsets.QuestionSet,
    entries: Sequence[dict],
    audit_document: dict,
) -> dict:
    """The whole document of `summary.json`: `run_id`, `question_set` and `questions` from
    the first two arguments, `audit` as given, and the three keys of `metrics.summarize`.
    Spec 3 writes exactly this document."""
    numbers = metrics.summarize(question_set.pairs(), entries, run_document["config"]["prices"])
    return {
        "run_id": run_document["run_id"],
        "question_set": {
            "version": question_set.version,
            "role": question_set.role,
            "fingerprint": question_set.fingerprint,
        },
        "questions": len(question_set.questions),
        "audit": audit_document,
        **numbers,
    }


def _leaves(config: dict) -> dict[str, object]:
    """The parameters of a config: every leaf under its dotted path. Objects are descended
    into; every other value, a list included, is a leaf. `experiment` and `combination` are
    not parameters (specs/008-exp-combination, data-model.md, "The combination entry",
    rule 3)."""
    found: dict[str, object] = {}

    def descend(value: object, path: str) -> None:
        if isinstance(value, dict):
            for key, inner in value.items():
                descend(inner, f"{path}.{key}" if path else str(key))
        else:
            found[path] = value

    for key, value in config.items():
        if key not in _NOT_PARAMETERS:
            descend(value, str(key))
    return found


def _same(first: object, second: object) -> bool:
    """Whether two JSON values are the same value: `true` is not 1, and `1` is not `1.0`."""
    return json.dumps(first, sort_keys=True) == json.dumps(second, sort_keys=True)


def config_differences(first_config: dict, second_config: dict) -> list[str]:
    """The parameters in which two configs differ, as a sorted list of dotted paths: a
    parameter differs when its value differs or when only one config has it. `experiment`
    and `combination` are not compared."""
    first, second = _leaves(first_config), _leaves(second_config)
    return sorted(
        path
        for path in first.keys() | second.keys()
        if path not in first or path not in second or not _same(first[path], second[path])
    )


# --- The check of a run record ------------------------------------------------------------------


class RunNotFound(Exception):
    """The run does not exist in the runs directory. `reason` is the line that a command
    prints for it."""

    def __init__(self, run: str, runs_dir: Path) -> None:
        self.reason = f"run {run} does not exist in {runs_dir.as_posix()}"
        super().__init__(self.reason)
        self.run = run


@dataclass(frozen=True)
class RunExamination:
    """The outcome of the check of one record."""

    run_id: str
    # Every difference, without the `difference: ` in front.
    differences: list[str]
    # The record of the question set, or None when it could not be read.
    question_set: questionsets.QuestionSet | None
    # The `config.question_set.role` of the record, or None when it cannot be read.
    role: str | None
    # Each None when its file could not be read.
    run_document: dict | None
    entries: list[dict] | None
    summary: dict | None
    # The number of entries that were asked, or None when the entries could not be read.
    asked: int | None = None
    # Whether at least one entry has the status `not_asked`.
    incomplete: bool = False


def _show(value: object) -> str:
    """A value as a line states it: a number in its shortest form, `null` for no number."""
    return json.dumps(value, ensure_ascii=False)


def _is_number(value: object) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _is_whole(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _not_finite(text: str):
    """`Infinity`, `-Infinity` and `NaN` are no JSON numbers, although `json` reads them."""
    raise ValueError(f"{text} is not a JSON number")


def _finite(text: str) -> float:
    """A number with a fraction or an exponent; one too large for a floating-point number,
    such as `1e999`, is no number of a record."""
    number = float(text)
    if not math.isfinite(number):
        raise ValueError(f"{text} is too large for a number of a record")
    return number


def _parse(text: str) -> object:
    """The JSON value of a text. Every number that it gives is a whole number or a finite
    floating-point number, so no number of a record can be infinite or "not a number".
    Raises `ValueError` for a text that is not such JSON."""
    return json.loads(text, parse_constant=_not_finite, parse_float=_finite)


def _exact_text(number) -> str:
    """An exact number as a line states it."""
    try:
        return str(number)
    except ValueError:
        return "a number too large to write"


def _read_text(file: Path, differences: list[str]) -> str | None:
    """The text of one of the three files, or None with difference 1."""
    if not file.is_file():
        differences.append(f"{file.name} is missing")
        return None
    try:
        return file.read_bytes().decode("utf-8")
    except UnicodeDecodeError:
        differences.append(f"{file.name} is not UTF-8")
        return None


def _read_object(file: Path, differences: list[str]) -> dict | None:
    """The document of `run.json` or of `summary.json`, or None with difference 1."""
    text = _read_text(file, differences)
    if text is None:
        return None
    try:
        document = _parse(text)
    except ValueError:
        differences.append(f"{file.name} is not JSON")
        return None
    if not isinstance(document, dict):
        differences.append(f"{file.name} is not a JSON object")
        return None
    return document


def _read_entries(file: Path, differences: list[str]) -> tuple[list[dict], bool]:
    """The entries of `results.jsonl` that can be read, and whether every line could be."""
    text = _read_text(file, differences)
    if text is None:
        return [], False
    entries, whole = [], True
    for number, line in enumerate(text.split("\n"), start=1):
        if not line.strip():
            continue
        try:
            entry = _parse(line)
        except ValueError:
            entry = None
        if isinstance(entry, dict):
            entries.append(entry)
        else:
            differences.append(f"{file.name} line {number} is not a JSON object")
            whole = False
    return entries, whole


def _config_of(document: dict | None) -> dict | None:
    config = None if document is None else document.get("config")
    return config if isinstance(config, dict) else None


def _question_set_of(config: dict | None) -> dict:
    recorded = None if config is None else config.get("question_set")
    return recorded if isinstance(recorded, dict) else {}


def _differences_of_run_json(document: dict, name: str, any_name: bool) -> list[str]:
    """Differences 2 and 3 of `run.json`."""
    found = [
        f"{RUN_FILE} lacks the field {field}" for field in _RUN_FIELDS if field not in document
    ]

    def wrong(path: str, what: str) -> None:
        found.append(f"{RUN_FILE}: {path} is not {what}")

    identifier, started_at = document.get("run_id"), document.get("started_at")
    if "run_id" in document:
        if not is_valid_run_id(identifier):
            wrong(f"run_id {_show(identifier)}", "a run identifier")
        elif identifier != name:
            found.append(f"run_id {identifier} is not the name of the directory {name}")
    if "started_at" in document:
        if not isinstance(started_at, str) or _STARTED_AT.fullmatch(started_at) is None:
            wrong(f"started_at {_show(started_at)}", "a time of the form 2026-11-01T10:00:00Z")
        elif is_valid_run_id(identifier):
            stated = started_at.replace("-", "").replace(":", "")
            if identifier[:_TIME_PART] != stated:
                found.append(f"the time part of run_id {identifier} is not started_at {started_at}")
    commit = document.get("commit")
    if "commit" in document and not (isinstance(commit, str) and _COMMIT.fullmatch(commit)):
        wrong("commit", "a full commit hash of 40 lower-case hexadecimal characters")
    if "uncommitted_changes" in document and not isinstance(document["uncommitted_changes"], bool):
        wrong("uncommitted_changes", "true or false")
    if "config" not in document:
        return found
    config = document["config"]
    if not isinstance(config, dict):
        wrong("config", "an object")
        return found

    found.extend(
        f"{RUN_FILE} lacks the field config.{field}"
        for field in _CONFIG_FIELDS
        if field not in config
    )
    for field, keys in (("dataset", ("name", "revision")), ("question_set", ())):
        if field in config and not isinstance(config[field], dict):
            wrong(f"config.{field}", "an object")
        elif field in config:
            found.extend(
                f"{RUN_FILE} lacks the field config.{field}.{key}"
                for key in keys
                if key not in config[field]
            )
    recorded = config.get("dataset")
    if isinstance(recorded, dict):
        if "name" in recorded and not isinstance(recorded["name"], str):
            wrong("config.dataset.name", "a text")
        if recorded.get("revision") is not None and not isinstance(recorded["revision"], str):
            wrong("config.dataset.revision", "a text or null")
    recorded = config.get("question_set")
    if isinstance(recorded, dict):
        for key in ("version", "role", "fingerprint"):
            if key not in recorded:
                found.append(f"{RUN_FILE} lacks the field config.question_set.{key}")
            elif not isinstance(recorded[key], str):
                wrong(f"config.question_set.{key}", "a text")
        if isinstance(recorded.get("role"), str) and recorded["role"] not in questionsets.ROLES:
            wrong(f"config.question_set.role {recorded['role']}", "golden or held-out")
    if "index" in config and not isinstance(config["index"], str):
        wrong("config.index", "a text")
    for field in _FREE_OBJECTS:
        if field in config and not isinstance(config[field], dict):
            wrong(f"config.{field}", "an object")
    models = config.get("models")
    if isinstance(models, dict) and not all(isinstance(model, str) for model in models.values()):
        wrong("config.models", "an object whose values are texts")
    limits = config.get("limits")
    if "limits" in config and not isinstance(limits, dict):
        wrong("config.limits", "an object")
    elif isinstance(limits, dict):
        for key in ("timeout_seconds", "max_calls"):
            if key not in limits:
                found.append(f"{RUN_FILE} lacks the field config.limits.{key}")
        if "timeout_seconds" in limits and not (
            _is_number(limits["timeout_seconds"]) and limits["timeout_seconds"] > 0
        ):
            wrong("config.limits.timeout_seconds", "a number above 0")
        if "max_calls" in limits and not (
            _is_whole(limits["max_calls"]) and limits["max_calls"] >= 1
        ):
            wrong("config.limits.max_calls", "a whole number of at least 1")
    if "concurrency" in config and not (
        _is_whole(config["concurrency"]) and config["concurrency"] >= 1
    ):
        wrong("config.concurrency", "a whole number of at least 1")
    if "prices" in config:
        if _prices_of(config) is None:
            wrong(
                "config.prices",
                "a list of objects with model, usd_per_million_input_tokens and "
                "usd_per_million_output_tokens",
            )
        else:
            for model, times in Counter(price["model"] for price in config["prices"]).items():
                if times > 1:
                    found.append(
                        f"{RUN_FILE}: the model {model} has {times} prices in config.prices"
                    )
    experiment = config.get("experiment")
    if experiment is not None and not isinstance(experiment, dict):
        wrong("config.experiment", "an object or null")
    elif isinstance(experiment, dict):
        found.extend(
            f"{RUN_FILE} lacks the field config.experiment.{key}"
            for key in _EXPERIMENT_FIELDS
            if key not in experiment
        )
        for key in ("baseline", "parameter"):
            if key in experiment and not isinstance(experiment[key], str):
                wrong(f"config.experiment.{key}", "a text")
    if any_name and not is_valid_run_id(name):
        found.append(f"the name of the directory {name} is not a run identifier")
    return found


def _prices_of(config: dict | None) -> list[dict] | None:
    """`config.prices` when it has its form, with or without a model named twice."""
    prices = None if config is None else config.get("prices")
    if not isinstance(prices, list):
        return None
    for price in prices:
        if not (
            isinstance(price, dict)
            and isinstance(price.get("model"), str)
            and _is_number(price.get("usd_per_million_input_tokens"))
            and _is_number(price.get("usd_per_million_output_tokens"))
            and price["usd_per_million_input_tokens"] >= 0
            and price["usd_per_million_output_tokens"] >= 0
        ):
            return None
    return prices


def _is_list_of_article_ids(value: object) -> bool:
    return value is None or (
        isinstance(value, list) and all(isinstance(item, str) and item for item in value)
    )


def _differences_of_tokens(question: str, tokens: object, prices: list[dict] | None) -> list[str]:
    """Differences 2 and 9 of the `tokens` of one entry."""
    if not isinstance(tokens, list):
        return [f"{question} has tokens that are not a list"]
    found = []
    for count in tokens:
        if not isinstance(count, dict):
            found.append(f"{question} has a tokens entry that is not an object")
            continue
        for key in ("model", "input_tokens", "output_tokens"):
            if key not in count:
                found.append(f"{question} has a tokens entry that lacks the field {key}")
            elif key == "model" and not isinstance(count[key], str):
                found.append(f"{question} has a tokens entry whose model is not a text")
            elif key != "model" and not (_is_whole(count[key]) and count[key] >= 0):
                found.append(
                    f"{question} has a tokens entry whose {key} is not a whole number of 0 or more"
                )
    if found:
        return found
    for model, times in Counter(count["model"] for count in tokens).items():
        if times > 1:
            found.append(f"{question} names the model {model} {times} times in its tokens")
    if prices is not None:
        priced = {price["model"] for price in prices}
        found.extend(
            f"{question} names the model {model} in its tokens, which has no price"
            for model in dict.fromkeys(count["model"] for count in tokens)
            if model not in priced
        )
    return found


def _differences_of_an_entry(
    entry: dict, line: int, prices: list[dict] | None
) -> tuple[list[str], bool]:
    """Differences 2, 6 to 9, 18 and 19 of one entry (of 19, rule 5 of the results and the
    latency of an entry that was asked), and whether the numbers of a summary can be
    computed from it: its status, its two lists, its tokens and its latency are sound."""
    question = entry.get("question_id")
    if "question_id" not in entry:
        return [f"{RESULTS_FILE} line {line} lacks the field question_id"], False
    if not isinstance(question, str):
        return [f"{RESULTS_FILE} line {line}: question_id is not a text"], False

    found = [f"{question} lacks the field {field}" for field in _ENTRY_FIELDS if field not in entry]
    usable = not any(
        field not in entry
        for field in ("status", "retrieved_list", "generation_list", "tokens", "latency_seconds")
    )

    status = entry.get("status")
    if "status" in entry and status not in metrics.STATUSES:
        shown = status if isinstance(status, str) else _show(status)
        found.append(f"{question} has the status {shown}, which is not one of the six")
        usable = False
    for field in metrics.LISTS:
        if field in entry and not _is_list_of_article_ids(entry[field]):
            found.append(
                f"{question} has a {field} that is neither null nor a list of non-empty texts"
            )
            usable = False
    for field in ("context", "answer", "answer_sha256"):
        if entry.get(field) is not None and not isinstance(entry[field], str):
            found.append(f"{question} has a {field} that is neither a text nor null")

    # Rules 1 and 2 of the results.
    if status in ("answered", "no_answer"):
        found.extend(
            f"{question} has the status {status} and no {field}"
            for field in ("retrieved_list", "generation_list", "context", "answer")
            if field in entry and entry[field] is None
        )
    elif entry.get("generation_list") is not None and (
        "retrieved_list" in entry and entry["retrieved_list"] is None
    ):
        found.append(f"{question} has a generation_list and no retrieved_list")

    # Difference 19, rule 5 of the results: what an entry that was not asked must not hold.
    not_asked = status == metrics.NOT_ASKED
    if not_asked:
        holds = [
            field
            for field in ("retrieved_list", "generation_list", "context", "answer", "answer_sha256")
            if entry.get(field) is not None
        ]
        if "tokens" in entry and entry["tokens"] != []:
            holds.append("tokens")
        if _is_number(entry.get("cost_usd")) and entry["cost_usd"] != 0:
            holds.append("cost_usd")
        if entry.get("latency_seconds") is not None:
            holds.append("latency_seconds")
        found.extend(f"{question} has the status not_asked and a {field}" for field in holds)

    # Difference 8: the hash of the answer.
    if "answer" in entry and "answer_sha256" in entry:
        answer, recorded = entry["answer"], entry["answer_sha256"]
        if isinstance(answer, str) and (recorded is None or isinstance(recorded, str)):
            matches = recorded == hashlib.sha256(answer.encode("utf-8")).hexdigest()
        else:
            matches = not (answer is None and isinstance(recorded, str))
        if not matches:
            found.append(f"{question} has an answer_sha256 that is not the hash of its answer")

    # Differences 2 and 9: the tokens and the cost.
    of_tokens = (
        _differences_of_tokens(question, entry["tokens"], prices) if "tokens" in entry else []
    )
    found.extend(of_tokens)
    if of_tokens:
        usable = False
    if "cost_usd" in entry and not _is_number(entry["cost_usd"]):
        found.append(f"{question} has a cost_usd that is not a number")
    elif not_asked:
        # Its cost is 0 by rule 5, reported above; it is not compared with its tokens.
        pass
    elif "cost_usd" in entry and "tokens" in entry and not of_tokens and prices is not None:
        # The comparison is exact where the cost is too large for a floating-point number.
        exact = metrics.exact_entry_cost(entry["tokens"], prices)
        try:
            computed = float(exact)
        except OverflowError:
            found.append(
                f"{question} has cost_usd {_show(entry['cost_usd'])}, "
                f"its tokens and the prices give {_exact_text(exact)}"
            )
            usable = False
        else:
            if entry["cost_usd"] != computed:
                found.append(
                    f"{question} has cost_usd {_show(entry['cost_usd'])}, "
                    f"its tokens and the prices give {_show(computed)}"
                )
    if not_asked:
        # Its latency is `null` by rule 5, reported above.
        pass
    elif (
        "latency_seconds" in entry
        and entry["latency_seconds"] is None
        and status in metrics.STATUSES
    ):
        # Difference 19: only an entry that was not asked has no latency.
        found.append(f"{question} has the status {status} and no latency_seconds")
        usable = False
    elif "latency_seconds" in entry and not (
        _is_number(entry["latency_seconds"]) and entry["latency_seconds"] >= 0
    ):
        found.append(f"{question} has a latency_seconds that is not a number of 0 or more")
        usable = False
    return found, usable


def _differences_of_the_audit(
    audit: object, config: dict | None, question_set: questionsets.QuestionSet | None
) -> list[str]:
    """Difference 10: the audit result in the summary."""
    if not isinstance(audit, dict):
        return ["the audit result is absent"]
    found = [
        f"the audit result lacks the field {field}" for field in _AUDIT_FIELDS if field not in audit
    ]
    recorded, named = audit.get("dataset"), audit.get("question_set")
    if "dataset" in audit and not (
        isinstance(recorded, dict) and "name" in recorded and "revision" in recorded
    ):
        found.append("the audit result has a dataset without its name and its revision")
        recorded = None
    if "question_set" in audit and not (
        isinstance(named, dict)
        and all(key in named for key in ("description", "parts", "questions"))
    ):
        found.append(
            "the audit result has a question_set without its description, its parts and its "
            "number of questions"
        )
        named = None
    for field in ("missing_from_index", "not_in_corpus", "unknown_references"):
        if field in audit and not isinstance(audit[field], list):
            found.append(f"the audit result has a {field} that is not a list")
    if "outcome" in audit and audit["outcome"] != "passed":
        found.append(f"the audit result has the outcome {_show(audit['outcome'])}, not passed")

    # A passed audit has three empty lists, and so as many articles in the index as in the
    # corpus (spec 1's data-model.md, "Audit result").
    if audit.get("outcome") == "passed":
        found.extend(
            f"the audit result has the outcome passed and {len(audit[field])} entries in {field}"
            for field in ("missing_from_index", "not_in_corpus", "unknown_references")
            if isinstance(audit.get(field), list) and audit[field]
        )
        in_corpus, in_index = audit.get("articles_in_corpus"), audit.get("articles_in_index")
        if "articles_in_corpus" in audit and "articles_in_index" in audit and in_corpus != in_index:
            found.append(
                f"the audit result has the outcome passed with {_show(in_corpus)} articles in "
                f"the corpus and {_show(in_index)} in the index"
            )
    if config is not None:
        if "index" in audit and "index" in config and audit["index"] != config["index"]:
            found.append(
                f"the audit result is of the index {_show(audit['index'])}, "
                f"the config records {_show(config['index'])}"
            )
        of_config = config.get("dataset")
        if isinstance(recorded, dict) and isinstance(of_config, dict):
            found.extend(
                f"the audit result is of the dataset {key} {_show(recorded[key])}, "
                f"the config records {_show(of_config[key])}"
                for key in ("name", "revision")
                if key in of_config and recorded[key] != of_config[key]
            )
    if isinstance(named, dict):
        of_config = _question_set_of(config)
        if "version" not in named or "fingerprint" not in named:
            found.append("the audit result names no question set")
        else:
            found.extend(
                f"the audit result names the {key} {_show(named[key])} of the question set, "
                f"the config records {_show(of_config[key])}"
                for key in ("version", "fingerprint")
                if key in of_config and named[key] != of_config[key]
            )
        if not _is_whole(named["questions"]):
            found.append(
                f"the audit result states questions {_show(named['questions'])}, "
                "which is not a whole number"
            )
        elif question_set is not None and named["questions"] != len(question_set.questions):
            found.append(
                f"the audit result is of {_show(named['questions'])} questions, "
                f"the question set holds {len(question_set.questions)}"
            )
    return found


def _differences_of_the_summary(
    summary: dict,
    run_document: dict | None,
    question_set: questionsets.QuestionSet | None,
    computed: dict | None,
) -> list[str]:
    """Differences 2, 11 and 12 of `summary.json`. `computed` is what `summary_document`
    gives from the other files, or None when it cannot be computed."""
    found = [
        f"{SUMMARY_FILE} lacks the field {field}"
        for field in _SUMMARY_FIELDS
        if field not in summary
    ]
    config = _config_of(run_document)

    # Difference 11: the run, the question set and its size.
    if run_document is not None and "run_id" in summary and "run_id" in run_document:
        if summary["run_id"] != run_document["run_id"]:
            found.append(
                f"the summary names the run {_show(summary['run_id'])}, "
                f"{RUN_FILE} names {_show(run_document['run_id'])}"
            )
    if "question_set" in summary:
        named, of_config = summary["question_set"], _question_set_of(config)
        if not isinstance(named, dict):
            found.append(f"{SUMMARY_FILE}: question_set is not an object")
        else:
            for key in ("version", "role", "fingerprint"):
                if key not in named:
                    found.append(f"{SUMMARY_FILE} lacks the field question_set.{key}")
                elif key in of_config and named[key] != of_config[key]:
                    found.append(
                        f"the summary records the {key} {_show(named[key])} of the question set, "
                        f"{RUN_FILE} records {_show(of_config[key])}"
                    )
    if "questions" in summary and question_set is not None:
        if not _is_whole(summary["questions"]) or summary["questions"] != len(
            question_set.questions
        ):
            found.append(
                f"the summary states questions {_show(summary['questions'])}, "
                f"the question set holds {len(question_set.questions)} questions"
            )

    # Differences 2 and 12: every number of the three breakdowns, each on its own.
    breakdowns = summary.get("breakdowns")
    if "breakdowns" in summary and not isinstance(breakdowns, dict):
        found.append(f"{SUMMARY_FILE}: breakdowns is not an object")
    elif isinstance(breakdowns, dict):
        for name in metrics.BREAKDOWNS:
            given = None if computed is None else computed["breakdowns"][name]
            found.extend(_differences_of_a_breakdown(name, breakdowns.get(name), given))

    if "retrieval_misses" in summary:
        misses = summary["retrieval_misses"]
        if not (isinstance(misses, list) and all(isinstance(item, str) for item in misses)):
            found.append(f"{SUMMARY_FILE}: retrieval_misses is not a list of texts")
        elif computed is not None and misses != computed["retrieval_misses"]:
            found.append(
                f"the summary states the retrieval misses {', '.join(misses) or 'none'}; "
                f"the results give {', '.join(computed['retrieval_misses']) or 'none'}"
            )
    if "questions_without_gold_articles" in summary and question_set is not None:
        stated = summary["questions_without_gold_articles"]
        without = sum(1 for _, article_ids in question_set.questions if not article_ids)
        if not _is_whole(stated) or stated != without:
            found.append(
                f"the summary states questions_without_gold_articles {_show(stated)}; "
                f"the question set gives {without}"
            )
    return found


def _differences_of_a_breakdown(name: str, stated: object, computed: dict | None) -> list[str]:
    """Differences 2 and 12 of one breakdown of the summary."""
    label = _BREAKDOWN[name]
    if not isinstance(stated, dict):
        return [f"{SUMMARY_FILE}: breakdowns.{name} is not an object"]
    found = []

    def compare(path: tuple[str, ...], line) -> None:
        """One number: absent, of a wrong kind, or another number than the results give. A
        count is a whole number: `8.0` is not one, although it is equal to 8."""
        value, given = stated, computed
        for key in path:
            if not isinstance(value, dict) or key not in value:
                found.append(f"{SUMMARY_FILE} lacks the field breakdowns.{name}.{'.'.join(path)}")
                return
            value = value[key]
            given = None if given is None else given.get(key)
        if path[-1] in _COUNTS or path[0] == "status":
            if not _is_whole(value):
                found.append(
                    f"{SUMMARY_FILE}: breakdowns.{name}.{'.'.join(path)} is not a whole number"
                )
                return
        if value is not None and not _is_number(value):
            found.append(f"{SUMMARY_FILE}: breakdowns.{name}.{'.'.join(path)} is not a number")
        elif computed is not None and (value != given or (value is None) != (given is None)):
            found.append(line(_show(value), _show(given)))

    def of_no_list(path: tuple[str, ...]) -> None:
        field = ".".join(path)
        compare(
            path,
            lambda value, given: (
                f"the summary states {field} {value} for {label}; the results give {given}"
            ),
        )

    def of_a_list(which: str, field: str) -> None:
        compare(
            (which, field),
            lambda value, given: (
                f"the summary states {field} {value} for the {_LIST[which]}, {label}; "
                f"the results give {given}"
            ),
        )

    # The sixth status is a key of the summary of an incomplete run only: it is compared
    # when the results give it or the summary states it.
    of_status = stated.get("status")
    sixth = (computed is not None and metrics.NOT_ASKED in computed["status"]) or (
        isinstance(of_status, dict) and metrics.NOT_ASKED in of_status
    )
    of_no_list(("questions",))
    for status in metrics.STATUSES if sixth else metrics.STATUSES[:-1]:
        of_no_list(("status", status))
    for which in metrics.LISTS:
        for field in _LIST_NUMBERS:
            of_a_list(which, field)
    for path in (
        ("cost_usd", "total"),
        ("cost_usd", "per_question"),
        ("latency_seconds", "median"),
        ("latency_seconds", "p95"),
    ):
        of_no_list(path)
    return found


def _differences_of_the_baseline_set(baseline: str, of_baseline: dict, config: dict) -> list[str]:
    """Difference 14, and row e of step 10a of `run make`: the line that says that the
    baseline is on another question set, or on another record of the same one; empty when
    both configs name the same version with the same fingerprint."""
    other, recorded = _question_set_of(of_baseline), _question_set_of(config)
    if other.get("version") != recorded.get("version"):
        return [
            f"the baseline {baseline} is on the question set {other.get('version')}, "
            f"the run is on {recorded.get('version')}"
        ]
    if other.get("fingerprint") != recorded.get("fingerprint"):
        return [
            f"the baseline {baseline} is on another record of the question set "
            f"{recorded.get('version')}"
        ]
    return []


def _parameters_that_differ(of_baseline: dict, config: dict, on_another_set: bool) -> list[str]:
    """The parameters in which a config differs from the config of its baseline, sorted, as
    the check of an experiment run and step 10a of `run make` count them: those of
    `config_differences`, without the leaves under `question_set` when the two are on
    another question set, which difference 14 reports on its own."""
    return [
        path
        for path in config_differences(of_baseline, config)
        if not (on_another_set and path.startswith("question_set."))
    ]


# A change of the embedding model (specs/018-exp-embedding-large, plan.md, "The owner's
# decision", option A, chosen by the owner on 2026-12-16): the three leaves that it changes, and
# the one parameter that they count as.
EMBEDDING_MODEL = "models.embedding"
_OF_AN_EMBEDDING_MODEL = ["index", EMBEDDING_MODEL, "prices"]
BUILD_FILE = "build.json"


def _build_record(index: object, indexes: Path) -> tuple[dict | None, str | None]:
    """The build record of an index in the indexes directory, or the line that says why it
    cannot be used."""
    file = indexes / index / BUILD_FILE if isinstance(index, str) and index else None
    if file is None or "/" in index or index in (".", "..") or not file.is_file():
        return None, f"the index {index} has no build record in {indexes.as_posix()}"
    try:
        document = json.loads(file.read_text(encoding="utf-8"))
    except OSError, UnicodeDecodeError, ValueError:
        document = None
    if not isinstance(document, dict):
        return None, (
            f"the build record of the index {index} in {indexes.as_posix()} cannot be read"
        )
    return document, None


def _built_with(record: dict) -> object:
    embedding = record.get("embedding")
    return embedding.get("model_requested") if isinstance(embedding, dict) else None


def _only_the_price_of_the_model(
    of_baseline: object, of_config: object, old_model: object, new_model: object
) -> bool:
    """Whether the prices of the config are those of the baseline with the entry of the old
    embedding model replaced, at its place, by an entry of the new one."""
    if not (isinstance(of_baseline, list) and isinstance(of_config, list)):
        return False
    if len(of_baseline) != len(of_config):
        return False
    replaced = [
        (first, second)
        for first, second in zip(of_baseline, of_config, strict=True)
        if not _same(first, second)
    ]
    return (
        len(replaced) == 1
        and isinstance(replaced[0][0], dict)
        and isinstance(replaced[0][1], dict)
        and replaced[0][0].get("model") == old_model
        and replaced[0][1].get("model") == new_model
    )


def _embedding_model_change(
    baseline: str, of_baseline: dict, config: dict, differing: list[str], indexes: Path
) -> list[str] | None:
    """The rule of a change of the embedding model. None when the config does not differ from
    the config of its baseline in exactly `index`, `models.embedding` and `prices`: the rule
    does not concern it, and it is counted leaf by leaf. Otherwise one line for each condition
    that does not hold, empty when the three leaves count as the one parameter
    `models.embedding`: the build record of each index names the embedding model of its config,
    the two indexes were built from the same corpus (`dataset`) by the same rule (`splitting`),
    and the prices differ only in the entry of the embedding model."""
    if differing != _OF_AN_EMBEDDING_MODEL:
        return None
    of_the_baseline, of_config = _leaves(of_baseline), _leaves(config)
    old_index, new_index = of_the_baseline.get("index"), of_config.get("index")
    old_model, new_model = of_the_baseline.get(EMBEDDING_MODEL), of_config.get(EMBEDDING_MODEL)
    found = []
    old_record, missing = _build_record(old_index, indexes)
    if missing:
        found.append(missing)
    new_record, missing = _build_record(new_index, indexes)
    if missing:
        found.append(missing)
    if old_record is not None and _built_with(old_record) != old_model:
        found.append(
            f"the index {old_index} was built with the embedding model "
            f"{_built_with(old_record)}, the config of the baseline {baseline} names {old_model}"
        )
    if new_record is not None and _built_with(new_record) != new_model:
        found.append(
            f"the index {new_index} was built with the embedding model "
            f"{_built_with(new_record)}, the config names {new_model}"
        )
    if old_record is not None and new_record is not None:
        if "dataset" not in new_record or not _same(
            old_record.get("dataset"), new_record.get("dataset")
        ):
            found.append(
                f"the index {new_index} was built from another corpus than the index {old_index}"
            )
        if "splitting" not in new_record or not _same(
            old_record.get("splitting"), new_record.get("splitting")
        ):
            found.append(
                f"the index {new_index} was split by another rule than the index {old_index}"
            )
    if not _only_the_price_of_the_model(
        of_baseline.get("prices"), config.get("prices"), old_model, new_model
    ):
        found.append(
            f"the prices differ from those of the baseline {baseline} in more than the entry "
            f"of the embedding model {old_model}, replaced by an entry of {new_model}"
        )
    return found


def _differences_of_an_experiment(
    name: str,
    config: dict,
    question_set: questionsets.QuestionSet | None,
    runs: Path,
    sets: Path,
    indexes: Path,
) -> list[str]:
    """Differences 13 to 16 and 20 of an experiment run."""
    experiment = config["experiment"]
    found = []
    recorded = _question_set_of(config)
    role = recorded.get("role") if question_set is None else question_set.role
    if role is not None and role != "golden":
        found.append(
            f"the run is an experiment on the {role} set {recorded.get('version')}; "
            "an experiment run is made on a golden set"
        )
    baseline, parameter = experiment.get("baseline"), experiment.get("parameter")
    if not isinstance(baseline, str):
        return found
    if baseline == name:
        found.append(f"the baseline {baseline} is the run itself")
        return found
    if not is_valid_run_id(baseline) or not (runs / baseline).is_dir():
        found.append(f"the baseline {baseline} does not exist in {runs.as_posix()}")
        return found

    # Difference 13: the record of the baseline, by differences 1 to 12.
    examination = _examine(baseline, runs, sets, with_experiment=False)
    if examination.differences:
        found.append(f"the baseline {baseline} does not pass its own check")
    # Difference 20: the baseline is a complete run.
    if examination.incomplete:
        found.append(f"the baseline {baseline} is {_incomplete(examination)}")
    of_baseline = _config_of(examination.run_document)
    if of_baseline is None:
        return found

    # Difference 14: the question set of the baseline.
    of_the_set = _differences_of_the_baseline_set(baseline, of_baseline, config)
    found.extend(of_the_set)
    on_another_set = bool(of_the_set)

    # Difference 16: exactly the one parameter differs, with the two recorded values. A change
    # of the embedding model, by its rule, is the one parameter `models.embedding`.
    if not isinstance(parameter, str):
        return found
    differing = _parameters_that_differ(of_baseline, config, on_another_set)
    rule = None
    if parameter == EMBEDDING_MODEL:
        rule = _embedding_model_change(baseline, of_baseline, config, differing, indexes)
    counted = _OF_AN_EMBEDDING_MODEL if rule == [] else [parameter]
    found.extend(
        f"the config differs from the baseline {baseline} in {path}, "
        "which is not the parameter the experiment names"
        for path in differing
        if path not in counted
    )
    found.extend(rule or [])
    if parameter not in config_differences(of_baseline, config):
        found.append(f"the config does not differ from the baseline {baseline} in {parameter}")
    if "baseline_value" in experiment:
        in_baseline = _leaves(of_baseline).get(parameter)
        if not _same(experiment["baseline_value"], in_baseline):
            found.append(
                f"the experiment records the baseline_value {_show(experiment['baseline_value'])} "
                f"for {parameter}, the config of the baseline {baseline} has {_show(in_baseline)}"
            )
    if "value" in experiment:
        in_config = _leaves(config).get(parameter)
        if not _same(experiment["value"], in_config):
            found.append(
                f"the experiment records the value {_show(experiment['value'])} for {parameter}, "
                f"the config has {_show(in_config)}"
            )
    # The indexes recorded next to a change of the embedding model.
    if "baseline_index" in experiment and not _same(
        experiment["baseline_index"], of_baseline.get("index")
    ):
        found.append(
            f"the experiment records the baseline_index {_show(experiment['baseline_index'])}, "
            f"the config of the baseline {baseline} has {_show(of_baseline.get('index'))}"
        )
    if "index" in experiment and not _same(experiment["index"], config.get("index")):
        found.append(
            f"the experiment records the index {_show(experiment['index'])}, "
            f"the config has {_show(config.get('index'))}"
        )
    return found


def _differences_of_the_combination_form(combination: object) -> tuple[list[str], list[dict]]:
    """The lines of difference 22 about the form of `config.combination`, and the items of
    `changes` that are objects with a `parameter` that is a text (specs/008-exp-combination,
    contracts/cli.md, "The lines of difference 22")."""
    if not isinstance(combination, dict):
        return [f"{RUN_FILE}: config.combination is not an object with baseline and changes"], []
    found = [
        f"{RUN_FILE} lacks the field config.combination.{field}"
        for field in _COMBINATION_FIELDS
        if field not in combination
    ]
    found.extend(
        f"{RUN_FILE}: config.combination has the field {field}, which is not a field of a "
        "combination"
        for field in combination
        if field not in _COMBINATION_FIELDS
    )
    if "baseline" in combination and not isinstance(combination["baseline"], str):
        found.append(f"{RUN_FILE}: config.combination.baseline is not a text")
    changes = combination.get("changes")
    if "changes" not in combination:
        return found, []
    if not isinstance(changes, list):
        found.append(f"{RUN_FILE}: config.combination.changes is not a list")
        return found, []

    named = []
    for place, item in enumerate(changes):
        at = f"config.combination.changes[{place}]"
        if not isinstance(item, dict):
            found.append(
                f"{RUN_FILE}: {at} is not an object with parameter, baseline_value, value and "
                "experiment_run"
            )
            continue
        found.extend(
            f"{RUN_FILE} lacks the field {at}.{field}"
            for field in _CHANGE_FIELDS
            if field not in item
        )
        found.extend(
            f"{RUN_FILE}: {at} has the field {field}, which is not a field of a combination"
            for field in item
            if field not in _CHANGE_FIELDS
        )
        for field in ("parameter", "experiment_run"):
            if field in item and not isinstance(item[field], str):
                found.append(f"{RUN_FILE}: {at}.{field} is not a text")
        if isinstance(item.get("parameter"), str):
            named.append(item)

    if len(changes) < 2:
        noun = "parameter" if len(changes) == 1 else "parameters"
        found.append(
            f"the combination names {len(changes)} {noun}; a combination run changes at least two"
        )
    paths = [item["parameter"] for item in named]
    if paths != sorted(paths):
        found.append("the combination names its parameters out of the order of their dotted paths")
    found.extend(
        f"the combination names {path} more than once"
        for path, times in Counter(paths).items()
        if times > 1
    )
    return found, named


def _differences_of_a_combination(
    name: str,
    config: dict,
    question_set: questionsets.QuestionSet | None,
    runs: Path,
    sets: Path,
    examining: frozenset[str],
) -> list[str]:
    """Difference 22 of a record whose `config` has the key `combination`
    (specs/008-exp-combination, data-model.md, "The check of a run record: difference 22";
    contracts/cli.md, "The lines of difference 22"). The baseline and the measuring runs are
    looked for in `runs`. The check does not look for further measuring runs. `examining`
    holds the runs whose check is under way, this one included: a measuring run among them
    is not examined again inside its own check (data-model.md, "The measuring run", step
    3), and only what its `run.json` records is compared."""
    combination = config["combination"]
    found, named = _differences_of_the_combination_form(combination)

    if config.get("experiment") is not None:
        found.append("a combination run has an experiment entry")
    recorded = _question_set_of(config)
    role = recorded.get("role") if question_set is None else question_set.role
    if role is not None and role != "golden":
        found.append(
            f"the run is a combination run on the {role} set {recorded.get('version')}; "
            "a combination run is made on a golden set"
        )

    # The baseline: the lines of differences 13, 14 and 20.
    baseline = combination.get("baseline") if isinstance(combination, dict) else None
    of_baseline, on_another_set = None, False
    if isinstance(baseline, str):
        if baseline == name:
            found.append(f"the baseline {baseline} is the run itself")
        elif not is_valid_run_id(baseline) or not (runs / baseline).is_dir():
            found.append(f"the baseline {baseline} does not exist in {runs.as_posix()}")
        else:
            examination = _examine(baseline, runs, sets, with_experiment=False)
            if examination.differences:
                found.append(f"the baseline {baseline} does not pass its own check")
            if examination.incomplete:
                found.append(f"the baseline {baseline} is {_incomplete(examination)}")
            of_baseline = _config_of(examination.run_document)
            if of_baseline is not None:
                of_the_set = _differences_of_the_baseline_set(baseline, of_baseline, config)
                found.extend(of_the_set)
                on_another_set = bool(of_the_set)

    # The parameters: exactly those named differ, with the recorded values.
    changes = combination.get("changes") if isinstance(combination, dict) else None
    paths = [item["parameter"] for item in named]
    if of_baseline is not None and isinstance(changes, list):
        found.extend(
            f"the config differs from the baseline {baseline} in {path}, a parameter that the "
            "combination does not name"
            for path in _parameters_that_differ(of_baseline, config, on_another_set)
            if path not in paths
        )
        differing = config_differences(of_baseline, config)
        found.extend(
            f"the config does not differ from the baseline {baseline} in {path}"
            for path in dict.fromkeys(paths)
            if path not in differing
        )
    of_config = _leaves(config)
    of_the_baseline = None if of_baseline is None else _leaves(of_baseline)
    for item in named:
        path = item["parameter"]
        if "baseline_value" in item and of_the_baseline is not None:
            in_baseline = of_the_baseline.get(path)
            if not _same(item["baseline_value"], in_baseline):
                found.append(
                    f"the combination records the baseline_value {_show(item['baseline_value'])} "
                    f"for {path}, the config of the baseline {baseline} has {_show(in_baseline)}"
                )
        if "value" in item and not _same(item["value"], of_config.get(path)):
            found.append(
                f"the combination records the value {_show(item['value'])} for {path}, "
                f"the config has {_show(of_config.get(path))}"
            )

    # The measuring runs: each exists, passes its check, is complete, and measured its
    # parameter with the two recorded values on the baseline.
    examined: dict[str, RunExamination] = {}
    for item in named:
        path, run = item["parameter"], item.get("experiment_run")
        if not isinstance(run, str):
            continue
        if not is_valid_run_id(run) or not (runs / run).is_dir():
            found.append(f"the experiment run {run} of {path} does not exist in {runs.as_posix()}")
            continue
        if run in examining:
            document = _read_object(runs / run / RUN_FILE, [])
        else:
            if run not in examined:
                examined[run] = _examine(run, runs, sets, examining=examining)
            examination = examined[run]
            if examination.differences:
                found.append(f"the experiment run {run} of {path} does not pass its check")
            if examination.incomplete:
                found.append(f"the experiment run {run} of {path} is {_incomplete(examination)}")
            document = examination.run_document
        if not (isinstance(baseline, str) and "baseline_value" in item and "value" in item):
            continue
        experiment = (_config_of(document) or {}).get("experiment")
        if not _measures(experiment, baseline, path, item["baseline_value"], item["value"]):
            found.append(
                f"{run} is not an experiment run that measured {path} from "
                f"{_show(item['baseline_value'])} to {_show(item['value'])} on the baseline "
                f"{baseline}"
            )
    return found


def _measures(experiment: object, baseline: str, path: str, first: object, second: object) -> bool:
    """Whether an experiment entry names the baseline, the parameter and its two values, each
    the same JSON value (data-model.md, "The measuring run of a changed parameter", step 2)."""
    return (
        isinstance(experiment, dict)
        and experiment.get("baseline") == baseline
        and experiment.get("parameter") == path
        and "baseline_value" in experiment
        and "value" in experiment
        and _same(experiment["baseline_value"], first)
        and _same(experiment["value"], second)
    )


def _differences_of_reranking(run_document: dict, config: dict, entries: list[dict]) -> list[str]:
    """Difference 21 of a run whose `config.reranking.enabled` is a text: the recipe is
    recorded under that name, no retrieved list holds more than its candidates, and the
    generation list of every entry is the first k of the order restored from the recorded
    scores in the order of the recorded recipe's rule (specs/015-exp-fused-rerank, FR-005),
    which `reranked` names with their scores and positions (specs/007-exp-reranker,
    data-model.md, "The check of a run record: difference 21"; FR-009)."""
    name = config["reranking"]["enabled"]
    found = []
    recipe = run_document.get("reranking_recipe")
    candidates = None
    if not isinstance(recipe, dict):
        found.append(f"{RUN_FILE} lacks the field reranking_recipe of the recipe {name}")
    elif recipe.get("name") != name:
        found.append(
            f"{RUN_FILE}: the name of reranking_recipe {_show(recipe.get('name'))} is not "
            f"config.reranking.enabled {name}"
        )
    elif _is_whole(recipe.get("candidates")):
        candidates = recipe["candidates"]
    # The rule of the recorded recipe (specs/015-exp-fused-rerank, FR-005); a recipe of spec 7
    # and a stand-in recipe state none or `first-top_k`.
    rule = recipe.get("to_generation", reranking.FIRST_TOP_K) if isinstance(recipe, dict) else None
    order_name = "fused order" if rule == reranking.RRF_C60 else "reranked order"
    if isinstance(recipe, dict) and rule not in reranking.TO_GENERATION:
        found.append(
            f"{RUN_FILE}: the to_generation of reranking_recipe {_show(rule)} is not a rule of "
            "to_generation"
        )
        rule = None
    retrieval = config.get("retrieval")
    top_k = retrieval.get("top_k") if isinstance(retrieval, dict) else None
    if not _is_whole(top_k):
        top_k = None

    for entry in entries:
        question = entry.get("question_id")
        if not isinstance(question, str):
            continue
        listed = entry.get("retrieved_list")
        if candidates is not None and isinstance(listed, list) and len(listed) > candidates:
            found.append(
                f"{question}: the retrieved list has {len(listed)} items, more than the "
                f"{candidates} candidates of the recipe {name}"
            )
        if entry.get("generation_list") is None:
            continue
        retrieved = entry.get("retrieved")
        if not isinstance(retrieved, list) or not all(
            isinstance(item, dict) and _is_number(item.get("score")) for item in retrieved
        ):
            found.append(f"{question}: an item of retrieved has no score from the reranker")
            continue
        if not isinstance(entry.get("reranked"), list):
            found.append(f"{question}: the entry has a generation list and no reranked")
            continue
        if top_k is None or rule is None:
            continue
        scores = [item["score"] for item in retrieved]
        if _has_selection(config):
            # With the selection, the passages that went to generation are those of
            # `selected`, which difference 23 checks against the reranked order
            # (specs/014-exp-article-selection, FR-008).
            selected = entry.get("selected")
            if not _selected_is_sound(selected, retrieved):
                continue
            expected = [
                {
                    "article_id": item["article_id"],
                    "passage_no": item["passage_no"],
                    "score": scores[item["retrieved_position"] - 1],
                    "retrieved_position": item["retrieved_position"],
                }
                for item in selected
            ]
            if entry["reranked"] != expected:
                found.append(
                    f"{question}: reranked does not name the selected candidates with their "
                    "scores and positions"
                )
            continue
        first = reranking.order_positions(scores, rule)[:top_k]
        if entry["generation_list"] != [
            retrieved[position].get("article_id") for position in first
        ]:
            found.append(
                f"{question}: the generation list is not the first {top_k} of its {order_name}"
            )
        expected = [
            {
                "article_id": retrieved[position].get("article_id"),
                "passage_no": retrieved[position].get("passage_no"),
                "score": scores[position],
                "retrieved_position": position + 1,
            }
            for position in first
        ]
        if entry["reranked"] != expected:
            found.append(
                f"{question}: reranked does not name the first {top_k} candidates of its "
                f"{order_name} with their scores and positions"
            )
    return found


def _has_selection(config: dict) -> bool:
    retrieval = config.get("retrieval")
    return isinstance(retrieval, dict) and isinstance(retrieval.get("selection"), str)


def _selected_is_sound(selected: object, retrieved: object) -> bool:
    """Whether `selected` is a list of passages of the retrieved items, each at its position
    (from 1) with its article and number."""
    if not isinstance(selected, list) or not isinstance(retrieved, list):
        return False
    for item in selected:
        if not isinstance(item, dict) or set(item) != {
            "article_id",
            "passage_no",
            "retrieved_position",
        }:
            return False
        position = item["retrieved_position"]
        if not _is_whole(position) or not 1 <= position <= len(retrieved):
            return False
        candidate = retrieved[position - 1]
        if not isinstance(candidate, dict) or (
            candidate.get("article_id"),
            candidate.get("passage_no"),
        ) != (item["article_id"], item["passage_no"]):
            return False
    return True


def _differences_of_selection(run_document: dict, config: dict, entries: list[dict]) -> list[str]:
    """Difference 23 of a run whose `config.retrieval.selection` is a text
    (specs/014-exp-article-selection: spec.md, FR-008; plan.md, "The check of a run record:
    difference 23"): `run.json` records the selection under that name; no retrieved list holds
    more than its candidates; and every entry with a generation list has `selected`, which
    names passages of the retrieved list at their positions, no article twice, at most k
    passages, each the first passage of its article in the order of the candidates (the
    order restored from the recorded scores with a reranker, the retrieved order without),
    in that order; the generation list is the articles of `selected`. Whether a passage was
    dropped for the type of its article is not checked here: the record holds no article
    type, and the corpus file gives it."""
    name = config["retrieval"]["selection"]
    found = []
    recorded = run_document.get("selection")
    candidates = None
    if not isinstance(recorded, dict):
        found.append(f"{RUN_FILE} lacks the field selection of the selection {name}")
    elif recorded.get("name") != name:
        found.append(
            f"{RUN_FILE}: the name of selection {_show(recorded.get('name'))} is not "
            f"config.retrieval.selection {name}"
        )
    elif _is_whole(recorded.get("candidates")):
        candidates = recorded["candidates"]
    top_k = config["retrieval"].get("top_k")
    if not _is_whole(top_k):
        top_k = None
    reranking_config = config.get("reranking")
    with_reranker = isinstance(reranking_config, dict) and isinstance(
        reranking_config.get("enabled"), str
    )
    # The order of the rule of the recorded recipe (specs/015-exp-fused-rerank, FR-005); an
    # unknown rule is reported by difference 21, and the order is then not examined here.
    recipe = run_document.get("reranking_recipe")
    rule = (
        recipe.get("to_generation", reranking.FIRST_TOP_K)
        if isinstance(recipe, dict)
        else reranking.FIRST_TOP_K
    )

    for entry in entries:
        question = entry.get("question_id")
        if not isinstance(question, str):
            continue
        listed = entry.get("retrieved_list")
        if candidates is not None and isinstance(listed, list) and len(listed) > candidates:
            found.append(
                f"{question}: the retrieved list has {len(listed)} items, more than the "
                f"{candidates} candidates of the selection {name}"
            )
        if entry.get("generation_list") is None:
            continue
        selected = entry.get("selected")
        retrieved = entry.get("retrieved")
        if not isinstance(selected, list):
            found.append(f"{question}: the entry has a generation list and no selected")
            continue
        if not _selected_is_sound(selected, retrieved):
            found.append(
                f"{question}: selected does not name passages of the retrieved list at their "
                "positions"
            )
            continue
        if entry["generation_list"] != [item["article_id"] for item in selected]:
            found.append(f"{question}: the generation list is not the articles of selected")
        if top_k is not None and len(selected) > top_k:
            found.append(
                f"{question}: selected has {len(selected)} passages, more than k = {top_k}"
            )
        articles = [item["article_id"] for item in selected]
        for article in dict.fromkeys(articles):
            if articles.count(article) > 1:
                found.append(f"{question}: selected names the article {article} twice")
        # The order of the candidates: that of the recipe's rule with a reranker, as retrieved
        # without.
        if with_reranker:
            if rule not in reranking.TO_GENERATION or not all(
                isinstance(item, dict) and _is_number(item.get("score")) for item in retrieved
            ):
                continue
            order = reranking.order_positions([item["score"] for item in retrieved], rule)
        else:
            order = list(range(len(retrieved)))
        rank = {position: place for place, position in enumerate(order)}
        places = [rank[item["retrieved_position"] - 1] for item in selected]
        if places != sorted(places):
            found.append(f"{question}: selected is not in the order of its candidates")
        for item, place in zip(selected, places, strict=True):
            earlier = [
                position
                for position in order[:place]
                if isinstance(retrieved[position], dict)
                and retrieved[position].get("article_id") == item["article_id"]
            ]
            if earlier:
                found.append(
                    f"{question}: selected does not name the first passage of the article "
                    f"{item['article_id']} in the order of its candidates"
                )
    return found


def _has_queries(config: dict) -> bool:
    retrieval = config.get("retrieval")
    return isinstance(retrieval, dict) and isinstance(retrieval.get("queries"), str)


_QUERIES_TOTALS = ("decomposed", "fallbacks", "input_tokens", "output_tokens")


def _queries_record_is_sound(found: object) -> bool:
    """Whether `queries` of an entry has its form: 1 to 3 queries that are texts, whether
    they were decomposed, the reason of a fallback exactly when not, and the tokens and the
    cost of the call, both counts or neither."""
    if not isinstance(found, dict) or list(found) != [
        "queries",
        "decomposed",
        "fallback",
        "input_tokens",
        "output_tokens",
        "cost_usd",
    ]:
        return False
    listed = found["queries"]
    if not (
        isinstance(listed, list)
        and 1 <= len(listed) <= queries.MAX_QUERIES
        and all(isinstance(query, str) and query for query in listed)
    ):
        return False
    if not isinstance(found["decomposed"], bool):
        return False
    if found["decomposed"] == (found["fallback"] is not None) or not (
        found["fallback"] is None or isinstance(found["fallback"], str)
    ):
        return False
    counts = (found["input_tokens"], found["output_tokens"])
    if counts == (None, None):
        return found["cost_usd"] is None
    return all(_is_whole(count) and count >= 0 for count in counts) and _is_number(
        found["cost_usd"]
    )


def _differences_of_queries(run_document: dict, config: dict, entries: list[dict]) -> list[str]:
    """Difference 24 of a run whose `config.retrieval.queries` is a text
    (specs/017-exp-query-decomposition: spec.md, FR-010; plan.md, "The check of a run record:
    difference 24"): `run.json` records the recipe under that name, with totals that are the
    sums of the entries; every entry with a retrieved list has `queries` of its form; the cost
    of the decomposition is what its tokens and the prices give; no retrieved list holds more
    than the candidates; every item of `retrieved` has its place in each query's list, no
    place of a query twice, and the retrieved list is in the merged order that the places
    give."""
    name = config["retrieval"]["queries"]
    found = []
    recorded = run_document.get("queries")
    candidates, model = None, None
    if not isinstance(recorded, dict):
        found.append(f"{RUN_FILE} lacks the field queries of the setting {name}")
    elif recorded.get("name") != name:
        found.append(
            f"{RUN_FILE}: the name of queries {_show(recorded.get('name'))} is not "
            f"config.retrieval.queries {name}"
        )
    else:
        if _is_whole(recorded.get("candidates")):
            candidates = recorded["candidates"]
        if isinstance(recorded.get("model"), str):
            model = recorded["model"]
    prices = _prices_of(config)
    sound = []
    for entry in entries:
        question = entry.get("question_id")
        if not isinstance(question, str):
            continue
        of_entry = entry.get("queries")
        if of_entry is None:
            if entry.get("retrieved_list") is not None:
                found.append(f"{question}: the entry has a retrieved list and no queries")
            continue
        if not _queries_record_is_sound(of_entry):
            found.append(f"{question}: queries of the entry does not have its form")
            continue
        sound.append(of_entry)
        if of_entry["input_tokens"] is not None and model is not None and prices is not None:
            tokens = [
                {
                    "model": model,
                    "input_tokens": of_entry["input_tokens"],
                    "output_tokens": of_entry["output_tokens"],
                }
            ]
            if model in {price["model"] for price in prices}:
                computed = metrics.entry_cost(tokens, prices)
                if of_entry["cost_usd"] != computed:
                    found.append(
                        f"{question}: queries.cost_usd {_show(of_entry['cost_usd'])}, its "
                        f"tokens and the prices give {_show(computed)}"
                    )
        listed = entry.get("retrieved_list")
        if candidates is not None and isinstance(listed, list) and len(listed) > candidates:
            found.append(
                f"{question}: the retrieved list has {len(listed)} items, more than the "
                f"{candidates} candidates of the setting {name}"
            )
        retrieved = entry.get("retrieved")
        if not isinstance(retrieved, list):
            continue
        width = len(of_entry["queries"])
        places = []
        for item in retrieved:
            item_places = item.get("query_places") if isinstance(item, dict) else None
            if not (
                isinstance(item_places, list)
                and len(item_places) == width
                and all(place is None or (_is_whole(place) and place >= 1) for place in item_places)
                and any(place is not None for place in item_places)
            ):
                found.append(
                    f"{question}: an item of retrieved has no query_places of its {width} queries"
                )
                break
            places.append(item_places)
        else:
            for query in range(width):
                column = [row[query] for row in places if row[query] is not None]
                if len(column) != len(set(column)):
                    found.append(
                        f"{question}: query_places name a place of query {query + 1} twice"
                    )
            if queries.order_of_places(places) != list(range(len(places))):
                found.append(
                    f"{question}: the retrieved list is not in the merged order of its queries"
                )
    if isinstance(recorded, dict) and recorded.get("name") == name:
        totals = {
            "decomposed": sum(1 for of_entry in sound if of_entry["decomposed"]),
            "fallbacks": sum(1 for of_entry in sound if not of_entry["decomposed"]),
            "input_tokens": sum(of_entry["input_tokens"] or 0 for of_entry in sound),
            "output_tokens": sum(of_entry["output_tokens"] or 0 for of_entry in sound),
        }
        for key in _QUERIES_TOTALS:
            if not _same(recorded.get(key), totals[key]):
                found.append(
                    f"{RUN_FILE}: queries.{key} {_show(recorded.get(key))} is not the sum of "
                    f"the entries, {totals[key]}"
                )
    return found


def _examine(
    name: str,
    runs: Path,
    sets: Path,
    *,
    with_experiment: bool = True,
    any_name: bool = False,
    baselines: Path | None = None,
    examining: frozenset[str] = frozenset(),
    indexes: Path | None = None,
) -> RunExamination:
    """The check of the record in the directory `name` of the registry. A file that cannot
    be read stops the examination of what depends on it; every difference that can still be
    found is reported. `with_experiment` is False for the record of a baseline, which is
    checked by the differences 1 to 12 only. `any_name` lets the check of the registry
    examine a directory whose name is not a run identifier. `baselines` is the runs
    directory in which the baseline of an experiment run, and the baseline and the measuring
    runs of a combination run, are looked for; without it, `runs`. `examining` holds the
    runs whose check is under way around this one: a measuring run passes its whole check,
    difference 22 included, but no run is examined again inside its own check, so records
    that name each other cannot make the check loop (data-model.md, "The measuring run",
    step 3). `indexes` is the directory of the build records that the rule of a change of the
    embedding model reads; without it, `evals/indexes`."""
    directory = runs / name
    differences: list[str] = []

    # Difference 1: the three files.
    run_document = _read_object(directory / RUN_FILE, differences)
    entries, whole = _read_entries(directory / RESULTS_FILE, differences)
    summary = _read_object(directory / SUMMARY_FILE, differences)

    # Differences 2 and 3: `run.json`.
    if run_document is not None:
        differences.extend(_differences_of_run_json(run_document, name, any_name))
    elif any_name and not is_valid_run_id(name):
        differences.append(f"the name of the directory {name} is not a run identifier")
    config = _config_of(run_document)
    recorded = _question_set_of(config)
    role = recorded.get("role") if isinstance(recorded.get("role"), str) else None

    # Difference 4: the question set of the config.
    question_set = None
    version = recorded.get("version")
    if isinstance(version, str):
        try:
            question_set = questionsets.read(version, sets)
        except questionsets.SetNotFound as error:
            differences.append(error.reason)
        except questionsets.SetError as error:
            differences.append(str(error))
    if question_set is not None:
        for key, present in (
            ("role", question_set.role),
            ("fingerprint", question_set.fingerprint),
        ):
            if isinstance(recorded.get(key), str) and recorded[key] != present:
                differences.append(
                    f"the config records the {key} {recorded[key]} for question set {version}, "
                    f"its record has {present}"
                )

    # Differences 2 and 6 to 9: every entry.
    prices = _prices_of(config)
    usable = whole
    for line, entry in enumerate(entries, start=1):
        of_entry, sound = _differences_of_an_entry(entry, line, prices)
        differences.extend(of_entry)
        usable = usable and sound

    # Difference 19, rule 6 of the results: after an entry that was not asked, in the order
    # of the file, every entry has that status.
    first_not_asked = None
    for entry in entries:
        question, status = entry.get("question_id"), entry.get("status")
        if not isinstance(question, str):
            continue
        if status == metrics.NOT_ASKED:
            if first_not_asked is None:
                first_not_asked = question
        elif first_not_asked is not None and status in metrics.STATUSES:
            differences.append(
                f"{question} has the status {status} after {first_not_asked}, which was not asked"
            )

    # Difference 5: exactly one entry for every question of the set.
    if question_set is not None:
        of_the_set = [question for question, _ in question_set.questions]
        named = Counter(
            entry["question_id"] for entry in entries if isinstance(entry.get("question_id"), str)
        )
        for question, times in named.items():
            if question not in set(of_the_set):
                differences.append(
                    f"{question} has an entry and is not a question of the question set"
                )
                usable = False
            elif times > 1:
                differences.append(f"{question} has {times} entries")
                usable = False
        if whole:
            for question in of_the_set:
                if question not in named:
                    differences.append(
                        f"{question} is a question of the question set and has no entry"
                    )
                    usable = False

    # Difference 17: the entries that name a question of the set stand in its order. The
    # first entry after which an entry of an earlier question stands is named, with the
    # first such entry.
    if question_set is not None:
        place = {question: number for number, question in enumerate(of_the_set)}
        in_file = [
            entry["question_id"]
            for entry in entries
            if isinstance(entry.get("question_id"), str) and entry["question_id"] in place
        ]
        for number, question in enumerate(in_file):
            earlier = [later for later in in_file[number + 1 :] if place[later] < place[question]]
            if earlier:
                differences.append(
                    f"{question} stands before {earlier[0]}; "
                    "the question set has them in the other order"
                )
                break

    # Differences 2 and 10 to 12: the summary, against what the other files give.
    if summary is not None:
        computed = None
        if usable and question_set is not None and run_document is not None and prices is not None:
            unique = len({price["model"] for price in prices}) == len(prices)
            if unique and "run_id" in run_document:
                try:
                    computed = summary_document(
                        run_document, question_set, entries, summary.get("audit")
                    )
                except OverflowError:
                    differences.append(
                        "the numbers of the summary cannot be computed from the results: "
                        "a number of the results is too large for a floating-point number"
                    )
        differences.extend(
            _differences_of_the_summary(summary, run_document, question_set, computed)
        )
        if "audit" in summary:
            differences.extend(_differences_of_the_audit(summary["audit"], config, question_set))

    # Difference 21: a run with a reranking recipe.
    if (
        run_document is not None
        and config is not None
        and isinstance(config.get("reranking"), dict)
        and isinstance(config["reranking"].get("enabled"), str)
    ):
        differences.extend(_differences_of_reranking(run_document, config, entries))

    # Difference 23: a run with the selection (specs/014-exp-article-selection).
    if run_document is not None and config is not None and _has_selection(config):
        differences.extend(_differences_of_selection(run_document, config, entries))

    # Difference 24: a run with the setting `retrieval.queries`
    # (specs/017-exp-query-decomposition).
    if run_document is not None and config is not None and _has_queries(config):
        differences.extend(_differences_of_queries(run_document, config, entries))

    # Differences 13 to 16 and 20: an experiment run.
    if with_experiment and config is not None and isinstance(config.get("experiment"), dict):
        differences.extend(
            _differences_of_an_experiment(
                name,
                config,
                question_set,
                runs if baselines is None else baselines,
                sets,
                _indexes_directory(indexes),
            )
        )

    # Difference 22: a combination run (specs/008-exp-combination), only for a record whose
    # `config` has the key `combination`.
    if with_experiment and config is not None and "combination" in config:
        differences.extend(
            _differences_of_a_combination(
                name,
                config,
                question_set,
                runs if baselines is None else baselines,
                sets,
                examining | {name},
            )
        )

    # The entries that were asked; counted when every line could be read.
    asked = sum(1 for entry in entries if entry.get("status") != metrics.NOT_ASKED)
    return RunExamination(
        run_id=name,
        differences=list(dict.fromkeys(differences)),
        question_set=question_set,
        role=role,
        run_document=run_document,
        entries=entries if whole else None,
        summary=summary,
        asked=asked if whole else None,
        incomplete=whole and asked < len(entries),
    )


def examine(
    run: str,
    runs_dir: Path | None = None,
    sets_dir: Path | None = None,
    *,
    baselines_dir: Path | None = None,
    indexes_dir: Path | None = None,
) -> RunExamination:
    """The check of `run check` for one record, without printing. Without `runs_dir`, in
    `evals/runs`; without `sets_dir`, with the sets of `evals/golden`; without `indexes_dir`,
    with the build records of `evals/indexes`. The baseline of an experiment run is looked for
    in `baselines_dir`, or without it in the runs directory: `run make` checks a new record
    next to the registry, against a baseline in the registry. Raises `RunNotFound` when the
    text is not a run identifier or the registry has no directory of that name."""
    runs = _runs_directory(runs_dir)
    if not is_valid_run_id(run) or not (runs / run).is_dir():
        raise RunNotFound(run, runs)
    baselines = None if baselines_dir is None else Path(baselines_dir)
    return _examine(run, runs, _sets_directory(sets_dir), baselines=baselines, indexes=indexes_dir)


def experiment_against(
    config: dict, baseline: str, runs_dir: Path | None = None, sets_dir: Path | None = None
) -> tuple[dict | None, list[str]]:
    """Step 10a of `run make` (specs/004-exp-more-passages, data-model.md): `config` is the
    `config` object that the run will record, `baseline` the identifier given with
    `--baseline`. Returns the experiment block and an empty list, or None and every reason
    line of the step that can be examined, in the order of its table. Reads files only."""
    reasons, of_baseline, differing = _rows_a_to_f(
        config, baseline, _runs_directory(runs_dir), _sets_directory(sets_dir)
    )
    if differing is not None and len(differing) > 1:
        reasons.append(_row_g(baseline, differing))
    if reasons:
        return None, reasons
    return _experiment_block(baseline, of_baseline, config, differing[0]), []


def against_baseline(
    config: dict,
    baseline: str,
    runs_dir: Path | None = None,
    sets_dir: Path | None = None,
    indexes_dir: Path | None = None,
) -> tuple[dict | None, dict | None, list[str]]:
    """Step 10a of `run make` with row g of specs/008-exp-combination (data-model.md, "Step
    10a, row g, for two or more parameters"). Returns `(experiment, combination, reasons)`,
    exactly one of which is not None or not empty: spec 004's experiment block for one
    changed parameter; the combination entry for two or more, each with exactly one
    measuring run; or every reason line of the step that can be examined, in the order of
    contracts/cli.md, "The refusals of AC-005". A change of the embedding model is one
    parameter, `models.embedding`, when its rule holds on the build records of
    `indexes_dir` (without it, `evals/indexes`); when it does not, the lines of the rule follow
    those of row g (specs/018-exp-embedding-large, plan.md, "The owner's decision"). Reads
    files only."""
    runs, sets = _runs_directory(runs_dir), _sets_directory(sets_dir)
    reasons, of_baseline, differing = _rows_a_to_f(config, baseline, runs, sets)
    rule = None
    if differing is not None:
        rule = _embedding_model_change(
            baseline, of_baseline, config, differing, _indexes_directory(indexes_dir)
        )
    combination = None
    if rule == []:
        differing = [EMBEDDING_MODEL]
    elif differing is not None and len(differing) > 1:
        found = measuring_runs(baseline, of_baseline, config, differing, runs, sets)
        if all(len(found[path]) == 1 for path in differing):
            of_the_baseline, of_config = _leaves(of_baseline), _leaves(config)
            combination = {
                "baseline": baseline,
                "changes": [
                    {
                        "parameter": path,
                        "baseline_value": of_the_baseline.get(path),
                        "value": of_config.get(path),
                        "experiment_run": found[path][0],
                    }
                    for path in differing
                ],
            }
        else:
            reasons.append(_row_g(baseline, differing))
            if any(found[path] for path in differing):
                reasons.extend(
                    _of_a_parameter(baseline, of_baseline, config, path, found[path])
                    for path in differing
                    if len(found[path]) != 1
                )
            reasons.extend(rule or [])
    if reasons:
        return None, None, reasons
    if combination is not None:
        return None, combination, []
    return _experiment_block(baseline, of_baseline, config, differing[0]), None, []


def measuring_runs(
    baseline: str,
    of_baseline: dict,
    config: dict,
    parameters: Sequence[str],
    runs_dir: Path | None = None,
    sets_dir: Path | None = None,
) -> dict[str, list[str]]:
    """The measuring runs of each changed parameter (specs/008-exp-combination,
    data-model.md, "The measuring run of a changed parameter"): for each dotted path of
    `parameters`, in their order, the sorted identifiers of the runs of the runs directory
    that are not the baseline, whose `run.json` names an experiment on the baseline of that
    parameter from its value in `of_baseline` to its value in `config`, and whose record
    passes its whole check and is complete. Reads files only."""
    runs, sets = _runs_directory(runs_dir), _sets_directory(sets_dir)
    found: dict[str, list[str]] = {path: [] for path in parameters}
    if not runs.is_dir():
        return found
    of_the_baseline, of_config = _leaves(of_baseline), _leaves(config)
    for run in run_ids(runs):
        # Steps 1 and 2: `run.json` only.
        if run == baseline or not is_valid_run_id(run):
            continue
        document = _read_object(runs / run / RUN_FILE, [])
        experiment = (_config_of(document) or {}).get("experiment")
        measured = [
            path
            for path in found
            if _measures(experiment, baseline, path, of_the_baseline.get(path), of_config.get(path))
        ]
        if not measured:
            continue
        # Step 3: the whole check of an experiment run, and a complete record.
        examination = _examine(run, runs, sets)
        if examination.differences or examination.incomplete:
            continue
        for path in measured:
            found[path].append(run)
    return found


def _row_g(baseline: str, differing: list[str]) -> str:
    """Spec 004's line of row g, word for word."""
    return (
        f"the config differs from the baseline {baseline} in {len(differing)} "
        f"parameters: {', '.join(differing)}; an experiment run differs in exactly one"
    )


def _of_a_parameter(
    baseline: str, of_baseline: dict, config: dict, path: str, found: list[str]
) -> str:
    """The line of a changed parameter without exactly one measuring run
    (specs/008-exp-combination, contracts/cli.md, "The refusals of AC-005")."""
    values = (
        f"{json.dumps(_leaves(of_baseline).get(path))} -> {json.dumps(_leaves(config).get(path))}"
    )
    if not found:
        return (
            f"no experiment run on the baseline {baseline} measured {path} with these values: "
            f"{values}"
        )
    return (
        f"more than one experiment run on the baseline {baseline} measured {path} with these "
        f"values: {values}; the runs are {', '.join(sorted(found))}"
    )


def _experiment_block(baseline: str, of_baseline: dict, config: dict, parameter: str) -> dict:
    """Spec 004's experiment block of a run that differs from its baseline in one parameter.
    A change of the embedding model records the two indexes next to the two models."""
    block = {
        "baseline": baseline,
        "parameter": parameter,
        "baseline_value": _leaves(of_baseline).get(parameter),
        "value": _leaves(config).get(parameter),
    }
    if parameter == EMBEDDING_MODEL and of_baseline.get("index") != config.get("index"):
        block["baseline_index"] = of_baseline.get("index")
        block["index"] = config.get("index")
    return block


def _rows_a_to_f(
    config: dict, baseline: str, runs: Path, sets: Path
) -> tuple[list[str], dict | None, list[str] | None]:
    """Rows a to f of spec 004's step 10a: their reason lines in the order of its table, the
    config of the baseline, and the parameters that differ, or None when row g is not
    examined because the config of the baseline cannot be read."""
    reasons: list[str] = []

    # Row a: the baseline is a run of the runs directory of this run.
    examination = None
    if is_valid_run_id(baseline) and (runs / baseline).is_dir():
        examination = _examine(baseline, runs, sets, with_experiment=False)
    else:
        reasons.append(f"the baseline {baseline} does not exist in {runs.as_posix()}")

    # Rows b and c: the baseline passes its check, as the check of an experiment run
    # examines it (differences 1 to 12), and is complete.
    if examination is not None:
        if examination.differences:
            reasons.append(f"the baseline {baseline} does not pass its check")
        if examination.incomplete:
            reasons.append(f"the baseline {baseline} is {_incomplete(examination)}")

    # Row d: the question set of the run is a golden set.
    recorded = _question_set_of(config)
    role = recorded.get("role")
    if role != "golden":
        reasons.append(
            f"the run is an experiment on the {role} set {recorded.get('version')}; "
            "an experiment run is made on a golden set"
        )

    # Rows e and f: the question set of the baseline, and at least one parameter. Row g is
    # left to the caller, with the parameters that differ.
    of_baseline = None if examination is None else _config_of(examination.run_document)
    differing = None
    if of_baseline is not None:
        of_the_set = _differences_of_the_baseline_set(baseline, of_baseline, config)
        reasons.extend(of_the_set)
        differing = _parameters_that_differ(of_baseline, config, bool(of_the_set))
        if not differing:
            reasons.append(
                f"the config does not differ from the baseline {baseline} in any parameter"
            )
    return reasons, of_baseline, differing


# --- The three commands -------------------------------------------------------------------------


def _incomplete(examination: RunExamination) -> str:
    """`an incomplete run: <m> of <n> questions asked`, for a run that is one; `n` is the
    number of questions of its set, or of its entries when the set could not be read."""
    question_set = examination.question_set
    questions = examination.entries if question_set is None else question_set.questions
    return f"an incomplete run: {examination.asked} of {len(questions)} questions asked"


def _print_incomplete(examination: RunExamination) -> None:
    """The line of an incomplete run. It follows the lines of the question set, and is left
    out with them."""
    if (
        examination.incomplete
        and examination.run_document is not None
        and examination.question_set is not None
    ):
        cli.result(
            "incomplete run",
            f"{examination.asked} of {len(examination.question_set.questions)} questions asked",
        )


def _print_identity(examination: RunExamination) -> None:
    """The lines of the question set, when `run.json` and the record of the set can be read."""
    question_set = examination.question_set
    if examination.run_document is not None and question_set is not None:
        cli.result("question set", f"{question_set.version} ({question_set.role})")
        cli.result("questions", len(question_set.questions))


def check(
    run: str | None = None, runs_dir: Path | None = None, sets_dir: Path | None = None
) -> int:
    """The command `run check`, for one run or, with `run=None`, for the registry."""
    name = "run check"
    runs, sets = _runs_directory(runs_dir), _sets_directory(sets_dir)
    if run is not None:
        try:
            examination = examine(run, runs, sets)
        except RunNotFound as error:
            cli.reason(error.reason)
            return cli.verdict(name, "not carried out")
        cli.result("run", run)
        _print_identity(examination)
        of_config = _config_of(examination.run_document) or {}
        experiment, combination = of_config.get("experiment"), of_config.get("combination")
        if "combination" in of_config:
            # A combination run (specs/008-exp-combination, contracts/cli.md, "`run check`").
            if isinstance(combination, dict) and isinstance(combination.get("baseline"), str):
                cli.result("baseline", combination["baseline"])
            if isinstance(combination, dict) and isinstance(combination.get("changes"), list):
                cli.result("combination", f"{len(combination['changes'])} parameters")
        elif isinstance(experiment, dict) and isinstance(experiment.get("baseline"), str):
            cli.result("baseline", experiment["baseline"])
        _print_incomplete(examination)
        for text in examination.differences:
            cli.difference(text)
        return cli.verdict(name, "failed" if examination.differences else "passed")

    if not runs.is_dir():
        cli.reason(f"the runs directory {runs.as_posix()} does not exist")
        return cli.verdict(name, "not carried out")
    examinations = [_examine(found, runs, sets, any_name=True) for found in run_ids(runs)]
    failed = [examination for examination in examinations if examination.differences]
    cli.result("runs", len(examinations))
    cli.result("failed runs", len(failed))
    cli.result("runs on golden sets", sum(1 for found in examinations if found.role == "golden"))
    cli.result(
        "runs on held-out sets", sum(1 for found in examinations if found.role == "held-out")
    )
    incomplete = sum(1 for found in examinations if found.incomplete)
    if incomplete:
        cli.result("incomplete runs", incomplete)
    for examination in failed:
        for text in examination.differences:
            cli.difference(f"{examination.run_id}: {text}")
    return cli.verdict(name, "failed" if failed else "passed")


def _mean(value: float | None) -> str:
    return "undefined" if value is None else f"{value:.4f}"


def _cost(value: float | None) -> str:
    return "undefined" if value is None else f"{value:.8f}"


def _latency(value: float | None) -> str:
    return "undefined" if value is None else f"{value:.3f}"


def _of_a_list(numbers: dict | None, gold: Sequence[str], label: str) -> str:
    """One list of one question in the block of `--per-question`."""
    if not gold:
        return f"{label} no gold articles"
    if numbers is None:
        return f"{label} absent"
    return f"{label} {numbers['found']} of {numbers['gold']}, all_found {numbers['all_found']}"


def report(
    run: str,
    per_question: bool = False,
    runs_dir: Path | None = None,
    sets_dir: Path | None = None,
) -> int:
    """The command `run report`: the numbers of one run, computed from its results."""
    name = "run report"
    try:
        examination = examine(run, runs_dir, sets_dir)
    except RunNotFound as error:
        cli.reason(error.reason)
        return cli.verdict(name, "not carried out")
    if examination.differences:
        cli.reason(f"the run check failed for {run}")
        return cli.verdict(name, "refused")

    question_set, entries = examination.question_set, examination.entries
    questions = question_set.pairs()
    numbers = metrics.summarize(questions, entries, examination.run_document["config"]["prices"])
    breakdowns = numbers["breakdowns"]

    def counted(key: str) -> str:
        """The questions that the cost and the latency of a breakdown are taken over."""
        of_breakdown = breakdowns[key]
        if not examination.incomplete:
            return f"{of_breakdown['questions']} questions"
        not_asked = of_breakdown["status"][metrics.NOT_ASKED]
        return f"{of_breakdown['questions'] - not_asked} questions asked"

    cli.result("run", run)
    _print_identity(examination)
    _print_incomplete(examination)
    for key, label in _BREAKDOWN.items():
        of_status = breakdowns[key]["status"]
        counts = ", ".join(f"{status} {count}" for status, count in of_status.items())
        cli.result(f"status, {label}", f"{breakdowns[key]['questions']} questions, {counts}")
    for which in metrics.LISTS:
        for key, label in _BREAKDOWN.items():
            of_list = breakdowns[key][which]
            cli.result(
                f"{_LIST[which]}, {label}",
                f"{of_list['questions']} questions, "
                f"mean share_found {_mean(of_list['mean_share_found'])}, "
                f"all_found {of_list['all_found']} of {of_list['questions']} "
                f"({_mean(of_list['share_all_found'])})",
            )
    cli.result("retrieval misses", len(numbers["retrieval_misses"]))
    for question in numbers["retrieval_misses"]:
        print(f"  {question}")
    cli.result("questions without gold articles", numbers["questions_without_gold_articles"])
    for key, label in _BREAKDOWN.items():
        cost = breakdowns[key]["cost_usd"]
        cli.result(
            f"cost_usd answering, {label}",
            f"{counted(key)}, total {_cost(cost['total'])}, "
            f"per question {_cost(cost['per_question'])}",
        )
    for key, label in _BREAKDOWN.items():
        latency = breakdowns[key]["latency_seconds"]
        cli.result(
            f"latency_seconds, {label}",
            f"{counted(key)}, median {_latency(latency['median'])}, p95 {_latency(latency['p95'])}",
        )
    if per_question:
        rows = metrics.per_question(questions, entries)
        cli.result("per question", len(rows))
        for row, (_, gold) in zip(rows, questions, strict=True):
            print(
                f"  {row['question_id']}: {row['status']}; "
                f"{_of_a_list(row['generation_list'], gold, 'generation list')}; "
                f"{_of_a_list(row['retrieved_list'], gold, 'retrieved list')}"
            )
    return cli.verdict(name, "done")


def compare(
    first: str, second: str, runs_dir: Path | None = None, sets_dir: Path | None = None
) -> int:
    """The command `run compare`: two runs on one question set, question by question, on
    `all_found` of the generation list."""
    name = "run compare"
    runs, sets = _runs_directory(runs_dir), _sets_directory(sets_dir)

    # Step 1: both runs exist.
    for run in (first, second):
        if not is_valid_run_id(run) or not (runs / run).is_dir():
            cli.reason(RunNotFound(run, runs).reason)
            return cli.verdict(name, "not carried out")

    # Step 2: both records pass their check; the first run is checked first.
    examinations = []
    for run in (first, second):
        examination = examine(run, runs, sets)
        if examination.differences:
            cli.reason(f"the run check failed for {run}")
            return cli.verdict(name, "refused")
        examinations.append(examination)

    # Step 3: both runs are on the same question set, by version and fingerprint.
    one, other = (examination.question_set for examination in examinations)
    if one.version != other.version:
        cli.reason(f"the runs are on different question sets: {one.version} and {other.version}")
        return cli.verdict(name, "refused")
    if one.fingerprint != other.fingerprint:
        cli.reason(
            f"the runs are on different records of the question set {one.version}: "
            f"{one.fingerprint} and {other.fingerprint}"
        )
        return cli.verdict(name, "refused")

    # Step 4: both runs are complete; the first run is looked at first.
    for examination in examinations:
        if examination.incomplete:
            cli.reason(f"{examination.run_id} is {_incomplete(examination)}")
            return cli.verdict(name, "refused")

    # Step 5: the comparison.
    compared = metrics.compare(one.pairs(), examinations[0].entries, examinations[1].entries)
    cli.result("first run", first)
    cli.result("second run", second)
    cli.result("question set", f"{one.version} ({one.role})")
    if one.role == "held-out":
        cli.result("held-out set", "its questions are not used to choose a setting")
    cli.result("outcome", "all_found on the generation list")
    cli.result("compared", compared["compared"])
    for label, key in (("left out", "left_out"), ("gained", "gained"), ("lost", "lost")):
        cli.result(label, len(compared[key]))
        for question in compared[key]:
            print(f"  {question}")
    return cli.verdict(name, "done")
