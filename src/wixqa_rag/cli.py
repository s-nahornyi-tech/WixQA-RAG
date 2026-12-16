"""The command line, `python -m wixqa_rag` (contracts/cli.md, "General rules").

The frame: the groups `dataset`, `index`, `set`, `run`, `retrieval`, `rerank`, `calibration`,
`judge` and `baseline`, the kinds
of output line, and the mapping of every outcome to an exit code.

A command is added to its group in `build_parser` with `_add_command`: the start of its
verdict line and `run`, a function that takes the parsed arguments, prints the result lines,
ends with `verdict(...)` and returns its exit code. `main` calls it through `carry_out`. A
command whose arguments have a rule that holds between them sets `wrong`, a function that
takes the parsed arguments and returns the reason for which they are wrong, or None.
"""

import argparse
import re
import sys
import traceback
from collections.abc import Callable, Sequence
from pathlib import Path

from wixqa_rag import settings, splitting

# The exit code of each verdict (contracts/cli.md, "Exit codes" and "Verdict lines"). Code 1
# means only that a check or an audit ran to the end and found a difference. Code 3 is that
# of `run make: stopped` and `judge make: stopped`: the run or the judging stopped at its
# budget, and its record was written.
EXIT_CODES = {
    "done": 0,
    "passed": 0,
    "failed": 1,
    "refused": 2,
    "not carried out": 2,
    "stopped": 3,
}


def result(name: str, value: object) -> None:
    """Print a result line, `name: value`, to standard output."""
    print(f"{name}: {value}")


def difference(text: str) -> None:
    """Print one difference; every difference comes before a verdict of `failed`."""
    print(f"difference: {text}")


def reason(text: str) -> None:
    """Print the reason; it comes before a verdict of `refused` or `not carried out`."""
    print(f"reason: {text}")


def progress(text: str) -> None:
    """Print a progress message to standard error."""
    print(text, file=sys.stderr)


def verdict(name: str, outcome: str) -> int:
    """Print the verdict line, the last line of standard output, and return its exit code."""
    exit_code = EXIT_CODES[outcome]
    print(f"{name}: {outcome}")
    return exit_code


def carry_out(name: str, action: Callable[[], int]) -> int:
    """Do the work of one command and return its exit code.

    `name` is the start of the verdict line of the command. `action` prints the result lines
    and the verdict line and returns the exit code, which is passed on unchanged. Without
    `dataset.json` in the current directory the action does not start. An error that the
    action raises ends as `not carried out` with exit code 2, never with exit code 1.
    """
    if not settings.DATASET_JSON.is_file():
        reason(f"{settings.DATASET_JSON} is not in the current directory")
        return verdict(name, "not carried out")
    try:
        return action()
    except settings.MissingSetting as error:
        reason(str(error))
    except Exception as error:
        if type(error).__name__ == "Unreachable" and type(error).__module__ == "wixqa_rag.store":
            # The store did not answer within a limit, or cannot be reached: its message
            # holds nothing of the library's error. The store is not imported for a command
            # that does not use it.
            reason(str(error))
            return verdict(name, "not carried out")
        progress(settings.hide_values(traceback.format_exc()).rstrip())
        text = settings.hide_values(f"unexpected error ({type(error).__name__}): {error}")
        reason(" ".join(text.split()))
    return verdict(name, "not carried out")


class _CommandParser(argparse.ArgumentParser):
    """The arguments of one command. Wrong arguments end with the verdict of the command."""

    verdict_name = ""

    def error(self, message: str):
        self.print_usage(sys.stderr)
        sys.exit(_wrong_arguments(self.verdict_name, message))


def _wrong_arguments(name: str, message: str) -> int:
    """contracts/cli.md, "Output", rule 7: a named command with wrong arguments."""
    reason(" ".join(settings.hide_values(message).split()))
    return verdict(name, "not carried out")


def _add_group(groups, name: str, description: str):
    """Add a group to the command line and return the place where its commands are added."""
    group = groups.add_parser(name, help=description, description=description)
    return group.add_subparsers(
        dest="command", metavar="COMMAND", required=True, parser_class=_CommandParser
    )


def _add_command(commands, name: str, verdict_name: str, run, description: str):
    """Add a command to its group and return its parser, for the arguments of the command."""
    command = commands.add_parser(
        name, help=description, description=description, allow_abbrev=False
    )
    command.verdict_name = verdict_name
    command.set_defaults(verdict_name=verdict_name, run=run)
    return command


def _dataset_fetch(arguments: argparse.Namespace) -> int:
    from wixqa_rag import dataset

    return dataset.fetch(dataset.download)


def _dataset_check(arguments: argparse.Namespace) -> int:
    from wixqa_rag import dataset

    return dataset.check(arguments.data_dir)


def _index_build(arguments: argparse.Namespace) -> int:
    from wixqa_rag import embedding, index

    if arguments.stand_in is not None:
        return index.build_with_stand_ins(
            arguments.index, arguments.data_dir, arguments.stand_in, rule=arguments.splitting
        )

    # The embedder makes its client, and reads the provider key, at its first request.
    model = arguments.embedding_model or embedding.MODEL
    return index.build(
        arguments.index,
        arguments.data_dir,
        embedding.Embedder(model=model),
        rule=arguments.splitting,
    )


def _wrong_index_build(arguments: argparse.Namespace) -> str | None:
    """specs/018-exp-embedding-large, FR-003: a stand-in directory names its own model."""
    if arguments.stand_in is not None and arguments.embedding_model is not None:
        return (
            "--embedding-model is given with --stand-in, whose directory names its own "
            "embedding model"
        )
    return None


def _index_audit(arguments: argparse.Namespace) -> int:
    from wixqa_rag import audit

    return audit.command(
        arguments.index, arguments.data_dir, arguments.json, arguments.set, arguments.sets_dir
    )


def _wrong_index_audit(arguments: argparse.Namespace) -> str | None:
    if arguments.sets_dir is not None and arguments.set is None:
        return "--sets-dir is given without --set"
    return None


def _set_build(arguments: argparse.Namespace) -> int:
    from wixqa_rag import questionsets

    return questionsets.build(
        arguments.version,
        arguments.role,
        arguments.take,
        arguments.seed,
        arguments.complement_of,
        arguments.data_dir,
        arguments.sets_dir,
    )


def _wrong_set_build(arguments: argparse.Namespace) -> str | None:
    """contracts/cli.md, "`set build`": exactly one of the two rules is given, and no part
    is given twice."""
    draws = arguments.take is not None or arguments.seed is not None
    if draws and arguments.complement_of is not None:
        return "--complement-of is given together with --take or --seed: a set has one rule"
    if arguments.complement_of is None:
        if not draws:
            return "no rule is given: --take with --seed, or --complement-of"
        if arguments.take is None:
            return "--seed is given without --take"
        if arguments.seed is None:
            return "--take is given without --seed"
        parts = [part for part, _ in arguments.take]
        for part in parts:
            if parts.count(part) > 1:
                return f"--take names the part {part} more than once"
    return None


def _set_check(arguments: argparse.Namespace) -> int:
    from wixqa_rag import questionsets

    return questionsets.check(arguments.version, arguments.data_dir, arguments.sets_dir)


def _run_report(arguments: argparse.Namespace) -> int:
    from wixqa_rag import runs

    return runs.report(
        arguments.run_id, arguments.per_question, arguments.runs_dir, arguments.sets_dir
    )


def _run_check(arguments: argparse.Namespace) -> int:
    from wixqa_rag import runs

    return runs.check(arguments.run_id, arguments.runs_dir, arguments.sets_dir)


def _run_compare(arguments: argparse.Namespace) -> int:
    from wixqa_rag import runs

    return runs.compare(arguments.first, arguments.second, arguments.runs_dir, arguments.sets_dir)


def _run_make(arguments: argparse.Namespace) -> int:
    from wixqa_rag import making

    return making.command(
        arguments.config,
        arguments.set,
        arguments.name,
        arguments.budget_usd,
        arguments.stand_in,
        arguments.data_dir,
        arguments.sets_dir,
        arguments.runs_dir,
        baseline=arguments.baseline,
        models_dir=arguments.models_dir,
    )


def _rerank_fetch(arguments: argparse.Namespace) -> int:
    import urllib.request

    from wixqa_rag import reranking

    try:
        recipe = reranking.read_recipe(arguments.recipe, arguments.rerankers_dir, None)
    except (reranking.UnknownRecipe, reranking.NotSound) as error:
        reason(error.reason)
        return verdict(reranking.FETCH, "refused")
    return reranking.fetch(recipe, arguments.models_dir, urllib.request.urlopen)


def _rerank_check(arguments: argparse.Namespace) -> int:
    from wixqa_rag import rerankcheck

    return rerankcheck.command(
        arguments.config,
        arguments.set,
        arguments.models_dir,
        arguments.stand_in,
        arguments.data_dir,
        arguments.sets_dir,
    )


def _calibration_build(arguments: argparse.Namespace) -> int:
    from wixqa_rag import calibration

    return calibration.build(
        arguments.question_set,
        arguments.size,
        arguments.seed,
        arguments.name,
        arguments.out_dir,
        arguments.data_dir,
        arguments.sets_dir,
    )


def _calibration_check(arguments: argparse.Namespace) -> int:
    from wixqa_rag import calibration

    return calibration.check(
        arguments.name, arguments.calibration_dir, arguments.data_dir, arguments.sets_dir
    )


def _judge_make(arguments: argparse.Namespace) -> int:
    from wixqa_rag import judging

    return judging.make(
        arguments.run_id,
        arguments.calibration_set,
        arguments.judge_config,
        arguments.name,
        arguments.budget_usd,
        arguments.stand_in,
        arguments.calibration_dir,
        arguments.data_dir,
        arguments.sets_dir,
        arguments.runs_dir,
        arguments.other_than_baseline,
    )


def _judge_check(arguments: argparse.Namespace) -> int:
    from wixqa_rag import judging

    return judging.check(
        arguments.run_id,
        arguments.judging,
        arguments.calibration_dir,
        arguments.data_dir,
        arguments.sets_dir,
        arguments.runs_dir,
    )


def _judge_report(arguments: argparse.Namespace) -> int:
    from wixqa_rag import judgereport

    return judgereport.report(
        arguments.run_id,
        arguments.judging,
        arguments.threshold,
        arguments.per_item,
        arguments.calibration_dir,
        arguments.data_dir,
        arguments.sets_dir,
        arguments.runs_dir,
    )


def _baseline_check(arguments: argparse.Namespace) -> int:
    from wixqa_rag import baselines

    return baselines.check(runs_dir=arguments.runs_dir)


def _add_calibration_dir(command) -> None:
    """The option `--calibration-dir` (specs/009-judge-and-calibration, contracts/cli.md)."""
    command.add_argument(
        "--calibration-dir",
        type=Path,
        metavar="DIR",
        help=f"where calibration sets are kept; without it, {settings.CALIBRATION_DIR.as_posix()}",
    )


def _add_models_dir(command) -> None:
    """The option `--models-dir` (specs/007-exp-reranker, contracts/cli.md)."""
    command.add_argument(
        "--models-dir",
        type=Path,
        metavar="DIR",
        help="where the files of a reranking recipe are, DIR/<recipe>/<path>; "
        "without it, data/models",
    )


def _retrieval_depth(arguments: argparse.Namespace) -> int:
    from wixqa_rag import depth

    return depth.command(
        arguments.set,
        arguments.index,
        arguments.name,
        arguments.budget_usd,
        arguments.stand_in,
        arguments.data_dir,
        arguments.sets_dir,
        arguments.out_dir,
    )


def _add_registry(command) -> None:
    """The options `--runs-dir` and `--sets-dir` of the commands of the group `run`."""
    command.add_argument(
        "--runs-dir",
        type=Path,
        metavar="DIR",
        help=f"the run registry; without it, {settings.RUNS_DIR.as_posix()}",
    )
    command.add_argument(
        "--sets-dir",
        type=Path,
        metavar="DIR",
        help=f"where question-set records are kept; without it, {settings.SETS_DIR.as_posix()}",
    )


def _take(text: str) -> tuple[str, int]:
    """The value of `--take`: `PART=N` with a whole number N of 1 or more."""
    found = re.fullmatch(r"([^=]+)=([0-9]+)", text)
    if found is None or int(found.group(2)) < 1:
        raise argparse.ArgumentTypeError(
            f"{text} is not of the form PART=N with a whole number N of 1 or more"
        )
    return found.group(1), int(found.group(2))


def _seed(text: str) -> int:
    """The value of `--seed`: a whole number, 0 or greater."""
    if re.fullmatch(r"[0-9]+", text) is None:
        raise argparse.ArgumentTypeError(f"{text} is not a whole number of 0 or more")
    return int(text)


def _add_directories(command) -> None:
    """The options `--data-dir` and `--sets-dir` of the commands of the group `set`."""
    command.add_argument(
        "--data-dir",
        type=Path,
        metavar="DIR",
        help="the data directory; without it, the default data directory",
    )
    command.add_argument(
        "--sets-dir",
        type=Path,
        metavar="DIR",
        help=f"where question-set records are kept; without it, {settings.SETS_DIR.as_posix()}",
    )


def build_parser() -> argparse.ArgumentParser:
    """The arguments of the command line. Wrong arguments end the program with exit code 2."""
    # The table of the embedding models; `embedding` reaches no provider when it is imported, and
    # is imported here so that `runs` and `metrics`, which import this module, do not import it.
    from wixqa_rag import embedding

    parser = argparse.ArgumentParser(
        prog="python -m wixqa_rag",
        description="The dataset, the index and the audit of the WixQA study.",
    )
    groups = parser.add_subparsers(dest="group", metavar="GROUP", required=True)

    dataset = _add_group(groups, "dataset", "The local copy of the dataset at the pinned revision.")
    _add_command(
        dataset,
        "fetch",
        "dataset fetch",
        _dataset_fetch,
        "Fetch the dataset at the pinned revision into the default data directory.",
    )
    check = _add_command(
        dataset,
        "check",
        "dataset check",
        _dataset_check,
        "Check a data directory against its manifest.",
    )
    check.add_argument(
        "--data-dir",
        type=Path,
        metavar="DIR",
        help="the data directory to check; without it, the default data directory",
    )

    index = _add_group(groups, "index", "The retrieval index built from the corpus.")
    build = _add_command(
        index,
        "build",
        "index build",
        _index_build,
        "Build an index from the corpus of a data directory.",
    )
    build.add_argument("--index", required=True, metavar="ID", help="the index identifier")
    build.add_argument(
        "--data-dir",
        type=Path,
        metavar="DIR",
        help="the data directory to build from; without it, the default data directory",
    )
    build.add_argument(
        "--stand-in",
        type=Path,
        metavar="STAND_IN_DIR",
        help="a stand-in directory in place of the embedding provider; needs --data-dir",
    )
    build.add_argument(
        "--splitting",
        choices=tuple(splitting.RULES),
        default=splitting.RULE,
        metavar="RULE",
        help=f"the splitting rule, one of {', '.join(splitting.RULES)}; without it, "
        f"{splitting.RULE}",
    )
    build.add_argument(
        "--embedding-model",
        choices=tuple(embedding.MODELS),
        metavar="MODEL",
        help=f"the embedding model, one of {', '.join(embedding.MODELS)}, at its full size; "
        f"without it, {embedding.MODEL}",
    )
    build.set_defaults(wrong=_wrong_index_build)
    audit = _add_command(
        index,
        "audit",
        "audit",
        _index_audit,
        "Audit an index against a data directory.",
    )
    audit.add_argument("--index", required=True, metavar="ID", help="the index identifier")
    audit.add_argument(
        "--data-dir",
        type=Path,
        metavar="DIR",
        help="the data directory to audit against; without it, the default data directory",
    )
    audit.add_argument(
        "--json",
        type=Path,
        metavar="FILE",
        help="where the result is written; without it, data/audits/ID/<time>.json",
    )
    audit.add_argument("--set", metavar="V", help="the version of the question set to audit with")
    audit.add_argument(
        "--sets-dir",
        type=Path,
        metavar="DIR",
        help=f"where the record of --set is read; without it, {settings.SETS_DIR.as_posix()}",
    )
    audit.set_defaults(wrong=_wrong_index_audit)

    sets = _add_group(groups, "set", "The question sets: the golden set and the held-out sets.")
    build = _add_command(
        sets,
        "build",
        "set build",
        _set_build,
        "Produce a question set from a data directory by a rule and write its record.",
    )
    build.add_argument("--version", required=True, metavar="V", help="the version of the set")
    build.add_argument(
        "--role", required=True, choices=("golden", "held-out"), help="the role of the set"
    )
    build.add_argument(
        "--take",
        action="append",
        type=_take,
        metavar="PART=N",
        help="draw N questions from the question part PART; needs --seed",
    )
    build.add_argument("--seed", type=_seed, metavar="S", help="the seed of the draw")
    build.add_argument(
        "--complement-of",
        metavar="W",
        help="the set is the complement of the set W of the same sets directory",
    )
    _add_directories(build)
    build.set_defaults(wrong=_wrong_set_build)
    check = _add_command(
        sets,
        "check",
        "set check",
        _set_check,
        "Check the record of a question set against a data directory.",
    )
    check.add_argument("--version", required=True, metavar="V", help="the version of the set")
    _add_directories(check)

    # The parsed arguments hold the function of a command as `run`, so the option `--run`
    # is kept as `run_id`.
    runs = _add_group(
        groups, "run", "The runs of the pipeline and the records of the run registry."
    )
    report = _add_command(
        runs, "report", "run report", _run_report, "Print the numbers of one run."
    )
    report.add_argument("--run", dest="run_id", required=True, metavar="ID", help="the run")
    report.add_argument(
        "--per-question", action="store_true", help="also print one line for every question"
    )
    _add_registry(report)
    check_run = _add_command(
        runs,
        "check",
        "run check",
        _run_check,
        "Check one run record, or every run of the registry.",
    )
    check_run.add_argument(
        "--run", dest="run_id", metavar="ID", help="the run; without it, every run of the registry"
    )
    _add_registry(check_run)
    compare = _add_command(
        runs, "compare", "run compare", _run_compare, "Compare two runs on one question set."
    )
    compare.add_argument("--first", required=True, metavar="ID", help="the first run")
    compare.add_argument("--second", required=True, metavar="ID", help="the second run")
    _add_registry(compare)
    # A name of the wrong form and a budget that is not a number above 0 are step 1 of the
    # command, not wrong arguments, so both values are taken as typed.
    make = _add_command(
        runs,
        "make",
        "run make",
        _run_make,
        "Make one run of the pipeline on a question set and write its record.",
    )
    make.add_argument(
        "--config", type=Path, required=True, metavar="FILE", help="the pipeline config"
    )
    make.add_argument("--set", required=True, metavar="V", help="the version of the question set")
    make.add_argument(
        "--name", required=True, metavar="NAME", help="the name in the run identifier"
    )
    make.add_argument(
        "--budget-usd", metavar="X", help="the budget in US dollars; without it, 1.00"
    )
    make.add_argument(
        "--stand-in",
        type=Path,
        metavar="DIR",
        help="a stand-in directory in place of both providers",
    )
    make.add_argument(
        "--data-dir",
        type=Path,
        metavar="DIR",
        help="the data directory; without it, the default data directory",
    )
    make.add_argument(
        "--baseline",
        metavar="ID",
        help=(
            "the identifier of the baseline run; with it, the run is an experiment run when "
            "its config differs from the baseline's in one parameter, or a combination run "
            "when it differs in two or more, each measured by exactly one experiment run"
        ),
    )
    _add_models_dir(make)
    _add_registry(make)

    # The depth check of spec 006 (contracts/cli.md, "`retrieval depth`"). A name of the
    # wrong form and a budget that is not a number above 0 are step 1 of the command.
    retrieval = _add_group(groups, "retrieval", "Diagnostics of retrieval alone; not runs.")
    depth = _add_command(
        retrieval,
        "depth",
        "depth check",
        _retrieval_depth,
        "Record where the gold articles of a question set stand in the dense list, the "
        "keyword list and the fused list.",
    )
    depth.add_argument("--set", required=True, metavar="V", help="the version of the question set")
    depth.add_argument("--index", required=True, metavar="I", help="the index identifier")
    depth.add_argument(
        "--name", required=True, metavar="NAME", help="the name in the identifier of the result"
    )
    depth.add_argument(
        "--budget-usd",
        metavar="X",
        help="the budget in US dollars, not above 1.00; without it, 1.00",
    )
    depth.add_argument(
        "--stand-in",
        type=Path,
        metavar="DIR",
        help="a stand-in directory in place of the embedding provider",
    )
    depth.add_argument(
        "--data-dir",
        type=Path,
        metavar="DIR",
        help="the data directory; without it, the default data directory",
    )
    depth.add_argument(
        "--sets-dir",
        type=Path,
        metavar="DIR",
        help=f"where question-set records are kept; without it, {settings.SETS_DIR.as_posix()}",
    )
    depth.add_argument(
        "--out-dir",
        type=Path,
        metavar="DIR",
        help="the directory of results; without it, evals/diagnostics",
    )

    rerank = _add_group(
        groups, "rerank", "The files of a reranking recipe and the timing of its reranker."
    )
    fetch = _add_command(
        rerank,
        "fetch",
        "rerank fetch",
        _rerank_fetch,
        "Fetch the files of a reranking recipe and check them against the recipe.",
    )
    fetch.add_argument("--recipe", required=True, metavar="NAME", help="the reranking recipe")
    _add_models_dir(fetch)
    fetch.add_argument(
        "--rerankers-dir",
        type=Path,
        metavar="DIR",
        help="where the recipe records are; without it, evals/rerankers",
    )
    check_rerank = _add_command(
        rerank,
        "check",
        "rerank check",
        _rerank_check,
        "Score the longest passages of the index against the longest question twice, and time "
        "both rounds.",
    )
    check_rerank.add_argument(
        "--config", type=Path, required=True, metavar="FILE", help="the pipeline config"
    )
    check_rerank.add_argument(
        "--set", required=True, metavar="V", help="the version of the question set"
    )
    _add_models_dir(check_rerank)
    check_rerank.add_argument(
        "--stand-in",
        type=Path,
        metavar="DIR",
        help="a stand-in directory: the stand-in reranker, for the tests",
    )
    _add_directories(check_rerank)

    # The calibration set and the judge of spec 009 (contracts/cli.md). A name of the wrong
    # form, a size that is not even and a budget out of its range are refusals of the
    # command, not wrong arguments, so the values are taken as typed where they can be.
    calibration = _add_group(
        groups, "calibration", "The calibration sets of the judge, made from the golden set."
    )
    build_set = _add_command(
        calibration,
        "build",
        "calibration build",
        _calibration_build,
        "Build a calibration set from a golden question set by the rule known-labels-v1.",
    )
    build_set.add_argument(
        "--question-set", required=True, metavar="V", help="the version of the golden set"
    )
    build_set.add_argument(
        "--size", required=True, type=_seed, metavar="Q", help="the number of questions"
    )
    build_set.add_argument("--seed", required=True, type=_seed, metavar="S", help="the seed")
    build_set.add_argument("--name", required=True, metavar="NAME", help="the name of the set")
    build_set.add_argument(
        "--out-dir",
        type=Path,
        metavar="DIR",
        help=f"where the record is written; without it, {settings.CALIBRATION_DIR.as_posix()}",
    )
    _add_directories(build_set)
    check_set = _add_command(
        calibration,
        "check",
        "calibration check",
        _calibration_check,
        "Make every item of a calibration set again and compare it with the record.",
    )
    check_set.add_argument("--name", required=True, metavar="NAME", help="the name of the set")
    _add_calibration_dir(check_set)
    _add_directories(check_set)

    judge = _add_group(groups, "judge", "The judgings of a run and their reports.")
    make_judging = _add_command(
        judge,
        "make",
        "judge make",
        _judge_make,
        "Judge the answers of a run and the items of a calibration set, and record the "
        "judging beside the run.",
    )
    make_judging.add_argument("--run", dest="run_id", required=True, metavar="ID", help="the run")
    make_judging.add_argument(
        "--calibration-set", required=True, metavar="NAME", help="the calibration set"
    )
    make_judging.add_argument(
        "--judge-config", required=True, metavar="FILE", help="the judge config"
    )
    make_judging.add_argument(
        "--name", required=True, metavar="NAME", help="the name in the judging identifier"
    )
    make_judging.add_argument(
        "--budget-usd", metavar="X", help="the budget in US dollars, at most 2.00; without it, 2.00"
    )
    make_judging.add_argument(
        "--stand-in",
        metavar="DIR",
        help="a stand-in directory with judge.json in place of the judge",
    )
    make_judging.add_argument(
        "--other-than-baseline",
        action="store_true",
        help="in the registry of the study, judge a run that is not the current baseline of "
        "evals/baseline.json (the owner's explicit choice)",
    )
    _add_calibration_dir(make_judging)
    make_judging.add_argument(
        "--data-dir",
        type=Path,
        metavar="DIR",
        help="the data directory; without it, the default data directory",
    )
    _add_registry(make_judging)
    check_judging = _add_command(
        judge,
        "check",
        "judge check",
        _judge_check,
        "Check every judging of a run, or one.",
    )
    check_judging.add_argument("--run", dest="run_id", required=True, metavar="ID", help="the run")
    check_judging.add_argument("--judging", metavar="ID", help="one judging of the run")
    _add_calibration_dir(check_judging)
    check_judging.add_argument(
        "--data-dir",
        type=Path,
        metavar="DIR",
        help="the data directory; without it, the default data directory",
    )
    _add_registry(check_judging)
    report_judging = _add_command(
        judge,
        "report",
        "judge report",
        _judge_report,
        "Print TPR and TNR of a judging and the judge's figures, or why they are withheld.",
    )
    report_judging.add_argument("--run", dest="run_id", required=True, metavar="ID", help="the run")
    report_judging.add_argument("--judging", required=True, metavar="ID", help="the judging")
    report_judging.add_argument(
        "--threshold",
        metavar="FILE|none",
        help="the calibration threshold, or none; without it, "
        f"{settings.THRESHOLD_FILE.as_posix()} when it exists",
    )
    report_judging.add_argument(
        "--per-item",
        action="store_true",
        help="also list every item on which the verdict differs from its known label",
    )
    _add_calibration_dir(report_judging)
    report_judging.add_argument(
        "--data-dir",
        type=Path,
        metavar="DIR",
        help="the data directory; without it, the default data directory",
    )
    _add_registry(report_judging)

    baseline = _add_group(
        groups, "baseline", "The baselines of the study, recorded in evals/baseline.json."
    )
    check_baseline = _add_command(
        baseline,
        "check",
        "baseline check",
        _baseline_check,
        "Check evals/baseline.json, its runs in the registry, and that PROJECT.md agrees with it.",
    )
    check_baseline.add_argument(
        "--runs-dir",
        type=Path,
        metavar="DIR",
        help=f"the run registry; without it, {settings.RUNS_DIR.as_posix()}",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Read the command line, carry out the command and return its exit code."""
    parser = build_parser()
    arguments, unrecognized = parser.parse_known_args(argv)
    if unrecognized:
        message = "unrecognized arguments: " + " ".join(unrecognized)
        name = getattr(arguments, "verdict_name", None)
        if name is None:
            parser.error(message)
        return _wrong_arguments(name, message)
    # A command may look at its arguments together: `wrong` gives the reason, or None.
    wrong = getattr(arguments, "wrong", None)
    message = None if wrong is None else wrong(arguments)
    if message is not None:
        return _wrong_arguments(arguments.verdict_name, message)
    return carry_out(arguments.verdict_name, lambda: arguments.run(arguments))
