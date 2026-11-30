"""Steps 4b and 10b of `run make`, the line `reranking:` and the two fields of `run.json`
(task T019 of specs/007-exp-reranker/tasks.md): `command` of `src/wixqa_rag/making.py`, with
the keyword `models_dir`, in a temporary repository root with the doubles of spec 3's
`World` for the audit and the store, and the option `--models-dir` of `cli.py`.

Covers:

- data-model.md, "The steps before a run": every reason line of step 4b (refused, exit code
  2) and of step 10b (not carried out, exit code 2), with nothing retrieved, no model called
  and nothing written; step 4b right after step 4 and the stand-in directory, step 10b after
  step 10a (plan.md, "Points the spec leaves open", 1); "A run whose config has
  `reranking.enabled` `false` passes both without a line or a check";
- research.md, sections 4 and 11: with `--stand-in` only the recipes of the stand-in file are
  known, without it only the files of `evals/rerankers/`;
- contracts/cli.md, "`run make`": `--models-dir DIR`, default `data/models`, the files in
  `DIR/<recipe>/<path>`, not read for a stand-in recipe or a config without a recipe; the
  line `reranking: <name>, <N> candidates, first <k> to generation` after `audit outcome:`
  (and after `changed parameter:` for an experiment run), before the bounds;
- data-model.md, "Additions to the run record", and contracts/records.md: `reranking_recipe`
  and `reranking_runtime` after `stand_ins`, only for a config with a recipe; for a stand-in
  recipe the row of the stand-in file with `"stand_in": true`, and `null`; `reranking_runtime`
  from the installed packages' metadata (`reranking.installed_versions`).

**How the runtime is handled.** No test imports the real runtime. A recipe that is not a
stand-in is written by the test into `evals/rerankers/` of the temporary root, with two small
files of its own and their own digests (tests/unit/_rerank_helpers.py). For the reason "not
installed" the three names are made impossible to import (`BlockedRuntime`); for the reasons
about the files and the opening, three small packages with the metadata of an installed
distribution stand for the runtime (`FakeRuntime`): their `InferenceSession` opens nothing
and raises `Fail`, as the real one does for a file that is not a model. The models directory
of a test is under `data/` of the temporary root. A run that is not a stand-in run has the
invented key of spec 3's helpers in its environment: steps 5 to 10 hold, and no client of the
provider is ever made (the `World` fails the test if one is).

What fails before spec 7 is implemented: `making.command` takes no keyword `models_dir`,
`pipelineconfig.read` refuses a recipe name, and there are no steps 4b and 10b.
"""

import importlib
import json
from pathlib import Path

import pytest
from _rerank_helpers import (
    MODEL_BYTES,
    VERSIONS,
    BlockedRuntime,
    FakeRuntime,
    RerankWorld,
    real_recipe_record,
    sha256,
    write_model_files,
    write_recipe,
)
from _skeleton_helpers import INVENTED_KEY, example_config, make_checkout, read_json

REAL = "test-cross-encoder-n4"
MODELS = Path("data/models/test")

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
LINES_OF_A_RUN_WITH_A_RECIPE = [*LINES_OF_A_RUN[:7], "reranking", *LINES_OF_A_RUN[7:]]
LINES_OF_A_REFUSAL_AT_4B = ["run", "config", "stand-ins", "reason", "run make"]
LINES_OF_10B = [
    "run",
    "config",
    "question set",
    "questions",
    "index",
    "audit outcome",
    "reason",
    "run make",
]


@pytest.fixture
def world(temporary_root, monkeypatch):
    """The temporary root as a Git checkout, with its doubles; see `RerankWorld`."""
    found = RerankWorld(temporary_root)
    found.commit = make_checkout(temporary_root, ignore=("data/",))
    try:
        found.settle(monkeypatch)
    except ImportError as error:
        found.missing = error
    found.monkeypatch = monkeypatch
    return found


def typed(world, capsys, **changes):
    missing = getattr(world, "missing", None)
    if missing is not None:
        pytest.fail(f"a module of the pipeline does not exist yet: {missing}")
    return world.command(capsys, **changes)


def config_with(world, name: str, source: str = "harness", **values) -> Path:
    """A copy of an example config with the time limit of `World.quick_config`, the name
    `name`, and the values of dotted paths (written with `__` for the dot)."""
    document = read_json(world.root / world.quick_config(source))
    document["name"] = name
    for key, value in values.items():
        target = document
        *parents, last = key.split("__")
        for part in parents:
            target = target[part]
        target[last] = value
    return world.write_config(document)


def line_names(result) -> list[str]:
    return [line.split(": ", 1)[0] for line in result.lines]


def without_stand_ins(world) -> dict:
    """The arguments of a run that is not a stand-in run: the key of the invented world."""
    world.monkeypatch.setenv("OPENAI_API_KEY", INVENTED_KEY)
    return {"stand_in": None}


def assert_nothing_done(world, result) -> None:
    assert not world.runs_dir.exists() or list(world.runs_dir.iterdir()) == [], "nothing is written"
    assert world.searches == [], "nothing is retrieved"
    assert world.model_calls == [], "no model is called"
    assert not [line for line in result.lines if line.startswith(("status,", "bound of"))]


# =============================================================================================
# The option --models-dir
# =============================================================================================


def test_run_make_takes_the_option_models_dir():
    """contracts/cli.md: `run make ... [--models-dir DIR]`."""
    from wixqa_rag import cli

    arguments, unknown = cli.build_parser().parse_known_args(
        ["run", "make", "--config", "c.json", "--set", "harness", "--name", "x"]
        + ["--models-dir", "data/other-models"]
    )
    assert unknown == [], f"the parser does not know {unknown}"
    assert Path(arguments.models_dir) == Path("data/other-models")


def test_the_command_line_passes_the_models_directory_as_the_keyword_models_dir(
    temporary_root, monkeypatch
):
    from wixqa_rag import cli, making

    calls: list[dict] = []

    def recorded(*arguments, **keywords):
        calls.append(keywords)
        return 0

    monkeypatch.chdir(temporary_root)
    monkeypatch.setattr(making, "command", recorded)
    cli.main(
        ["run", "make", "--config", "c.json", "--set", "harness", "--name", "x"]
        + ["--models-dir", "data/other-models"]
    )
    assert len(calls) == 1
    assert Path(calls[0]["models_dir"]) == Path("data/other-models")


def test_the_rerank_group_has_the_commands_fetch_and_check():
    """contracts/cli.md: `rerank fetch --recipe NAME [--models-dir DIR] [--rerankers-dir
    DIR]` and `rerank check --config FILE --set V [--models-dir DIR] [--stand-in DIR]
    [--data-dir DIR] [--sets-dir DIR]`."""
    from wixqa_rag import cli

    parser = cli.build_parser()
    _, unknown = parser.parse_known_args(
        ["rerank", "fetch", "--recipe", "ce-minilm-l6-n50", "--models-dir", "m"]
        + ["--rerankers-dir", "r"]
    )
    assert unknown == []
    _, unknown = parser.parse_known_args(
        ["rerank", "check", "--config", "c.json", "--set", "golden-001", "--models-dir", "m"]
        + ["--stand-in", "s", "--data-dir", "d", "--sets-dir", "e"]
    )
    assert unknown == []


# =============================================================================================
# Step 4b
# =============================================================================================


def test_an_unknown_recipe_is_refused_at_step_4b(world, capsys):
    """data-model.md, step 4b: `the config <FILE> has a reranking.enabled that names no
    reranking recipe: <name>`; contracts/cli.md, "A refusal at step 4b": the lines `run:`,
    `config:`, `stand-ins:`, the reason and the verdict."""
    config = config_with(world, "harness-rerank-unknown", reranking__enabled="no-such-recipe")
    result = typed(world, capsys, config_file=config, name="unknown")

    assert result.exit_code == 2, result.stdout
    assert result.reasons == [
        f"the config {config.as_posix()} has a reranking.enabled that names no reranking "
        "recipe: no-such-recipe"
    ]
    assert result.last_line == "run make: refused"
    assert line_names(result) == LINES_OF_A_REFUSAL_AT_4B
    assert world.audit_calls == [], "step 4b comes before the audit of step 9"
    assert_nothing_done(world, result)


def test_a_recipe_with_fewer_candidates_than_k_is_refused_at_step_4b(world, capsys):
    """data-model.md, "The recipe record", rule 3, and step 4b: `the config <FILE> has a
    reranking.enabled whose recipe <name> has <N> candidates, fewer than k = <k>`."""
    config = config_with(world, "harness-rerank-n2", reranking__enabled="stand-in-rerank-n2")
    result = typed(world, capsys, config_file=config, name="n2")

    assert result.exit_code == 2, result.stdout
    assert result.reasons == [
        f"the config {config.as_posix()} has a reranking.enabled whose recipe "
        "stand-in-rerank-n2 has 2 candidates, fewer than k = 3"
    ]
    assert result.last_line == "run make: refused"
    assert line_names(result) == LINES_OF_A_REFUSAL_AT_4B
    assert_nothing_done(world, result)


def test_k_equal_to_the_candidates_is_not_refused(world, capsys):
    """Rule 3: refused only when `top_k` is above `candidates`."""
    config = config_with(
        world, "harness-rerank-k6", reranking__enabled="stand-in-rerank-n6", retrieval__top_k=6
    )
    result = typed(world, capsys, config_file=config, name="k6")
    assert result.exit_code == 0, result.stdout
    assert "reranking: stand-in-rerank-n6, 6 candidates, first 6 to generation" in result.lines


def test_a_real_recipe_is_refused_with_stand_ins(world, capsys):
    """plan.md, "Points the spec leaves open", 2: "A real recipe with `--stand-in` is refused
    as naming no recipe", even where its file is in `evals/rerankers/`."""
    write_recipe(world.root / "evals" / "rerankers", real_recipe_record(REAL))
    config = config_with(world, "harness-real", reranking__enabled=REAL)
    result = typed(world, capsys, config_file=config, name="real")

    assert result.exit_code == 2, result.stdout
    assert result.reasons == [
        f"the config {config.as_posix()} has a reranking.enabled that names no reranking "
        f"recipe: {REAL}"
    ]
    assert_nothing_done(world, result)


def test_a_stand_in_recipe_is_refused_without_stand_ins(world, capsys):
    """research.md, section 4: without `--stand-in`, the recipes are those of
    `evals/rerankers/` and no others. Step 4b comes before step 5, so no key is needed for
    the refusal."""
    config = config_with(world, "harness-rerank", reranking__enabled="stand-in-rerank-n6")
    result = typed(world, capsys, config_file=config, name="rerank", stand_in=None)

    assert result.exit_code == 2, result.stdout
    assert result.reasons == [
        f"the config {config.as_posix()} has a reranking.enabled that names no reranking "
        "recipe: stand-in-rerank-n6"
    ]
    assert line_names(result) == ["run", "config", "reason", "run make"]
    assert_nothing_done(world, result)


@pytest.mark.parametrize(
    "change",
    ["no ties", "another field", "candidates 0", "another name"],
)
def test_a_recipe_record_that_breaks_a_rule_makes_the_config_not_sound(world, capsys, change):
    """data-model.md, "The recipe record", rule 1, and step 4b: `the reranking recipe <name>
    is not sound: <what>`; refused."""
    record = real_recipe_record(REAL)
    if change == "no ties":
        record.pop("ties")
    elif change == "another field":
        record["more"] = True
    elif change == "candidates 0":
        record["candidates"] = 0
    else:
        record["name"] = "another-name"
    write_recipe(world.root / "evals" / "rerankers", record, name=REAL)
    config = config_with(world, "harness-real", reranking__enabled=REAL)
    result = typed(world, capsys, config_file=config, name="real", **without_stand_ins(world))

    assert result.exit_code == 2, result.stdout
    assert len(result.reasons) == 1, result.reasons
    assert result.reasons[0].startswith(f"the reranking recipe {REAL} is not sound: "), (
        result.reasons
    )
    assert result.last_line == "run make: refused"
    assert_nothing_done(world, result)


def test_a_real_recipe_with_fewer_candidates_than_k_is_refused(world, capsys):
    write_recipe(world.root / "evals" / "rerankers", real_recipe_record(REAL, candidates=2))
    config = config_with(world, "harness-real", reranking__enabled=REAL)
    result = typed(world, capsys, config_file=config, name="real", **without_stand_ins(world))
    assert result.exit_code == 2, result.stdout
    assert result.reasons == [
        f"the config {config.as_posix()} has a reranking.enabled whose recipe {REAL} has 2 "
        "candidates, fewer than k = 3"
    ]


@pytest.mark.parametrize("value", [True, "Not-A-Name", "two--hyphens", "", 6])
def test_a_reranking_setting_of_another_form_is_not_sound_at_step_4(world, capsys, value):
    """data-model.md, "The setting `reranking.enabled`": `false`, or a string of lower-case
    letters, digits and single hyphens; any other value is not sound, at step 4, with a
    reason that names the field."""
    config = config_with(world, "harness-odd", reranking__enabled=value)
    result = typed(world, capsys, config_file=config, name="odd")
    assert result.exit_code == 2, result.stdout
    assert [reason for reason in result.reasons if "reranking.enabled" in reason], result.lines
    assert result.last_line == "run make: refused"
    assert_nothing_done(world, result)


# =============================================================================================
# Step 10b
# =============================================================================================


def real_config(world, candidates: int = 4) -> Path:
    write_recipe(world.root / "evals" / "rerankers", real_recipe_record(REAL, candidates))
    return config_with(world, "harness-real", reranking__enabled=REAL)


def test_a_runtime_that_is_not_installed_is_not_carried_out_at_step_10b(world, capsys):
    """data-model.md, step 10b: `the runtime of the reranker is not installed: uv sync
    --extra rerank`; the lines up to `audit outcome:`, the reason and the verdict."""
    BlockedRuntime(world.monkeypatch)
    write_model_files(world.root / MODELS, REAL)
    config = real_config(world)
    result = typed(
        world,
        capsys,
        config_file=config,
        name="real",
        models_dir=MODELS,
        **without_stand_ins(world),
    )

    assert result.exit_code == 2, result.stdout
    assert result.reasons == [
        "the runtime of the reranker is not installed: uv sync --extra rerank"
    ]
    assert result.last_line == "run make: not carried out"
    assert line_names(result) == LINES_OF_10B
    assert_nothing_done(world, result)


def test_a_missing_file_is_not_carried_out_at_step_10b(world, tmp_path, capsys):
    """data-model.md, step 10b: `the file <path> of the reranking recipe <name> is missing in
    <models directory>`."""
    runtime = FakeRuntime(tmp_path / "site", world.monkeypatch)
    write_model_files(world.root / MODELS, REAL, model=None)
    config = real_config(world)
    result = typed(
        world,
        capsys,
        config_file=config,
        name="real",
        models_dir=MODELS,
        **without_stand_ins(world),
    )

    assert result.exit_code == 2, result.stdout
    start = f"the file onnx/model.onnx of the reranking recipe {REAL} is missing in "
    found = [reason for reason in result.reasons if reason.startswith(start)]
    assert found and MODELS.as_posix() in found[0], result.reasons
    assert result.last_line == "run make: not carried out"
    assert runtime.opened() == [], "a recipe whose files do not match is not opened"
    assert_nothing_done(world, result)


@pytest.mark.parametrize("which", ["model", "tokenizer"])
def test_a_file_that_does_not_match_its_digest_is_not_carried_out(world, tmp_path, capsys, which):
    """data-model.md, step 10b: `the file <path> of the reranking recipe <name> does not
    match its recorded digest`."""
    runtime = FakeRuntime(tmp_path / "site", world.monkeypatch)
    if which == "model":
        write_model_files(world.root / MODELS, REAL, model=b"other bytes\n")
        path = "onnx/model.onnx"
    else:
        write_model_files(world.root / MODELS, REAL, tokenizer=b"{}\n")
        path = "tokenizer.json"
    config = real_config(world)
    result = typed(
        world,
        capsys,
        config_file=config,
        name="real",
        models_dir=MODELS,
        **without_stand_ins(world),
    )

    assert result.exit_code == 2, result.stdout
    assert (
        f"the file {path} of the reranking recipe {REAL} does not match its recorded digest"
    ) in result.reasons, result.reasons
    assert result.last_line == "run make: not carried out"
    assert runtime.opened() == []
    assert_nothing_done(world, result)


def test_a_file_of_the_same_size_and_other_bytes_does_not_match(world, tmp_path, capsys):
    """The SHA-256 is checked, not only the size."""
    FakeRuntime(tmp_path / "site", world.monkeypatch)
    same_size = bytes(len(MODEL_BYTES))
    assert len(same_size) == len(MODEL_BYTES) and sha256(same_size) != sha256(MODEL_BYTES)
    write_model_files(world.root / MODELS, REAL, model=same_size)
    config = real_config(world)
    result = typed(
        world,
        capsys,
        config_file=config,
        name="real",
        models_dir=MODELS,
        **without_stand_ins(world),
    )
    assert (
        f"the file onnx/model.onnx of the reranking recipe {REAL} does not match its recorded "
        "digest"
    ) in result.reasons, result.reasons


def test_a_model_that_cannot_be_opened_is_not_carried_out(world, tmp_path, capsys):
    """data-model.md, step 10b: `the reranker <name> could not be opened (<type of the
    error>)`; the files match, and the runtime raises when it opens the model."""
    runtime = FakeRuntime(tmp_path / "site", world.monkeypatch)
    write_model_files(world.root / MODELS, REAL)
    config = real_config(world)
    result = typed(
        world,
        capsys,
        config_file=config,
        name="real",
        models_dir=MODELS,
        **without_stand_ins(world),
    )

    assert result.exit_code == 2, result.stdout
    assert result.reasons == [f"the reranker {REAL} could not be opened (Fail)"], result.reasons
    assert result.last_line == "run make: not carried out"
    assert line_names(result) == LINES_OF_10B
    assert [Path(opened).name for opened in runtime.opened()] == ["model.onnx"]
    assert_nothing_done(world, result)


def test_the_default_models_directory_is_data_models(world, tmp_path, capsys):
    """contracts/cli.md: `--models-dir DIR`, "Default `data/models`": a file under
    `data/models/<recipe>/` of the root is the one that is checked."""
    FakeRuntime(tmp_path / "site", world.monkeypatch)
    write_model_files(world.root / "data" / "models", REAL, model=b"other bytes\n")
    config = real_config(world)
    result = typed(world, capsys, config_file=config, name="real", **without_stand_ins(world))
    assert (
        f"the file onnx/model.onnx of the reranking recipe {REAL} does not match its recorded "
        "digest"
    ) in result.reasons, result.reasons


def test_step_10a_comes_before_step_10b(world, capsys):
    """plan.md, "Points the spec leaves open", 1: step 10b after step 10a, "so that a wrong
    baseline is reported before anything is downloaded or opened"."""
    BlockedRuntime(world.monkeypatch)
    config = real_config(world)
    result = typed(
        world,
        capsys,
        config_file=config,
        name="real",
        models_dir=MODELS,
        baseline="20261201T000000Z-none",
        **without_stand_ins(world),
    )
    assert result.exit_code == 2, result.stdout
    assert result.last_line == "run make: refused"
    assert [reason for reason in result.reasons if "20261201T000000Z-none" in reason]
    assert "the runtime of the reranker is not installed: uv sync --extra rerank" not in (
        result.reasons
    )


def test_installed_versions_reads_the_metadata_of_the_installed_packages(tmp_path, monkeypatch):
    """data-model.md: `reranking_runtime`: "The installed versions: `onnxruntime`,
    `tokenizers`, `numpy`, read from the installed packages' metadata";
    contracts/records.md: `{"onnxruntime": …, "tokenizers": …, "numpy": …}`."""
    FakeRuntime(tmp_path / "site", monkeypatch)
    reranking = importlib.import_module("wixqa_rag.reranking")
    versions = reranking.installed_versions()
    assert versions == VERSIONS
    assert list(versions) == ["onnxruntime", "tokenizers", "numpy"]


# =============================================================================================
# A config without a recipe and a stand-in recipe: the line and the fields
# =============================================================================================


def test_a_config_without_a_recipe_passes_both_steps_without_a_line_or_a_check(world, capsys):
    """data-model.md: "A run whose config has `reranking.enabled` `false` passes both without
    a line or a check"; contracts/cli.md: the models directory is "not read for ... a config
    without a recipe". The runtime is not importable and the models directory does not
    exist; the run is made as in spec 3."""
    BlockedRuntime(world.monkeypatch)
    result = typed(
        world,
        capsys,
        config_file=world.quick_config("harness"),
        name="base",
        models_dir=Path("data/no-models"),
    )
    assert result.exit_code == 0, result.stdout
    assert line_names(result) == LINES_OF_A_RUN
    document = json.loads(next(world.runs_dir.iterdir()).joinpath("run.json").read_text())
    assert "reranking_recipe" not in document and "reranking_runtime" not in document
    assert not (world.root / "data" / "no-models").exists()


def test_a_stand_in_recipe_prints_its_line_and_records_its_row(world, capsys):
    """contracts/cli.md: the line `reranking:` after `audit outcome:` and before the bounds;
    data-model.md: the recipe record of a stand-in in `run.json` "is the object of its row,
    with `"stand_in": true`", `reranking_runtime` `null`, both after `stand_ins`. The runtime
    is not importable: a stand-in recipe needs none, and no models directory is read."""
    BlockedRuntime(world.monkeypatch)
    config = config_with(world, "harness-rerank-quick", reranking__enabled="stand-in-rerank-n6")
    result = typed(
        world, capsys, config_file=config, name="rerank", models_dir=Path("data/no-models")
    )

    assert result.exit_code == 0, result.stdout
    assert line_names(result) == LINES_OF_A_RUN_WITH_A_RECIPE
    assert result.value("reranking") == "stand-in-rerank-n6, 6 candidates, first 3 to generation"
    assert not (world.root / "data" / "no-models").exists()
    document = json.loads(next(world.runs_dir.iterdir()).joinpath("run.json").read_text())
    keys = list(document)
    at = keys.index("stand_ins")
    assert keys[at + 1 : at + 3] == ["reranking_recipe", "reranking_runtime"], keys
    assert document["reranking_recipe"] == {
        "name": "stand-in-rerank-n6",
        "candidates": 6,
        "stand_in": True,
    }
    assert document["reranking_runtime"] is None
    assert world.searches and {search["top_k"] for search in world.searches} == {6}


def test_the_line_names_k_of_the_config(world, capsys):
    """contracts/cli.md: `first <k> to generation`, with k of the config: 4 for
    `harness-rerank-k4`."""
    document = example_config("harness-rerank-k4")
    document["limits"] = read_json(world.root / world.quick_config("harness"))["limits"]
    config = world.write_config(document)
    result = typed(world, capsys, config_file=config, name="k4")
    assert result.exit_code == 0, result.stdout
    assert result.value("reranking") == "stand-in-rerank-n6, 6 candidates, first 4 to generation"


def test_the_line_of_an_experiment_run_follows_changed_parameter(world, capsys):
    """contracts/cli.md: "for an experiment run, after `changed parameter:`, before the
    bounds"."""
    base = typed(world, capsys, config_file=world.quick_config("harness"), name="base")
    assert base.exit_code == 0, base.stdout
    config = config_with(world, "harness-rerank-quick", reranking__enabled="stand-in-rerank-n6")
    result = typed(world, capsys, config_file=config, name="rerank", baseline=base.value("run"))

    assert result.exit_code == 0, result.stdout
    names = line_names(result)
    assert names[7:11] == [
        "baseline",
        "changed parameter",
        "reranking",
        "bound of an embedding call",
    ]
    assert result.value("changed parameter") == 'reranking.enabled, false -> "stand-in-rerank-n6"'


def test_the_tokens_of_the_record_are_those_of_the_run_without_a_recipe(world, capsys):
    """FR-012 and FR-013: the reranker adds no entry to `tokens`, no cost and no call; the
    bounds are those of the same config without a recipe."""
    base = typed(world, capsys, config_file=world.quick_config("harness"), name="base")
    config = config_with(world, "harness-rerank-quick", reranking__enabled="stand-in-rerank-n6")
    rerank = typed(world, capsys, config_file=config, name="rerank")
    assert base.exit_code == 0 and rerank.exit_code == 0, rerank.stdout
    for name in ("bound of an embedding call", "bound of a generation call", "bound of a question"):
        assert base.value(name) == rerank.value(name), name
    assert base.value("spent_usd") == rerank.value("spent_usd")
    assert base.value("status, all questions") == rerank.value("status, all questions")
