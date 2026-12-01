"""`run make --baseline` with two or more changed parameters (task T015 of
specs/008-exp-combination/tasks.md): `making.command` of `src/wixqa_rag/making.py` and the help
text of `src/wixqa_rag/cli.py`.

Covers:

- contracts/cli.md, "`run make --baseline ID` with two or more changed parameters", and
  data-model.md, "Step 10a, row g": the lines `baseline:`, `combination: <n> parameters` and
  one `changed parameter: <path>, <baseline value> -> <value>, measured by <run id>` per
  parameter, in the order of the dotted paths, stand where the lines of an experiment run
  stand: after `audit outcome:` (and after `keyword side:` for the method `hybrid-rrf-v1`)
  and before `reranking:` and the bounds; the values written as JSON;
- contracts/records.md, "`run.json` of the combination run": `config.experiment` `null`
  followed by `config.combination` as the last two keys of `config`, the keys of the entry and
  of each item in their order; FR-006: the record of a run without `--baseline`, and of an
  experiment run with one parameter, is key for key what it is before this feature, with no
  key `combination`;
- FR-004 and contracts/cli.md, "The refusals of AC-005": a refused combination prints every
  reason line and `run make: refused`, ends with exit code 2, and writes nothing under the
  runs directory or next to it (spec 3's working place `<runs directory>.writing`);
- research.md, section 13, point 7: the help text of `--baseline` says that with it the run is
  an experiment run or a combination run.

**How the runs are made.** `Pool` (tests/unit/_combination_helpers.py) makes, once for the
module and without the store, the baseline `base` and the measuring runs `k4` and `rerank`.
Each test copies the runs it needs into a runs directory of its own under the temporary
repository root and types `making.command` there with the config `harness-rerank-k4.json`
(k = 4 and the recipe `stand-in-rerank-n6`) and the short limits of the pool, naming `base`
as its baseline. These runs use dense search, so their output has no line `keyword side:`;
the place of the lines after `keyword side:` in a run of the method `hybrid-rrf-v1` is
checked on the store by the second test of tests/acceptance/test_s8_ac_001_combination_run.py,
which reads the output of AC-001 against contracts/cli.md. So no test here needs the store,
and none carries the marker `store`.

What fails before spec 8 is implemented: the combination is refused with spec 004's line of
row g alone, the record has no combination entry, and the help text names only the
experiment run. The tests of the records of a run without a baseline and of an experiment run
hold today; they are kept because FR-006 requires that they stay so.
"""

import contextlib
import importlib
import io
import json
import subprocess
import sys
from pathlib import Path

import pytest
from _combination_helpers import Pool, write_quick_config

# The keys of `run.json` and of its `config` before this feature, for a run made with
# stand-ins (specs 2, 3, 004 and 007; a run with a recipe adds `reranking_recipe` and
# `reranking_runtime` after `stand_ins`).
RUN_KEYS = [
    "run_id",
    "started_at",
    "commit",
    "uncommitted_changes",
    "pipeline_config",
    "stand_ins",
    "budget_usd",
    "spent_usd",
    "bound_of_a_question_usd",
    "calls_at_bound",
    "calls_above_bound",
    "replies_off_price",
    "config",
]
CONFIG_KEYS = [
    "dataset",
    "question_set",
    "index",
    "models",
    "prompts",
    "retrieval",
    "reranking",
    "context",
    "generation",
    "limits",
    "seeds",
    "concurrency",
    "prices",
    "experiment",
]


@pytest.fixture(scope="module")
def pool(tmp_path_factory):
    made = Pool(tmp_path_factory, "making-combination")
    yield made
    made.close()


class Typed:
    def __init__(self, exit_code: int, stdout: str) -> None:
        self.exit_code = exit_code
        self.lines = stdout.splitlines()


counter = iter(range(1000))


def a_registry(pool: Pool, *names: str) -> Path:
    """A runs directory of its own under `data/` of the temporary root, with copies of the
    named runs; returned as the relative path that `--runs-dir` would give."""
    relative = Path("data") / f"runs-{next(counter)}"
    pool.registry(pool.root / relative, *names)
    return relative


def make(pool: Pool, runs_dir: Path, source: str, name: str, baseline: str | None) -> Typed:
    making = importlib.import_module("wixqa_rag.making")
    config_file = write_quick_config(pool.world, source, name, {})
    arguments = pool.world.arguments(config_file=config_file, name=name, runs_dir=runs_dir)
    if baseline is not None:
        arguments["baseline"] = baseline
    output = io.StringIO()
    with contextlib.redirect_stdout(output):
        exit_code = making.command(**arguments)
    return Typed(exit_code, output.getvalue())


def files_below(pool: Pool) -> dict[str, bytes]:
    """Every file and directory below `data/` of the temporary root."""
    data = pool.root / "data"
    return {
        path.relative_to(data).as_posix() + ("/" if path.is_dir() else ""): (
            b"" if path.is_dir() else path.read_bytes()
        )
        for path in sorted(data.rglob("*"))
    }


def the_combination(pool: Pool):
    """The combination of `harness-rerank-k4.json` on `base`, with `k4` and `rerank` in its
    runs directory."""
    runs_dir = a_registry(pool, "base", "k4", "rerank")
    typed = make(pool, runs_dir, "harness-rerank-k4", "comb", pool.id("base"))
    assert typed.exit_code == 0, (
        "the combination of reranking.enabled and retrieval.top_k, each measured once, is "
        "made: exit code 0 expected, got " + str(typed.exit_code) + "\n" + "\n".join(typed.lines)
    )
    made = [
        path.name
        for path in (pool.root / runs_dir).iterdir()
        if path.name not in {pool.id("base"), pool.id("k4"), pool.id("rerank")}
    ]
    assert len(made) == 1, made
    return runs_dir, made[0], typed


# =============================================================================================
# The output
# =============================================================================================


def test_the_lines_of_the_combination_stand_where_those_of_an_experiment_run_stand(pool):
    """contracts/cli.md: `baseline:`, `combination:` and the `changed parameter:` lines in
    the order of the dotted paths, after `audit outcome:` and before `reranking:`."""
    _, run, typed = the_combination(pool)
    names = [line.split(": ", 1)[0] for line in typed.lines]
    at = names.index("audit outcome")
    assert names[at + 1 : at + 7] == [
        "baseline",
        "combination",
        "changed parameter",
        "changed parameter",
        "reranking",
        "bound of an embedding call",
    ], typed.lines
    assert typed.lines[at + 1 : at + 6] == [
        f"baseline: {pool.id('base')}",
        "combination: 2 parameters",
        'changed parameter: reranking.enabled, false -> "stand-in-rerank-n6", measured by '
        f"{pool.id('rerank')}",
        f"changed parameter: retrieval.top_k, 3 -> 4, measured by {pool.id('k4')}",
        "reranking: stand-in-rerank-n6, 6 candidates, first 4 to generation",
    ]
    assert typed.lines[-1] == "run make: done"
    assert "record check: passed" in typed.lines


# =============================================================================================
# The record
# =============================================================================================


def test_the_record_has_experiment_null_followed_by_combination(pool):
    """contracts/records.md: "as the last two keys of `config`, in this order, and the keys of
    each item in the order shown"."""
    runs_dir, run, _ = the_combination(pool)
    document = json.loads((pool.root / runs_dir / run / "run.json").read_text(encoding="utf-8"))
    config = document["config"]
    assert list(config) == [*CONFIG_KEYS, "combination"]
    assert config["experiment"] is None
    assert config["combination"] == {
        "baseline": pool.id("base"),
        "changes": [
            {
                "parameter": "reranking.enabled",
                "baseline_value": False,
                "value": "stand-in-rerank-n6",
                "experiment_run": pool.id("rerank"),
            },
            {
                "parameter": "retrieval.top_k",
                "baseline_value": 3,
                "value": 4,
                "experiment_run": pool.id("k4"),
            },
        ],
    }
    assert list(config["combination"]) == ["baseline", "changes"]
    for item in config["combination"]["changes"]:
        assert list(item) == ["parameter", "baseline_value", "value", "experiment_run"]


@pytest.mark.parametrize("name", ["base", "k4"])
def test_a_run_without_baseline_or_with_one_parameter_is_recorded_as_before(pool, name):
    """FR-006: "The record of a run that is not a combination run has no combination entry,
    so that it is written exactly as before this feature"."""
    document = pool.run_document(name)
    assert list(document) == RUN_KEYS
    assert list(document["config"]) == CONFIG_KEYS, "no key `combination`"
    if name == "k4":
        assert document["config"]["experiment"] == {
            "baseline": pool.id("base"),
            "parameter": "retrieval.top_k",
            "baseline_value": 3,
            "value": 4,
        }
    else:
        assert document["config"]["experiment"] is None


# =============================================================================================
# A refused combination
# =============================================================================================


def test_a_refused_combination_prints_every_reason_and_writes_nothing(pool):
    """FR-004; contracts/cli.md: `reranking.enabled` has no measuring run in a runs directory
    that holds `base` and `k4` alone, so the run is refused with spec 004's line of row g and
    the line of that parameter; nothing is written under the runs directory or next to it."""
    runs_dir = a_registry(pool, "base", "k4")
    before = files_below(pool)
    typed = make(pool, runs_dir, "harness-rerank-k4", "refused", pool.id("base"))
    base = pool.id("base")

    assert typed.exit_code == 2, typed.lines
    reasons = [line for line in typed.lines if line.startswith("reason: ")]
    assert reasons == [
        f"reason: the config differs from the baseline {base} in 2 parameters: "
        "reranking.enabled, retrieval.top_k; an experiment run differs in exactly one",
        f"reason: no experiment run on the baseline {base} measured reranking.enabled with "
        'these values: false -> "stand-in-rerank-n6"',
    ]
    assert typed.lines[-1] == "run make: refused"
    assert not [
        line
        for line in typed.lines
        if line.split(": ", 1)[0] in ("baseline", "combination", "changed parameter")
        or line.startswith("status,")
    ], typed.lines
    assert files_below(pool) == before, "a refused run writes nothing below data/"
    assert not (pool.root / f"{runs_dir}.writing").exists()


# =============================================================================================
# The help text
# =============================================================================================


def test_the_help_text_of_baseline_names_the_combination_run():
    """research.md, section 13, point 7: "with it, the run is an experiment run or a
    combination run"; contracts/cli.md: "The help text says so"."""
    done = subprocess.run(
        [sys.executable, "-m", "wixqa_rag", "run", "make", "--help"],
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    assert done.returncode == 0, done.stderr
    text = " ".join(done.stdout.split())
    # The last `--baseline ID` of the text is the option's own line, after the usage line.
    at = text.rfind("--baseline ID")
    assert at >= 0, done.stdout
    option = text[at : text.find(" --", at + 1)]
    assert "experiment run" in option and "combination run" in option, (
        f"the help text of --baseline names the experiment run and the combination run; it is "
        f"{option!r}"
    )
