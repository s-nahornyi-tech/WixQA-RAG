"""The option `--baseline` of `run make` and step 10a (task T015 of
specs/004-exp-more-passages/tasks.md, and the unit tests of step 10a that plan.md, "Project
Structure", names): `build_parser` and `main` of `src/wixqa_rag/cli.py`, and `command` of
`src/wixqa_rag/making.py` with the keyword `baseline`, in a temporary repository root with
doubles for the audit and the store.

Covers:

- contracts/cli.md, "`run make --baseline ID`": the option and its value; with it, step 10a
  runs after step 10; a reason of step 10a ends the command with `run make: refused` and exit
  code 2, after every reason line of the step; the two result lines `baseline:` and
  `changed parameter:` after `audit outcome:` and before the bounds, the values written with
  `json.dumps`; the output of a refusal line by line;
- contracts/records.md, "Python names": `making.command(..., baseline=None)`; "with `None`,
  nothing differs from spec 3";
- data-model.md, "Step 10a": "between step 10 and step 11"; "nothing is retrieved, no model is
  called and nothing is written"; the experiment block in `run.json` in place of `null`;
  the baseline is looked for in the runs directory of the run;
- spec.md, FR-002 to FR-006 and SC-002: without a baseline the run is made, recorded and
  reported exactly as before this feature, `config.experiment` is `null` and no line
  `baseline:` or `changed parameter:` is printed.

The doubles are those of `World` in tests/unit/_skeleton_helpers.py: no store, no provider,
no key. The temporary root is a Git checkout, so that a record can name the commit of its
code; `data/` is ignored there. The runs use copies of the example configs with a time limit
of 0.3 seconds (`World.quick_config`), so that the question whose generation does not answer
in time costs a third of a second.

What fails before spec 4 is implemented: the parser does not know `--baseline`, and
`making.command` takes no keyword `baseline`. The tests of a run without a baseline pass
today; they are kept because FR-006 requires that this stays so.
"""

import json
from pathlib import Path

import pytest
from _skeleton_helpers import World, example_config, make_checkout, read_json

# Spec 3's contracts/cli.md, "`run make`": the result lines of a complete run made with
# stand-ins, by the text before the value.
LINES_OF_A_RUN = [
    "run",
    "config",
    "stand-ins",
    "question set",
    "questions",
    "index",
    "audit outcome",
    "bound of an embedding call",
    "bound of a generation call",
    "bound of a question",
    "status, all questions",
    "questions asked",
    "questions not asked",
    "answers cut off",
    "calls counted at their bound",
    "calls above their bound",
    "replies off price",
    "budget_usd",
    "spent_usd",
    "record",
    "record check",
    "run make",
]
# contracts/cli.md: the same lines for an experiment run, with the two lines after
# `audit outcome:`.
LINES_OF_AN_EXPERIMENT_RUN = [
    *LINES_OF_A_RUN[:7],
    "baseline",
    "changed parameter",
    *LINES_OF_A_RUN[7:],
]
# contracts/cli.md, the refusal of AC-003, by the text before the value.
LINES_OF_A_REFUSAL = [
    "run",
    "config",
    "stand-ins",
    "question set",
    "questions",
    "index",
    "audit outcome",
    "reason",
    "run make",
]


@pytest.fixture
def world(temporary_root, monkeypatch):
    """The temporary root as a Git checkout, with its doubles; see `World`."""
    found = World(temporary_root)
    found.commit = make_checkout(temporary_root, ignore=("data/",))
    try:
        found.settle(monkeypatch)
    except ImportError as error:
        found.missing = error
    return found


def typed(world, capsys, **changes):
    """Type the command; it fails while a module of the pipeline does not exist."""
    missing = getattr(world, "missing", None)
    if missing is not None:
        pytest.fail(f"a module of the pipeline does not exist yet: {missing}")
    return world.command(capsys, **changes)


def quick(world, source: str = "harness", **changes) -> Path:
    """A quick copy of an example config, named `<source>-quick` and, with changes,
    `<source>-quick-<the last part of each changed path>`; `changes` maps a dotted path,
    written with `__` for the dot, to its value."""
    file = world.quick_config(source)
    if not changes:
        return file
    document = read_json(world.root / file)
    for key, value in changes.items():
        target = document
        *parents, last = key.split("__")
        for part in parents:
            target = target[part]
        target[last] = value
    document["name"] = "-".join([document["name"], *(key.split("__")[-1] for key in changes)])
    document["name"] = document["name"].replace("_", "-")
    return world.write_config(document)


def made_baseline(world, capsys, config: Path | None = None, **changes) -> str:
    """Make the run `base` without a baseline and return its identifier."""
    result = typed(world, capsys, config_file=config or quick(world), name="base", **changes)
    assert result.exit_code == 0, result.stdout
    assert result.last_line == "run make: done"
    return result.value("run")


def line_names(result) -> list[str]:
    return [line.split(": ", 1)[0] for line in result.lines]


# =============================================================================================
# The option on the command line
# =============================================================================================


def test_run_make_takes_the_option_baseline_with_its_value():
    """contracts/cli.md: `run make ... [--baseline ID]`. The parser knows the option and
    keeps its value as typed."""
    from wixqa_rag import cli

    arguments, unknown = cli.build_parser().parse_known_args(
        [
            "run",
            "make",
            "--config",
            "tests/data/configs/harness-k4.json",
            "--set",
            "harness",
            "--name",
            "k4",
            "--baseline",
            "20261201T093000Z-base",
        ]
    )
    assert unknown == [], f"the parser does not know {unknown}"
    assert arguments.baseline == "20261201T093000Z-base"


def test_without_the_option_the_baseline_is_none():
    from wixqa_rag import cli

    arguments, unknown = cli.build_parser().parse_known_args(
        ["run", "make", "--config", "c.json", "--set", "harness", "--name", "k4"]
    )
    assert unknown == []
    assert getattr(arguments, "baseline", "absent") is None, (
        "contracts/records.md: the keyword `baseline` is the identifier given with "
        "`--baseline`, or `None`"
    )


def test_the_command_line_passes_the_baseline_as_the_keyword_baseline(
    temporary_root, monkeypatch, capsys
):
    """contracts/records.md, "Python names": `making.command(..., baseline=None)`; the
    keyword `baseline` is the identifier given with `--baseline`. tasks.md, T019: cli.py
    passes it "as the keyword `baseline` of `making.command`"."""
    from wixqa_rag import cli, making

    calls: list[dict] = []

    def recorded(*arguments, **keywords):
        calls.append(keywords)
        return 0

    monkeypatch.chdir(temporary_root)
    monkeypatch.setattr(making, "command", recorded)
    exit_code = cli.main(
        [
            "run",
            "make",
            "--config",
            "c.json",
            "--set",
            "harness",
            "--name",
            "k4",
            "--baseline",
            "20261201T093000Z-base",
        ]
    )
    assert exit_code == 0, capsys.readouterr().out
    assert len(calls) == 1 and calls[0].get("baseline") == "20261201T093000Z-base", calls


# =============================================================================================
# A run that names no baseline is the run of spec 3 (FR-006)
# =============================================================================================


def test_a_run_without_a_baseline_records_no_experiment_and_prints_no_new_line(world, capsys):
    """tasks.md, T015; FR-005 and FR-006: without `--baseline` the record's
    `config.experiment` is `null`, no line `baseline:` or `changed parameter:` is printed,
    and the result lines are those of spec 3. Passes before spec 4: kept for FR-006."""
    result = typed(world, capsys, config_file=quick(world), name="base")
    assert result.exit_code == 0, result.stdout
    assert line_names(result) == LINES_OF_A_RUN
    assert not [
        line for line in result.lines if line.startswith(("baseline:", "changed parameter:"))
    ]
    run = result.value("run")
    document = read_json(world.runs_dir / run / "run.json")
    assert "experiment" in document["config"] and document["config"]["experiment"] is None


def test_a_run_with_the_keyword_baseline_none_is_the_run_without_one(world, capsys):
    """contracts/records.md, "Python names": "with `None`, nothing differs from spec 3"."""
    result = typed(world, capsys, config_file=quick(world), name="base", baseline=None)
    assert result.exit_code == 0, result.stdout
    assert line_names(result) == LINES_OF_A_RUN
    document = read_json(world.runs_dir / result.value("run") / "run.json")
    assert document["config"]["experiment"] is None


# =============================================================================================
# An experiment run (step 10a holds)
# =============================================================================================


def test_an_experiment_run_prints_the_baseline_and_the_changed_parameter(world, capsys):
    """contracts/cli.md: `baseline: <ID>` and `changed parameter: <path>, <baseline value as
    JSON> -> <value as JSON>` after `audit outcome:` and before the bounds; the rest as for a
    run without a baseline."""
    base = made_baseline(world, capsys)
    result = typed(
        world, capsys, config_file=quick(world, retrieval__top_k=4), name="k4", baseline=base
    )
    assert result.exit_code == 0, result.stdout
    assert result.last_line == "run make: done"
    assert line_names(result) == LINES_OF_AN_EXPERIMENT_RUN
    assert result.value("baseline") == base
    assert result.value("changed parameter") == "retrieval.top_k, 3 -> 4"
    assert result.value("record check") == "passed"


def test_an_experiment_run_writes_the_experiment_block_into_its_record(world, capsys):
    """data-model.md, "The experiment block of a run record", and FR-002: the record names
    the baseline, the parameter and both values, as JSON numbers; everything else of
    `config` is the config of the run."""
    base = made_baseline(world, capsys)
    result = typed(
        world, capsys, config_file=quick(world, retrieval__top_k=4), name="k4", baseline=base
    )
    assert result.exit_code == 0, result.stdout
    document = read_json(world.runs_dir / result.value("run") / "run.json")
    experiment = document["config"]["experiment"]
    assert experiment == {
        "baseline": base,
        "parameter": "retrieval.top_k",
        "baseline_value": 3,
        "value": 4,
    }
    assert list(experiment) == ["baseline", "parameter", "baseline_value", "value"]
    assert type(experiment["baseline_value"]) is int and type(experiment["value"]) is int
    assert document["config"]["retrieval"]["top_k"] == 4
    assert document["pipeline_config"] == "harness-quick-top-k"


def test_the_values_of_the_changed_parameter_are_written_as_json(world, capsys):
    """contracts/cli.md: "The values after `changed parameter:` are written as JSON with
    `json.dumps`": a text in quotation marks, a number in its JSON form."""
    base = made_baseline(world, capsys)
    result = typed(
        world,
        capsys,
        config_file=quick(world, prompts__no_answer="I do not know."),
        name="text",
        baseline=base,
    )
    assert result.exit_code == 0, result.stdout
    assert result.value("changed parameter") == (
        f"prompts.no_answer, {json.dumps("I don't know.")} -> {json.dumps('I do not know.')}"
    )

    result = typed(
        world,
        capsys,
        config_file=quick(world, limits__retry_wait_seconds=0.02),
        name="wait",
        baseline=base,
    )
    assert result.exit_code == 0, result.stdout
    assert result.value("changed parameter") == "limits.retry_wait_seconds, 0.01 -> 0.02"


# =============================================================================================
# A refusal of step 10a: nothing retrieved, no model called, nothing written
# =============================================================================================


def assert_nothing_done(world, before: dict, searches: int, calls: int) -> None:
    assert len(world.searches) == searches, "FR-004: nothing is retrieved"
    assert len(world.model_calls) == calls, "FR-004: no model is called"
    assert world.held() == before, "FR-004: nothing is recorded; the runs directory is as it was"


def test_a_config_with_two_changes_is_refused_before_anything_is_retrieved(world, capsys):
    """AC-003 on the doubles; contracts/cli.md, "A refusal, the command of AC-003": the lines
    up to `audit outcome:`, the reason of row g, and `run make: refused` with exit code 2."""
    base = made_baseline(world, capsys)
    before, searches, calls = world.held(), len(world.searches), len(world.model_calls)
    result = typed(
        world,
        capsys,
        config_file=quick(world, retrieval__top_k=4, generation__max_output_tokens=200),
        name="two",
        baseline=base,
    )
    assert result.exit_code == 2
    assert result.last_line == "run make: refused"
    assert line_names(result) == LINES_OF_A_REFUSAL
    assert result.reasons == [
        f"the config differs from the baseline {base} in 2 parameters: "
        "generation.max_output_tokens, retrieval.top_k; an experiment run differs in exactly one"
    ]
    assert_nothing_done(world, before, searches, calls)


def test_a_config_with_no_change_is_refused(world, capsys):
    """AC-004 on the doubles: row f."""
    config = quick(world)
    base = made_baseline(world, capsys, config)
    before, searches, calls = world.held(), len(world.searches), len(world.model_calls)
    result = typed(world, capsys, config_file=config, name="same", baseline=base)
    assert result.exit_code == 2
    assert result.last_line == "run make: refused"
    assert result.reasons == [
        f"the config does not differ from the baseline {base} in any parameter"
    ]
    assert_nothing_done(world, before, searches, calls)


def test_a_baseline_is_looked_for_in_the_runs_directory_of_the_run(world, capsys):
    """contracts/cli.md: `--baseline ID` is "a run of the runs directory of this run
    (`--runs-dir`)". A baseline recorded in `data/runs` does not exist for a run written to
    `data/other-runs`: row a, with that directory."""
    base = made_baseline(world, capsys)
    before, searches, calls = world.held(), len(world.searches), len(world.model_calls)
    result = typed(
        world,
        capsys,
        config_file=quick(world, retrieval__top_k=4),
        name="k4",
        baseline=base,
        runs_dir=Path("data/other-runs"),
    )
    assert result.exit_code == 2
    assert result.last_line == "run make: refused"
    assert result.reasons == [f"the baseline {base} does not exist in data/other-runs"]
    assert_nothing_done(world, before, searches, calls)
    assert not (world.root / "data" / "other-runs").exists() or not any(
        (world.root / "data" / "other-runs").iterdir()
    ), "nothing is written to the runs directory of the refused run"


def test_every_reason_of_the_step_is_printed_before_the_verdict(world, capsys):
    """contracts/cli.md: "a reason of step 10a ends the command with `run make: refused` and
    exit code 2, after every reason line of the step". A baseline that does not exist, for a
    run on the held-out set `harness-hxc`: rows a and d, in the order of the table, then the
    verdict."""
    made_baseline(world, capsys)
    before, searches, calls = world.held(), len(world.searches), len(world.model_calls)
    result = typed(
        world,
        capsys,
        config_file=quick(world, retrieval__top_k=4),
        question_set="harness-hxc",
        name="held",
        baseline="20261101T100000Z-no-such-run",
    )
    assert result.exit_code == 2
    assert result.last_line == "run make: refused"
    assert result.reasons == [
        "the baseline 20261101T100000Z-no-such-run does not exist in data/runs",
        "the run is an experiment on the held-out set harness-hxc; "
        "an experiment run is made on a golden set",
    ]
    reasons_at = [number for number, line in enumerate(result.lines) if line.startswith("reason: ")]
    assert reasons_at == [len(result.lines) - 3, len(result.lines) - 2]
    assert_nothing_done(world, before, searches, calls)


def test_an_incomplete_baseline_is_refused(world, capsys):
    """AC-006 on the doubles: row c. The budget example of spec 3: with `harness-budget` and
    a budget of 0.012 the run asks 3 of the 8 questions."""
    stopped = typed(
        world,
        capsys,
        config_file=quick(world, "harness-budget"),
        name="stopped",
        budget_usd="0.012",
    )
    assert stopped.exit_code == 3, stopped.stdout
    baseline = stopped.value("run")
    before, searches, calls = world.held(), len(world.searches), len(world.model_calls)
    result = typed(
        world,
        capsys,
        config_file=quick(world, "harness-budget", retrieval__top_k=4),
        name="on-stopped",
        baseline=baseline,
    )
    assert result.exit_code == 2
    assert result.last_line == "run make: refused"
    assert result.reasons == [
        f"the baseline {baseline} is an incomplete run: 3 of 8 questions asked"
    ]
    assert_nothing_done(world, before, searches, calls)


# =============================================================================================
# Where step 10a stands: after step 10, before step 11
# =============================================================================================


def test_step_10_comes_before_step_10a(world, capsys):
    """data-model.md: step 10a stands between step 10 and step 11. A config whose embedding
    model is not that of the index is refused by step 10, with its reason alone, even when
    it also differs from the baseline in two parameters."""
    base = made_baseline(world, capsys)
    document = example_config("harness-other-embedding")
    document["name"] = "other-embedding-quick"
    document["limits"] = read_json(world.root / quick(world))["limits"]
    config = world.write_config(document)
    result = typed(world, capsys, config_file=config, name="other", baseline=base)
    assert result.exit_code == 2
    assert result.last_line == "run make: refused"
    assert result.reasons == [
        "the config names the embedding model other-embedding, "
        "the index harness was built with stand-in-embedding"
    ]


def test_step_10a_comes_before_step_11(world, capsys):
    """data-model.md: step 10a stands before step 11, the budget. A budget too small for one
    question and a config with two changes: the reason of step 10a, not that of the
    budget."""
    base = made_baseline(world, capsys)
    result = typed(
        world,
        capsys,
        config_file=quick(world, retrieval__top_k=4, generation__max_output_tokens=200),
        name="two",
        baseline=base,
        budget_usd="0.000001",
    )
    assert result.exit_code == 2
    assert result.last_line == "run make: refused"
    assert result.reasons == [
        f"the config differs from the baseline {base} in 2 parameters: "
        "generation.max_output_tokens, retrieval.top_k; an experiment run differs in exactly one"
    ]


def test_the_lines_of_step_10a_follow_the_audit_and_precede_the_bounds(world, capsys):
    """research.md, section 2: "The two new lines then follow `index:` and `audit outcome:`";
    the bounds come after them."""
    base = made_baseline(world, capsys)
    result = typed(
        world, capsys, config_file=quick(world, retrieval__top_k=4), name="k4", baseline=base
    )
    assert result.exit_code == 0, result.stdout
    names = line_names(result)
    at = names.index("audit outcome")
    assert names[at + 1 : at + 4] == ["baseline", "changed parameter", "bound of an embedding call"]
