"""The report of a judging: TPR and TNR of each criterion on the calibration set, the note,
the threshold, and the judge's figures of the run or why they are withheld
(specs/009-judge-and-calibration: spec.md, FR-012 and FR-019 to FR-025; data-model.md,
"Calibration and the report"; contracts/cli.md, "`judge report`"; contracts/records.md,
"Signatures fixed by the tests"); and, when the figure of *correct* is printed, the count of
the run's `no_answer` entries right after its three lines (specs/010-baseline-k10-judged:
spec.md, FR-016; contracts/commands.md, "The addition to `judge report`").

Every rate, figure and threshold of the report is printed through `ratio`, and every
withholding line through `withheld`. The module reads files only and calls no model.
"""

import json
import math
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path

from wixqa_rag import calibration, cli, judgeconfig, judging, settings

NAME = "judge report"

# FR-012: the line of the note, without `calibration note: `.
NOTE = (
    "the errors in the calibration set are made on purpose and are easier to find than the "
    "errors of real answers, so TPR and TNR are likely higher than on real answers"
)

CRITERIA = judging.CRITERIA
_BREAKDOWNS = (("all", None), ("single-article", "single"), ("multi-article", "multi"))
_THRESHOLD_FIELDS = ("tpr", "tnr", "decided_on", "after_judging")
_PLACES = 10_000


def ratio(numerator: int, denominator: int) -> str:
    """The value of a fraction with four places after the point, rounded half to even from
    the exact fraction; `undefined` when the denominator is 0."""
    if denominator == 0:
        return "undefined"
    scaled = round(Fraction(numerator, denominator) * _PLACES)
    return f"{scaled // _PLACES}.{scaled % _PLACES:04d}"


def _value(rate: Fraction) -> str:
    return ratio(rate.numerator, rate.denominator)


def withheld(
    complete: bool,
    threshold: tuple[Fraction, Fraction] | None,
    tpr: Fraction | None,
    tnr: Fraction | None,
) -> str | None:
    """None when the figure of a criterion is printed; otherwise the words that follow
    `withheld: ` in its line, by the first condition of data-model.md, "Withholding", that
    fails. The comparison is made on the exact fractions."""
    if not complete:
        return "the judging is incomplete"
    if threshold is None:
        return "no calibration threshold is set"
    of_tpr, of_tnr = threshold
    if tpr is None:
        return "TPR is undefined"
    if tpr < of_tpr:
        return f"TPR {_value(tpr)} is below {_value(of_tpr)}"
    if tnr is None:
        return "TNR is undefined"
    if tnr < of_tnr:
        return f"TNR {_value(tnr)} is below {_value(of_tnr)}"
    return None


@dataclass(frozen=True)
class Count:
    """A share with its numerator and denominator."""

    numerator: int
    denominator: int

    @property
    def rate(self) -> Fraction | None:
        return None if self.denominator == 0 else Fraction(self.numerator, self.denominator)


def rates(items: list[dict], entries: list[dict]) -> dict:
    """FR-020 for one judging: for each criterion, TPR and TNR over all items, the items of
    single-article and of multi-article questions, and for each kind the items decided as
    their known label says. `items` are those of the calibration set, `entries` those of
    `items.jsonl`."""
    verdicts = {entry["item_id"]: entry.get("verdict") for entry in entries}
    found: dict = {}
    for criterion in CRITERIA:
        of_criterion = [item for item in items if item["criterion"] == criterion]
        found[criterion] = {"breakdowns": {}, "kinds": {}}
        for label, articles in _BREAKDOWNS:
            chosen = [i for i in of_criterion if articles is None or i["articles"] == articles]
            good = [i for i in chosen if i["known_label"] == "good"]
            bad = [i for i in chosen if i["known_label"] == "bad"]
            found[criterion]["breakdowns"][label] = (
                Count(sum(1 for i in good if verdicts.get(i["id"]) == "accept"), len(good)),
                Count(sum(1 for i in bad if verdicts.get(i["id"]) == "reject"), len(bad)),
            )
        for kind in calibration.KINDS[criterion]:
            of_kind = [item for item in of_criterion if item["kind"] == kind]
            decided = sum(1 for item in of_kind if verdicts.get(item["id"]) == _known(item))
            found[criterion]["kinds"][kind] = Count(decided, len(of_kind))
    return found


def _known(item: dict) -> str:
    """The verdict that the known label of an item asks for."""
    return "accept" if item["known_label"] == "good" else "reject"


def figures(run: judging.Run, entries: list[dict]) -> dict:
    """FR-023: `correct` over the questions of the run's set and `grounded` over the
    answered questions, each in the three breakdowns."""
    by_question = {entry["question_id"]: entry for entry in entries}
    found: dict = {criterion: {} for criterion in CRITERIA}
    for label, articles in _BREAKDOWNS:
        chosen = [
            question
            for question, gold in run.questions
            if articles is None or _articles(gold) == articles
        ]
        answered = [question for question in chosen if run.answered(question)]
        for criterion, over in (("correct", chosen), ("grounded", answered)):
            accepted = 0
            for question in over:
                verdicts = (by_question.get(question) or {}).get("verdicts") or {}
                shown = verdicts.get(criterion) or {}
                accepted += shown.get("verdict") == "accept"
            found[criterion][label] = Count(accepted, len(over))
    return found


def _articles(gold) -> str | None:
    distinct = len(set(gold))
    if distinct == 0:
        return None
    return "single" if distinct == 1 else "multi"


class ThresholdError(Exception):
    """A threshold file that cannot be read or breaks its form; `reason` is the line."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


def _is_share(value: object) -> bool:
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(value)
        and 0 <= value <= 1
    )


def read_threshold(option: str | None) -> tuple[Fraction, Fraction] | None:
    """The calibration threshold: `--threshold none` stands for none; without the option,
    `evals/calibration/threshold.json` when it exists. Raises `ThresholdError`."""
    if option == "none":
        return None
    file = settings.THRESHOLD_FILE if option is None else Path(option)
    if option is None and not file.exists():
        return None
    try:
        document = json.loads(file.read_bytes().decode("utf-8"))
    except OSError, ValueError:
        raise ThresholdError(
            f"the calibration threshold {file.as_posix()} cannot be read"
        ) from None
    if not (
        isinstance(document, dict)
        and set(document) == set(_THRESHOLD_FIELDS)
        and _is_share(document["tpr"])
        and _is_share(document["tnr"])
        and (document["decided_on"] is None or isinstance(document["decided_on"], str))
        and (document["after_judging"] is None or isinstance(document["after_judging"], str))
    ):
        raise ThresholdError(
            f"the calibration threshold {file.as_posix()} does not have the form of a threshold: "
            "tpr and tnr, numbers from 0 to 1, decided_on and after_judging"
        )
    return _exact(document["tpr"]), _exact(document["tnr"])


def _exact(number: int | float) -> Fraction:
    return Fraction(number) if isinstance(number, int) else Fraction(repr(number))


def _share(count: Count) -> str:
    return f"{ratio(count.numerator, count.denominator)} ({count.numerator} of {count.denominator})"


def report(
    run_id: str,
    judging_id: str,
    threshold_option: str | None = None,
    per_item: bool = False,
    calibration_dir: Path | None = None,
    data_dir: Path | None = None,
    sets_dir: Path | None = None,
    runs_dir: Path | None = None,
) -> int:
    """The command `judge report` (contracts/cli.md, "`judge report`")."""
    try:
        context = judging.context_of(run_id, calibration_dir, data_dir, sets_dir, runs_dir)
    except calibration.NotCarriedOut as error:
        cli.reason(error.reason)
        return cli.verdict(NAME, "not carried out")
    directory = context.registry / run_id / judging.JUDGINGS / judging_id
    if not directory.is_dir():
        cli.reason(f"the judging {judging_id} does not exist in the run {run_id}")
        return cli.verdict(NAME, "not carried out")
    try:
        threshold = read_threshold(threshold_option)
    except ThresholdError as error:
        cli.reason(error.reason)
        return cli.verdict(NAME, "refused")

    # FR-019: a judging that does not pass its check gets no report.
    differences = judging.examine_judging(
        directory, context.run, None, context.data, context.calibration_dir
    )
    if differences:
        cli.reason("the judging did not pass its check")
        return cli.verdict(NAME, "refused")
    read, _ = judging.read(directory)
    document, summary = read.document, read.summary
    record = calibration.read(document["calibration_set"]["name"], context.calibration_dir)
    # The criteria of the recorded judge config (specs/022-judge-correct-j-vs-k20, FR-007).
    criteria = judgeconfig.criteria_of(document["judge_config"])
    items = [item for item in record.document["items"] if item["criterion"] in criteria]
    complete = summary["complete"]

    cli.result("run", run_id)
    cli.result("judging", judging_id)
    cli.result("calibration set", record.name)
    cli.result("judge config", document["judge_config"]["name"])
    cli.result("judge model", document["judge_config"]["model"])
    counts = summary["items"]
    cli.result(
        "items",
        f"{counts['total']}, "
        + ", ".join(f"{status} {counts[status]}" for status in judging.ITEM_STATUSES),
    )
    counts = summary["questions"]
    cli.result(
        "questions",
        f"{counts['total']}, "
        + ", ".join(f"{status} {counts[status]}" for status in judging.QUESTION_STATUSES),
    )
    cli.result("judging complete", "yes" if complete else "no")
    cost = summary["cost"]
    cli.result(
        "cost of judging the answers",
        f"{judging.usd(cost['answers_total_usd'])} total, "
        f"{judging.usd(cost['answers_per_question_usd'])} per question",
    )
    cli.result(
        "cost of judging the calibration set",
        f"{judging.usd(cost['calibration_total_usd'])} total, "
        f"{judging.usd(cost['calibration_per_item_usd'])} per item",
    )

    # TPR and TNR, only for a complete judging (FR-015: never calibrated otherwise).
    of_rates = rates(items, read.items) if complete else None
    if of_rates is not None:
        for criterion in criteria:
            for label, _ in _BREAKDOWNS:
                tpr, tnr = of_rates[criterion]["breakdowns"][label]
                cli.result(f"{criterion}, {label} items", f"TPR {_share(tpr)}, TNR {_share(tnr)}")
            for kind, count in of_rates[criterion]["kinds"].items():
                cli.result(
                    f"{criterion}, kind {kind}",
                    f"{count.numerator} of {count.denominator} decided as known",
                )
        if per_item:
            entries = {entry["item_id"]: entry for entry in read.items}
            for item in items:
                entry = entries[item["id"]]
                if entry["verdict"] != _known(item):
                    print(
                        f"item differs: {item['id']}, kind {item['kind']}, question "
                        f"{item['question_id']}, known label {item['known_label']}, verdict "
                        f"{entry['verdict']}, reason: {entry['reason']}"
                    )

    cli.result("calibration note", NOTE)
    if threshold is None:
        cli.result("calibration threshold", "none")
    else:
        cli.result(
            "calibration threshold", f"TPR {_value(threshold[0])}, TNR {_value(threshold[1])}"
        )
    of_figures = figures(context.run, read.questions)
    for criterion in CRITERIA:
        if criterion not in criteria:
            cli.result(criterion, "not judged in this judging")
            continue
        tpr = tnr = None
        if of_rates is not None:
            of_tpr, of_tnr = of_rates[criterion]["breakdowns"]["all"]
            tpr, tnr = of_tpr.rate, of_tnr.rate
        words = withheld(complete, threshold, tpr, tnr)
        if words is not None:
            cli.result(criterion, f"withheld: {words}")
            continue
        for label, _ in _BREAKDOWNS:
            count = of_figures[criterion][label]
            cli.result(
                f"{criterion}, {label} questions",
                f"{count.numerator} of {count.denominator} "
                f"({ratio(count.numerator, count.denominator)})",
            )
        if criterion == "correct":
            # Spec 010, FR-016: the count of `no_answer` of the run beside the figure.
            no_answer = sum(
                1 for entry in context.run.entries.values() if entry.get("status") == "no_answer"
            )
            cli.result(
                "correct, no_answer of the run",
                f"{no_answer} of {of_figures['correct']['all'].denominator} questions",
            )
    return cli.verdict(NAME, "done")
