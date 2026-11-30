"""The command `retrieval depth`: where the gold articles of a question set stand in the dense
list and in the keyword list, and where they would stand in the fused list for 20, 50 and 100
candidates per list (specs/006-exp-hybrid-search: spec.md, FR-021 to FR-026; data-model.md,
"The result of a depth check"; contracts/cli.md, "`retrieval depth`"; research.md, section 7).

The check is not a run: it calls no generation model, answers no question and writes no run
record. Its result goes to a directory of diagnostics apart from the run registry, written
under a temporary name and moved into place only after its summary was recomputed from the
written entries and found equal.

`entry_of` and `summary_of` are pure; `command` is the only function that reaches the store,
the embedder or a file.
"""

import json
import os
import re
import shutil
import time
from collections.abc import Callable, Mapping, Sequence
from datetime import UTC, datetime
from fractions import Fraction
from pathlib import Path

from wixqa_rag import (
    audit,
    bounds,
    cli,
    embedding,
    hybrid,
    index,
    making,
    providers,
    runs,
    settings,
    standin,
    store,
)

NAME = "depth check"

# The directory of the results of the study (FR-024): apart from the run registry.
DIAGNOSTICS_DIR = Path("evals", "diagnostics")

# FR-022: the lists are made down to this place; the fused lists for these numbers of
# candidates per list. Both chosen as a starting point, no run.
MAXIMUM_PLACE = 200
CANDIDATES = (20, 50, 100)
# A gold article "reaches the first five places" of the fused list, and the dense first five
# of the baseline (FR-023).
FIRST_PLACES = 5

# The limits of one question, those of `baseline-001` (research.md, section 7).
TIMEOUT_SECONDS = 60
MAX_CALLS = 4
RETRY_WAIT_SECONDS = 2

DEFAULT_BUDGET_USD = "1.00"
_BUDGET = re.compile(r"[0-9]+(\.[0-9]+)?")

DEPTH_FILE = "depth.json"
PLACES_FILE = "places.jsonl"
SUMMARY_FILE = "summary.json"

LISTED = "listed"
LEFT_OUT = "left_out"

_BREAKDOWNS = {"all": "all questions", "single": "single-article", "multi": "multi-article"}


# --- The places of one question ---------------------------------------------------------------


def _place(place: int | None, limit: int) -> bool:
    """Whether a place is within the first `limit` places; None is beyond every limit."""
    return place is not None and place <= limit


def entry_of(
    question_id: str,
    gold: Sequence[str],
    dense: Sequence[tuple[str, int]],
    keyword: Sequence[tuple[str, int]],
    has_stem: Mapping[str, bool],
) -> dict:
    """The line of `places.jsonl` of one listed question, without its token count: for each
    gold article, in the order given, its place in the dense list and in the keyword list
    (the place of its best passage, or None beyond the lists), whether a passage of it holds
    a stem of the question, and its place in the fused list of the first N places of each
    list, for each N of `CANDIDATES` (FR-022)."""
    fused = {
        n: [(item.article_id, item.passage_no) for item in hybrid.fuse(dense[:n], keyword[:n])]
        for n in CANDIDATES
    }
    return {
        "question_id": question_id,
        "status": LISTED,
        "reason": None,
        "gold": [
            {
                "article_id": article,
                "dense_place": hybrid.article_place(dense, article),
                "keyword_place": hybrid.article_place(keyword, article),
                "has_stem": bool(has_stem[article]),
                "fused_place": {
                    str(n): hybrid.article_place(fused[n], article) for n in CANDIDATES
                },
            }
            for article in gold
        ],
    }


def _left_out_entry(question_id: str, gold: Sequence[str], reason: str, tokens: int) -> dict:
    """The line of a question whose embedding or searches failed, or whose time passed."""
    return {
        "question_id": question_id,
        "status": LEFT_OUT,
        "reason": reason,
        "gold": [
            {
                "article_id": article,
                "dense_place": None,
                "keyword_place": None,
                "has_stem": None,
                "fused_place": {str(n): None for n in CANDIDATES},
            }
            for article in gold
        ],
        "tokens": tokens,
    }


# --- The summary ------------------------------------------------------------------------------


def _share(count: int, denominator: int) -> float | None:
    """The count divided by the denominator, exactly, written as a floating-point number;
    None when the denominator is 0."""
    return None if denominator == 0 else float(Fraction(count, denominator))


def _summary_of_breakdown(entries: Sequence[dict]) -> dict:
    listed = [entry for entry in entries if entry["status"] == LISTED]
    questions = len(listed)
    left_out = len(entries) - questions

    def counted(holds: Callable[[dict], bool]) -> int:
        """The listed questions whose gold articles all hold."""
        return sum(1 for entry in listed if all(holds(item) for item in entry["gold"]))

    golds = [item for entry in listed for item in entry["gold"]]
    dense_first = counted(lambda item: _place(item["dense_place"], FIRST_PLACES))
    by_candidates = {}
    for n in CANDIDATES:
        key = str(n)

        def in_dense(item: dict, n: int = n) -> bool:
            return _place(item["dense_place"], n)

        def in_keyword(item: dict, n: int = n) -> bool:
            return _place(item["keyword_place"], n)

        def in_fused(item: dict, key: str = key) -> bool:
            return _place(item["fused_place"][key], FIRST_PLACES)

        all_in_dense = counted(in_dense)
        all_in_keyword = counted(in_keyword)
        all_in_either = counted(lambda item: in_dense(item) or in_keyword(item))
        all_in_both = counted(lambda item: in_dense(item) and in_keyword(item))
        gold_in_fused = sum(1 for item in golds if in_fused(item))
        all_in_fused = counted(in_fused)
        by_candidates[key] = {
            "all_in_dense": all_in_dense,
            "all_in_dense_share": _share(all_in_dense, questions),
            "all_in_keyword": all_in_keyword,
            "all_in_keyword_share": _share(all_in_keyword, questions),
            "all_in_either": all_in_either,
            "all_in_either_share": _share(all_in_either, questions),
            "all_in_both": all_in_both,
            "all_in_both_share": _share(all_in_both, questions),
            "gold_in_fused_first_5": gold_in_fused,
            "gold_in_fused_first_5_share": _share(gold_in_fused, len(golds)),
            "gold_articles": len(golds),
            "all_in_fused_first_5": all_in_fused,
            "all_in_fused_first_5_share": _share(all_in_fused, questions),
        }
    without_stem = sum(1 for item in golds if item["has_stem"] is False)
    return {
        "questions": questions,
        "left_out": left_out,
        "dense_first_5_all_found": dense_first,
        "dense_first_5_all_found_share": _share(dense_first, questions),
        "by_candidates": by_candidates,
        "gold_without_stem": without_stem,
        # data-model.md, "`summary.json`", as amended on 2026-11-30: `gold_without_stem`
        # counts gold articles, so its share is of the gold articles of the listed questions
        # of the breakdown (the `gold_articles` of each N), not of the questions.
        "gold_without_stem_share": _share(without_stem, len(golds)),
    }


def summary_of(entries: Sequence[dict]) -> dict:
    """The summary of data-model.md, "`summary.json`", from the lines of `places.jsonl`: for
    all, single-article and multi-article questions (constitution, Principle VIII), computed
    on the listed questions, with the left-out questions counted apart. A question is
    single-article when its line lists exactly one gold article."""
    entries = list(entries)
    return {
        "all": _summary_of_breakdown(entries),
        "single": _summary_of_breakdown([e for e in entries if len(e["gold"]) == 1]),
        "multi": _summary_of_breakdown([e for e in entries if len(e["gold"]) >= 2]),
    }


# --- The command ------------------------------------------------------------------------------


def _usd(amount) -> str:
    return f"{float(amount):.8f}"


def _exact(number: int | float) -> Fraction:
    """The decimal number that the shortest text of a number states, as `bounds` reads a
    price."""
    return Fraction(number) if isinstance(number, int) else Fraction(repr(number))


def _stop(reason: str, outcome: str) -> int:
    cli.reason(reason)
    return cli.verdict(NAME, outcome)


def _write_json(file: Path, document: dict) -> None:
    file.write_text(json.dumps(document, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def _summary_line(breakdown: dict) -> str:
    parts = [f"{breakdown['questions']} questions"]
    for n in CANDIDATES:
        counts = breakdown["by_candidates"][str(n)]
        parts.append(
            f"{n}: dense {counts['all_in_dense']}, keyword {counts['all_in_keyword']}, "
            f"either {counts['all_in_either']}, both {counts['all_in_both']}, "
            f"fused first 5 {counts['gold_in_fused_first_5']} of {counts['gold_articles']} "
            "gold articles"
        )
    return "; ".join(parts)


class _Spent:
    """What the check spent, exactly: a call with its token count at its price, a call
    without one at its bound (spec 3, data-model.md, "The budget of a run")."""

    def __init__(self, price: Fraction, call_bound: Fraction) -> None:
        self.price = price
        self.call_bound = call_bound
        self.spent = Fraction(0)
        self.cost = Fraction(0)
        self.tokens = 0

    def count(self, tokens: int | None) -> None:
        if tokens is None:
            self.spent += self.call_bound
            return
        cost = tokens * self.price / 1_000_000
        self.tokens += tokens
        self.cost += cost
        self.spent += cost


def _embed(embedder, text: str, deadline: float, spent: _Spent):
    """Embed one question with the retries of spec 3 (FR-008): returns the vector, its token
    count and None, or None, the tokens and the reason it is left out. A
    `providers.RunFailure` reaches the caller."""
    calls, tokens, step = 0, 0, "the embedding of the question"
    while True:
        time_left = deadline - time.monotonic()
        if time_left <= 0:
            return None, tokens, f"the time limit of {TIMEOUT_SECONDS} seconds passed during {step}"
        if calls >= MAX_CALLS:
            return None, tokens, f"the limit of {MAX_CALLS} model calls was reached before {step}"
        calls += 1
        try:
            reply = embedder.embed(text, time_left)
        except providers.RunFailure:
            spent.count(None)
            raise
        except providers.TemporaryFailure as failure:
            spent.count(None)
            if calls >= MAX_CALLS:
                return (
                    None,
                    tokens,
                    (
                        f"the limit of {MAX_CALLS} model calls was reached; "
                        f"the last call failed: {failure.reason}"
                    ),
                )
            time.sleep(max(0.0, min(RETRY_WAIT_SECONDS, deadline - time.monotonic())))
            step = "the wait before a further attempt"
            continue
        except providers.FailureForGood as failure:
            spent.count(None)
            return None, tokens, failure.reason
        except Exception as error:
            spent.count(None)
            return None, tokens, f"the call to {embedder.model} failed ({type(error).__name__})"
        if time.monotonic() > deadline:
            spent.count(None)
            return (
                None,
                tokens,
                (f"the time limit of {TIMEOUT_SECONDS} seconds passed during {step}"),
            )
        spent.count(reply.input_tokens)
        tokens += reply.input_tokens
        return reply.vector, tokens, None


def command(
    question_set: str,
    index_name: str,
    name: str,
    budget_usd: str | None = None,
    stand_in: Path | None = None,
    data_dir: Path | None = None,
    sets_dir: Path | None = None,
    out_dir: Path | None = None,
) -> int:
    """The command `retrieval depth`: prints the lines and the verdict and returns the exit
    code 0, 2 or 3 (contracts/cli.md, "`retrieval depth`")."""
    started = datetime.now(UTC).replace(microsecond=0)
    began = time.monotonic()
    results_dir = DIAGNOSTICS_DIR if out_dir is None else Path(out_dir)
    # contracts/cli.md, step 1a: `evals/diagnostics` under any spelling, both paths read from
    # the repository root, the current directory, with symbolic links followed, by the rule of
    # `run make` for `evals/runs`; a directory inside it is another directory. Step 3 uses it.
    for_the_study = results_dir.resolve() == DIAGNOSTICS_DIR.resolve()

    # Step 1: the name and the budget have their form.
    try:
        check_id = runs.run_id(started, name)
    except ValueError:
        return _stop(f"{name} is not a name of a run", "not carried out")
    typed = DEFAULT_BUDGET_USD if budget_usd is None else str(budget_usd)
    budget = Fraction(typed) if _BUDGET.fullmatch(typed) else Fraction(0)
    if budget <= 0:
        return _stop(f"{typed} is not a budget", "not carried out")

    # Step 1a: the limits of the spec (FR-026, FR-028; constitution, Principle III), the first
    # that does not hold, in this order. The limit of the budget is that of `run make`.
    limit = making.LARGEST_BUDGET_USD
    if budget > Fraction(repr(limit)):
        return _stop(f"the budget {typed} is above the limit {limit:.2f}", "refused")
    if for_the_study and stand_in is not None:
        return _stop(
            f"a depth check with stand-ins is not written to {DIAGNOSTICS_DIR.as_posix()}",
            "refused",
        )
    if for_the_study and data_dir is not None:
        return _stop(
            "a depth check on other data than the pinned dataset is not written to "
            f"{DIAGNOSTICS_DIR.as_posix()}",
            "refused",
        )
    cli.result("depth", check_id)
    if stand_in is not None:
        cli.result("stand-ins", Path(stand_in).as_posix())
        try:
            stand_ins = standin.read(stand_in)
        except standin.StandInError as error:
            return _stop(
                f"the stand-in directory {Path(stand_in).as_posix()} cannot be read: {error}",
                "not carried out",
            )
        embedder = stand_ins.question_embedder
        price_per_million = stand_ins.index_embedder.price_usd_per_million_tokens
    else:
        embedder = providers.OpenAIQuestionEmbedder(embedding.Embedder.model)
        price_per_million = embedding.Embedder.price_usd_per_million_tokens

    # Step 2: the settings are present. No value of a setting is printed or recorded.
    needed = ["DATABASE_URL"] if stand_in is not None else ["DATABASE_URL", "OPENAI_API_KEY"]
    missing = [setting for setting in needed if not os.environ.get(setting, "")]
    if missing:
        for setting in missing:
            cli.reason(str(settings.MissingSetting(setting)))
        return cli.verdict(NAME, "not carried out")

    # Step 3: the commit can be read; for the study's directory, the checkout does not differ
    # from it.
    code = index._code_commit()
    if code is None:
        return _stop("the commit of the code cannot be read", "not carried out")
    commit, uncommitted_changes = code
    if for_the_study and uncommitted_changes:
        return _stop(f"the code differs from its commit {commit}", "refused")

    # Step 4: the directory of results holds no result with this identifier.
    if (results_dir / check_id).exists():
        return _stop(f"the result {check_id} exists in {results_dir.as_posix()}", "refused")

    # Step 5: the data directory passes the dataset check, and the question set its check.
    checked_data = making.check_data_and_set(NAME, question_set, data_dir, sets_dir)
    if isinstance(checked_data, int):
        return checked_data
    directory, manifest, _, checked = checked_data
    the_set = checked.question_set
    cli.result("question set", f"{the_set.version} ({the_set.role})")
    cli.result("questions", len(the_set.questions))

    # Step 5a: for the study's directory, the question set has the role golden (FR-028: no
    # held-out set is used for the choice of N); the store is not yet reached.
    if for_the_study and the_set.role != "golden":
        return _stop(
            f"a depth check on the held-out set {question_set} is not written to "
            f"{DIAGNOSTICS_DIR.as_posix()}",
            "refused",
        )

    # Step 6: the audit gate of the index with the question set.
    cli.result("index", index_name)
    try:
        audited = audit.require_passed_audit(
            index_name, data_dir, question_set=question_set, sets_dir=sets_dir
        )
    except audit.AuditNotPassed as error:
        result = error.result
        if result.outcome is audit.AuditOutcome.NOT_CARRIED_OUT:
            return _stop(
                f"the audit of the index {index_name} was not carried out: {result.reason}",
                "not carried out",
            )
        cli.result("audit outcome", "failed")
        return _stop(f"the audit of the index {index_name} failed", "not carried out")
    cli.result("audit outcome", "passed")

    try:
        connection = store.connect()
    except store.Unreachable as error:
        return _stop(str(error), "not carried out")
    with connection:
        # Step 7: the embedding model of the build record of the index is the embedder's.
        try:
            _, build_record = store.state_of(connection, index_name)
            connection.rollback()
        except store.Unreachable as error:
            return _stop(str(error), "not carried out")
        built_with = ((build_record or {}).get("embedding") or {}).get("model_requested")
        if built_with != embedder.model:
            return _stop(
                f"the index {index_name} was built with {built_with}, "
                f"the embedder is {embedder.model}",
                "refused",
            )

        # Step 8: the keyword side (step 10h of `run make`).
        try:
            side, refusal = making.keyword_side_step(
                connection, index_name, audited.articles_in_index
            )
        except store.Unreachable as error:
            return _stop(str(error), "not carried out")
        if side is None:
            return _stop(refusal, "not carried out")
        cli.result("keyword side", making.keyword_side_line(side))
        cli.result("maximum place", MAXIMUM_PLACE)
        cli.result("candidates per list", ", ".join(str(n) for n in CANDIDATES))

        # Step 9: the bound of a question is covered by the budget.
        texts = making._question_texts(directory, manifest)
        asked = [(question, texts[question], gold) for question, gold in the_set.questions]
        longest_question = max((len(text.encode("utf-8")) for _, text, _ in asked), default=0)
        price = _exact(price_per_million)
        call_bound = bounds.call_bound(
            bounds.embedding_input_limit(longest_question),
            0,
            {"usd_per_million_input_tokens": price_per_million, "usd_per_million_output_tokens": 0},
        )
        question_bound = MAX_CALLS * call_bound
        if budget < question_bound:
            return _stop(
                f"the budget {_usd(budget)} does not cover one question, "
                f"whose bound is {_usd(question_bound)}",
                "refused",
            )
        cli.result("bound of a question", _usd(question_bound))

        # Step 10: the questions, in the order of the set, the budget before each.
        spent = _Spent(price, call_bound)
        entries: list[dict] = []
        for number, (question, text, gold) in enumerate(asked, start=1):
            if spent.spent + question_bound > budget:
                cli.result("spent_usd", _usd(spent.spent))
                cli.reason(
                    f"the depth check stopped at its budget of {_usd(budget)} before "
                    f"{question}: {_usd(spent.spent)} spent, and one question can cost "
                    f"{_usd(question_bound)}; nothing is written"
                )
                return cli.verdict(NAME, "stopped")
            deadline = time.monotonic() + TIMEOUT_SECONDS
            try:
                vector, tokens, reason = _embed(embedder, text, deadline, spent)
            except providers.RunFailure as failure:
                cli.result("spent_usd", _usd(spent.spent))
                return _stop(failure.reason, "not carried out")
            if vector is not None:
                entry, reason = _listed(
                    connection, index_name, question, text, gold, vector, deadline
                )
                if entry is not None:
                    entry["tokens"] = tokens
            if vector is None or entry is None:
                entry = _left_out_entry(question, gold, reason, tokens)
            entries.append(entry)
            cli.progress(f"{number} of {len(asked)}: {question} {entry['status']}")
        try:
            store.drop_keyword_side(connection)
        except store.Unreachable:
            # The session ends right after; the store drops a temporary table at the end of
            # its session in any case (research.md, section 1).
            pass

    summary = summary_of(entries)
    left = [entry["question_id"] for entry in entries if entry["status"] == LEFT_OUT]
    cli.result("left out", len(left))
    for question in left:
        print(f"  {question}")
    of_all = summary["all"]
    cli.result(
        "dense, first 5, all found", f"{of_all['dense_first_5_all_found']} of {of_all['questions']}"
    )
    for key, label in _BREAKDOWNS.items():
        cli.result(f"by candidates, {label}", _summary_line(summary[key]))
    cli.result("spent_usd", _usd(spent.spent))

    document = {
        "id": check_id,
        "started_at": started.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "commit": commit,
        "uncommitted_changes": uncommitted_changes,
        "kind": "depth",
        "dataset": {"name": manifest.name, "revision": manifest.revision},
        "question_set": {
            "version": the_set.version,
            "role": the_set.role,
            "fingerprint": the_set.fingerprint,
        },
        "index": index_name,
        "embedding": {
            "model": embedder.model,
            "usd_per_million_input_tokens": price_per_million,
        },
        "limits": {
            "timeout_seconds": TIMEOUT_SECONDS,
            "max_calls": MAX_CALLS,
            "retry_wait_seconds": RETRY_WAIT_SECONDS,
        },
        "keyword_side": making.keyword_side_document(index_name, side),
        "maximum_place": MAXIMUM_PLACE,
        "candidates_per_list": list(CANDIDATES),
        "audit": audited.to_document(),
        "budget_usd": float(budget),
        "spent_usd": float(spent.spent),
        "tokens": spent.tokens,
        "cost_usd": float(spent.cost),
        "seconds": time.monotonic() - began,
        "stand_ins": stand_in is not None,
    }

    # The result, written under a temporary name, its summary recomputed from the written
    # entries, and only then moved into place (FR-024).
    writing = results_dir.with_name(results_dir.name + ".writing")
    written = writing / check_id
    try:
        written.mkdir(parents=True)
    except FileExistsError:
        # A folder left by an earlier attempt with this identifier: reported, not replaced.
        return _stop(
            f"the folder {written.as_posix()} of an earlier attempt exists; nothing is written",
            "not carried out",
        )
    _write_json(written / DEPTH_FILE, document)
    (written / PLACES_FILE).write_text(
        "".join(json.dumps(entry, ensure_ascii=False) + "\n" for entry in entries),
        encoding="utf-8",
    )
    _write_json(written / SUMMARY_FILE, summary)
    read_back = [
        json.loads(line)
        for line in (written / PLACES_FILE).read_text(encoding="utf-8").split("\n")
        if line
    ]
    recorded = json.loads((written / SUMMARY_FILE).read_text(encoding="utf-8"))
    if summary_of(read_back) != recorded:
        shutil.rmtree(written)
        _remove_if_empty(writing)
        return _stop(
            "the summary recomputed from the written entries differs from the written summary",
            "not carried out",
        )
    results_dir.mkdir(parents=True, exist_ok=True)
    os.rename(written, results_dir / check_id)
    _remove_if_empty(writing)
    cli.result("result", (results_dir / check_id).as_posix())
    return cli.verdict(NAME, "done")


def _listed(connection, index_name, question_id, text, gold, vector, deadline):
    """The two lists of a question down to `MAXIMUM_PLACE`, whether each gold article holds a
    stem of the question, and the line of the question; or None and the reason it is left
    out when a search failed or the time passed."""

    def time_left() -> float:
        return deadline - time.monotonic()

    def passed() -> str:
        return f"the time limit of {TIMEOUT_SECONDS} seconds passed during the search of the index"

    try:
        if time_left() <= 0:
            return None, passed()
        dense = store.search(connection, index_name, vector, MAXIMUM_PLACE, time_left())
        if time_left() <= 0:
            return None, passed()
        keyword = store.keyword_search(
            connection, index_name, text, vector, MAXIMUM_PLACE, time_left()
        )
        if time_left() <= 0:
            return None, passed()
        holding = store.articles_holding_a_stem(connection, text, gold, time_left())
    except store.Unreachable as error:
        if time_left() <= 0:
            return None, passed()
        return None, f"the search of the index failed: {error}"
    if time_left() <= 0:
        return None, passed()
    entry = entry_of(
        question_id,
        gold,
        [(row[0], row[1]) for row in dense],
        [(row[0], row[1]) for row in keyword],
        {article: article in holding for article in gold},
    )
    return entry, None


def _remove_if_empty(directory: Path) -> None:
    try:
        directory.rmdir()
    except OSError:
        pass
