"""The baseline of an experiment run (task T014 of specs/004-exp-more-passages/tasks.md):
`experiment_against` of `src/wixqa_rag/runs.py`.

Covers:

- contracts/records.md, "Python names": `runs.experiment_against(config, baseline, runs_dir,
  sets_dir)`, where `config` is the `config` object that the run will record; it returns
  `(experiment, reasons)`: the experiment block and an empty list, or `None` and the reason
  lines of step 10a in the order of its table; it reads files only;
- data-model.md, "Step 10a: the baseline of an experiment run": one reason line for each of
  the rows a to g, with the wording of the table, each examined when the column "Examined
  when" says; "Every condition below that does not hold and can be examined gives one
  reason line"; in f and g the parameters are those of `config_differences(baseline config,
  run config)`, without `experiment` and, when e does not hold, without the leaves under
  `question_set`; the parameters of g in the order of that function, which is sorted;
- data-model.md, "The experiment block of a run record": four fields in the order
  `baseline`, `parameter`, `baseline_value`, `value`, the values as JSON values (3, not "3";
  `false`, not 0);
- spec.md, FR-002, FR-003, FR-004 and SC-002; plan.md, "Points the spec leaves open", point
  2: a baseline identifier that is not of the form of a run identifier is treated as a run
  that does not exist.

Every registry is a temporary copy: the fixture `skeleton_registry` of tests/conftest.py, a
copy of `tests/data/runs-invalid-003` and of `tests/data/sets`, to which a test adds a copy of
a record of `tests/data/runs` where it needs one on a held-out set. The runs directory and the
sets directory are given as relative paths from the temporary root, as `run make` receives
them from `--runs-dir data/runs-invalid-003 --sets-dir data/sets`, so the reason of row a
names `data/runs-invalid-003`.

The records used, by what their check gives (tests/unit/test_run_check_new_rules.py):
`example-a` is complete and passes; `example-e` is incomplete, 3 of 8 questions asked, and
passes; `other-order` is complete and fails its check; `asked-after-not-asked` fails its
check and is incomplete, 4 of 8 questions asked. `example-c` of `tests/data/runs` is complete,
passes, and is on the held-out set `harness-hxc`.

The function does not exist before spec 4 is implemented, so every test here fails on the
missing name.
"""

import copy
import hashlib
import importlib
import json
import shutil
from pathlib import Path

import pytest

DATA = Path(__file__).resolve().parents[1] / "data"
EXAMPLE_RUNS = DATA / "runs"

RUN_A = "20261101T100000Z-example-a"
RUN_E = "20261105T100000Z-example-e"
OTHER_ORDER = "20261101T100700Z-other-order"
ASKED_AFTER = "20261105T100100Z-asked-after-not-asked"
HELD_OUT_RUN = "20261103T100000Z-example-c"
NO_SUCH_RUN = "20261101T100000Z-no-such-run"

RUNS_DIR = Path("data/runs-invalid-003")
SETS_DIR = Path("data/sets")


def load_runs():
    return importlib.import_module("wixqa_rag.runs")


@pytest.fixture
def registry(skeleton_registry, monkeypatch):
    """The temporary registry, with the temporary root as the current directory."""
    monkeypatch.chdir(skeleton_registry.root)
    return skeleton_registry


def experiment_against(config: dict, baseline: str):
    """Call the function as `run make` calls it, with the relative directories."""
    return load_runs().experiment_against(config, baseline, RUNS_DIR, SETS_DIR)


def config_of(registry, run: str) -> dict:
    """The `config` object that a run would record: the one of the record of `run`, with no
    experiment, as `run make` builds it before step 10a."""
    document = copy.deepcopy(registry.run_document(run)["config"])
    document["experiment"] = None
    return document


def changed(document: dict, path: str, value) -> dict:
    result = copy.deepcopy(document)
    target = result
    *parents, last = path.split(".")
    for key in parents:
        target = target[key]
    target[last] = value
    return result


def on_the_held_out_set(registry, document: dict) -> dict:
    """The same config, on the held-out set `harness-hxc` of the sets directory."""
    file = registry.sets_dir / "harness-hxc.json"
    return changed(
        document,
        "question_set",
        {
            "version": "harness-hxc",
            "role": "held-out",
            "fingerprint": hashlib.sha256(file.read_bytes()).hexdigest(),
        },
    )


def refused(result) -> list[str]:
    """The reasons of a refusal; the experiment block is then `None`."""
    experiment, reasons = result
    assert experiment is None, f"a refusal returns no experiment block; got {experiment!r}"
    assert reasons, "a refusal returns at least one reason"
    return list(reasons)


# The reason lines of data-model.md, "Step 10a", for the example registry.
def reason_a(baseline: str) -> str:
    return f"the baseline {baseline} does not exist in {RUNS_DIR.as_posix()}"


def reason_b(baseline: str) -> str:
    return f"the baseline {baseline} does not pass its check"


def reason_c(baseline: str, asked: int, questions: int) -> str:
    return f"the baseline {baseline} is an incomplete run: {asked} of {questions} questions asked"


REASON_D = (
    "the run is an experiment on the held-out set harness-hxc; "
    "an experiment run is made on a golden set"
)


def reason_e_other_set(baseline: str, of_baseline: str, of_run: str) -> str:
    return f"the baseline {baseline} is on the question set {of_baseline}, the run is on {of_run}"


def reason_e_other_record(baseline: str, version: str) -> str:
    return f"the baseline {baseline} is on another record of the question set {version}"


def reason_f(baseline: str) -> str:
    return f"the config does not differ from the baseline {baseline} in any parameter"


def reason_g(baseline: str, paths: list[str]) -> str:
    return (
        f"the config differs from the baseline {baseline} in {len(paths)} parameters: "
        f"{', '.join(paths)}; an experiment run differs in exactly one"
    )


# =============================================================================================
# The experiment block, when every condition holds
# =============================================================================================


def test_a_config_that_differs_in_one_parameter_gives_the_experiment_block(registry):
    """FR-002, FR-003; data-model.md, "The experiment block": the baseline as given, the one
    dotted path, its value in the baseline's config and in this run's config, and no
    reason."""
    config = changed(config_of(registry, RUN_A), "retrieval.top_k", 4)

    experiment, reasons = experiment_against(config, RUN_A)

    assert list(reasons) == []
    assert experiment == {
        "baseline": RUN_A,
        "parameter": "retrieval.top_k",
        "baseline_value": 3,
        "value": 4,
    }


def test_the_experiment_block_has_its_four_fields_in_their_order(registry):
    """data-model.md, "The experiment block of a run record": "an object with four fields in
    this order"."""
    config = changed(config_of(registry, RUN_A), "retrieval.top_k", 4)
    experiment, _ = experiment_against(config, RUN_A)
    assert list(experiment) == ["baseline", "parameter", "baseline_value", "value"]


def test_the_values_of_the_block_are_json_values_of_their_own_type(registry):
    """data-model.md: `baseline_value` and `value` are "any JSON value": the values of the two
    leaves themselves, 3 and 4 as numbers, `false` and `true` as booleans; never their text,
    and never a number for a boolean."""
    config = changed(config_of(registry, RUN_A), "retrieval.top_k", 4)
    experiment, _ = experiment_against(config, RUN_A)
    assert type(experiment["baseline_value"]) is int and type(experiment["value"]) is int

    config = changed(config_of(registry, RUN_A), "reranking.enabled", True)
    experiment, reasons = experiment_against(config, RUN_A)
    assert list(reasons) == []
    assert experiment["parameter"] == "reranking.enabled"
    assert experiment["baseline_value"] is False and experiment["value"] is True
    assert json.dumps(experiment) == (
        '{"baseline": "' + RUN_A + '", "parameter": "reranking.enabled", '
        '"baseline_value": false, "value": true}'
    )


def test_the_experiment_field_of_the_config_is_not_a_parameter(registry):
    """data-model.md, "Step 10a": the parameters are those of `config_differences`, without
    `experiment`: a config that already carries an experiment block is compared without it."""
    config = changed(config_of(registry, RUN_A), "retrieval.top_k", 4)
    config["experiment"] = {
        "baseline": RUN_A,
        "parameter": "retrieval.top_k",
        "baseline_value": 3,
        "value": 4,
    }
    experiment, reasons = experiment_against(config, RUN_A)
    assert list(reasons) == []
    assert experiment["parameter"] == "retrieval.top_k"


# =============================================================================================
# One reason line for each row a to g, with the wording of the table
# =============================================================================================


def test_row_a_a_baseline_that_is_not_in_the_runs_directory(registry):
    """Row a, examined always: `the baseline <ID> does not exist in <runs directory>`. Rows b,
    c, e, f and g need the record, so they are not examined."""
    config = changed(config_of(registry, RUN_A), "retrieval.top_k", 4)
    assert refused(experiment_against(config, NO_SUCH_RUN)) == [reason_a(NO_SUCH_RUN)]


@pytest.mark.parametrize("baseline", ["base", "20261101T100000Z", "../runs", ""])
def test_row_a_a_baseline_of_another_form_is_a_run_that_does_not_exist(registry, baseline):
    """plan.md, "Points the spec leaves open", point 2: a baseline identifier that is not of
    the form of a run identifier is refused with the reason of row a."""
    config = changed(config_of(registry, RUN_A), "retrieval.top_k", 4)
    assert refused(experiment_against(config, baseline)) == [reason_a(baseline)]


def test_row_a_a_file_of_the_runs_directory_is_no_run(registry):
    """Row a: the identifier "names a directory of the runs directory"; a file of that name
    is not one."""
    (registry.runs_dir / NO_SUCH_RUN).write_text("not a record\n", encoding="utf-8")
    config = changed(config_of(registry, RUN_A), "retrieval.top_k", 4)
    assert refused(experiment_against(config, NO_SUCH_RUN)) == [reason_a(NO_SUCH_RUN)]


def test_row_b_a_baseline_that_does_not_pass_its_check(registry):
    """Row b, examined when a holds: `the baseline <ID> does not pass its check`. The record
    of `other-order` is complete, so row c holds."""
    config = changed(config_of(registry, OTHER_ORDER), "retrieval.top_k", 4)
    assert refused(experiment_against(config, OTHER_ORDER)) == [reason_b(OTHER_ORDER)]


def test_row_c_a_baseline_that_is_an_incomplete_run(registry):
    """Row c, examined when a holds and the record can be read: `the baseline <ID> is an
    incomplete run: <m> of <n> questions asked`. `example-e` passes its check, and asked 3 of
    the 8 questions of `harness`."""
    entries = registry.entries(RUN_E)
    asked = sum(1 for entry in entries if entry["status"] != "not_asked")
    assert (asked, len(entries)) == (3, 8)
    config = changed(config_of(registry, RUN_E), "retrieval.top_k", 4)
    assert refused(experiment_against(config, RUN_E)) == [reason_c(RUN_E, 3, 8)]


def test_row_d_a_run_on_a_held_out_set(registry):
    """Row d, examined always: `the run is an experiment on the held-out set <V>; an
    experiment run is made on a golden set`. The baseline `example-c` is on the same
    held-out set, so rows e, f and g hold."""
    shutil.copytree(EXAMPLE_RUNS / HELD_OUT_RUN, registry.runs_dir / HELD_OUT_RUN)
    config = changed(config_of(registry, HELD_OUT_RUN), "retrieval.top_k", 4)
    assert config["question_set"]["version"] == "harness-hxc"
    assert refused(experiment_against(config, HELD_OUT_RUN)) == [REASON_D]


def test_row_e_a_baseline_on_another_question_set(registry):
    """Row e, examined when a holds and the baseline's config can be read: `the baseline
    <ID> is on the question set <W>, the run is on <V>`. The run is on `harness-hxc`, so row
    d gives its reason first; the leaves under `question_set` are not counted, so the one
    parameter `retrieval.top_k` remains and rows f and g hold."""
    config = on_the_held_out_set(
        registry, changed(config_of(registry, RUN_A), "retrieval.top_k", 4)
    )
    assert refused(experiment_against(config, RUN_A)) == [
        REASON_D,
        reason_e_other_set(RUN_A, "harness", "harness-hxc"),
    ]


def test_row_e_a_baseline_on_another_record_of_the_same_question_set(registry):
    """Row e, its second wording: the same version with another fingerprint is "another
    record of the question set <V>". The leaves under `question_set` are not counted, so the
    one parameter `retrieval.top_k` remains."""
    config = changed(config_of(registry, RUN_A), "retrieval.top_k", 4)
    config["question_set"]["fingerprint"] = "0" * 64
    assert refused(experiment_against(config, RUN_A)) == [reason_e_other_record(RUN_A, "harness")]


def test_row_f_a_config_that_does_not_differ_in_any_parameter(registry):
    """Row f: `the config does not differ from the baseline <ID> in any parameter`
    (AC-004)."""
    assert refused(experiment_against(config_of(registry, RUN_A), RUN_A)) == [reason_f(RUN_A)]


def test_row_g_a_config_that_differs_in_two_parameters(registry):
    """Row g: `the config differs from the baseline <ID> in <k> parameters: <p1>, <p2>, …; an
    experiment run differs in exactly one`, the parameters in sorted order (AC-003)."""
    config = changed(config_of(registry, RUN_A), "retrieval.top_k", 4)
    config = changed(config, "reranking.enabled", True)
    assert refused(experiment_against(config, RUN_A)) == [
        reason_g(RUN_A, ["reranking.enabled", "retrieval.top_k"])
    ]


def test_row_g_names_every_parameter_that_differs_sorted(registry):
    """Row g with three parameters, changed in an order that is not the sorted one; a field
    that only the run's config has is a parameter that differs, too (spec 2: "a parameter
    differs when its value differs or when only one config has it")."""
    config = changed(config_of(registry, RUN_A), "retrieval.top_k", 4)
    config = changed(config, "limits.max_calls", 3)
    config["seeds"] = {"draw": 7}
    assert refused(experiment_against(config, RUN_A)) == [
        reason_g(RUN_A, ["limits.max_calls", "retrieval.top_k", "seeds.draw"])
    ]


# =============================================================================================
# Every reason that can be examined, in the order of the table
# =============================================================================================


def test_rows_b_and_c_a_baseline_that_fails_its_check_and_is_incomplete(registry):
    """Rows b and c together, in this order: `asked-after-not-asked` fails its check and
    asked 4 of 8 questions."""
    entries = registry.entries(ASKED_AFTER)
    asked = sum(1 for entry in entries if entry["status"] != "not_asked")
    assert (asked, len(entries)) == (4, 8)
    config = changed(config_of(registry, ASKED_AFTER), "retrieval.top_k", 4)
    assert refused(experiment_against(config, ASKED_AFTER)) == [
        reason_b(ASKED_AFTER),
        reason_c(ASKED_AFTER, 4, 8),
    ]


def test_rows_a_and_d_a_missing_baseline_for_a_run_on_a_held_out_set(registry):
    """Row d is examined always, also when row a does not hold."""
    config = on_the_held_out_set(
        registry, changed(config_of(registry, RUN_A), "retrieval.top_k", 4)
    )
    assert refused(experiment_against(config, NO_SUCH_RUN)) == [reason_a(NO_SUCH_RUN), REASON_D]


def test_rows_d_e_and_f_the_question_set_alone_is_no_parameter(registry):
    """When row e does not hold, the leaves under `question_set` are not counted: a config
    that differs from the baseline only in its question set differs in no parameter."""
    config = on_the_held_out_set(registry, config_of(registry, RUN_A))
    assert refused(experiment_against(config, RUN_A)) == [
        REASON_D,
        reason_e_other_set(RUN_A, "harness", "harness-hxc"),
        reason_f(RUN_A),
    ]


def test_rows_b_d_e_and_g_every_reason_in_the_order_of_the_table(registry):
    """Every condition that does not hold and can be examined gives one reason line, in the
    order of the table: a baseline that fails its check, a run on a held-out set, the other
    question set, and two parameters."""
    config = changed(config_of(registry, OTHER_ORDER), "retrieval.top_k", 4)
    config = changed(config, "reranking.enabled", True)
    config = on_the_held_out_set(registry, config)
    assert refused(experiment_against(config, OTHER_ORDER)) == [
        reason_b(OTHER_ORDER),
        REASON_D,
        reason_e_other_set(OTHER_ORDER, "harness", "harness-hxc"),
        reason_g(OTHER_ORDER, ["reranking.enabled", "retrieval.top_k"]),
    ]


def test_rows_c_and_f_an_incomplete_baseline_and_no_parameter(registry):
    """Rows c and f together: an incomplete baseline and a config equal to its config."""
    assert refused(experiment_against(config_of(registry, RUN_E), RUN_E)) == [
        reason_c(RUN_E, 3, 8),
        reason_f(RUN_E),
    ]


# =============================================================================================
# The function reads files only
# =============================================================================================


def test_the_function_writes_nothing(registry):
    """contracts/records.md, "Python names": "Reads files only". Neither a refusal nor an
    accepted experiment changes a file of the registry or of the sets directory."""
    before = registry.files()
    experiment_against(changed(config_of(registry, RUN_A), "retrieval.top_k", 4), RUN_A)
    experiment_against(config_of(registry, RUN_A), RUN_A)
    experiment_against(changed(config_of(registry, RUN_A), "retrieval.top_k", 4), NO_SUCH_RUN)
    assert registry.files() == before


def test_the_module_of_the_function_needs_neither_the_store_nor_a_provider(run_command):
    """contracts/records.md, "Python names": `runs.experiment_against` "imports neither the
    store nor a provider"; plan.md, "Constraints": `runs.py` keeps importing neither. Checked
    in a fresh interpreter, so that no other test has loaded them."""
    script = (
        "import sys; from wixqa_rag import runs; "
        "assert callable(runs.experiment_against), 'no experiment_against'; "
        "loaded = sorted(name for name in ('wixqa_rag.store', 'wixqa_rag.providers', "
        "'psycopg', 'openai') if name in sys.modules); "
        "print('loaded:', loaded); sys.exit(1 if loaded else 0)"
    )
    result = run_command(
        f'python -c "{script}"', env={"DATABASE_URL": None, "OPENAI_API_KEY": None}
    )
    assert result.exit_code == 0, result.stdout + result.stderr
