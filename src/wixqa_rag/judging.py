"""The judging of a run: `judge make` and `judge check` (specs/009-judge-and-calibration:
spec.md, FR-003, FR-007, FR-014 to FR-017, FR-019, FR-026 and FR-027; data-model.md,
"Judging"; contracts/cli.md, "`judge make`" and "`judge check`"; contracts/records.md, "A
judging"; research.md, sections 6, 8, 10 and 11).

`make` works through the 15 steps of data-model.md, and the steps J1 and J2 of issue #38 after
step 6, and ends at the first that does not hold; nothing is written and nothing is called
before all of them hold. J1 and J2 apply to the registry of the study only, as step 11 does: J1
takes only the current baseline of `evals/baseline.json`, unless the owner names another run
with `--other-than-baseline`; J2 refuses a run that already has a complete judging with a judge
config of the same name. Step 14 reads the commit of the
code with Git in the folder of the package, with the environment of the command (so `GIT_DIR`
and `GIT_WORK_TREE` are honoured); step 15 refuses a judging identifier that exists or is left
over, so that no paid call is made for a record that could not be written or moved. It then
judges the items of the calibration set in their order and the questions of the run in the order
of its question set, one request at a time, and compares the budget before each item and each
answered question.
The record is written next to its place, checked, and moved into the run's directory by one
rename. It changes no file of the run and no file of the calibration set.

`make` is the only function of this module that calls the judge; the judge comes in as a
`providers.Judge`, the provider's or the stand-in's, so the two are the same to it. The module
imports neither the store nor the reranker.
"""

import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import time
from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from fractions import Fraction
from pathlib import Path

from wixqa_rag import baselines, calibration, cli, judgeconfig, providers, runs, settings, standin

JUDGINGS = "judgings"
JUDGING_FILE = "judging.json"
ITEMS_FILE = "items.jsonl"
QUESTIONS_FILE = "questions.jsonl"
SUMMARY_FILE = "summary.json"
FILES = (JUDGING_FILE, ITEMS_FILE, QUESTIONS_FILE, SUMMARY_FILE)

MAKE = "judge make"
CHECK = "judge check"

# FR-017: the budget of a judging without `--budget-usd`, and the largest budget of a judging
# (the owner's decision of 2026-11-30, recorded in PROJECT.md).
DEFAULT_BUDGET_USD = Fraction(2)
LARGEST_BUDGET_USD = Fraction(2)

JUDGED = "judged"
NOT_ANSWERED = "not_answered"
NOT_JUDGED = "not_judged"
FAILURES = ("error", "timeout", "call_limit")
ITEM_STATUSES = (JUDGED, *FAILURES, NOT_JUDGED)
QUESTION_STATUSES = (JUDGED, NOT_ANSWERED, *FAILURES, NOT_JUDGED)
CRITERIA = judgeconfig.CRITERIA

_BUDGET = re.compile(r"[0-9]+(\.[0-9]+)?")
_CALIBRATION_LINE = re.compile(r"- Calibration set:")
_CALIBRATION_NAME = re.compile(r"- Calibration set: `([^`]*)`")
_STARTED_AT = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z")
_COMMIT = re.compile(r"[0-9a-f]{40}")
_SHA256 = re.compile(r"[0-9a-f]{64}")
_PROJECT = Path("PROJECT.md")


def money(amount) -> float:
    """A sum of money as a record writes it: the float of the exact amount rounded to 8
    places (contracts/records.md)."""
    return float(round(Fraction(amount), 8))


def usd(amount) -> str:
    """A sum of money as a result line prints it: eight digits after the point."""
    return f"{money(amount):.8f}"


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _code_commit() -> tuple[str | None, bool | None]:
    """The commit of the checkout that holds the code, and whether its working tree differs
    from it; (None, None) when the code is not in a Git checkout (data-model.md, "Step 14: how
    the commit is read"). Git runs in the folder of the package, not in the current directory,
    and with the environment of the command, so it honours `GIT_DIR` and `GIT_WORK_TREE`."""
    folder = Path(__file__).resolve().parent
    try:
        commit = subprocess.run(
            ["git", "rev-parse", "--verify", "HEAD"],
            capture_output=True,
            text=True,
            check=True,
            cwd=folder,
        ).stdout.strip()
        status = subprocess.run(
            ["git", "status", "--porcelain"], capture_output=True, text=True, check=True, cwd=folder
        ).stdout
    except OSError, subprocess.CalledProcessError:
        return None, None
    return commit, status.strip() != ""


def is_the_study_registry(registry: Path) -> bool:
    """Whether a runs directory is the registry of the study, `evals/runs`, under any spelling
    (spec 3's rule)."""
    return Path(registry).resolve() == settings.RUNS_DIR.resolve()


# --- The run and the calibration set -------------------------------------------------------------


@dataclass(frozen=True)
class Run:
    """A run as a judging uses it: its record, its entries by question, and its question
    set."""

    run_id: str
    document: dict
    entries: dict[str, dict]
    # The questions of its set in their order, each with its gold article ids.
    questions: list[tuple[str, tuple[str, ...]]]
    # The number of questions that the run asked.
    asked: int

    @property
    def config(self) -> dict:
        return self.document["config"]

    @property
    def question_set(self) -> dict:
        return self.config["question_set"]

    @property
    def dataset(self) -> dict:
        return self.config["dataset"]

    def answered(self, question_id: str) -> bool:
        entry = self.entries.get(question_id)
        return entry is not None and entry.get("status") == "answered"


def _run_of(examination: runs.RunExamination) -> Run | None:
    """The run of an examination, or None when its record, its entries or its question set
    cannot be read."""
    if (
        examination.run_document is None
        or examination.entries is None
        or examination.question_set is None
        or not isinstance(examination.run_document.get("config"), dict)
    ):
        return None
    entries = {
        entry["question_id"]: entry
        for entry in examination.entries
        if isinstance(entry.get("question_id"), str)
    }
    asked = sum(1 for entry in examination.entries if entry.get("status") != "not_asked")
    return Run(
        run_id=examination.run_id,
        document=examination.run_document,
        entries=entries,
        questions=list(examination.question_set.questions),
        asked=asked,
    )


# --- The budget ----------------------------------------------------------------------------------


class Budget:
    """What a judging spent, exactly, and the counters of its calls (research.md, section 6)."""

    def __init__(self, budget: Fraction, config: judgeconfig.Config) -> None:
        self.budget = budget
        self.config = config
        self.spent = Fraction(0)
        self.calls_at_bound = 0
        self.calls_above_bound = 0
        self.replies_off_price = 0

    def covers(self, bound: Fraction) -> bool:
        return self.spent + bound <= self.budget

    def at_bound(self, bound: Fraction) -> None:
        """A call that ended without token counts."""
        self.spent += bound
        self.calls_at_bound += 1

    def reported(self, tokens: dict, bound: Fraction, reply: providers.JudgeReply) -> None:
        """A call that reported its token counts."""
        cost = judgeconfig.cost([tokens], self.config)
        self.spent += cost
        if cost > bound:
            self.calls_above_bound += 1
        if (
            reply.service_tier != self.config.request["service_tier"]
            or reply.cached_tokens
            or reply.cache_write_tokens
        ):
            self.replies_off_price += 1


# --- One request ---------------------------------------------------------------------------------


@dataclass
class Request:
    """One request of a judging: what is sent, and its bound."""

    unit: str
    criterion: str
    instructions: str
    message: str
    bound: Fraction = Fraction(0)


@dataclass
class Outcome:
    """How a request ended."""

    status: str
    verdict: str | None = None
    reason: str | None = None
    reply: str | None = None
    model_reported: str | None = None
    calls: int = 0
    tokens: list[dict] = field(default_factory=list)
    latency: float = 0.0
    usage: dict | None = None

    def shown(self) -> dict:
        """The verdict object of a question entry."""
        return {
            "verdict": self.verdict,
            "reason": self.reason,
            "reply": self.reply,
            "model_reported": self.model_reported,
            "calls": self.calls,
            "latency_seconds": self.latency,
            "usage": self.usage,
        }


def ask(
    judge: providers.Judge,
    request: Request,
    config: judgeconfig.Config,
    budget: Budget,
    clock=time.monotonic,
    sleep=time.sleep,
) -> Outcome:
    """Send one request until it ends, by research.md, section 8: a temporary failure is tried
    again after the wait while the calls are fewer than `max_calls` and the time of the
    request is not over. Raises `providers.RunFailure` for a failure about the whole judging,
    after the call is counted at its bound."""
    limits = config.limits
    started = clock()
    outcome = Outcome(status="error")

    def left() -> float:
        return started + limits["timeout_seconds"] - clock()

    def ended(status: str) -> Outcome:
        outcome.status = status
        outcome.latency = clock() - started
        if status == "timeout":
            outcome.latency = max(outcome.latency, limits["timeout_seconds"])
        return outcome

    while True:
        time_left = left()
        if time_left <= 0:
            return ended("timeout")
        if outcome.calls >= limits["max_calls"]:
            return ended("call_limit")
        outcome.calls += 1
        try:
            reply = judge.judge(request.instructions, request.message, time_left)
        except providers.RunFailure:
            budget.at_bound(request.bound)
            raise
        except settings.MissingSetting:
            # The key is looked for at step 13; one that is gone ends the command.
            raise
        except providers.TemporaryFailure:
            budget.at_bound(request.bound)
            if left() <= 0:
                return ended("timeout")
            if outcome.calls >= limits["max_calls"]:
                return ended("call_limit")
            sleep(max(0.0, min(limits["retry_wait_seconds"], left())))
            continue
        except Exception:
            budget.at_bound(request.bound)
            return ended("error")
        if left() <= 0:
            # A reply that arrives after the time of the request is not used: the call counts
            # without its token counts.
            budget.at_bound(request.bound)
            return ended("timeout")
        tokens = {
            "model": config.model,
            "input_tokens": reply.input_tokens,
            "output_tokens": reply.output_tokens,
        }
        outcome.tokens.append(tokens)
        budget.reported(tokens, request.bound, reply)
        outcome.reply = reply.text
        outcome.model_reported = reply.model
        outcome.usage = {
            "service_tier": reply.service_tier,
            "cached_tokens": reply.cached_tokens,
            "cache_write_tokens": reply.cache_write_tokens,
            "reasoning_tokens": reply.reasoning_tokens,
        }
        try:
            read = judgeconfig.read_reply(reply.text)
        except judgeconfig.ReplyError:
            return ended("error")
        outcome.verdict, outcome.reason = read.verdict, read.reason
        return ended(JUDGED)


# --- The entries ---------------------------------------------------------------------------------


def item_entry(item: dict, outcome: Outcome | None, config: judgeconfig.Config) -> dict:
    """The entry of an item; `outcome` is None for an item that was not judged."""
    if outcome is None:
        return {
            "item_id": item["id"],
            "status": NOT_JUDGED,
            "answer_sha256": item["answer_sha256"],
            "context_sha256": item["context_sha256"],
            "verdict": None,
            "reason": None,
            "reply": None,
            "model_reported": None,
            "calls": 0,
            "tokens": [],
            "cost_usd": 0.0,
            "latency_seconds": None,
            "usage": None,
        }
    return {
        "item_id": item["id"],
        "status": outcome.status,
        "answer_sha256": item["answer_sha256"],
        "context_sha256": item["context_sha256"],
        "verdict": outcome.verdict,
        "reason": outcome.reason,
        "reply": outcome.reply,
        "model_reported": outcome.model_reported,
        "calls": outcome.calls,
        "tokens": outcome.tokens,
        "cost_usd": money(judgeconfig.cost(outcome.tokens, config)),
        "latency_seconds": outcome.latency,
        "usage": outcome.usage,
    }


def _context_hash(entry: dict) -> str | None:
    context = entry.get("context")
    return _sha256(context) if isinstance(context, str) else None


def question_entry(
    question_id: str,
    run_entry: dict,
    status: str,
    shown: tuple[str, str] | None = None,
    outcomes: dict[str, Outcome | None] | None = None,
    config: judgeconfig.Config | None = None,
) -> dict:
    """The entry of a question of the run's set."""
    entry = {
        "question_id": question_id,
        "status": status,
        "question": None,
        "gold_answer": None,
        "answer_sha256": run_entry.get("answer_sha256"),
        "context_sha256": _context_hash(run_entry),
        "verdicts": None,
        "tokens": [],
        "cost_usd": 0.0,
        "latency_seconds": None,
    }
    if outcomes is None:
        return entry
    tokens = [count for outcome in outcomes.values() if outcome for count in outcome.tokens]
    entry.update(
        question=shown[0],
        gold_answer=shown[1],
        verdicts={
            criterion: None if outcome is None else outcome.shown()
            for criterion, outcome in outcomes.items()
        },
        tokens=tokens,
        cost_usd=money(judgeconfig.cost(tokens, config)),
        latency_seconds=sum(outcome.latency for outcome in outcomes.values() if outcome),
    )
    return entry


def _exact_money(value) -> Fraction:
    return Fraction(str(value))


def summary_of(items: list[dict], questions: list[dict], run: Run, set_items: int) -> dict:
    """`summary.json` as data-model.md, "What J15 recomputes", derives it: the counts of the
    entries as they stand, whether the judging is complete from the entries and the run, and
    the costs per unit over the questions the run asked and the items of the set."""

    def counted(entries: list[dict], statuses: Sequence[str]) -> dict:
        counts = {"total": len(entries)}
        for status in statuses:
            counts[status] = sum(1 for entry in entries if entry.get("status") == status)
        return counts

    judged = {entry.get("question_id") for entry in questions if entry.get("status") == JUDGED}
    answered = [question for question, _ in run.questions if run.answered(question)]
    complete = all(entry.get("status") == JUDGED for entry in items) and all(
        question in judged for question in answered
    )
    answers = sum((_exact_money(entry["cost_usd"]) for entry in questions), Fraction(0))
    of_items = sum((_exact_money(entry["cost_usd"]) for entry in items), Fraction(0))
    return {
        "items": counted(items, ITEM_STATUSES),
        "questions": counted(questions, QUESTION_STATUSES),
        "complete": complete,
        "cost": {
            "answers_total_usd": money(answers),
            "answers_per_question_usd": money(answers / run.asked) if run.asked else 0.0,
            "calibration_total_usd": money(of_items),
            "calibration_per_item_usd": money(of_items / set_items) if set_items else 0.0,
        },
    }


def _canonical(document: dict) -> bytes:
    return (json.dumps(document, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


def _json_lines(entries: list[dict]) -> bytes:
    return "".join(json.dumps(entry, ensure_ascii=False) + "\n" for entry in entries).encode(
        "utf-8"
    )


# --- `judge make` --------------------------------------------------------------------------------


def _stop(reason: str, outcome: str) -> int:
    cli.reason(reason)
    return cli.verdict(MAKE, outcome)


def _other_revision(data: calibration.Data, run_id: str, run: Run) -> str:
    """The reason of step 8 when the dataset copy is at another revision than the run, in
    the words of `calibration build` and `calibration check` (contracts/cli.md), `none` for a
    revision `null`."""
    copy_at, run_at = data.manifest.revision, run.dataset.get("revision")
    return (
        f"the dataset copy {data.directory.as_posix()} is at the revision "
        f"{'none' if copy_at is None else copy_at}, and the run {run_id} was made at the "
        f"revision {'none' if run_at is None else run_at}"
    )


def _project_line(name: str) -> str | None:
    """Step 11: the reason when `PROJECT.md` does not name the calibration set `name` in
    exactly one line `- Calibration set:`, or None."""
    try:
        text = _PROJECT.read_text(encoding="utf-8")
    except OSError, UnicodeDecodeError:
        text = ""
    lines = [line for line in text.split("\n") if _CALIBRATION_LINE.match(line)]
    if not lines:
        return 'PROJECT.md has no line "- Calibration set:"'
    if len(lines) > 1:
        return f'PROJECT.md has {len(lines)} lines "- Calibration set:", not exactly one'
    found = _CALIBRATION_NAME.match(lines[0])
    named = found.group(1) if found else lines[0].removeprefix("- Calibration set:").strip()
    if named != name:
        return (
            f'PROJECT.md names the calibration set {named} in its line "- Calibration set:", '
            f"not {name}"
        )
    return None


def _complete_judging_with(run_dir: Path, config_name: str) -> str | None:
    """Step J2: the identifier of a complete judging of the run whose judge config has the
    name `config_name`, or None. A judging whose `summary.json` or `judging.json` cannot be
    read, or whose `judge_config` is not an object, is not counted as complete with it."""
    for judging_id in judgings_of(run_dir):
        folder = Path(run_dir) / JUDGINGS / judging_id
        try:
            summary = json.loads((folder / SUMMARY_FILE).read_text(encoding="utf-8"))
            document = json.loads((folder / JUDGING_FILE).read_text(encoding="utf-8"))
        except OSError, UnicodeDecodeError, json.JSONDecodeError:
            continue
        if not isinstance(summary, dict) or not isinstance(document, dict):
            continue
        recorded = document.get("judge_config")
        named = recorded.get("name") if isinstance(recorded, dict) else None
        if summary.get("complete") is True and named == config_name:
            return judging_id
    return None


def make(
    run_id: str,
    calibration_set: str,
    judge_config: str,
    name: str,
    budget_usd: str | None = None,
    stand_in: str | None = None,
    calibration_dir: Path | None = None,
    data_dir: Path | None = None,
    sets_dir: Path | None = None,
    runs_dir: Path | None = None,
    other_than_baseline: bool = False,
) -> int:
    """The command `judge make`: prints the lines and the verdict and returns the exit code
    0, 2 or 3. `judge_config` and `stand_in` are the paths as typed; `budget_usd` is the
    budget as typed, or None for 2.00. `other_than_baseline` is the owner's explicit choice to
    judge, in the registry of the study, a run that is not the current baseline (step J1)."""
    started = datetime.now(UTC).replace(microsecond=0)
    registry = settings.RUNS_DIR if runs_dir is None else Path(runs_dir)
    for_the_study = is_the_study_registry(registry)
    calibrations = settings.CALIBRATION_DIR if calibration_dir is None else Path(calibration_dir)

    # Step 1: the name and the budget.
    try:
        judging_id = runs.run_id(started, name)
    except ValueError:
        return _stop(
            f"{name} is not a name of a judging: lower-case letters and digits, words joined "
            "by single hyphens, at most 40 characters",
            "refused",
        )
    if budget_usd is None:
        budget = DEFAULT_BUDGET_USD
    else:
        typed = str(budget_usd)
        budget = Fraction(typed) if _BUDGET.fullmatch(typed) else Fraction(0)
        if budget <= 0:
            return _stop(f"{typed} is not a budget: a number above 0", "refused")
        if budget > LARGEST_BUDGET_USD:
            return _stop(
                "the budget of a judging is at most 2.00 US dollars (PROJECT.md)", "refused"
            )

    # Step 2: stand-ins are never used with the registry of the study.
    if for_the_study and stand_in is not None:
        return _stop(
            f"stand-ins are not used with the registry {settings.RUNS_DIR.as_posix()}", "refused"
        )

    # Step 3: the run exists and passes the run check of spec 2.
    try:
        examination = runs.examine(run_id, registry, sets_dir)
    except runs.RunNotFound as error:
        return _stop(error.reason, "refused")
    run = _run_of(examination)
    if examination.differences or run is None:
        return _stop(
            f"the run {run_id} does not pass the run check (run check: "
            f"{len(examination.differences)} differences)",
            "refused",
        )

    # Step 4: the run is complete.
    if examination.incomplete:
        return _stop(
            f"the run {run_id} is incomplete: {run.asked} of {len(run.questions)} questions "
            "asked; only a complete run is judged",
            "refused",
        )

    # Step 5: the run is on the golden set.
    if run.question_set.get("role") != "golden":
        return _stop(
            f"the run {run_id} is on the held-out set {run.question_set.get('version')}; no "
            "held-out set is judged in this feature",
            "refused",
        )

    # Step 6: the judge config.
    try:
        config = judgeconfig.read(judge_config)
    except judgeconfig.ConfigError as error:
        return _stop(error.reason, "refused")

    # Step J1 (issue #38): the registry of the study judges the current baseline of
    # evals/baseline.json, unless the owner names another run with --other-than-baseline.
    if for_the_study:
        try:
            current = baselines.load().current.run
        except baselines.BaselineFileError as error:
            return _stop(f"{baselines.BASELINE_FILE.as_posix()}: {error}", "not carried out")
        if run_id != current and not other_than_baseline:
            return _stop(
                f"the run {run_id} is not the current baseline {current} of "
                f"{baselines.BASELINE_FILE.as_posix()}; a judging of another run needs "
                "--other-than-baseline",
                "refused",
            )

    # Step J2 (issue #38): the registry of the study does not judge a run again with a judge
    # config of the same name once a complete judging of it exists.
    if for_the_study:
        judged = _complete_judging_with(registry / run_id, config.name)
        if judged is not None:
            return _stop(
                f"the run {run_id} already has a complete judging {judged} with the judge "
                f"config {config.name}",
                "refused",
            )

    # Between steps 6 and 7: the stand-in directory, read as spec 3 reads its stand-ins.
    judge_file = None
    if stand_in is not None:
        try:
            judge_file = standin.read_judge(stand_in)
        except standin.StandInError as error:
            return _stop(
                f"the stand-in directory {stand_in} cannot be read: {error}", "not carried out"
            )

    # Step 7: the judge model is not the generation model of the run.
    generation = (run.config.get("models") or {}).get("generation")
    if config.model == generation:
        return _stop(
            f"the judge model {config.model} is the generation model of the run {run_id}",
            "refused",
        )

    # Step 8: the dataset copy, at the run's revision.
    try:
        data = calibration.read_data(data_dir)
    except calibration.NotCarriedOut as error:
        return _stop(error.reason, "not carried out")
    if data.manifest.revision != run.dataset.get("revision"):
        return _stop(_other_revision(data, run_id, run), "not carried out")

    # Step 9: the calibration set exists and passes its check.
    try:
        checked = calibration.examine(calibration_set, calibrations, data, sets_dir)
    except calibration.NotCarriedOut as error:
        return _stop(error.reason, "refused")
    if checked.differences or checked.made is None:
        return _stop(
            f"the calibration set {calibration_set} in {calibrations.as_posix()} did not pass "
            f"its check (calibration check: {len(checked.differences)} differences)",
            "refused",
        )
    record = checked.record.document

    # Step 10: the calibration set was made from the run's question set.
    made_from = record["question_set"]
    if made_from.get("version") != run.question_set.get("version"):
        return _stop(
            f"the calibration set {calibration_set} was made from the question set "
            f"{made_from.get('version')}, and the run is on {run.question_set.get('version')}",
            "refused",
        )
    if made_from.get("fingerprint") != run.question_set.get("fingerprint"):
        return _stop(
            f"the calibration set {calibration_set} was made from another record of the "
            f"question set {made_from.get('version')} than the run",
            "refused",
        )

    # Step 11: the registry of the study takes the calibration set that PROJECT.md names.
    if for_the_study:
        refusal = _project_line(calibration_set)
        if refusal is not None:
            return _stop(refusal, "refused")

    # Step 12: every request can be made.
    made = checked.made
    # Only the items of the criteria that the judge config judges (specs/022-judge-correct-
    # j-vs-k20, FR-004).
    criteria = config.criteria
    items = [item for item in record["items"] if item["criterion"] in criteria]
    requests: dict[str, Request] = {}
    for item in items:
        answer, context = made.texts[item["id"]]
        question, gold = made.shown[item["question_id"]]
        criterion = item["criterion"]
        reference = gold if criterion == "correct" else context
        requests[item["id"]] = Request(
            unit=item["id"],
            criterion=criterion,
            instructions=config.rubric(criterion),
            message=judgeconfig.message(criterion, question, reference, answer),
        )
    answered = [question for question, _ in run.questions if run.answered(question)]
    shown: dict[str, tuple[str, str]] = {}
    for question_id in answered:
        entry = run.entries[question_id]
        if question_id not in data.questions:
            return _stop(
                f"the question {question_id} of the run is not in the dataset copy",
                "not carried out",
            )
        if not isinstance(entry.get("context"), str) or not isinstance(entry.get("answer"), str):
            return _stop(
                f"the entry of {question_id} in the run has no context or no answer",
                "not carried out",
            )
        shown[question_id] = (data.question(question_id), data.gold_answer(question_id))
        for criterion in criteria:
            reference = shown[question_id][1] if criterion == "correct" else entry["context"]
            requests[f"{question_id}/{criterion}"] = Request(
                unit=question_id,
                criterion=criterion,
                instructions=config.rubric(criterion),
                message=judgeconfig.message(
                    criterion, shown[question_id][0], reference, entry["answer"]
                ),
            )
    for request in requests.values():
        limit = judgeconfig.input_limit(request.instructions, request.message)
        if limit > judgeconfig.LONGEST_INPUT:
            return _stop(
                f"the request of {request.unit} under {request.criterion} has an input limit of "
                f"{limit} tokens, above {judgeconfig.LONGEST_INPUT:,}",
                "not carried out",
            )
        request.bound = judgeconfig.request_bound(limit, config)

    # Step 13: without stand-ins, the provider key is set. Its value is never printed.
    if judge_file is None and not os.environ.get("OPENAI_API_KEY", ""):
        return _stop(str(settings.MissingSetting("OPENAI_API_KEY")), "not carried out")

    # Step 14: the commit of the code can be read; for the registry of the study, the code does
    # not differ from that commit.
    commit, uncommitted_changes = _code_commit()
    if commit is None:
        return _stop("the commit of the code cannot be read", "not carried out")
    if for_the_study and uncommitted_changes:
        return _stop(f"the code differs from its commit {commit}", "refused")

    # Step 15: no judging of this identifier exists or is left over.
    run_dir = registry / run_id
    for parent in (
        run_dir / JUDGINGS,
        run_dir / f"{JUDGINGS}.writing",
        settings.REJECTED_JUDGINGS_DIR / run_id,
    ):
        if os.path.lexists(parent / judging_id):
            return _stop(f"the judging {judging_id} exists in {parent.as_posix()}", "refused")

    # The judge.
    if judge_file is None:
        judge = providers.OpenAIJudge(
            config.model,
            config.request["reasoning_effort"],
            config.request["max_output_tokens"],
            config.request["service_tier"],
        )
    else:
        log = settings.STAND_IN_REQUESTS_DIR / f"{judging_id}.jsonl"
        judge = judge_file.judge(config.request["service_tier"], log)

    # The bounds.
    max_calls = config.limits["max_calls"]
    item_bound = {item["id"]: max_calls * requests[item["id"]].bound for item in items}
    answer_bound = {
        question: max_calls
        * sum(requests[f"{question}/{criterion}"].bound for criterion in criteria)
        for question in answered
    }
    largest = max((request.bound for request in requests.values()), default=Fraction(0))
    bound_of_the_judging = sum(item_bound.values(), Fraction(0)) + sum(
        answer_bound.values(), Fraction(0)
    )

    cli.result("judging", judging_id)
    cli.result("run", run_id)
    cli.result(
        "question set", f"{run.question_set.get('version')} ({run.question_set.get('role')})"
    )
    cli.result("calibration set", calibration_set)
    cli.result("judge config", config.name)
    cli.result("judge model", config.model)
    if stand_in is not None:
        cli.result("stand-ins", stand_in)
    cli.result("items", len(items))
    cli.result("questions", len(run.questions))
    cli.result("answered questions", len(answered))
    cli.result("largest bound of a request", usd(largest))
    cli.result("bound of the judging", usd(bound_of_the_judging))

    # The items, then the questions; the budget before each item and each answered question.
    spent = Budget(budget, config)
    total = len(items) + len(run.questions)
    number = 0
    stopped_before: tuple[str, str, Fraction] | None = None
    item_entries: list[dict] = []
    question_entries: list[dict] = []

    def progress(unit: str, status: str) -> None:
        nonlocal number
        number += 1
        cli.progress(f"{number} of {total}: {unit} {status}")

    try:
        for item in items:
            outcome = None
            if stopped_before is None and not spent.covers(item_bound[item["id"]]):
                stopped_before = (item["id"], "item", item_bound[item["id"]])
            if stopped_before is None:
                outcome = ask(judge, requests[item["id"]], config, spent)
            item_entries.append(item_entry(item, outcome, config))
            progress(item["id"], item_entries[-1]["status"])
        for question_id, _ in run.questions:
            run_entry = run.entries.get(question_id, {})
            if not run.answered(question_id):
                question_entries.append(question_entry(question_id, run_entry, NOT_ANSWERED))
            else:
                if stopped_before is None and not spent.covers(answer_bound[question_id]):
                    stopped_before = (question_id, "answer", answer_bound[question_id])
                if stopped_before is not None:
                    question_entries.append(question_entry(question_id, run_entry, NOT_JUDGED))
                else:
                    outcomes: dict[str, Outcome | None] = dict.fromkeys(criteria)
                    status = JUDGED
                    for criterion in criteria:
                        outcome = ask(judge, requests[f"{question_id}/{criterion}"], config, spent)
                        outcomes[criterion] = outcome
                        if outcome.status != JUDGED:
                            status = outcome.status
                            break
                    question_entries.append(
                        question_entry(
                            question_id, run_entry, status, shown[question_id], outcomes, config
                        )
                    )
            progress(question_id, question_entries[-1]["status"])
    except providers.RunFailure as failure:
        # A failure about the whole judging: no record.
        cli.result("spent_usd", usd(spent.spent))
        return _stop(failure.reason, "not carried out")

    # The record, written next to its place, checked, and moved into the run's directory. The
    # commit is the one read at step 14.
    document = {
        "judging_id": judging_id,
        "run_id": run_id,
        "started_at": started.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "commit": commit,
        "uncommitted_changes": uncommitted_changes,
        "stand_ins": stand_in is not None,
        "calibration_set": {"name": calibration_set, "fingerprint": checked.record.fingerprint},
        "question_set": {
            "version": run.question_set.get("version"),
            "role": run.question_set.get("role"),
            "fingerprint": run.question_set.get("fingerprint"),
        },
        "dataset": {"name": run.dataset.get("name"), "revision": run.dataset.get("revision")},
        "judge_config_file": judge_config,
        "judge_config": config.document,
        "budget_usd": money(budget),
        "spent_usd": money(spent.spent),
        "bound_of_the_judging_usd": money(bound_of_the_judging),
        "calls_at_bound": spent.calls_at_bound,
        "calls_above_bound": spent.calls_above_bound,
        "replies_off_price": spent.replies_off_price,
    }
    summary = summary_of(item_entries, question_entries, run, len(items))
    writing = run_dir / f"{JUDGINGS}.writing"
    written = writing / judging_id
    written.mkdir(parents=True)
    (written / JUDGING_FILE).write_bytes(_canonical(document))
    (written / ITEMS_FILE).write_bytes(_json_lines(item_entries))
    (written / QUESTIONS_FILE).write_bytes(_json_lines(question_entries))
    (written / SUMMARY_FILE).write_bytes(_canonical(summary))
    differences = examine_judging(written, run, checked.record, data)

    items_counts, questions_counts = summary["items"], summary["questions"]
    for status in (JUDGED, *FAILURES, NOT_JUDGED):
        cli.result(f"items {status}", items_counts[status])
    cli.result("questions judged", questions_counts[JUDGED])
    cli.result("not_answered", questions_counts[NOT_ANSWERED])
    for status in FAILURES:
        cli.result(f"questions {status}", questions_counts[status])
    cli.result("not_judged", questions_counts[NOT_JUDGED])
    cli.result("judging complete", "yes" if summary["complete"] else "no")
    cli.result("calls counted at their bound", spent.calls_at_bound)
    cli.result("calls above their bound", spent.calls_above_bound)
    cli.result("replies off price", spent.replies_off_price)
    cost = summary["cost"]
    cli.result(
        "cost of judging the answers",
        f"{usd(cost['answers_total_usd'])} total, {usd(cost['answers_per_question_usd'])} per "
        "question",
    )
    cli.result(
        "cost of judging the calibration set",
        f"{usd(cost['calibration_total_usd'])} total, {usd(cost['calibration_per_item_usd'])} "
        "per item",
    )
    cli.result("budget_usd", usd(budget))
    cli.result("spent_usd", usd(spent.spent))

    if differences:
        rejected = settings.REJECTED_JUDGINGS_DIR / run_id / judging_id
        rejected.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(written), str(rejected))
        _remove_if_empty(writing)
        cli.result("record check", "failed")
        for text in differences:
            cli.difference(text)
        return _stop(
            f"the record did not pass the judging check; it is kept in {rejected.as_posix()}",
            "not carried out",
        )

    judgings = run_dir / JUDGINGS
    judgings.mkdir(exist_ok=True)
    os.rename(written, judgings / judging_id)
    _remove_if_empty(writing)
    cli.result("record", (judgings / judging_id).as_posix())
    cli.result("record check", "passed")
    if stopped_before is not None:
        unit, kind, bound = stopped_before
        cli.reason(
            f"the judging stopped at its budget of {usd(budget)} before {unit}: "
            f"{usd(spent.spent)} spent, and this {kind} can cost {usd(bound)}"
        )
        return cli.verdict(MAKE, "stopped")
    return cli.verdict(MAKE, "done")


def _remove_if_empty(directory: Path) -> None:
    try:
        directory.rmdir()
    except OSError:
        pass


# --- Reading and checking a judging --------------------------------------------------------------


@dataclass
class Judging:
    """The four files of a judging as read; each None when it could not be read."""

    judging_id: str
    document: dict | None
    items: list[dict] | None
    questions: list[dict] | None
    summary: dict | None


def _parse(text: str) -> object:
    return json.loads(text, parse_constant=_not_finite)


def _not_finite(text: str):
    raise ValueError(f"{text} is not a JSON number")


def _read_document(file: Path, differences: list[str]) -> dict | None:
    if not file.is_file():
        differences.append(f"{file.name} is missing")
        return None
    try:
        document = _parse(file.read_bytes().decode("utf-8"))
    except UnicodeDecodeError, ValueError:
        differences.append(f"{file.name} is not UTF-8 JSON")
        return None
    if not isinstance(document, dict):
        differences.append(f"{file.name} is not a JSON object")
        return None
    return document


def _read_lines(file: Path, differences: list[str]) -> list[dict] | None:
    if not file.is_file():
        differences.append(f"{file.name} is missing")
        return None
    try:
        text = file.read_bytes().decode("utf-8")
    except UnicodeDecodeError:
        differences.append(f"{file.name} is not UTF-8")
        return None
    entries, whole = [], True
    for number, line in enumerate(text.split("\n"), start=1):
        if not line.strip():
            continue
        try:
            entry = _parse(line)
        except ValueError:
            entry = None
        if not isinstance(entry, dict):
            differences.append(f"{file.name} line {number} is not a JSON object")
            whole = False
        else:
            entries.append(entry)
    return entries if whole else None


def read(directory: Path) -> tuple[Judging, list[str]]:
    """Read the four files of a judging directory, with the differences of J1 that reading
    finds."""
    directory = Path(directory)
    differences: list[str] = []
    judging = Judging(
        judging_id=directory.name,
        document=_read_document(directory / JUDGING_FILE, differences),
        items=_read_lines(directory / ITEMS_FILE, differences),
        questions=_read_lines(directory / QUESTIONS_FILE, differences),
        summary=_read_document(directory / SUMMARY_FILE, differences),
    )
    return judging, differences


# The type of each field (J1). A type is a tuple of the allowed kinds of value.
_TEXT, _NULL, _WHOLE, _NUMBER, _BOOL, _OBJECT, _LIST = (
    "text",
    "null",
    "whole number",
    "number",
    "true or false",
    "object",
    "list",
)


def _kind_holds(value: object, kind: str) -> bool:
    if kind == _TEXT:
        return isinstance(value, str)
    if kind == _NULL:
        return value is None
    if kind == _WHOLE:
        return isinstance(value, int) and not isinstance(value, bool) and value >= 0
    if kind == _NUMBER:
        return (
            isinstance(value, (int, float))
            and not isinstance(value, bool)
            and math.isfinite(value)
            and value >= 0
        )
    if kind == _BOOL:
        return isinstance(value, bool)
    if kind == _OBJECT:
        return isinstance(value, dict)
    return isinstance(value, list)


_JUDGING_FIELDS = {
    "judging_id": (_TEXT,),
    "run_id": (_TEXT,),
    "started_at": (_TEXT,),
    "commit": (_TEXT, _NULL),
    "uncommitted_changes": (_BOOL, _NULL),
    "stand_ins": (_BOOL,),
    "calibration_set": (_OBJECT,),
    "question_set": (_OBJECT,),
    "dataset": (_OBJECT,),
    "judge_config_file": (_TEXT,),
    "judge_config": (_OBJECT,),
    "budget_usd": (_NUMBER,),
    "spent_usd": (_NUMBER,),
    "bound_of_the_judging_usd": (_NUMBER,),
    "calls_at_bound": (_WHOLE,),
    "calls_above_bound": (_WHOLE,),
    "replies_off_price": (_WHOLE,),
}
_ITEM_FIELDS = {
    "item_id": (_TEXT,),
    "status": (_TEXT,),
    "answer_sha256": (_TEXT,),
    "context_sha256": (_TEXT, _NULL),
    "verdict": (_TEXT, _NULL),
    "reason": (_TEXT, _NULL),
    "reply": (_TEXT, _NULL),
    "model_reported": (_TEXT, _NULL),
    "calls": (_WHOLE,),
    "tokens": (_LIST,),
    "cost_usd": (_NUMBER,),
    "latency_seconds": (_NUMBER, _NULL),
    "usage": (_OBJECT, _NULL),
}
_QUESTION_FIELDS = {
    "question_id": (_TEXT,),
    "status": (_TEXT,),
    "question": (_TEXT, _NULL),
    "gold_answer": (_TEXT, _NULL),
    "answer_sha256": (_TEXT, _NULL),
    "context_sha256": (_TEXT, _NULL),
    "verdicts": (_OBJECT, _NULL),
    "tokens": (_LIST,),
    "cost_usd": (_NUMBER,),
    "latency_seconds": (_NUMBER, _NULL),
}
_VERDICT_FIELDS = {
    "verdict": (_TEXT, _NULL),
    "reason": (_TEXT, _NULL),
    "reply": (_TEXT, _NULL),
    "model_reported": (_TEXT, _NULL),
    "calls": (_WHOLE,),
    "latency_seconds": (_NUMBER, _NULL),
    "usage": (_OBJECT, _NULL),
}
_USAGE_FIELDS = {
    "service_tier": (_TEXT, _NULL),
    "cached_tokens": (_WHOLE,),
    "cache_write_tokens": (_WHOLE,),
    "reasoning_tokens": (_WHOLE,),
}
_TOKENS_FIELDS = {"model": (_TEXT,), "input_tokens": (_WHOLE,), "output_tokens": (_WHOLE,)}


def _fields(where: str, document: object, fields: dict) -> list[str]:
    """J1: the fields of an object, each present with a value of its type, and no other."""
    if not isinstance(document, dict):
        return [f"{where} is not an object"]
    found = []
    for name, kinds in fields.items():
        if name not in document:
            found.append(f"{where} lacks the field {name}")
        elif not any(_kind_holds(document[name], kind) for kind in kinds):
            found.append(f"{where} has a {name} that is not {' or '.join(kinds)}")
    found.extend(
        f"{where} has the field {name}, which is not a field of it"
        for name in document
        if name not in fields
    )
    return found


def _fields_of_tokens(where: str, tokens: object) -> list[str]:
    if not isinstance(tokens, list):
        return []
    found = []
    for count in tokens:
        found.extend(_fields(f"{where}: a tokens entry", count, _TOKENS_FIELDS))
    return found


def _fields_of_judging(judging: Judging, criteria: tuple[str, ...] = CRITERIA) -> list[str]:
    """J1 for the fields of the four files; `criteria` are those of the recorded judge config
    (specs/022-judge-correct-j-vs-k20, FR-006)."""
    found = []
    document = judging.document
    if document is not None:
        found.extend(_fields(JUDGING_FILE, document, _JUDGING_FIELDS))
        if isinstance(document.get("started_at"), str) and not _STARTED_AT.fullmatch(
            document["started_at"]
        ):
            found.append(f"{JUDGING_FILE} has a started_at that is not a time in UTC")
        if isinstance(document.get("commit"), str) and not _COMMIT.fullmatch(document["commit"]):
            found.append(f"{JUDGING_FILE} has a commit that is not a full commit hash")
        if isinstance(document.get("calibration_set"), dict):
            found.extend(
                _fields(
                    f"{JUDGING_FILE}: calibration_set",
                    document["calibration_set"],
                    {"name": (_TEXT,), "fingerprint": (_TEXT,)},
                )
            )
        if document.get("judging_id") != judging.judging_id:
            found.append(
                f"the directory {judging.judging_id} is not named as its judging_id "
                f"{document.get('judging_id')}"
            )
    for entry in judging.items or []:
        where = f"{ITEMS_FILE}: {entry.get('item_id')}"
        found.extend(_fields(where, entry, _ITEM_FIELDS))
        found.extend(_fields_of_tokens(where, entry.get("tokens")))
        if isinstance(entry.get("usage"), dict):
            found.extend(_fields(f"{where}: usage", entry["usage"], _USAGE_FIELDS))
        if entry.get("status") not in ITEM_STATUSES:
            found.append(f"{where} has a status that is not a judging status of an item")
    for entry in judging.questions or []:
        where = f"{QUESTIONS_FILE}: {entry.get('question_id')}"
        found.extend(_fields(where, entry, _QUESTION_FIELDS))
        found.extend(_fields_of_tokens(where, entry.get("tokens")))
        if entry.get("status") not in QUESTION_STATUSES:
            found.append(f"{where} has a status that is not a judging status of a question")
        verdicts = entry.get("verdicts")
        if isinstance(verdicts, dict):
            found.extend(
                _fields(
                    f"{where}: verdicts",
                    verdicts,
                    {criterion: (_OBJECT, _NULL) for criterion in criteria},
                )
            )
            for criterion in criteria:
                shown = verdicts.get(criterion)
                if isinstance(shown, dict):
                    found.extend(_fields(f"{where}: {criterion}", shown, _VERDICT_FIELDS))
                    if isinstance(shown.get("usage"), dict):
                        found.extend(
                            _fields(f"{where}: {criterion}: usage", shown["usage"], _USAGE_FIELDS)
                        )
    if judging.summary is not None:
        summary = judging.summary
        if not isinstance(summary.get("complete"), bool) and "complete" in summary:
            found.append(f"{SUMMARY_FILE} has a complete that is not true or false")
    return found


def _order(expected: list[str], found: list[str], kind: str, missing_reason) -> list[str]:
    """J5 and J7: one line for each missing, extra, repeated or misplaced entry."""
    lines = []
    wanted = set(expected)
    seen: set[str] = set()
    for unit in found:
        if unit not in wanted:
            lines.append(f"{unit}: the {kind} has an entry and is not in the {_OF[kind]}")
        elif unit in seen:
            lines.append(f"{unit}: the {kind} has more than one entry")
        seen.add(unit)
    lines.extend(missing_reason(unit) for unit in expected if unit not in seen)
    present = [unit for unit in dict.fromkeys(found) if unit in wanted]
    in_order = [unit for unit in expected if unit in set(present)]
    lines.extend(
        f"{unit}: the entry of the {kind} is not in the order of the {_OF[kind]}"
        for unit, place in zip(present, in_order, strict=True)
        if unit != place
    )
    return lines


_OF = {"item": "calibration set", "question": "run's question set"}


def _verdict_lines(unit: str, shown: dict) -> list[str]:
    """J11 for one verdict object or item entry that holds a verdict."""
    verdict, reason, reply = shown.get("verdict"), shown.get("reason"), shown.get("reply")
    try:
        read_ = judgeconfig.read_reply(reply)
    except judgeconfig.ReplyError:
        return [f"{unit}: the verdict is not what its reply reads to"]
    if (verdict, reason) != (read_.verdict, read_.reason):
        return [f"{unit}: the verdict is not what its reply reads to"]
    return []


def examine_judging(
    directory: Path,
    run: Run,
    record: calibration.Record | None,
    data: calibration.Data,
    calibration_dir: Path | None = None,
) -> list[str]:
    """The check of one judging (data-model.md, J1 to J15), without printing: every
    difference, without the judging in front. `record` is the calibration set the judging
    names when the caller has read it; without it, it is read from `calibration_dir`."""
    judging, differences = read(directory)
    recorded = (judging.document or {}).get("judge_config")
    criteria = judgeconfig.criteria_of(recorded) if isinstance(recorded, dict) else ()
    criteria = criteria or CRITERIA
    differences.extend(_fields_of_judging(judging, criteria))
    document, items, questions, summary = (
        judging.document,
        judging.items,
        judging.questions,
        judging.summary,
    )

    # J2: the run.
    if document is not None and document.get("run_id") != run.run_id:
        differences.append(
            f"run_id is {document.get('run_id')}, and the judging lies in the run {run.run_id}"
        )

    # J3: the judge config as recorded.
    config = None
    if document is not None and isinstance(document.get("judge_config"), dict):
        file = document.get("judge_config_file")
        file = file if isinstance(file, str) else f"{document['judge_config'].get('name')}.json"
        reason = judgeconfig.why_not(document["judge_config"], file)
        if reason is not None:
            differences.append(f"judge_config breaks a rule: {reason}")
        else:
            config = judgeconfig.Config(file=file, document=document["judge_config"])

    # J4: the calibration set.
    set_items: list[dict] | None = None
    named = (document or {}).get("calibration_set")
    if isinstance(named, dict) and isinstance(named.get("name"), str):
        found = record if record is not None and record.name == named["name"] else None
        if found is None:
            try:
                found = calibration.read(named["name"], calibration_dir)
            except calibration.NotCarriedOut as error:
                differences.append(f"the calibration set cannot be read: {error.reason}")
        if found is not None:
            if found.fingerprint != named.get("fingerprint"):
                differences.append(
                    f"the calibration set {named['name']} has the fingerprint "
                    f"{found.fingerprint}, and the judging records {named.get('fingerprint')}"
                )
            made_from = found.document.get("question_set") or {}
            revision = (found.document.get("dataset") or {}).get("revision")
            if (
                made_from.get("version") != run.question_set.get("version")
                or made_from.get("fingerprint") != run.question_set.get("fingerprint")
                or revision != run.dataset.get("revision")
            ):
                differences.append(
                    f"the calibration set {named['name']} was not made from the run's question "
                    "set and revision"
                )
            set_items = [
                item for item in found.document["items"] if item.get("criterion") in criteria
            ]

    # J5 and J6: the items.
    if items is not None and set_items is not None:
        by_id = {item.get("id"): item for item in set_items}
        differences.extend(
            _order(
                [item.get("id") for item in set_items],
                [entry.get("item_id") for entry in items],
                "item",
                lambda unit: f"{unit}: the item has no entry",
            )
        )
        for entry in items:
            item = by_id.get(entry.get("item_id"))
            if item is None:
                continue
            for name in ("answer_sha256", "context_sha256"):
                if entry.get(name) != item.get(name):
                    differences.append(
                        f"{entry['item_id']}: {name} differs from the calibration set's"
                    )

    # J7 to J10: the questions.
    if questions is not None:
        differences.extend(
            _order(
                [question for question, _ in run.questions],
                [entry.get("question_id") for entry in questions],
                "question",
                lambda unit: (
                    f"{unit}: the question is answered in the run and has no entry"
                    if run.answered(unit)
                    else f"{unit}: the question has no entry"
                ),
            )
        )
        for entry in questions:
            question_id = entry.get("question_id")
            run_entry = run.entries.get(question_id)
            if run_entry is None:
                continue
            status = entry.get("status")
            if run.answered(question_id) and status == NOT_ANSWERED:
                differences.append(
                    f"{question_id}: the question is answered in the run, and its entry is "
                    "not_answered"
                )
            elif not run.answered(question_id) and status != NOT_ANSWERED:
                differences.append(
                    f"{question_id}: the question is {run_entry.get('status')} in the run, and "
                    f"its entry is {status}"
                )
            if entry.get("answer_sha256") != run_entry.get("answer_sha256"):
                differences.append(f"{question_id}: answer_sha256 differs from the run's entry")
            if entry.get("context_sha256") != _context_hash(run_entry):
                differences.append(
                    f"{question_id}: context_sha256 is not the hash of the run entry's context"
                )
            sent = status in (JUDGED, *FAILURES)
            for name, text in (
                ("question", data.questions.get(question_id, {}).get("question")),
                ("gold_answer", data.questions.get(question_id, {}).get("answer")),
            ):
                if sent and entry.get(name) != text:
                    differences.append(f"{question_id}: {name} is not the text of the dataset copy")
                elif not sent and entry.get(name) is not None:
                    differences.append(f"{question_id}: {name} is shown, and it was not judged")

    # J11: the verdicts.
    for entry in items or []:
        unit = entry.get("item_id")
        if entry.get("status") == JUDGED:
            if entry.get("verdict") is None:
                differences.append(f"{unit}: the entry is judged and has no verdict")
            else:
                differences.extend(_verdict_lines(unit, entry))
        elif entry.get("verdict") is not None or entry.get("reason") is not None:
            differences.append(f"{unit}: the entry is {entry.get('status')} and has a verdict")
    for entry in questions or []:
        unit = entry.get("question_id")
        status, verdicts = entry.get("status"), entry.get("verdicts")
        if status in (NOT_ANSWERED, NOT_JUDGED):
            if verdicts is not None:
                differences.append(f"{unit}: the entry is {status} and has a verdict")
            continue
        verdicts = verdicts if isinstance(verdicts, dict) else {}
        for criterion in criteria:
            shown = verdicts.get(criterion)
            if status == JUDGED and (not isinstance(shown, dict) or shown.get("verdict") is None):
                differences.append(f"{unit}: the entry is judged and has no verdict of {criterion}")
            elif isinstance(shown, dict) and shown.get("verdict") is not None:
                differences.extend(_verdict_lines(f"{unit}: {criterion}", shown))

    # J12: the costs.
    if config is not None:
        for entries, key in ((items or [], "item_id"), (questions or [], "question_id")):
            for entry in entries:
                tokens = entry.get("tokens")
                if not isinstance(tokens, list) or not all(
                    isinstance(count, dict)
                    and isinstance(count.get("model"), str)
                    and _kind_holds(count.get("input_tokens"), _WHOLE)
                    and _kind_holds(count.get("output_tokens"), _WHOLE)
                    for count in tokens
                ):
                    continue
                try:
                    given = money(judgeconfig.cost(tokens, config))
                except ValueError as error:
                    differences.append(f"{entry.get(key)}: {error}")
                    continue
                if entry.get("cost_usd") != given:
                    stated = entry.get("cost_usd")
                    stated = f"{stated:.8f}" if _kind_holds(stated, _NUMBER) else str(stated)
                    differences.append(
                        f"{entry.get(key)}: cost_usd is {stated}, and its tokens and prices give "
                        f"{given:.8f}"
                    )

    # J13: no entry that called stands after one that was not judged.
    order = [(entry.get("item_id"), entry.get("status")) for entry in items or []] + [
        (entry.get("question_id"), entry.get("status")) for entry in questions or []
    ]
    after_stop = False
    for unit, status in order:
        if status == NOT_JUDGED:
            after_stop = True
        elif after_stop and status in (JUDGED, *FAILURES):
            differences.append(
                f"{unit}: the entry is {status} and stands after one that is not_judged"
            )

    # J14: what was spent.
    costs_ok = all(
        _kind_holds(entry.get("cost_usd"), _NUMBER) for entry in (items or []) + (questions or [])
    )
    if (
        document is not None
        and items is not None
        and questions is not None
        and costs_ok
        and _kind_holds(document.get("spent_usd"), _NUMBER)
        and _kind_holds(document.get("budget_usd"), _NUMBER)
    ):
        entries = items + questions
        costs = sum((_exact_money(entry["cost_usd"]) for entry in entries), Fraction(0))
        # Each recorded amount is rounded to 8 places.
        rounding = Fraction(len(entries) + 1, 2 * 10**8)
        spent = _exact_money(document["spent_usd"])
        if spent < costs - rounding:
            differences.append(
                f"spent_usd is {usd(spent)}, below the sum of the costs of the entries, "
                f"{usd(costs)}"
            )
        if spent > _exact_money(document["budget_usd"]):
            differences.append(
                f"spent_usd is {usd(spent)}, above budget_usd "
                f"{usd(_exact_money(document['budget_usd']))}"
            )

    # J15: the summary.
    if summary is not None and items is not None and questions is not None and costs_ok:
        set_size = len(set_items) if set_items is not None else len(items)
        derived = summary_of(items, questions, run, set_size)
        if summary != derived:
            fields = [name for name in derived if summary.get(name) != derived[name]]
            fields += [name for name in summary if name not in derived]
            differences.append(
                f"summary.json differs from what the entries and the run give: {', '.join(fields)}"
            )
    return differences


def judgings_of(run_dir: Path) -> list[str]:
    """The judgings of a run: the names of the directories of its folder `judgings`."""
    folder = Path(run_dir) / JUDGINGS
    if not folder.is_dir():
        return []
    return sorted(entry.name for entry in folder.iterdir() if entry.is_dir())


@dataclass(frozen=True)
class Context:
    """What the check and the report of a judging need besides the judging."""

    run: Run
    data: calibration.Data
    calibration_dir: Path
    registry: Path


def context_of(
    run_id: str,
    calibration_dir: Path | None,
    data_dir: Path | None,
    sets_dir: Path | None,
    runs_dir: Path | None,
) -> Context:
    """The run, the dataset copy and the places of a check or a report. Raises
    `calibration.NotCarriedOut`."""
    registry = settings.RUNS_DIR if runs_dir is None else Path(runs_dir)
    try:
        examination = runs.examine(run_id, registry, sets_dir)
    except runs.RunNotFound as error:
        raise calibration.NotCarriedOut(error.reason) from None
    run = _run_of(examination)
    if run is None:
        raise calibration.NotCarriedOut(
            f"the record of the run {run_id} or its question set cannot be read"
        )
    data = calibration.read_data(data_dir)
    if data.manifest.revision != run.dataset.get("revision"):
        raise calibration.NotCarriedOut(_other_revision(data, run_id, run))
    calibrations = settings.CALIBRATION_DIR if calibration_dir is None else Path(calibration_dir)
    return Context(run=run, data=data, calibration_dir=calibrations, registry=registry)


def check(
    run_id: str,
    judging: str | None = None,
    calibration_dir: Path | None = None,
    data_dir: Path | None = None,
    sets_dir: Path | None = None,
    runs_dir: Path | None = None,
) -> int:
    """The command `judge check`: every judging of a run, or the one named."""
    try:
        context = context_of(run_id, calibration_dir, data_dir, sets_dir, runs_dir)
    except calibration.NotCarriedOut as error:
        cli.reason(error.reason)
        return cli.verdict(CHECK, "not carried out")
    run_dir = context.registry / run_id
    if judging is None:
        names = judgings_of(run_dir)
    elif (run_dir / JUDGINGS / judging).is_dir():
        names = [judging]
    else:
        cli.reason(f"the judging {judging} does not exist in the run {run_id}")
        return cli.verdict(CHECK, "not carried out")
    cli.result("run", run_id)
    cli.result("judgings", len(names))
    failed = False
    for name in names:
        directory = run_dir / JUDGINGS / name
        differences = examine_judging(
            directory, context.run, None, context.data, context.calibration_dir
        )
        if differences:
            failed = True
            for text in differences:
                cli.difference(f"{name}: {text}")
        else:
            summary = json.loads((directory / SUMMARY_FILE).read_text(encoding="utf-8"))
            cli.result(f"judging {name}", "complete" if summary["complete"] else "incomplete")
    return cli.verdict(CHECK, "failed" if failed else "passed")
