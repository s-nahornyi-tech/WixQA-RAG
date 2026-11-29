"""The steps before a run (task T058 of spec 3): `command` of `src/wixqa_rag/making.py`, in a
temporary repository root with doubles for the audit and the store.

Covers:

- spec.md, FR-012: the eleven steps in their order, each with its verdict; "In every such
  case nothing is retrieved, no model is called and no record is written"; FR-014 (a run
  is not carried out when the commit of the code cannot be read, "whatever registry it is
  for" (owner's decision of 2026-11-29); a run written to `evals/runs/` is refused when the
  code differs from its commit, and every run when the registry holds its identifier);
  FR-018 (the budget); FR-025 (stand-ins and other
  data are not combined with the study's registry); FR-029 (refused and not carried out
  share exit code 2 and are told apart by the verdict line); FR-030 (no secret in the
  output);
- data-model.md, "The steps before a run": for each step what has to hold, the verdict
  otherwise, and the reason line; the stand-in directory is read between steps 4 and 5;
- contracts/cli.md, "`run make`": the table of the situations, and "After exit code 2 the
  runs directory holds what it held before";
- contracts/pipeline.md, "`wixqa_rag.making`": `NAME`, `DEFAULT_BUDGET_USD`,
  `LARGEST_BUDGET_USD`, and `command(config_file, question_set, name, budget_usd=None,
  stand_in=None, data_dir=None, sets_dir=None, runs_dir=None)`.

Each test makes one step fail with every earlier step holding. The command is called as the
command line calls it: paths as `Path` values relative to the current directory, and the
budget as the text that was typed (`src/wixqa_rag/cli.py` takes both values "as typed",
because a budget that is no number is step 1 and not a wrong argument).

**The doubles** are those of `World` in tests/unit/_skeleton_helpers.py: the gate
`audit.require_passed_audit`; the functions `connect`, `state_of`, `article_ids`, `search`
and `longest_passage_bytes` of `store`; `standin.read`, wrapped so that every model call is
counted; and `openai.OpenAI`, which fails the test when a client is made. The build record of
the index `harness` is also written to `data/indexes/harness/build.json`, where spec 1
keeps it. The documents named are in specs/003-end-to-end-skeleton/.
"""

import datetime
import importlib
import re
from pathlib import Path

import pytest
from _skeleton_helpers import (
    INVENTED_KEY,
    INVENTED_STORE,
    World,
    baseline_001,
    changed,
    example_config,
    git,
    make_checkout,
    without,
    write_json,
)

RUN_ID = re.compile(r"[0-9]{8}T[0-9]{6}Z-[a-z0-9]+(-[a-z0-9]+)*")


@pytest.fixture
def world(temporary_root, monkeypatch):
    """The temporary root with its doubles; see `World`. While a module of this feature does
    not exist, the doubles cannot be put in place, and the test fails when it types the
    command."""
    found = World(temporary_root)
    try:
        found.settle(monkeypatch)
    except ImportError as error:
        found.missing = error
    return found


def typed(world, capsys, **changes):
    """Type the command; it fails while `src/wixqa_rag/making.py` does not exist."""
    missing = getattr(world, "missing", None)
    if missing is not None:
        pytest.fail(f"a module of the pipeline does not exist yet: {missing}")
    before = world.held()
    result = world.command(capsys, **changes)
    result.before = before
    return result


def assert_ended(world, result, verdict: str, *, reached_the_store: bool = False) -> None:
    """FR-012: the command ends with the verdict of the step, exit code 2 and a `reason:`
    line; "nothing is retrieved, no model is called and no record is written"."""
    assert result.exit_code == 2, result.stdout
    assert result.last_line == f"run make: {verdict}", result.stdout
    assert result.reasons and all(result.reasons), "a `reason:` line stands before the verdict"
    assert not [line for line in result.lines if line in ("run make: done", "run make: stopped")]
    assert world.held() == result.before, "the runs directory holds what it held before"
    assert not (world.root / "data" / "rejected-runs").exists()
    assert world.model_calls == [], "no model is called"
    assert world.searches == [], "nothing is retrieved"
    if not reached_the_store:
        assert world.connections == [], "steps 1 to 8 need no store"
        assert world.audit_calls == [], "the audit is step 9"
    for secret in (INVENTED_STORE, INVENTED_KEY, "invented-word"):
        assert secret not in result.stdout and secret not in result.stderr


def only_reason_and_verdict(result) -> bool:
    """contracts/cli.md: "A request that ends at step 1 to 3 prints its reason and the
    verdict only." """
    return all(line.startswith("reason: ") for line in result.lines[:-1])


# --- The names of the module --------------------------------------------------------------------


def test_the_command_has_its_name_and_the_two_budgets():
    """contracts/pipeline.md, "`wixqa_rag.making`": `NAME` is `"run make"`;
    `DEFAULT_BUDGET_USD` and `LARGEST_BUDGET_USD` are 1.00 and 1.00 (FR-018)."""
    making = importlib.import_module("wixqa_rag.making")

    assert making.NAME == "run make"
    assert making.DEFAULT_BUDGET_USD == 1.00
    assert making.LARGEST_BUDGET_USD == 1.00


# --- Step 1: the request is sound ---------------------------------------------------------------


@pytest.mark.parametrize(
    "name",
    ["Harness", "harness_run", "harness--run", "-harness", "harness-", "a b", "", "x" * 41],
    ids=[
        "capital",
        "underscore",
        "two hyphens",
        "hyphen first",
        "hyphen last",
        "space",
        "empty",
        "41 characters",
    ],
)
def test_step_1_a_name_of_the_wrong_form_is_not_carried_out(world, capsys, name):
    """Step 1: "`--name` has the form of the name in a run identifier": `<NAME> is not a
    name of a run`; contracts/cli.md: "lower-case letters, digits and single hyphens, at most
    40 characters"."""
    result = typed(world, capsys, name=name)

    assert_ended(world, result, "not carried out")
    assert result.reasons == [f"{name} is not a name of a run"]
    assert only_reason_and_verdict(result)


@pytest.mark.parametrize("budget", ["0", "-1", "0.0", "one", "", "1,5", "nan", "inf"])
def test_step_1_a_budget_that_is_not_a_number_above_0_is_not_carried_out(world, capsys, budget):
    """Step 1: "`--budget-usd` is a number above 0": `<X> is not a budget`. A request of the
    wrong form is not carried out, and is not refused (FR-012)."""
    result = typed(world, capsys, budget_usd=budget)

    assert_ended(world, result, "not carried out")
    assert result.reasons == [f"{budget} is not a budget"]
    assert only_reason_and_verdict(result)


def test_step_1_comes_before_step_2(world, capsys):
    """FR-012: the command ends "at the first step that does not hold": a name of the wrong
    form with a budget above the limit is not carried out, not refused."""
    result = typed(world, capsys, name="Harness", budget_usd="1.5")

    assert_ended(world, result, "not carried out")
    assert result.reasons == ["Harness is not a name of a run"]


# --- Step 2: the request keeps the limits of the spec -------------------------------------------


@pytest.mark.parametrize("budget", ["1.5", "1.01", "200"])
def test_step_2_a_budget_above_the_limit_is_refused(world, capsys, budget):
    """Step 2: "The budget is not above 1.00": `the budget <X> is above the limit 1.00`
    (FR-018; AC-019 names the budget `1.5` and the limit `1.00`)."""
    result = typed(world, capsys, budget_usd=budget)

    assert_ended(world, result, "refused")
    assert result.reasons == [f"the budget {budget} is above the limit 1.00"]
    assert only_reason_and_verdict(result)


@pytest.mark.parametrize(
    "runs_dir", [None, "evals/runs"], ids=["no --runs-dir", "evals/runs named"]
)
def test_step_2_a_run_with_stand_ins_is_not_written_to_the_study_registry(world, capsys, runs_dir):
    """Step 2: "`--stand-in` ... is not given together with the registry `evals/runs`": `a
    run with stand-ins is not written to evals/runs` (FR-025; AC-014). "`evals/runs` is the
    registry of the study when `--runs-dir` is absent or names that directory." """
    result = typed(world, capsys, runs_dir=None if runs_dir is None else Path(runs_dir))

    assert_ended(world, result, "refused")
    assert result.reasons == ["a run with stand-ins is not written to evals/runs"]
    assert not (world.root / "evals").exists()


def test_step_2_a_run_on_other_data_is_not_written_to_the_study_registry(world, capsys):
    """Step 2: "`--data-dir` is not given together with the registry `evals/runs`": `a run
    on other data than the pinned dataset is not written to evals/runs` (FR-025)."""
    result = typed(world, capsys, stand_in=None, runs_dir=None)

    assert_ended(world, result, "refused")
    assert result.reasons == [
        "a run on other data than the pinned dataset is not written to evals/runs"
    ]
    assert not (world.root / "evals").exists()


def test_step_2_comes_before_the_config_and_the_settings_are_looked_at(world, capsys, monkeypatch):
    """AC-014: the refusal of step 2 "comes before the settings, the dataset and the store
    are looked at, so the verdict is `refused` whatever their state": here without a
    connection string and with a config that does not exist."""
    monkeypatch.delenv("DATABASE_URL")

    result = typed(world, capsys, runs_dir=None, config_file=world.config("no-such-config"))

    assert_ended(world, result, "refused")
    assert result.reasons == ["a run with stand-ins is not written to evals/runs"]


# --- Step 3: the config can be read -------------------------------------------------------------


def test_step_3_a_config_that_does_not_exist_is_not_carried_out(world, capsys):
    """Step 3: "The config file exists and is one JSON object": `the config <FILE> cannot be
    read`, with the file as it was named."""
    file = world.config("no-such-config")

    result = typed(world, capsys, config_file=file)

    assert_ended(world, result, "not carried out")
    assert result.reasons == [f"the config {file.as_posix()} cannot be read"]
    assert only_reason_and_verdict(result)


@pytest.mark.parametrize("text", ["{", "[]", ""], ids=["cut off", "a list", "empty"])
def test_step_3_a_config_that_is_not_one_json_object_is_not_carried_out(world, capsys, text):
    """Step 3, for a file that exists and is not one JSON object."""
    file = world.config("broken")
    (world.root / file).write_text(text, encoding="utf-8")

    result = typed(world, capsys, config_file=file)

    assert_ended(world, result, "not carried out")
    assert result.reasons == [f"the config {file.as_posix()} cannot be read"]


# --- Step 4: the config is sound ----------------------------------------------------------------


def test_step_4_a_config_that_lacks_a_field_is_refused(world, capsys):
    """Step 4: "The config is sound": `the config <FILE> lacks <field>`; the verdict is
    "refused" (FR-012)."""
    document = without(example_config("harness"), "limits.max_calls") | {"name": "lacking"}
    file = world.write_config(document)

    result = typed(world, capsys, config_file=file)

    assert_ended(world, result, "refused")
    assert result.reasons == [f"the config {file.as_posix()} lacks limits.max_calls"]


def test_step_4_a_value_outside_its_rule_is_refused(world, capsys):
    """Step 4: `… has a <field> that is not <rule>`: here a reranker that is switched on."""
    document = changed(example_config("harness"), "reranking.enabled", True) | {"name": "reranked"}
    file = world.write_config(document)

    result = typed(world, capsys, config_file=file)

    assert_ended(world, result, "refused")
    (reason,) = result.reasons
    assert reason.startswith(f"the config {file.as_posix()} has a reranking.enabled that is not")


def test_step_4_a_model_without_a_price_is_refused(world, capsys):
    """Step 4: `… has no price for the model <model>` (spec.md, edge cases: "without the
    price neither the cost nor the budget can be computed")."""
    document = example_config("harness") | {"name": "unpriced"}
    document["prices"] = document["prices"][:1]
    file = world.write_config(document)

    result = typed(world, capsys, config_file=file)

    assert_ended(world, result, "refused")
    assert result.reasons == [
        f"the config {file.as_posix()} has no price for the model stand-in-generation"
    ]


def test_step_4_a_further_field_is_refused(world, capsys):
    """Step 4: `… has the field <field>, which is not a field of a pipeline config`."""
    document = example_config("harness") | {"name": "extended", "note": "a field of its own"}
    file = world.write_config(document)

    result = typed(world, capsys, config_file=file)

    assert_ended(world, result, "refused")
    assert result.reasons == [
        f"the config {file.as_posix()} has the field note, "
        "which is not a field of a pipeline config"
    ]


def test_step_4_comes_before_the_settings(world, capsys, monkeypatch):
    """FR-012: step 4 before step 5: a config that is not sound is refused also when the
    connection string is missing."""
    monkeypatch.delenv("DATABASE_URL")
    file = world.write_config(without(example_config("harness"), "index") | {"name": "lacking"})

    result = typed(world, capsys, config_file=file)

    assert_ended(world, result, "refused")
    assert result.reasons == [f"the config {file.as_posix()} lacks index"]


# --- Between steps 4 and 5: the stand-in directory ----------------------------------------------


def test_a_stand_in_directory_that_cannot_be_read_is_not_carried_out(world, capsys):
    """data-model.md: "the stand-in directory is read between steps 4 and 5, and one that
    cannot be read ends the command as not carried out"; contracts/cli.md: `reason: the
    stand-in directory <DIR> cannot be read: …`."""
    result = typed(world, capsys, stand_in=Path("no-such-stand-in"))

    assert_ended(world, result, "not carried out")
    (reason,) = result.reasons
    assert reason.startswith("the stand-in directory no-such-stand-in cannot be read: "), reason


def test_a_stand_in_file_of_the_wrong_form_is_not_carried_out(world, capsys):
    """The same, for a directory whose `generation.json` is not a JSON object: the reason
    names the file (contracts/pipeline.md, `StandInError`)."""
    (world.root / "stand-in" / "generation.json").write_text("[]", encoding="utf-8")

    result = typed(world, capsys)

    assert_ended(world, result, "not carried out")
    (reason,) = result.reasons
    assert reason.startswith("the stand-in directory stand-in cannot be read: "), reason
    assert "generation.json" in reason


# --- Step 5: the settings are present -----------------------------------------------------------


def test_step_5_with_stand_ins_only_the_connection_string_is_needed(world, capsys, monkeypatch):
    """Step 5: "`DATABASE_URL` is set, and `OPENAI_API_KEY` unless `--stand-in` is given":
    `the environment variable <NAME> is not set`. With stand-ins the key is not asked for
    (FR-025: "a command reads no provider key")."""
    monkeypatch.delenv("DATABASE_URL")

    result = typed(world, capsys)

    assert_ended(world, result, "not carried out")
    assert result.reasons == ["the environment variable DATABASE_URL is not set"]


def a_run_of_the_study(world) -> dict:
    """The arguments of the command of AC-016: the config `baseline-001` on `golden-001`
    with the registry of the study, the pinned dataset and the real providers."""
    file = world.write_config(baseline_001())
    return {
        "config_file": file,
        "question_set": "golden-001",
        "name": "baseline",
        "stand_in": None,
        "data_dir": None,
        "sets_dir": None,
        "runs_dir": None,
    }


def test_step_5_without_stand_ins_the_key_is_needed(world, capsys):
    """Step 5 and AC-016: without stand-ins the missing key is named, and the command is not
    carried out, "before the code, the registry, the dataset and the store are looked at"."""
    result = typed(world, capsys, **a_run_of_the_study(world))

    assert_ended(world, result, "not carried out")
    assert result.reasons == ["the environment variable OPENAI_API_KEY is not set"]


def test_step_5_every_missing_setting_is_named(world, capsys, monkeypatch):
    """tasks.md, T058: "every missing setting is named"; step 5: "One line per missing
    setting" (AC-016: "When the connection string of the store is missing too, it is named
    as well")."""
    monkeypatch.delenv("DATABASE_URL")

    result = typed(world, capsys, **a_run_of_the_study(world))

    assert_ended(world, result, "not carried out")
    assert sorted(result.reasons) == [
        "the environment variable DATABASE_URL is not set",
        "the environment variable OPENAI_API_KEY is not set",
    ]


def test_step_5_a_setting_that_is_empty_is_not_set(world, capsys, monkeypatch):
    """Spec 1's `settings.MissingSetting`: "A setting is not set, or is set to an empty
    text."""
    monkeypatch.setenv("DATABASE_URL", "")

    result = typed(world, capsys)

    assert_ended(world, result, "not carried out")
    assert result.reasons == ["the environment variable DATABASE_URL is not set"]


def test_the_lines_run_and_config_are_printed_once_steps_1_to_4_hold(world, capsys, monkeypatch):
    """contracts/cli.md: "The lines `run:` and `config:` are printed once steps 1 to 4 hold";
    "With `--stand-in`, the line `stand-ins: <DIR>` follows `config:`". The run identifier
    is formed from the start time and the name (FR-014)."""
    monkeypatch.delenv("DATABASE_URL")
    before = datetime.datetime.now(datetime.UTC).replace(microsecond=0)

    result = typed(world, capsys)

    after = datetime.datetime.now(datetime.UTC)
    assert result.lines[1:3] == ["config: harness", "stand-ins: stand-in"]
    run_id = result.value("run")
    assert RUN_ID.fullmatch(run_id) and run_id.endswith("-harness")
    started = datetime.datetime.strptime(run_id[:16], "%Y%m%dT%H%M%SZ").replace(tzinfo=datetime.UTC)
    assert before <= started <= after
    assert not [line for line in result.lines if line.startswith(("question set:", "index:"))]


# --- Step 6: the code does not differ from its commit (a temporary Git checkout) ----------------


@pytest.fixture
def study(world, monkeypatch):
    """The arguments of a run of the study, with both settings set to invented values."""
    monkeypatch.setenv("OPENAI_API_KEY", INVENTED_KEY)
    return a_run_of_the_study(world)


def test_step_6_a_run_of_the_study_is_refused_when_the_code_differs_from_its_commit(
    world, capsys, study
):
    """tasks.md, T058: "the refusal when the code differs from its commit ... in a temporary
    Git checkout"; step 6: "For `evals/runs`: the working tree does not differ from its
    commit": `the code differs from its commit <hash>` (FR-014)."""
    commit = make_checkout(world.root)
    (world.root / "dataset.json").write_text("{}\n", encoding="utf-8")

    result = typed(world, capsys, **study)

    assert_ended(world, result, "refused")
    assert result.reasons == [f"the code differs from its commit {commit}"]
    assert not (world.root / "evals" / "runs").exists()


def test_step_6_a_new_file_in_the_checkout_is_a_difference_too(world, capsys, study):
    """FR-014: "the code differs from that commit": a file that the commit does not hold."""
    commit = make_checkout(world.root)
    (world.root / "new_module.py").write_text("print('new')\n", encoding="utf-8")

    result = typed(world, capsys, **study)

    assert_ended(world, result, "refused")
    assert result.reasons == [f"the code differs from its commit {commit}"]


def test_step_6_without_a_checkout_the_commit_cannot_be_read(world, capsys, study, monkeypatch):
    """Step 6: "not carried out with `the commit of the code cannot be read` when there is no
    checkout". The temporary root is no checkout, and Git is kept from finding one above
    it."""
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(world.root.parent))

    result = typed(world, capsys, **study)

    assert_ended(world, result, "not carried out")
    assert result.reasons == ["the commit of the code cannot be read"]


def test_step_6_holds_for_a_clean_checkout_and_the_command_goes_on_to_the_dataset(
    world, capsys, study
):
    """With a working tree that does not differ from its commit, steps 6 and 7 hold, and the
    command ends at step 8: the temporary root has no copy of the pinned dataset. So the
    refusal of step 6 is about the difference and not about the registry of the study."""
    make_checkout(world.root)

    result = typed(world, capsys, **study)

    assert_ended(world, result, "not carried out")
    (reason,) = result.reasons
    assert reason.startswith("the dataset check failed for "), reason


def test_step_6_does_not_apply_to_another_registry(world, capsys):
    """Step 6: "For `evals/runs`". A run with stand-ins into `data/runs` is made in a
    checkout whose working tree differs from its commit: it is not refused for that. Here it
    ends at step 8, because the question set does not exist."""
    make_checkout(world.root)
    (world.root / "dataset.json").write_text("{}\n", encoding="utf-8")

    result = typed(world, capsys, question_set="no-such-set")

    assert_ended(world, result, "not carried out")
    assert not [reason for reason in result.reasons if "differs from its commit" in reason]


# --- Step 6, for every registry: the commit of the code can be read -----------------------------

NO_COMMIT = "the commit of the code cannot be read"


@pytest.fixture
def no_checkout(world, monkeypatch):
    """The temporary root is no Git checkout, and Git is kept from finding one above it."""
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(world.root.parent))
    assert not (world.root / ".git").exists()


def assert_ended_at_step_6_without_a_commit(world, result) -> None:
    """Step 6: "For every registry: the commit of the code can be read"; otherwise "not
    carried out with `the commit of the code cannot be read` when there is no checkout, for
    every registry"; spec.md, clarification of 2026-11-29: "before any provider is called".
    The command ends before step 8 (no line of the question set), before step 9 (no audit,
    no connection to the store, no line of the index) and before a model is called."""
    assert_ended(world, result, "not carried out")
    assert result.exit_code == 2
    assert result.reasons == [NO_COMMIT]
    assert not [
        line
        for line in result.lines
        if line.startswith(("question set:", "questions:", "index:", "audit outcome:", "bound of"))
    ], result.stdout
    assert world.audit_calls == [] and world.connections == [] and world.model_calls == []


@pytest.mark.parametrize(
    "runs_dir", ["data/runs", "registries/of-a-test"], ids=["data/runs", "another directory"]
)
def test_step_6_without_a_checkout_a_run_for_another_registry_is_not_carried_out(
    world, capsys, no_checkout, runs_dir
):
    """FR-014: "a run MUST NOT be carried out when that commit cannot be read, whatever
    registry it is for". A run with stand-ins into another registry than `evals/runs`, with
    every other step holding: it ends at step 6, and the registry is not made."""
    result = typed(world, capsys, runs_dir=Path(runs_dir))

    assert_ended_at_step_6_without_a_commit(world, result)
    assert not (world.root / runs_dir).exists()
    assert not (world.root / "evals").exists()


def a_changed_corpus(world) -> dict:
    corpus = world.root / "data" / "harness" / "hx.jsonl"
    corpus.write_bytes(corpus.read_bytes().replace(b"48 hours", b"72 hours"))
    return {}


def a_failed_audit(world) -> dict:
    audit = importlib.import_module("wixqa_rag.audit")
    world.audit_result = audit.AuditResult(
        index="harness",
        outcome=audit.AuditOutcome.NOT_CARRIED_OUT,
        reason="index harness does not exist",
    )
    return {}


def a_silent_store(world) -> dict:
    world.unreachable = True
    return {}


@pytest.mark.parametrize(
    "later_step",
    [
        a_changed_corpus,
        lambda world: {"data_dir": Path("data/no-such-data")},
        lambda world: {"question_set": "no-such-set"},
        lambda world: {"question_set": "harness-other-gold"},
        a_failed_audit,
        a_silent_store,
        lambda world: {"config_file": world.config("harness-other-embedding")},
        lambda world: {"config_file": world.config("harness-budget"), "budget_usd": "0.005"},
    ],
    ids=[
        "step 8, the data directory fails its check",
        "step 8, the data directory does not exist",
        "step 8, the question set does not exist",
        "step 8, the question set fails its check",
        "step 9, the audit was not carried out",
        "step 9, the store cannot be reached",
        "step 10, another embedding model",
        "step 11, a budget below the bound",
    ],
)
def test_step_6_without_a_checkout_comes_before_the_dataset_the_set_the_audit_and_the_store(
    world, capsys, no_checkout, later_step
):
    """FR-012: the command ends "at the first step that does not hold"; data-model.md: "Steps
    1 to 7 need neither the dataset nor the store". Without a checkout, a run for another
    registry whose step 8, 9, 10 or 11 does not hold either ends with the reason of step 6
    alone: the dataset, the question set, the audit and the store were not reached."""
    changes = later_step(world)

    result = typed(world, capsys, **changes)

    assert_ended_at_step_6_without_a_commit(world, result)


def test_step_6_without_a_checkout_comes_before_step_7(world, capsys, no_checkout):
    """FR-012, steps 6 and 7: a run whose identifier the registry already holds, typed where
    no commit can be read, is not carried out for the commit, and is not refused for the
    identifier."""
    occupy(world.runs_dir, "harness")

    result = typed(world, capsys)

    assert_ended_at_step_6_without_a_commit(world, result)
    assert not [reason for reason in result.reasons if "exists in" in reason]


def a_config_that_lacks_a_field(world) -> dict:
    document = without(example_config("harness"), "limits.max_calls") | {"name": "lacking"}
    return {"config_file": world.write_config(document)}


@pytest.mark.parametrize(
    ("earlier_step", "verdict", "reason"),
    [
        (lambda world: {"name": "Harness"}, "not carried out", "Harness is not a name of a run"),
        (lambda world: {"budget_usd": "zero"}, "not carried out", "zero is not a budget"),
        (
            lambda world: {"budget_usd": "1.5"},
            "refused",
            "the budget 1.5 is above the limit 1.00",
        ),
        (
            lambda world: {"runs_dir": None},
            "refused",
            "a run with stand-ins is not written to evals/runs",
        ),
        (
            lambda world: {"config_file": world.config("no-such-config")},
            "not carried out",
            "the config configs/no-such-config.json cannot be read",
        ),
        (
            a_config_that_lacks_a_field,
            "refused",
            "the config configs/lacking.json lacks limits.max_calls",
        ),
    ],
    ids=[
        "step 1, the name",
        "step 1, the budget",
        "step 2, the budget above the limit",
        "step 2, stand-ins with evals/runs",
        "step 3, the config cannot be read",
        "step 4, the config lacks a field",
    ],
)
def test_without_a_checkout_the_reason_of_an_earlier_step_still_wins(
    world, capsys, no_checkout, earlier_step, verdict, reason
):
    """FR-012: the steps are checked in their order. Where no commit can be read, a request
    that does not hold at step 1, 2, 3 or 4 ends with the verdict and the reason of that
    step, and the commit is not named."""
    result = typed(world, capsys, **earlier_step(world))

    assert_ended(world, result, verdict)
    assert result.reasons == [reason]


def test_without_a_checkout_the_missing_setting_of_step_5_still_wins(
    world, capsys, no_checkout, monkeypatch
):
    """FR-012, steps 5 and 6: without the connection string and without a checkout, the
    command names the setting and not the commit."""
    monkeypatch.delenv("DATABASE_URL")

    result = typed(world, capsys)

    assert_ended(world, result, "not carried out")
    assert result.reasons == ["the environment variable DATABASE_URL is not set"]


# --- Step 7: the registry holds no run with this identifier -------------------------------------


def occupy(runs_dir, name: str, seconds: int = 30) -> None:
    """Make a directory for every run identifier that a run of this name can get if it
    starts within the next seconds: the start time is taken by the command, so the test
    cannot know the second."""
    now = datetime.datetime.now(datetime.UTC).replace(microsecond=0)
    for second in range(-2, seconds):
        time = (now + datetime.timedelta(seconds=second)).strftime("%Y%m%dT%H%M%SZ")
        (runs_dir / f"{time}-{name}").mkdir(parents=True)


def test_step_7_a_run_identifier_that_exists_is_refused(world, capsys):
    """tasks.md, T058: "and when the run identifier exists"; step 7: "The registry holds no
    directory named by the run identifier": `run <run id> exists in <runs directory>`
    (FR-014: "every run MUST be refused when the registry already holds its identifier")."""
    make_checkout(world.root)  # Step 6 holds: the commit of the code can be read.
    occupy(world.runs_dir, "harness")

    result = typed(world, capsys)

    assert_ended(world, result, "refused")
    (reason,) = result.reasons
    found = re.fullmatch(r"run (\S+) exists in data/runs", reason)
    assert found, reason
    assert found.group(1) == result.value("run") and found.group(1).endswith("-harness")


def test_step_7_in_the_registry_of_the_study_in_a_git_checkout(world, capsys, study):
    """tasks.md, T058: "each in a temporary Git checkout". The directories of the occupied
    identifiers are empty, so the working tree does not differ from its commit, step 6
    holds, and step 7 refuses the run."""
    make_checkout(world.root)
    occupy(world.root / "evals" / "runs", "baseline")
    assert git(world.root, "status", "--porcelain") == ""
    held = world.held("evals/runs")

    result = typed(world, capsys, **study)

    assert_ended(world, result, "refused")
    (reason,) = result.reasons
    assert re.fullmatch(r"run \S+-baseline exists in evals/runs", reason), reason
    assert world.held("evals/runs") == held


def test_step_7_a_run_of_another_name_is_not_refused_for_it(world, capsys):
    """The identifier is the start time and the name: a run of another name, started in the
    same second, has another identifier. Here it goes on and ends at step 8."""
    make_checkout(world.root)  # Step 6 holds: the commit of the code can be read.
    occupy(world.runs_dir, "other")

    result = typed(world, capsys, question_set="no-such-set")

    assert_ended(world, result, "not carried out")
    assert result.reasons == ["question set no-such-set does not exist in data/sets"]


# --- Step 8: the dataset copy and the question set ----------------------------------------------


def test_step_8_a_data_directory_that_fails_its_check_is_not_carried_out(world, capsys):
    """Step 8: "The data directory passes the dataset check": `the dataset check failed for
    <DIR>`. Here one article of the corpus file is changed, so the file no longer has the
    fingerprint of its manifest."""
    make_checkout(world.root)  # Step 6 holds: the commit of the code can be read.
    corpus = world.root / "data" / "harness" / "hx.jsonl"
    corpus.write_bytes(corpus.read_bytes().replace(b"48 hours", b"72 hours"))

    result = typed(world, capsys)

    assert_ended(world, result, "not carried out")
    assert result.reasons == ["the dataset check failed for data/harness"]


def test_step_8_a_data_directory_that_does_not_exist_is_not_carried_out(world, capsys):
    """Step 8, for a directory that is absent (spec.md, edge cases: "the local copy of the
    dataset is absent")."""
    make_checkout(world.root)  # Step 6 holds: the commit of the code can be read.
    result = typed(world, capsys, data_dir=Path("data/no-such-data"))

    assert_ended(world, result, "not carried out")
    (reason,) = result.reasons
    assert "data/no-such-data" in reason


def test_step_8_a_question_set_that_does_not_exist_is_not_carried_out(world, capsys):
    """Step 8: "the question set exists": `question set <V> does not exist in <sets
    directory>`."""
    make_checkout(world.root)  # Step 6 holds: the commit of the code can be read.
    result = typed(world, capsys, question_set="no-such-set")

    assert_ended(world, result, "not carried out")
    assert result.reasons == ["question set no-such-set does not exist in data/sets"]


def test_step_8_a_question_set_that_fails_its_check_is_not_carried_out(world, capsys):
    """Step 8: "and passes the check of `set check`": `the check of question set <V>
    failed`. `harness-other-gold` records other gold articles for `hxa-003` than the dataset
    has (spec 2's data-model.md, "Example data")."""
    make_checkout(world.root)  # Step 6 holds: the commit of the code can be read.
    result = typed(world, capsys, question_set="harness-other-gold")

    assert_ended(world, result, "not carried out")
    assert result.reasons[-1] == "the check of question set harness-other-gold failed"


def test_the_lines_of_the_question_set_are_printed_once_step_8_holds(world, capsys):
    """contracts/cli.md: "`question set:` and `questions:` once step 8 holds; `index:` with
    step 9". A run that ends at step 9 has printed them; one that ends at step 8 has not."""
    make_checkout(world.root)  # Step 6 holds: the commit of the code can be read.
    audit = importlib.import_module("wixqa_rag.audit")
    world.audit_result = audit.AuditResult(
        index="harness",
        outcome=audit.AuditOutcome.NOT_CARRIED_OUT,
        reason="index harness does not exist",
    )

    at_9 = typed(world, capsys)
    at_8 = typed(world, capsys, question_set="no-such-set")

    assert "question set: harness (golden)" in at_9.lines and "questions: 8" in at_9.lines
    assert "index: harness" in at_9.lines
    assert not [
        line for line in at_8.lines if line.startswith(("question set:", "questions:", "index:"))
    ]


# --- Step 9: the audit of the index with the run's question set ---------------------------------


def test_step_9_the_audit_is_made_through_the_gate_with_the_question_set_of_the_run(world, capsys):
    """Step 9: "`require_passed_audit(index, question_set=V)` returns" (Principle I; US1,
    scenario 1). The gate is asked once, for the index of the config, the data directory and
    the sets directory of the request, and the question set of the run. Here the audit was
    not carried out, so nothing follows."""
    make_checkout(world.root)  # Step 6 holds: the commit of the code can be read.
    audit = importlib.import_module("wixqa_rag.audit")
    world.audit_result = audit.AuditResult(
        index="harness",
        outcome=audit.AuditOutcome.NOT_CARRIED_OUT,
        reason="index harness does not exist",
    )

    typed(world, capsys)

    (call,) = world.audit_calls
    assert call["index"] == "harness"
    assert call["question_set"] == "harness"
    assert (world.root / call["data_dir"]).resolve() == (world.root / "data/harness").resolve()
    assert (world.root / call["sets_dir"]).resolve() == (world.root / "data/sets").resolve()


def test_step_9_an_audit_that_was_not_carried_out_ends_the_run_with_its_reason(world, capsys):
    """Step 9: `the audit of the index <index> was not carried out: <the audit's reason>`;
    AC-011: "a `reason:` line that names the index `no-such-index` and the audit"."""
    make_checkout(world.root)  # Step 6 holds: the commit of the code can be read.
    audit = importlib.import_module("wixqa_rag.audit")
    world.audit_result = audit.AuditResult(
        index="no-such-index",
        outcome=audit.AuditOutcome.NOT_CARRIED_OUT,
        reason="index no-such-index does not exist",
    )

    result = typed(world, capsys, config_file=world.config("harness-no-index"))

    assert_ended(world, result, "not carried out", reached_the_store=True)
    assert result.reasons == [
        "the audit of the index no-such-index was not carried out: "
        "index no-such-index does not exist"
    ]
    assert world.audit_calls[0]["index"] == "no-such-index"


def test_step_9_an_audit_that_failed_prints_its_lines_and_ends_the_run(world, capsys):
    """Step 9: `the audit of the index <index> failed` "after the lines of the audit";
    contracts/cli.md, the output of AC-012: the lines of the audit as `index audit` prints
    them, "with `audit outcome: failed` in place of the audit's own verdict line"."""
    make_checkout(world.root)  # Step 6 holds: the commit of the code can be read.
    audit = importlib.import_module("wixqa_rag.audit")
    document = {
        "index": "harness",
        "dataset": {"name": "harness", "revision": None},
        "question_set": {
            "description": "question set harness (golden)",
            "parts": ["hxa", "hxb"],
            "questions": 8,
        },
        "articles_in_corpus": 7,
        "articles_in_index": 6,
        "missing_from_index": ["hx-007"],
        "not_in_corpus": [],
        "unknown_references": [],
        "questions_without_article_ids": 0,
        "outcome": "failed",
        "audited_at": "2026-12-01T09:29:00Z",
    }
    world.audit_result = audit.AuditResult.from_document(document)

    result = typed(world, capsys)

    assert_ended(world, result, "not carried out", reached_the_store=True)
    assert result.reasons == ["the audit of the index harness failed"]
    start = result.lines.index("index: harness")
    assert result.lines[start:] == [
        "index: harness",
        "missing from index: 1",
        "  hx-007",
        "not in corpus: 0",
        "unknown question references: 0",
        "audit outcome: failed",
        "reason: the audit of the index harness failed",
        "run make: not carried out",
    ]
    assert "audit: failed" not in result.lines


def test_step_9_a_store_that_cannot_be_reached_ends_the_run_as_not_carried_out(world, capsys):
    """FR-022: "A store that does not answer within the limit for connecting ends ... a run
    as not carried out, with the reason". The gate reports it as an audit that was not
    carried out, with the reason of `store.Unreachable`."""
    make_checkout(world.root)  # Step 6 holds: the commit of the code can be read.
    audit = importlib.import_module("wixqa_rag.audit")
    world.audit_result = audit.AuditResult(
        index="harness",
        outcome=audit.AuditOutcome.NOT_CARRIED_OUT,
        reason="the vector store did not answer within 10 seconds",
    )

    result = typed(world, capsys)

    assert_ended(world, result, "not carried out", reached_the_store=True)
    assert result.reasons == [
        "the audit of the index harness was not carried out: "
        "the vector store did not answer within 10 seconds"
    ]


# --- Step 10: the embedding model of the config is the one of the index -------------------------


def test_step_10_another_embedding_model_than_the_index_was_built_with_is_refused(world, capsys):
    """Step 10: "`models.embedding` is the `model_requested` of the build record": `the
    config names the embedding model <a>, the index <index> was built with <b>` (FR-003;
    AC-013). `harness-other-embedding.json` is sound, so it passes step 4."""
    make_checkout(world.root)  # Step 6 holds: the commit of the code can be read.
    result = typed(world, capsys, config_file=world.config("harness-other-embedding"))

    assert_ended(world, result, "refused", reached_the_store=True)
    assert result.reasons == [
        "the config names the embedding model other-embedding, "
        "the index harness was built with stand-in-embedding"
    ]
    assert "audit outcome: passed" in result.lines, "step 9 held"


def test_step_10_compares_the_model_that_was_requested_for_the_build(world, capsys):
    """Step 10 names `model_requested`: an index whose provider reported a more specific
    name than the one requested is still the index of the config."""
    make_checkout(world.root, ignore=("data/",))
    world.build_record["embedding"]["model_reported"] = "stand-in-embedding-2026-11-29"
    write_json(world.root / "data" / "indexes" / "harness" / "build.json", world.build_record)

    result = typed(world, capsys, question_set="harness-hxc", config_file=world.quick_config())

    assert result.exit_code == 0, result.stdout
    assert result.last_line == "run make: done"


# --- Step 11: the budget covers the bound of one question ---------------------------------------


def test_step_11_a_budget_below_the_bound_of_a_question_is_refused(world, capsys):
    """Step 11: "The budget is not below the bound of a question": `the budget <X> does not
    cover one question, whose bound is <Y>` (FR-018, FR-019; AC-020 names the budget `0.005`
    and the bound `0.009`). With `harness-budget.json` the bound of a question is 0.009."""
    make_checkout(world.root)  # Step 6 holds: the commit of the code can be read.
    result = typed(world, capsys, config_file=world.config("harness-budget"), budget_usd="0.005")

    assert_ended(world, result, "refused", reached_the_store=True)
    (reason,) = result.reasons
    assert re.fullmatch(
        r"the budget 0\.0050* does not cover one question, whose bound is 0\.0090*", reason
    ), reason


def test_step_11_a_budget_equal_to_the_bound_of_a_question_covers_it(world, capsys):
    """Step 11: "not below": a budget of exactly 0.009 covers one question. The run asks
    `hxa-001`, which costs 0.001, and stops before `hxa-002`: 0.001 + 0.009 is above 0.009."""
    make_checkout(world.root, ignore=("data/",))

    result = typed(world, capsys, config_file=world.config("harness-budget"), budget_usd="0.009")

    assert result.exit_code == 3, result.stdout
    assert result.last_line == "run make: stopped"
    assert "questions asked: 1" in result.lines and "questions not asked: 7" in result.lines
