"""Difference 22 of the check of a run record, the check of a combination run (task T014 of
specs/008-exp-combination/tasks.md): `runs.examine` and `runs.check` of
`src/wixqa_rag/runs.py`, on records built from a combination run made with stand-ins.

Covers:

- data-model.md, "The check of a run record: difference 22", examined for a record whose
  `config` has the key `combination`: the form of the entry; `config.experiment` not `null`;
  a run not on a golden set; the baseline (the lines of differences 13, 14 and 20); the
  parameters named against the parameters that differ, and the recorded values against the
  two configs; each named measuring run; contracts/cli.md, "The lines of difference 22": one
  record for each line of its table, each reported with its text;
- FR-007: "The check does not look for further measuring runs"; "The check of the registry
  passes only when every combination run in it passes"; "A run that is not a combination run
  MUST be checked exactly as before this feature"; research.md, section 13, point 5: a
  record with no key `combination` is not examined by difference 22;
- data-model.md, "The measuring run of a changed parameter", step 3: "A run is never
  examined again inside its own check, so two records that name each other cannot make the
  check loop": the check ends, with the lines of the contract, when two combination records
  name each other, or one names itself, as a measuring run (added after the code, at the
  request of the code review of d3cc37b);
- data-model.md, "The combination entry", rule 3: `combination` is not a parameter:
  `runs.config_differences` and the leaves of a config leave it out, as they leave out
  `experiment`;
- contracts/cli.md, "`run check`", "One run": `run check --run` of a combination run prints
  `baseline: <id>` and `combination: <n> parameters` after `question set:` and
  `questions:`; when `changes` is not a list the line `combination:` is left out.

**How the records are built.** `Pool` (tests/unit/_combination_helpers.py) makes, once for the
module and without the store, the baseline `base`, the measuring runs `k4` (`retrieval.top_k`,
3 -> 4) and `rerank` (`reranking.enabled`, `false` -> `"stand-in-rerank-n6"`), and the
combination run `comb` of `harness-rerank-k4.json` on `base`, with the other runs of its table.
Each test copies the runs it needs into a registry of its own, changes the copy of `comb` or
of another run by hand as its case says, and examines it. A change of the record can make the
check report further differences; each test asks for the line of its case.

**Readings these tests rest on**, where contracts/cli.md leaves the words open: an item of
`changes` that lacks one of its four fields is reported with a line that names
`config.combination.changes[<i>]`, read as either the line of a missing field or the line of
an item that is not an object with its four fields; `changes` that is not a list is reported
with a `run.json` line that names `config.combination`.

What fails before spec 8 is implemented: the run `comb` cannot be made, because step 10a
refuses a config that differs from its baseline in two parameters; every test that reads it
fails with the reason the pool records. The tests of `config_differences` fail because it
counts the leaves of `combination` as parameters.
"""

import importlib
import json
from pathlib import Path

import pytest
from _combination_helpers import (
    Pool,
    as_made,
    change_run,
    change_summary,
    copy_run,
    copy_with_a_combination_entry,
    read_run,
)

NO_SUCH_RUN = "20261101T100000Z-no-such-run"


@pytest.fixture(scope="module")
def pool(tmp_path_factory):
    made = Pool(tmp_path_factory, "difference-22")
    yield made
    made.close()


def runs():
    return importlib.import_module("wixqa_rag.runs")


class Registry:
    """A registry of one test with copies of runs of the pool; `comb` among them."""

    def __init__(self, pool: Pool, directory: Path, *others: str, comb: bool = True) -> None:
        self.pool = pool
        self._directory = directory
        self._others = ("comb", *others) if comb else others
        self._made = False

    @property
    def directory(self) -> Path:
        """The registry, made on first use, so that a test fails, rather than errs, when a
        run of the pool could not be made."""
        if not self._made:
            self.pool.registry(self._directory, "base", "k4", "rerank", *self._others)
            self._made = True
        return self._directory

    @property
    def comb(self) -> str:
        return self.pool.id("comb")

    @property
    def base(self) -> str:
        return self.pool.id("base")

    def id(self, name: str) -> str:
        return self.pool.id(name)

    def change_comb(self, change) -> dict:
        return change_run(self.directory, self.comb, change)

    def change_combination(self, change) -> dict:
        return self.change_comb(lambda document: change(document["config"]["combination"]))

    def differences(self, run: str | None = None) -> list[str]:
        examination = runs().examine(run or self.comb, self.directory, self.pool.sets)
        return list(examination.differences)

    def asked(self, run: str) -> tuple[int, int]:
        lines = (self.directory / run / "results.jsonl").read_text(encoding="utf-8").splitlines()
        statuses = [json.loads(line)["status"] for line in lines]
        return sum(1 for status in statuses if status != "not_asked"), len(statuses)


@pytest.fixture
def registry(pool, tmp_path) -> Registry:
    return Registry(pool, tmp_path / "runs")


def including(differences: list[str], text: str) -> None:
    assert text in differences, f"the check reports `{text}`; it reports {differences}"


def the_change(combination: dict, parameter: str) -> dict:
    (found,) = [item for item in combination["changes"] if item["parameter"] == parameter]
    return found


# =============================================================================================
# The record as it is made
# =============================================================================================


def test_the_combination_run_as_made_names_its_baseline_and_two_changes(registry):
    """FR-006: the record of the combination run made with stand-ins; the basis of every case
    below."""
    config = read_run(registry.directory, registry.comb)["config"]
    assert config["experiment"] is None
    assert config["combination"] == {
        "baseline": registry.base,
        "changes": [
            {
                "parameter": "reranking.enabled",
                "baseline_value": False,
                "value": "stand-in-rerank-n6",
                "experiment_run": registry.id("rerank"),
            },
            {
                "parameter": "retrieval.top_k",
                "baseline_value": 3,
                "value": 4,
                "experiment_run": registry.id("k4"),
            },
        ],
    }


def test_the_combination_run_as_made_passes_its_check(registry):
    assert registry.differences() == []


def test_the_check_does_not_look_for_further_measuring_runs(pool, tmp_path):
    """FR-007 and the edge case of a later experiment run: a second measuring run of
    `retrieval.top_k` in the registry does not make the record of the combination fail."""
    registry = Registry(pool, tmp_path / "runs", "k4b")
    assert registry.differences() == []


@pytest.mark.parametrize("name", ["base", "k4", "rerank"])
def test_a_record_without_combination_is_checked_as_before(pool, tmp_path, name):
    """FR-007: the baseline and the two experiment runs pass, as they did."""
    registry = Registry(pool, tmp_path / "runs", comb=False)
    assert registry.differences(registry.id(name)) == []


def test_a_record_without_combination_gets_no_line_of_difference_22(pool, tmp_path):
    """research.md, section 13, point 5: a record with no key `combination` is not examined
    by difference 22; an experiment run with a wrong value gets spec 004's line and no line
    of a combination."""
    registry = Registry(pool, tmp_path / "runs", comb=False)
    k4 = registry.id("k4")
    change_run(
        registry.directory, k4, lambda document: document["config"]["experiment"].update(value=5)
    )
    found = registry.differences(k4)
    including(found, "the experiment records the value 5 for retrieval.top_k, the config has 4")
    assert not [text for text in found if "combination" in text], found


# =============================================================================================
# `combination` is not a parameter
# =============================================================================================


def test_config_differences_leaves_out_combination(pool):
    """data-model.md, "The combination entry", rule 3: `config_differences` leaves out
    `combination` as it leaves out `experiment`; written by hand, so it fails on the leaves
    and not on a missing run."""
    base = as_made(pool.config_of("base"))
    config = json.loads(json.dumps(base))
    config["retrieval"]["top_k"] = 4
    config["reranking"]["enabled"] = "stand-in-rerank-n6"
    config["combination"] = {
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
    assert runs().config_differences(base, config) == ["reranking.enabled", "retrieval.top_k"]
    assert runs().config_differences(config, base) == ["reranking.enabled", "retrieval.top_k"]
    only_entry = json.loads(json.dumps(base))
    only_entry["combination"] = config["combination"]
    assert runs().config_differences(base, only_entry) == []


# =============================================================================================
# The form of the entry
# =============================================================================================


@pytest.mark.parametrize("value", ["x", None, [], 5], ids=["text", "null", "list", "number"])
def test_an_entry_that_is_not_an_object_is_reported(registry, value):
    registry.change_comb(lambda document: document["config"].update(combination=value))
    including(
        registry.differences(),
        "run.json: config.combination is not an object with baseline and changes",
    )


@pytest.mark.parametrize("field", ["baseline", "changes"])
def test_an_entry_without_a_field_is_reported(registry, field):
    registry.change_combination(lambda combination: combination.pop(field))
    including(registry.differences(), f"run.json lacks the field config.combination.{field}")


def test_an_item_that_is_not_an_object_is_reported(registry):
    def first_not_an_object(combination):
        combination["changes"][0] = "reranking.enabled"

    registry.change_combination(first_not_an_object)
    including(
        registry.differences(),
        "run.json: config.combination.changes[0] is not an object with parameter, "
        "baseline_value, value and experiment_run",
    )


@pytest.mark.parametrize("field", ["parameter", "baseline_value", "value", "experiment_run"])
def test_an_item_without_a_field_is_reported(registry, field):
    """contracts/cli.md, "A field is missing, or an item is not an object"; the module's text
    says how the line is read."""
    registry.change_combination(lambda combination: combination["changes"][1].pop(field))
    found = registry.differences()
    assert (
        f"run.json lacks the field config.combination.changes[1].{field}" in found
        or "run.json: config.combination.changes[1] is not an object with parameter, "
        "baseline_value, value and experiment_run"
        in found
    ), f"the item changes[1] without {field} is reported; got {found}"


def test_changes_that_is_not_a_list_is_reported(registry):
    registry.change_combination(lambda combination: combination.update(changes="x"))
    found = registry.differences()
    assert [text for text in found if text.startswith("run.json") and "config.combination" in text]


def test_a_further_field_of_the_entry_is_reported(registry):
    registry.change_combination(lambda combination: combination.update(note="by hand"))
    including(
        registry.differences(),
        "run.json: config.combination has the field note, which is not a field of a combination",
    )


def test_a_further_field_of_an_item_is_reported(registry):
    registry.change_combination(lambda combination: combination["changes"][0].update(note=1))
    including(
        registry.differences(),
        "run.json: config.combination.changes[0] has the field note, which is not a field of a "
        "combination",
    )


@pytest.mark.parametrize("path", ["baseline", "changes[0].parameter", "changes[1].experiment_run"])
def test_a_text_that_is_not_a_text_is_reported(registry, path):
    def not_a_text(combination):
        if path == "baseline":
            combination["baseline"] = 5
        elif path == "changes[0].parameter":
            combination["changes"][0]["parameter"] = 5
        else:
            combination["changes"][1]["experiment_run"] = 5

    registry.change_combination(not_a_text)
    including(registry.differences(), f"run.json: config.combination.{path} is not a text")


def test_fewer_than_two_parameters_are_reported(registry):
    """contracts/cli.md: "Fewer than two"; the parameter that is no longer named is reported
    too."""
    registry.change_combination(
        lambda combination: combination.update(changes=combination["changes"][1:])
    )
    found = registry.differences()
    including(found, "the combination names 1 parameter; a combination run changes at least two")
    including(
        found,
        f"the config differs from the baseline {registry.base} in reranking.enabled, a "
        "parameter that the combination does not name",
    )


def test_parameters_out_of_order_are_reported(registry):
    registry.change_combination(
        lambda combination: combination.update(changes=combination["changes"][::-1])
    )
    including(
        registry.differences(),
        "the combination names its parameters out of the order of their dotted paths",
    )


def test_a_parameter_named_twice_is_reported(registry):
    registry.change_combination(
        lambda combination: combination["changes"].append(dict(combination["changes"][1]))
    )
    including(registry.differences(), "the combination names retrieval.top_k more than once")


# =============================================================================================
# The run, its experiment entry and its question set
# =============================================================================================


def test_an_experiment_entry_is_reported(registry):
    k4 = read_run(registry.directory, registry.id("k4"))["config"]["experiment"]
    registry.change_comb(lambda document: document["config"].update(experiment=k4))
    including(registry.differences(), "a combination run has an experiment entry")


def test_a_combination_on_a_held_out_set_is_reported(pool, registry):
    held_out = pool.config_of("hxc")["question_set"]
    registry.change_comb(lambda document: document["config"].update(question_set=held_out))
    including(
        registry.differences(),
        "the run is a combination run on the held-out set harness-hxc; a combination run is "
        "made on a golden set",
    )


# =============================================================================================
# The baseline: the lines of differences 13, 14 and 20
# =============================================================================================


def test_a_baseline_that_is_the_run_itself_is_reported(registry):
    registry.change_combination(lambda combination: combination.update(baseline=registry.comb))
    including(registry.differences(), f"the baseline {registry.comb} is the run itself")


def test_a_baseline_that_does_not_exist_is_reported(registry):
    registry.change_combination(lambda combination: combination.update(baseline=NO_SUCH_RUN))
    including(
        registry.differences(),
        f"the baseline {NO_SUCH_RUN} does not exist in {registry.directory.as_posix()}",
    )


def test_a_baseline_that_does_not_pass_its_check_is_reported(registry):
    change_summary(registry.directory, registry.base, lambda document: document.update(questions=9))
    including(registry.differences(), f"the baseline {registry.base} does not pass its own check")


def test_an_incomplete_baseline_is_reported(pool, tmp_path):
    registry = Registry(pool, tmp_path / "runs", "small")
    small = registry.id("small")
    registry.change_combination(lambda combination: combination.update(baseline=small))
    asked, questions = registry.asked(small)
    including(
        registry.differences(),
        f"the baseline {small} is an incomplete run: {asked} of {questions} questions asked",
    )


def test_a_baseline_on_another_question_set_is_reported(pool, tmp_path):
    registry = Registry(pool, tmp_path / "runs", "hxc")
    hxc = registry.id("hxc")
    registry.change_combination(lambda combination: combination.update(baseline=hxc))
    including(
        registry.differences(),
        f"the baseline {hxc} is on the question set harness-hxc, the run is on harness",
    )


def test_a_baseline_on_another_record_of_the_question_set_is_reported(registry):
    def other_record(document):
        document["config"]["question_set"]["fingerprint"] = "0" * 64

    change_run(registry.directory, registry.base, other_record)
    including(
        registry.differences(),
        f"the baseline {registry.base} is on another record of the question set harness",
    )


# =============================================================================================
# The parameters and their values
# =============================================================================================


def test_a_named_parameter_that_does_not_differ_is_reported(pool, tmp_path):
    registry = Registry(pool, tmp_path / "runs", "tokens")

    def unchanged_first(combination):
        combination["changes"].insert(
            0,
            {
                "parameter": "generation.max_output_tokens",
                "baseline_value": 300,
                "value": 300,
                "experiment_run": pool.id("tokens"),
            },
        )

    registry.change_combination(unchanged_first)
    including(
        registry.differences(),
        f"the config does not differ from the baseline {registry.base} in "
        "generation.max_output_tokens",
    )


def test_a_recorded_baseline_value_that_is_not_the_baselines_is_reported(registry):
    registry.change_combination(
        lambda combination: the_change(combination, "retrieval.top_k").update(baseline_value=5)
    )
    including(
        registry.differences(),
        f"the combination records the baseline_value 5 for retrieval.top_k, the config of the "
        f"baseline {registry.base} has 3",
    )


def test_a_recorded_value_that_is_not_the_configs_is_reported(registry):
    registry.change_combination(
        lambda combination: the_change(combination, "reranking.enabled").update(value="x")
    )
    including(
        registry.differences(),
        'the combination records the value "x" for reranking.enabled, the config has '
        '"stand-in-rerank-n6"',
    )


# =============================================================================================
# The measuring runs
# =============================================================================================


def measured_by(registry: Registry, run: str) -> None:
    registry.change_combination(
        lambda combination: the_change(combination, "retrieval.top_k").update(experiment_run=run)
    )


def test_a_measuring_run_that_does_not_exist_is_reported(registry):
    measured_by(registry, NO_SUCH_RUN)
    including(
        registry.differences(),
        f"the experiment run {NO_SUCH_RUN} of retrieval.top_k does not exist in "
        f"{registry.directory.as_posix()}",
    )


def test_a_measuring_run_that_does_not_pass_its_check_is_reported(registry):
    k4 = registry.id("k4")
    change_summary(registry.directory, k4, lambda document: document.update(questions=9))
    including(
        registry.differences(),
        f"the experiment run {k4} of retrieval.top_k does not pass its check",
    )


def test_a_measuring_run_whose_combination_entry_fails_its_check_is_reported(registry):
    """FR-007: "each named measuring run ... passes its check"; the check of a record whose
    `config` has the key `combination` examines difference 22 (data-model.md, "The check of a
    run record: difference 22"). A copy of `k4` with a combination entry beside its experiment
    entry measured `retrieval.top_k` from 3 to 4 on the baseline, yet fails its own check;
    named as the measuring run of `retrieval.top_k`, it is reported as not passing it."""
    copy = copy_with_a_combination_entry(
        registry.directory,
        registry.id("k4"),
        read_run(registry.directory, registry.comb)["config"]["combination"],
    )
    own = runs().examine(copy, registry.directory, registry.pool.sets)
    including(list(own.differences), "a combination run has an experiment entry")
    measured_by(registry, copy)
    including(
        registry.differences(),
        f"the experiment run {copy} of retrieval.top_k does not pass its check",
    )


def test_an_incomplete_measuring_run_is_reported(pool, tmp_path):
    registry = Registry(pool, tmp_path / "runs", "k4small")
    k4small = registry.id("k4small")
    measured_by(registry, k4small)
    asked, questions = registry.asked(k4small)
    including(
        registry.differences(),
        f"the experiment run {k4small} of retrieval.top_k is an incomplete run: {asked} of "
        f"{questions} questions asked",
    )


@pytest.mark.parametrize("name", ["base", "rerank", "k4on2"])
def test_a_run_that_did_not_measure_the_parameter_is_reported(pool, tmp_path, name):
    """The baseline itself (AC-006), an experiment run of another parameter, and an experiment
    run of the same parameter on another baseline."""
    registry = Registry(pool, tmp_path / "runs", "base2", "k4on2")
    run = registry.id(name)
    measured_by(registry, run)
    including(
        registry.differences(),
        f"{run} is not an experiment run that measured retrieval.top_k from 3 to 4 on the "
        f"baseline {registry.base}",
    )


# =============================================================================================
# `run check`
# =============================================================================================


def test_run_check_of_one_combination_run_prints_baseline_and_combination(registry, capsys):
    """contracts/cli.md, "`run check`", "One run"."""
    capsys.readouterr()
    exit_code = runs().check(registry.comb, registry.directory, registry.pool.sets)
    lines = capsys.readouterr().out.splitlines()
    assert exit_code == 0, lines
    assert lines == [
        f"run: {registry.comb}",
        "question set: harness (golden)",
        "questions: 8",
        f"baseline: {registry.base}",
        "combination: 2 parameters",
        "run check: passed",
    ]


def test_run_check_leaves_out_combination_when_changes_is_not_a_list(registry, capsys):
    """contracts/cli.md: "when it is not, the line `combination:` is left out and difference
    22 names the form"."""
    registry.change_combination(lambda combination: combination.update(changes="x"))
    capsys.readouterr()
    exit_code = runs().check(registry.comb, registry.directory, registry.pool.sets)
    lines = capsys.readouterr().out.splitlines()
    assert exit_code == 1, lines
    assert f"baseline: {registry.base}" in lines
    assert not [line for line in lines if line.startswith("combination:")], lines
    assert lines[-1] == "run check: failed"


def test_the_check_of_a_registry_with_a_failing_combination_run_fails(registry, capsys):
    """FR-007: "The check of the registry passes only when every combination run in it
    passes"."""
    measured_by(registry, registry.base)
    capsys.readouterr()
    exit_code = runs().check(None, registry.directory, registry.pool.sets)
    lines = capsys.readouterr().out.splitlines()
    assert exit_code == 1, lines
    assert "failed runs: 1" in lines
    assert lines[-1] == "run check: failed"
    assert [line for line in lines if line.startswith(f"difference: {registry.comb}: ")], lines


def test_the_check_of_the_registry_with_the_combination_run_passes(registry, capsys):
    capsys.readouterr()
    exit_code = runs().check(None, registry.directory, registry.pool.sets)
    lines = capsys.readouterr().out.splitlines()
    assert exit_code == 0, lines
    assert "failed runs: 0" in lines and lines[-1] == "run check: passed"


# =============================================================================================
# Records that name each other, or themselves, as measuring runs
# =============================================================================================
#
# Added after the code (commit 50268ec), as extra coverage that the code review of d3cc37b
# asked for; they were not written red before it. The project has no pytest timeout: a check
# that examined a run again inside its own check would recurse until Python raises
# `RecursionError`, and the test would fail on it rather than finish.


def a_second_combination_record(registry: Registry) -> str:
    """A copy of `comb` under an identifier of its own: a second combination record that
    passes its check as `comb` does, until a test changes it."""
    return copy_run(registry.directory, registry.comb, f"{registry.comb}-twin")


def names_as_measuring_run(registry: Registry, run: str, measuring: str) -> None:
    """The record `run` names `measuring` as the measuring run of `retrieval.top_k`."""
    change_run(
        registry.directory,
        run,
        lambda document: the_change(document["config"]["combination"], "retrieval.top_k").update(
            experiment_run=measuring
        ),
    )


def not_a_measuring_run(registry: Registry, run: str) -> str:
    return (
        f"{run} is not an experiment run that measured retrieval.top_k from 3 to 4 on the "
        f"baseline {registry.base}"
    )


def test_two_combination_records_that_name_each_other_end_their_check(registry, capsys):
    """data-model.md, "The measuring run of a changed parameter", step 3: "A run is never
    examined again inside its own check, so two records that name each other cannot make the
    check loop"; contracts/cli.md, "The lines of difference 22", "The measuring run".

    Added after the code (commit 50268ec), as extra coverage that the code review of d3cc37b
    asked for.

    `comb` names its copy `twin` as the measuring run of `retrieval.top_k`, and `twin` names
    `comb`. The check of `comb` examines `twin`; inside it, `comb` is not examined again and
    only its `run.json` is compared: `comb` has no experiment entry, so `twin` fails its
    check. Each record is reported with the two lines of the measuring run, and with no
    other line; the check of one run and the check of the registry end with `failed`."""
    comb = registry.comb
    twin = a_second_combination_record(registry)
    names_as_measuring_run(registry, comb, twin)
    names_as_measuring_run(registry, twin, comb)

    for run, other in ((comb, twin), (twin, comb)):
        assert sorted(registry.differences(run)) == sorted(
            [
                f"the experiment run {other} of retrieval.top_k does not pass its check",
                not_a_measuring_run(registry, other),
            ]
        ), run

    capsys.readouterr()
    exit_code = runs().check(comb, registry.directory, registry.pool.sets)
    lines = capsys.readouterr().out.splitlines()
    assert exit_code == 1, lines
    including(
        lines, f"difference: the experiment run {twin} of retrieval.top_k does not pass its check"
    )
    including(lines, f"difference: {not_a_measuring_run(registry, twin)}")
    assert lines[-1] == "run check: failed", lines

    exit_code = runs().check(None, registry.directory, registry.pool.sets)
    lines = capsys.readouterr().out.splitlines()
    assert exit_code == 1, lines
    assert "failed runs: 2" in lines, lines
    for run, other in ((comb, twin), (twin, comb)):
        including(
            lines,
            f"difference: {run}: the experiment run {other} of retrieval.top_k does not pass "
            "its check",
        )
        including(lines, f"difference: {run}: {not_a_measuring_run(registry, other)}")
    assert lines[-1] == "run check: failed", lines


def test_a_combination_record_that_names_itself_ends_its_check(registry, capsys):
    """data-model.md, "The measuring run of a changed parameter", step 3: "A run is never
    examined again inside its own check"; contracts/cli.md, "The lines of difference 22",
    "The measuring run".

    Added after the code (commit 50268ec), as extra coverage that the code review of d3cc37b
    asked for.

    `comb` names itself as the measuring run of `retrieval.top_k`. It is not examined again
    inside its own check, so it gets no line `does not pass its check` for itself; its
    `run.json` has no experiment entry, so it is reported with the one line `<comb> is not an
    experiment run that measured ...`. The check of the run and the check of the registry end
    with `failed`."""
    comb = registry.comb
    names_as_measuring_run(registry, comb, comb)

    assert registry.differences() == [not_a_measuring_run(registry, comb)]

    capsys.readouterr()
    exit_code = runs().check(comb, registry.directory, registry.pool.sets)
    lines = capsys.readouterr().out.splitlines()
    assert exit_code == 1, lines
    assert [line for line in lines if line.startswith("difference: ")] == [
        f"difference: {not_a_measuring_run(registry, comb)}"
    ], lines
    assert lines[-1] == "run check: failed", lines

    exit_code = runs().check(None, registry.directory, registry.pool.sets)
    lines = capsys.readouterr().out.splitlines()
    assert exit_code == 1, lines
    assert "failed runs: 1" in lines, lines
    assert [line for line in lines if line.startswith("difference: ")] == [
        f"difference: {comb}: {not_a_measuring_run(registry, comb)}"
    ], lines
    assert lines[-1] == "run check: failed", lines
