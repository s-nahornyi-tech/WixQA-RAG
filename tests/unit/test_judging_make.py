"""The command `judge make` beyond the acceptance checks (task T029 of
specs/009-judge-and-calibration/tasks.md).

Covers data-model.md, "Judging", and research.md, sections 6 and 8:

- "The steps of `judge make`": the 13 steps in their order; where two steps fail, the first is
  named; each refusal or `not carried out` comes before any call, and nothing is written;
- the order of judging: the items in the order of the calibration set, then the questions in
  the order of the run's question set;
- the judging statuses of FR-015 for a failure for good, a reply that cannot be read, a
  temporary failure tried again up to `max_calls`, the time of a request, and a question whose
  first request fails (the second is not sent);
- the budget before each item and each answered question: a budget below the first item stops
  before it; `not_judged` after the stop and `not_answered` kept;
- `spent` with calls that ended without token counts counted at their bound; a call above its
  bound counted;
- the record written next to its place and moved by one rename: `judgings.writing` is gone
  after a judging;
- SC-007: with `OPENAI_API_KEY` set to a known text, no line of the output and no file written
  holds it.
- (task T079, G3 and G4) steps 14 and 15, each before any call, with nothing written and no
  request received: the commit that cannot be read (`GIT_DIR` naming a folder that is no
  repository), outside the registry and in it; in the registry, a temporary checkout named by
  `GIT_DIR` and `GIT_WORK_TREE` whose working tree differs from its commit (refused), and a
  clean one (the command goes on to step 15); a judging identifier that exists in `judgings/`,
  in `judgings.writing/` or in `data/rejected-judgings/<run id>/`; step 13 before 14 and 14
  before 15; the commit recorded is that of the folder of the package. A command that has to
  pass step 13 in the registry gets a key that is not a key and a provider address on this
  machine at which nothing listens (`OPENAI_BASE_URL`), so that no request can leave it.

Every command is typed in a temporary repository root (`JudgeWorld` of
tests/unit/_judge_helpers.py: copies of the example data, the calibration set `example`, the
judge config `harness` and the stand-in directory). The stand-in's prescriptions and the judge
config are changed there by hand.

Added on 2026-11-30 (tasks.md, T029; research.md, section 13, "What the example data cannot
reach"; contracts/records.md, "The stand-in judge"; contracts/cli.md, "`judge make`"):

- replies off price, through stand-in entries that hold `usage`: the tier `flex`,
  `cached_tokens` above 0 and `cache_write_tokens` above 0 each count 1 in the line
  `replies off price:` and in `replies_off_price` of `judging.json`; `reasoning_tokens` above 0
  counts 0;
- a failure about the whole judging, through `fails: "for the whole judging"`: exit code 2,
  the last three lines `spent_usd:`, `reason: the stand-in prescribes a failure of the whole
  judging` and `judge make: not carried out`, no judging, no `judgings.writing`, and the
  requests the stand-in received kept in `data/stand-in-requests/`;
- the progress lines `<n> of <N>: <item id or question id> <judging status>` on standard error,
  *N* the items plus the questions of the set (24), *n* from 1 over both, every unit with its
  line, after a stop at the budget too.

Added on 2026-12-01 (task T089; second code review of `48f17ee`): the revision at
steps 8 and 9 of data-model.md, "Steps 8 to 10: the revision", and contracts/cli.md, each before
any call and with nothing written: a dataset copy at another revision than the run ends as
`not carried out` with the reason of step 8 in the words of `calibration build` and `calibration
check`; a calibration set made at another revision than the copy ends as `refused` with the
reason of step 9, not one of step 10; `judge check` and `judge report` on a copy at another
revision than the run end as `not carried out` with the reason of step 8. What fails before
T092: the reason of step 8 has other words in `48f17ee`'s code (`the dataset copy has the
revision <a>, and the run <run id> records <b>`). The case of step 9 passes already: it checks
what `48f17ee` does.

Not tested, because no input of `judge make` brings it about: a record that fails its own check
and is kept in `data/rejected-judgings/` (research.md, section 13: the code review covers it).

What fails before the feature is implemented: the command group `judge` is unknown.

Added for issue #38 (the order of steps of a judging; the contract is the body of the issue, "In
`judge make`"), registry of the study only: J1, after step 6, the run is the current baseline of
`evals/baseline.json` unless `--other-than-baseline` is given (reason `the run <run> is not the
current baseline <current> of evals/baseline.json; a judging of another run needs
--other-than-baseline`; a file that cannot be read gives `not carried out` with a reason that
starts `evals/baseline.json: `); J2, after J1, the run has no complete judging whose
`judging.json` names a judge config of the same `name` (reason `the run <run> already has a
complete judging <judging id> with the judge config <name>`). Both come before step 7, with
nothing written and no request received; outside the registry neither applies and the option
changes nothing. The tests are at the end of the file; `registry_world` gives the stand-in run
as the current baseline, so that the tests of steps 11 to 15 keep reaching their step.
"""

import datetime
import json
import os
import re
import shutil
import subprocess
from fractions import Fraction
from pathlib import Path

import pytest
from _judge_helpers import (
    ANSWERED,
    ITEM_IDS,
    ITEM_TABLE,
    QUESTION_ORDER,
    RUN,
    RUNS_INVALID_003,
    JudgeWorld,
    gold_answer,
    input_limit,
    item_request,
    question,
    read_json,
    read_lines,
    request_bound,
    run_entries,
    sha256,
    sound_judging,
    write_judging,
)

KNOWN_KEY = "sk-known-text-that-must-never-be-printed-or-written-77aa"
PROGRESS = re.compile(r"\d+ of \d+: (\S+) (\S+)")


def output(result) -> str:
    return f"{result.stdout}\n{result.stderr}"


@pytest.fixture
def world(tmp_path) -> JudgeWorld:
    return JudgeWorld(tmp_path)


def value_of(lines: list[str], name: str) -> str:
    values = [line[len(name) + 2 :] for line in lines if line.startswith(f"{name}: ")]
    assert len(values) == 1, f"one line `{name}:` expected in {lines}"
    return values[0]


def prescription(document: dict, item_or_question: str, criterion: str | None = None) -> dict:
    """The prescription of an item, or of one request of an answered question."""
    if "/" in item_or_question:
        _, answer_hash, context_hash = ITEM_TABLE[item_or_question]
        criterion = item_or_question.split("/")[1]
        owner = item_or_question.split("/")[0]
        reference = sha256(gold_answer(owner)) if criterion == "correct" else context_hash
    else:
        entry = run_entries()[item_or_question]
        answer_hash = entry["answer_sha256"]
        reference = sha256(
            gold_answer(item_or_question) if criterion == "correct" else entry["context"]
        )
    found = [
        r
        for r in document["replies"]
        if (r["criterion"], r["answer_sha256"], r["reference_sha256"])
        == (criterion, answer_hash, reference)
    ]
    assert len(found) == 1
    return found[0]


def fail(entry: dict, way: str) -> None:
    for key in ("reply", "input_tokens", "output_tokens"):
        entry.pop(key, None)
    entry["fails"] = way


def refused_or_not_carried_out(run_command, world, command, verdict, *words):
    """A command that ends before any call: the verdict, one reason naming the words, and
    nothing written."""
    before = world.files()
    result = run_command(command, cwd=world.root)
    assert result.exit_code == 2, output(result)
    assert result.last_line == f"judge make: {verdict}", output(result)
    assert len(result.reasons) == 1, output(result)
    for word in words:
        assert word in result.reasons[0], f"the reason names {word!r}: {result.reasons[0]!r}"
    assert world.files() == before, "nothing is written before all 13 steps hold"
    return result


# --- The steps and their order -------------------------------------------------------------------


@pytest.mark.parametrize("budget", ["0", "-0.5", "2.01", "2.5"])
def test_step_1_a_budget_not_above_0_or_above_2_is_refused(run_command, world, budget):
    """Step 1: "a budget above 0 and at most 2.00"; contracts/cli.md: `the budget of a judging
    is at most 2.00 US dollars (PROJECT.md)` for a budget above 2.00."""
    result = refused_or_not_carried_out(
        run_command, world, world.judge_make(extra=f"--budget-usd={budget}"), "refused"
    )
    if Fraction(budget) > 2:
        assert result.reasons == ["the budget of a judging is at most 2.00 US dollars (PROJECT.md)"]


def test_step_1_a_name_of_the_wrong_form_is_refused(run_command, world):
    refused_or_not_carried_out(run_command, world, world.judge_make(name="Not_A_Name"), "refused")


def test_step_1_comes_before_step_2(run_command, world):
    """A budget above 2.00 together with stand-ins and the registry: the budget is named."""
    command = world.judge_make(extra="--budget-usd 2.5").replace(
        f" --runs-dir {world.RUNS_DIR}", ""
    )
    result = refused_or_not_carried_out(run_command, world, command, "refused", "2.00")
    assert "stand-in" not in result.reasons[0]


def test_step_2_comes_before_step_3(run_command, world):
    """Stand-ins with the registry `evals/runs` (any spelling, as spec 3's rule) and a run that
    does not exist there: the stand-ins are named."""
    command = world.judge_make().replace(
        f"--runs-dir {world.RUNS_DIR}", "--runs-dir ./evals//runs/"
    )
    refused_or_not_carried_out(
        run_command,
        world,
        command,
        "refused",
        "stand-ins are not used with the registry evals/runs",
    )


def test_step_3_a_run_that_does_not_exist_is_refused(run_command, world):
    command = world.judge_make().replace(f"--run {RUN}", "--run 20261101T100000Z-absent")
    refused_or_not_carried_out(run_command, world, command, "refused", "20261101T100000Z-absent")


def test_step_4_comes_before_step_7(run_command, world):
    """An incomplete run judged by its own generation model: the incomplete run is named."""
    shutil.copytree(RUNS_INVALID_003, world.root / "data" / "runs-003")
    document = read_json(world.root / world.JUDGE_CONFIG)
    document.update(name="same", model="example-model")
    document["prices"][0]["model"] = "example-model"
    config = world.write_config(document, name="same")
    command = (
        world.judge_make()
        .replace(f"--run {RUN}", "--run 20261105T100000Z-example-e")
        .replace(f"--runs-dir {world.RUNS_DIR}", "--runs-dir data/runs-003")
        .replace(f"--judge-config {world.JUDGE_CONFIG}", f"--judge-config {config}")
    )
    result = refused_or_not_carried_out(run_command, world, command, "refused", "incomplete")
    assert "example-model" not in result.reasons[0]


def test_step_5_comes_before_step_6(run_command, world):
    """A run on the held-out set with a broken judge config: the held-out set is named."""
    world.change_config(lambda d: d.update(layout="judge-v2"))
    command = world.judge_make().replace(f"--run {RUN}", "--run 20261103T100000Z-example-c")
    result = refused_or_not_carried_out(run_command, world, command, "refused", "harness-hxc")
    assert "layout" not in result.reasons[0]


def test_step_6_comes_before_step_7(run_command, world):
    """A broken config whose model is the run's generation model: the field is named."""
    world.change_config(
        lambda d: (
            d.update(layout="judge-v2", model="example-model")
            or d["prices"][0].update(model="example-model")
        )
    )
    result = refused_or_not_carried_out(run_command, world, world.judge_make(), "refused", "layout")
    assert "generation model" not in result.reasons[0]


def test_step_7_comes_before_step_9(run_command, world):
    """The run's generation model as judge and a calibration set that fails its check: the
    model is named."""
    world.change_config(
        lambda d: d.update(model="example-model") or d["prices"][0].update(model="example-model")
    )
    record = world.root / world.CALIBRATION_DIR / "example.json"
    text = record.read_text(encoding="utf-8")
    record.write_text(text.replace('"known_label": "good"', '"known_label": "bad"', 1), "utf-8")
    refused_or_not_carried_out(run_command, world, world.judge_make(), "refused", "example-model")


def test_step_8_a_dataset_copy_that_cannot_be_read_is_not_carried_out(run_command, world):
    command = world.judge_make().replace(f"--data-dir {world.DATA_DIR}", "--data-dir data/absent")
    refused_or_not_carried_out(run_command, world, command, "not carried out")


def test_step_9_a_calibration_set_that_does_not_exist_is_refused(run_command, world):
    command = world.judge_make().replace("--calibration-set example", "--calibration-set absent")
    refused_or_not_carried_out(run_command, world, command, "refused", "absent")


# --- Steps 8 and 9: the revision (task T089) -----------------------------------------------------

# Two revisions that are full commit hashes, as a manifest and a record hold them
# (specs/001, data-model.md, "Pinned revision"); the example data has the revision `null`.
REVISION_A = "a1" * 20
REVISION_B = "b2" * 20
JUDGING = "20261201T093000Z-harness"


def at_revision(world: JudgeWorld, revision: str) -> None:
    """The copy `data/harness` of the temporary root with its manifest naming this revision;
    its parts, and so the dataset check, are unchanged."""
    manifest = world.root / world.DATA_DIR / "manifest.json"
    text = manifest.read_text(encoding="utf-8")
    assert text.count('"revision": null') == 1
    manifest.write_text(text.replace('"revision": null', f'"revision": "{revision}"'), "utf-8")


def step_8_reason(world: JudgeWorld) -> str:
    """contracts/cli.md, "`judge make`", the table of steps 8 and 9: `the dataset copy <DIR> is
    at the revision <a>, and the run <run id> was made at the revision <b>`, `<DIR>` the copy's
    directory as read and `none` for the revision `null` of the run."""
    return (
        f"the dataset copy {world.DATA_DIR} is at the revision {REVISION_A}, and the run {RUN}"
        " was made at the revision none"
    )


def ended_at_step_8_or_9(run_command, world: JudgeWorld, command: str, verdict: str) -> str:
    """A command that ends at step 8 or 9: exit code 2, the verdict, one reason just before
    it; nothing written below the temporary root (no judging, no `judgings.writing`, nothing in
    `data/rejected-judgings/`), and no line in `data/stand-in-requests/`."""
    before = paths(world.root)
    result = run_command(command, cwd=world.root)
    assert result.exit_code == 2, output(result)
    assert result.last_line == f"judge make: {verdict}", output(result)
    assert len(result.reasons) == 1, output(result)
    assert result.lines[-2] == f"reason: {result.reasons[0]}", output(result)
    assert paths(world.root) == before, "nothing is written before all 15 steps hold"
    assert not (world.run_dir / "judgings").exists()
    assert not (world.run_dir / "judgings.writing").exists()
    assert not (world.root / "data" / "rejected-judgings").exists()
    assert not (world.root / "data" / "stand-in-requests").exists(), "no request was sent"
    return result.reasons[0]


def test_step_8_a_dataset_copy_at_another_revision_than_the_run_is_not_carried_out(
    run_command, world
):
    """data-model.md, "The steps of `judge make`", step 8: "The dataset copy can be read, and
    its revision is the run's"; otherwise `not carried out` with `the dataset copy <DIR> is at
    the revision <a>, and the run <run id> was made at the revision <b>` ("in the words of
    `calibration build` and `calibration check`"); contracts/cli.md, the table of steps 8 and
    9: `judge make: not carried out`, exit code 2, before any call and with nothing written.
    The copy names the revision `a1a1…`; the run was made at `null`."""
    at_revision(world, REVISION_A)
    reason = ended_at_step_8_or_9(run_command, world, world.judge_make(), "not carried out")
    assert reason == step_8_reason(world)


def test_step_9_a_calibration_set_made_at_another_revision_than_the_copy_is_refused(
    run_command, world
):
    """data-model.md, step 9: "a calibration set made at another revision than the dataset
    copy's is refused with the reason of "The check of a calibration set", `the dataset copy
    <DIR> is at the revision <a>, and the calibration set <NAME> was made at the revision
    <b>`"; "Steps 8 to 10: the revision": "Step 10 compares no revision". The record's
    `dataset.revision` is `b2b2…`, every other field as built; the copy and the run are at
    `null`. So the reason is that of step 9 and not one of step 10, and the verdict `refused`,
    exit code 2 (contracts/cli.md, the table of steps 8 and 9). This case passes on `48f17ee`'s
    code: its step 9 already refuses with these words."""
    record = world.root / world.CALIBRATION_DIR / "example.json"
    text = record.read_text(encoding="utf-8")
    assert text.count('"revision": null') == 1
    record.write_text(text.replace('"revision": null', f'"revision": "{REVISION_B}"'), "utf-8")
    reason = ended_at_step_8_or_9(run_command, world, world.judge_make(), "refused")
    assert reason == (
        f"the dataset copy {world.DATA_DIR} is at the revision none, and the calibration set"
        f" example was made at the revision {REVISION_B}"
    )


@pytest.mark.parametrize("command", ["check", "report"])
def test_judge_check_and_report_on_a_copy_at_another_revision_are_not_carried_out(
    run_command, world, command
):
    """contracts/cli.md, "`judge make`": "`judge check` and `judge report` read the dataset
    copy as step 8 does and end as `not carried out` with the same reason as step 8 when it is
    at another revision than the run". The run holds the sound example judging, so that the
    revision is the only thing that stops the command; nothing is written."""
    write_judging(world.run_dir, JUDGING, sound_judging(JUDGING))
    at_revision(world, REVISION_A)
    typed = world.judge_check() if command == "check" else world.judge_report(JUDGING)
    before = paths(world.root)
    result = run_command(typed, cwd=world.root)
    assert result.exit_code == 2, output(result)
    assert result.last_line == f"judge {command}: not carried out", output(result)
    assert result.reasons == [step_8_reason(world)], output(result)
    assert paths(world.root) == before, "nothing is written"


def baseline_file(*runs: str) -> str:
    """The text of an `evals/baseline.json` that names these runs in the order of their
    acceptance; the last one is the current baseline."""
    entries = [
        {
            "run": run,
            "accepted": f"2026-11-{number:02d}",
            "replaced": None if number == len(runs) else f"2026-11-{number + 1:02d}",
        }
        for number, run in enumerate(runs, start=1)
    ]
    return json.dumps({"baselines": entries}, indent=2) + "\n"


SAME_BASELINE = ...  # the default of `registry_world`: the stand-in run is the current baseline


def registry_world(
    world: JudgeWorld, project: str | None, baseline: str | None = SAME_BASELINE, extra: str = ""
) -> str:
    """The example run in the registry `evals/runs` of the temporary root, a `PROJECT.md` with
    this text (none when `project` is None) and an `evals/baseline.json` with this text (by
    default one that names the example run as the current baseline, issue #38, J1; none when
    `baseline` is None). The command has no stand-ins and no key; `extra` is added to it."""
    registry = world.root / "evals" / "runs"
    registry.mkdir(parents=True)
    shutil.copytree(world.run_dir, registry / RUN)
    if project is not None:
        (world.root / "PROJECT.md").write_text(project, encoding="utf-8")
    if baseline is SAME_BASELINE:
        baseline = baseline_file(RUN)
    if baseline is not None:
        (world.root / "evals" / "baseline.json").write_text(baseline, encoding="utf-8")
    command = world.judge_make(stand_in=False, extra=extra)
    return command.replace(f" --runs-dir {world.RUNS_DIR}", "")


@pytest.mark.parametrize(
    ("project", "reason"),
    [
        ("# P\n\n### Decided\n\n- Other line.\n", 'PROJECT.md has no line "- Calibration set:"'),
        (
            "# P\n\n- Calibration set: `calibration-001`, built on 2026-12-01 from `golden-001`,"
            " 100 questions, seed 20261130.\n",
            'PROJECT.md names the calibration set calibration-001 in its line "- Calibration'
            ' set:", not example',
        ),
    ],
)
def test_step_11_the_registry_takes_the_calibration_set_of_project_md(
    run_command, world, project, reason
):
    """Step 11 and FR-014: "A judging of a run in the study's registry (`evals/runs/`) MUST use
    the calibration set that `PROJECT.md` names in its line `- Calibration set:`"."""
    command = registry_world(world, project)
    result = refused_or_not_carried_out(
        run_command, world, f"env -u OPENAI_API_KEY {command}", "refused"
    )
    assert result.reasons == [reason]


def test_step_11_holds_and_step_13_ends_without_the_key(run_command, world):
    """With the right line in `PROJECT.md`, step 11 holds, and without `--stand-in` step 13
    needs `OPENAI_API_KEY`: `not carried out`, naming the setting, nothing written."""
    command = registry_world(
        world,
        "# P\n\n- Calibration set: `example`, built on 2026-12-01 from `harness`, 4 questions,"
        " seed 7.\n",
    )
    refused_or_not_carried_out(
        run_command, world, f"env -u OPENAI_API_KEY {command}", "not carried out", "OPENAI_API_KEY"
    )


def test_step_13_without_stand_ins_and_without_the_key_is_not_carried_out(run_command, world):
    command = f"env -u OPENAI_API_KEY {world.judge_make(stand_in=False)}"
    refused_or_not_carried_out(run_command, world, command, "not carried out", "OPENAI_API_KEY")


# --- Steps 14 and 15 (task T079; data-model.md, "The steps of `judge make`") ---------------------

# The provider's address for a command that passes step 13 with a key that is not a key: a port
# of this machine on which nothing listens, so that no request can leave it, even from code in
# which steps 14 and 15 are missing (the red run, tasks.md, T082).
NO_PROVIDER = {"OPENAI_API_KEY": KNOWN_KEY, "OPENAI_BASE_URL": "http://127.0.0.1:9/v1"}
PROJECT_EXAMPLE = (
    "# P\n\n- Calibration set: `example`, built on 2026-12-01 from `harness`, 4 questions,"
    " seed 7.\n"
)
PACKAGE = Path(__file__).resolve().parents[2] / "src" / "wixqa_rag"


def _git(folder: Path, *arguments: str) -> str:
    """Git in a temporary checkout, with no configuration of the machine and no `GIT_*` of the
    test run."""
    environment = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    environment |= {"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
    completed = subprocess.run(
        [
            "git",
            "-c",
            "user.name=test",
            "-c",
            "user.email=test@example.invalid",
            "-c",
            "commit.gpgsign=false",
            *arguments,
        ],
        cwd=folder,
        env=environment,
        capture_output=True,
        text=True,
        check=True,
    )
    return completed.stdout.strip()


def temporary_checkout(folder: Path, *, differs: bool) -> tuple[dict[str, str], str]:
    """A Git checkout with one commit; with `differs`, a file of its working tree is changed
    after the commit. Returns the environment that points a command's Git at it (`GIT_DIR` and
    `GIT_WORK_TREE`, data-model.md, "Step 14: how the commit is read") and its commit."""
    folder.mkdir(parents=True)
    _git(folder, "init", "-q", ".")
    (folder / "code.py").write_text("VALUE = 1\n", encoding="utf-8")
    _git(folder, "add", "code.py")
    _git(folder, "commit", "-q", "-m", "the code")
    if differs:
        (folder / "code.py").write_text("VALUE = 2\n", encoding="utf-8")
    commit = _git(folder, "rev-parse", "--verify", "HEAD")
    assert re.fullmatch(r"[0-9a-f]{40}", commit), commit
    return {"GIT_DIR": str(folder / ".git"), "GIT_WORK_TREE": str(folder)}, commit


def no_repository(tmp_path: Path) -> dict[str, str]:
    """`GIT_DIR` naming a folder that is no repository: the commit cannot be read."""
    folder = tmp_path / "no-repository"
    folder.mkdir()
    return {"GIT_DIR": str(folder)}


def occupy(parent: Path, name: str = "harness", seconds: int = 60) -> list[str]:
    """Make a directory for every judging identifier that a judging of this name can get if
    it starts within the next seconds (as `occupy` of tests/unit/test_making_steps.py): the
    start time is taken by the command, so the test cannot know the second."""
    now = datetime.datetime.now(datetime.UTC).replace(microsecond=0)
    made = []
    for second in range(-2, seconds):
        time = (now + datetime.timedelta(seconds=second)).strftime("%Y%m%dT%H%M%SZ")
        (parent / f"{time}-{name}").mkdir(parents=True)
        made.append(f"{time}-{name}")
    return made


def paths(root: Path) -> dict[str, bytes | None]:
    """Every file and folder below the root: its path inside it -> its bytes (None for a
    folder), so that a test also sees a folder made by the command."""
    return {
        path.relative_to(root).as_posix(): (path.read_bytes() if path.is_file() else None)
        for path in sorted(root.rglob("*"))
    }


def ended_before_any_call(run_command, world, command, env, verdict) -> str:
    """A command that ends at step 14 or 15: exit code 2, the verdict, one reason; nothing
    written below the temporary root (no judging, no `judgings.writing`, no record in
    `data/rejected-judgings/`), and no request received by the stand-in."""
    before = paths(world.root)
    result = run_command(command, cwd=world.root, env=env, timeout=120)
    assert result.exit_code == 2, output(result)
    assert result.last_line == f"judge make: {verdict}", output(result)
    assert len(result.reasons) == 1, output(result)
    assert result.lines[-2] == f"reason: {result.reasons[0]}"
    assert paths(world.root) == before, "nothing is written before all 15 steps hold"
    assert not (world.root / "data" / "stand-in-requests").exists(), "no request was sent"
    assert result.settings_printed == (), "SC-007: no value of a setting is printed"
    return result.reasons[0]


@pytest.fixture
def built_world(run_command, world) -> JudgeWorld:
    """`JudgeWorld` whose calibration set `example` is the one that `calibration build` of the
    code at hand writes (the command of AC-001), not the copy of `harness-s7.json`: steps 14 and
    15 do not depend on the rule of the calibration set, so these tests reach them whatever rule
    the code has (under `known-labels-v2` the two records are the same file)."""
    (world.root / world.CALIBRATION_DIR / "example.json").unlink()
    result = run_command(
        "python -m wixqa_rag calibration build --question-set harness --size 4 --seed 7"
        f" --name example --out-dir {world.CALIBRATION_DIR} --data-dir {world.DATA_DIR}"
        f" --sets-dir {world.SETS_DIR}",
        cwd=world.root,
        env={"OPENAI_API_KEY": None},
    )
    assert result.exit_code == 0, output(result)
    return world


def test_step_14_the_commit_cannot_be_read_outside_the_registry(run_command, built_world, tmp_path):
    """Step 14 (G3): "The commit of the code can be read"; otherwise `not carried out:` `the
    commit of the code cannot be read`, for a runs directory that is not the registry too
    (contracts/cli.md, steps 14 and 15). `GIT_DIR` names a folder that is no repository."""
    world = built_world
    reason = ended_before_any_call(
        run_command, world, world.judge_make(), no_repository(tmp_path), "not carried out"
    )
    assert reason == "the commit of the code cannot be read"


def test_step_14_the_commit_cannot_be_read_in_the_registry(run_command, built_world, tmp_path):
    """Step 14 in the registry `evals/runs` of a temporary repository root, past step 13 with
    a key: `not carried out`, `the commit of the code cannot be read`."""
    world = built_world
    command = registry_world(world, PROJECT_EXAMPLE)
    reason = ended_before_any_call(
        run_command, world, command, NO_PROVIDER | no_repository(tmp_path), "not carried out"
    )
    assert reason == "the commit of the code cannot be read"


def test_step_14_in_the_registry_code_that_differs_from_its_commit_is_refused(
    run_command, built_world, tmp_path_factory
):
    """Step 14 (G3): "when the runs directory is the registry, the working tree does not differ
    from that commit"; otherwise `refused:` `the code differs from its commit <hash>`, with the
    commit of the checkout that `GIT_DIR` and `GIT_WORK_TREE` name."""
    world = built_world
    git_env, commit = temporary_checkout(tmp_path_factory.mktemp("git") / "c", differs=True)
    command = registry_world(world, PROJECT_EXAMPLE)
    reason = ended_before_any_call(run_command, world, command, NO_PROVIDER | git_env, "refused")
    assert reason == f"the code differs from its commit {commit}"


def test_step_14_holds_in_the_registry_for_a_clean_checkout_and_step_15_follows(
    run_command, built_world, tmp_path_factory
):
    """With a checkout whose working tree is its commit, step 14 holds in the registry and the
    command goes on: here to step 15, which refuses, since every judging identifier the
    command can get exists in `judgings/` (so no request is sent)."""
    world = built_world
    git_env, _ = temporary_checkout(tmp_path_factory.mktemp("git") / "c", differs=False)
    command = registry_world(world, PROJECT_EXAMPLE)
    occupied = occupy(world.root / "evals" / "runs" / RUN / "judgings")
    reason = ended_before_any_call(run_command, world, command, NO_PROVIDER | git_env, "refused")
    found = re.fullmatch(rf"the judging (\S+) exists in evals/runs/{RUN}/judgings", reason)
    assert found and found.group(1) in occupied, reason


@pytest.mark.parametrize(
    ("where", "directory"),
    [
        ("judgings", f"data/runs/{RUN}/judgings"),
        ("judgings.writing", f"data/runs/{RUN}/judgings.writing"),
        ("rejected", f"data/rejected-judgings/{RUN}"),
    ],
)
def test_step_15_a_judging_that_exists_or_is_left_over_is_refused(
    run_command, built_world, where, directory
):
    """Step 15 (G4): "No judging of this identifier exists or is left over: none of `<runs
    dir>/<run id>/judgings/<judging id>`, `<runs dir>/<run id>/judgings.writing/<judging id>`
    and `data/rejected-judgings/<run id>/<judging id>` exists"; otherwise `refused:` `the
    judging <judging id> exists in <directory>`, the directory as a path."""
    world = built_world
    occupied = occupy(world.root / directory)
    reason = ended_before_any_call(run_command, world, world.judge_make(), None, "refused")
    found = re.fullmatch(r"the judging (\S+) exists in (\S+)", reason)
    assert found, reason
    assert found.group(1) in occupied and found.group(1).endswith("-harness"), reason
    assert found.group(2) == directory, reason


def test_step_13_comes_before_step_14(run_command, built_world, tmp_path):
    """Without `--stand-in` and without the key, and with a commit that cannot be read: step
    13 is named (the key), not step 14."""
    world = built_world
    command = f"env -u OPENAI_API_KEY {world.judge_make(stand_in=False)}"
    reason = ended_before_any_call(
        run_command, world, command, no_repository(tmp_path), "not carried out"
    )
    assert "OPENAI_API_KEY" in reason and "commit" not in reason, reason


def test_step_14_comes_before_step_15(run_command, built_world, tmp_path):
    """A commit that cannot be read and an identifier that exists: step 14 is named."""
    world = built_world
    occupy(world.run_dir / "judgings")
    reason = ended_before_any_call(
        run_command, world, world.judge_make(), no_repository(tmp_path), "not carried out"
    )
    assert reason == "the commit of the code cannot be read"


def test_a_judging_with_the_stand_in_records_the_commit_of_the_package(run_command, built_world):
    """data-model.md, "Step 14: how the commit is read": in the folder of the package, not in
    the current directory (a temporary root that is no checkout). `judging.json` records the
    commit that `git rev-parse HEAD` gives in `src/wixqa_rag/`."""
    world = built_world
    environment = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    expected = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=PACKAGE,
        env=environment,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()
    make(run_command, world)
    document = read_json(world.judging_file(world.only_judging(), "judging.json"))
    assert document["commit"] == expected


def test_outside_the_registry_code_that_differs_from_its_commit_is_judged(
    run_command, built_world, tmp_path_factory
):
    """Step 14 outside the registry: only "can be read" matters, so a working tree that differs
    from its commit does not stop the judging; `judging.json` records that commit and
    `uncommitted_changes` true."""
    world = built_world
    git_env, commit = temporary_checkout(tmp_path_factory.mktemp("git") / "c", differs=True)
    make(run_command, world, env=git_env)
    document = read_json(world.judging_file(world.only_judging(), "judging.json"))
    assert (document["commit"], document["uncommitted_changes"]) == (commit, True)


# --- The order of judging and the statuses -------------------------------------------------------


def make(run_command, world, *, extra="", expected_exit=0, env=None):
    result = run_command(world.judge_make(extra=extra), cwd=world.root, env=env)
    assert result.exit_code == expected_exit, output(result)
    return result


def entries(world: JudgeWorld) -> tuple[dict[str, dict], dict[str, dict]]:
    judging = world.only_judging()
    items = {e["item_id"]: e for e in read_lines(world.judging_file(judging, "items.jsonl"))}
    questions = {
        e["question_id"]: e for e in read_lines(world.judging_file(judging, "questions.jsonl"))
    }
    return items, questions


def test_the_items_come_first_then_the_questions_in_the_order_of_the_set(run_command, world):
    """FR-015: "A judging judges the calibration items first, in the order of the calibration
    set, and then the questions of the run, in the order of the set"; the stand-in received
    them in that order."""
    result = make(run_command, world)
    progress = [m.group(1) for m in map(PROGRESS.fullmatch, result.stderr.splitlines()) if m]
    assert progress == ITEM_IDS + QUESTION_ORDER
    items, questions = entries(world)
    assert list(items) == ITEM_IDS and list(questions) == QUESTION_ORDER
    log = world.root / "data" / "stand-in-requests" / f"{world.only_judging()}.jsonl"
    messages = [line for line in log.read_text(encoding="utf-8").splitlines()]
    owners = []
    for line in messages[16:]:
        owners += [q for q in ANSWERED if question(q) in line]
    assert owners == [q for q in ANSWERED for _ in ("correct", "grounded")]
    assert not (world.run_dir / "judgings.writing").exists(), (
        "data-model.md: `judgings.writing` is removed when it is empty"
    )


@pytest.mark.parametrize(
    ("change", "status", "calls"),
    [
        (lambda p: fail(p, "for good"), "error", 1),
        (lambda p: p.update(reply="the verdict is accept"), "error", 1),
        (lambda p: p.update(reply='{"reason": "", "verdict": "accept"}'), "error", 1),
        (lambda p: fail(p, "temporarily"), "call_limit", 2),
    ],
    ids=["for-good", "not-json", "empty-reason", "temporarily"],
)
def test_the_status_of_an_item_that_does_not_get_a_verdict(
    run_command, world, change, status, calls
):
    """FR-015 and research.md, sections 4 and 8: a failure for good and a reply that cannot be
    read end as `error`; a temporary failure is tried again up to `max_calls` (2) and ends as
    `call_limit`. The judging is incomplete and the command ends as done."""
    world.change_stand_in(lambda d: change(prescription(d, "hxa-003/correct/known-bad")))
    result = make(run_command, world)
    items, _ = entries(world)
    entry = items["hxa-003/correct/known-bad"]
    assert (entry["status"], entry["calls"], entry["verdict"]) == (status, calls, None)
    assert "judging complete: no" in result.lines
    assert result.last_line == "judge make: done"
    summary = read_json(world.judging_file(world.only_judging(), "summary.json"))
    assert summary["complete"] is False and summary["items"][status] == 1


def test_a_request_whose_time_passes_ends_as_timeout(run_command, world):
    """research.md, section 8: a temporary failure is tried again "while the calls of the
    request are fewer than `max_calls` and its time is not over; otherwise the request ends as
    `call_limit` or `timeout`". With 0.5 seconds for the request, a wait of 1 second and 5
    calls allowed, the time passes first."""
    world.change_config(
        lambda d: d["limits"].update(timeout_seconds=0.5, max_calls=5, retry_wait_seconds=1)
    )
    world.change_stand_in(
        lambda d: fail(prescription(d, "hxa-002/correct/known-good"), "temporarily")
    )
    make(run_command, world)
    items, _ = entries(world)
    assert items["hxa-002/correct/known-good"]["status"] == "timeout"
    assert items["hxa-002/correct/known-good"]["calls"] < 5


def test_a_question_whose_first_request_fails_gets_no_second_request(run_command, world):
    """data-model.md, "Judging statuses": "when the first fails, the second is not sent, and
    the question has the status of the failure"."""
    world.change_stand_in(lambda d: fail(prescription(d, "hxa-001", "correct"), "for good"))
    make(run_command, world)
    _, questions = entries(world)
    assert questions["hxa-001"]["status"] == "error"
    log = world.root / "data" / "stand-in-requests" / f"{world.only_judging()}.jsonl"
    received = [line for line in log.read_text(encoding="utf-8").splitlines()]
    about = [line for line in received if question("hxa-001") in line]
    assert len(about) == 1 and '"criterion": "correct"' in about[0], (
        "only the request of *correct* of hxa-001 was sent"
    )


def test_a_question_whose_second_request_fails_keeps_the_first_verdict(run_command, world):
    """research.md, section 8: "a verdict already returned is recorded"."""
    world.change_stand_in(lambda d: fail(prescription(d, "hxa-002", "grounded"), "for good"))
    make(run_command, world)
    _, questions = entries(world)
    entry = questions["hxa-002"]
    assert entry["status"] == "error"
    assert entry["verdicts"]["correct"]["verdict"] == "accept"


# --- The budget and what was spent ---------------------------------------------------------------


def test_a_budget_below_the_first_item_stops_before_it(run_command, world):
    """FR-017 and research.md, section 6: the bound of the first item is 0.002874; with a budget
    of 0.002 the judging stops before it, spends nothing, and every item and every answered
    question is `not_judged`; the four questions the run did not answer stay `not_answered`
    (plan.md, point 4)."""
    result = make(run_command, world, extra="--budget-usd 0.002", expected_exit=3)
    assert result.last_line == "judge make: stopped"
    assert value_of(result.lines, "spent_usd") == "0.00000000"
    items, questions = entries(world)
    assert {e["status"] for e in items.values()} == {"not_judged"}
    assert {q: e["status"] for q, e in questions.items()} == {
        q: ("not_judged" if q in ANSWERED else "not_answered") for q in QUESTION_ORDER
    }
    first = items[ITEM_IDS[0]]
    assert first["verdict"] is None and first["calls"] == 0 and first["tokens"] == []
    assert first["cost_usd"] == 0 and first["latency_seconds"] is None
    assert result.reasons and ITEM_IDS[0] in result.reasons[0]


def test_a_call_without_token_counts_is_counted_at_its_bound(run_command, world):
    """research.md, section 6: "*Spent* is the cost of the reported token counts plus the bound
    of every call that ended without token counts". The first item fails for good: its one
    call is counted at the bound of its request, 0.001437; the 15 other items and the 4
    answers cost 0.0057 and 0.00576."""
    world.change_stand_in(lambda d: fail(prescription(d, ITEM_IDS[0]), "for good"))
    result = make(run_command, world)
    bound = request_bound(input_limit(*item_request(ITEM_IDS[0])))
    assert bound == Fraction("0.001437")
    spent = Fraction("0.00038") * 15 + Fraction("0.00576") + bound
    assert value_of(result.lines, "spent_usd") == "0.01289700"
    assert spent == Fraction("0.012897")
    assert value_of(result.lines, "calls counted at their bound") == "1"
    document = read_json(world.judging_file(world.only_judging(), "judging.json"))
    assert document["calls_at_bound"] == 1
    assert Fraction(str(document["spent_usd"])) == spent


def test_a_call_above_its_bound_is_counted_and_still_judged(run_command, world):
    """research.md, section 6: "Every call that reports tokens is compared with the bound of
    its request; the count of calls above it is printed and recorded". 1,000 output tokens at
    2.00 per million exceed the bound of the first item's request."""
    world.change_stand_in(lambda d: prescription(d, ITEM_IDS[0]).update(output_tokens=1000))
    result = make(run_command, world)
    assert value_of(result.lines, "calls above their bound") == "1"
    assert (
        read_json(world.judging_file(world.only_judging(), "judging.json"))["calls_above_bound"]
        == 1
    )
    items, _ = entries(world)
    assert items[ITEM_IDS[0]]["status"] == "judged"
    assert items[ITEM_IDS[0]]["cost_usd"] == 0.0023


# --- The key -------------------------------------------------------------------------------------


def test_no_output_and_no_file_holds_the_key(run_command, world):
    """SC-007 and FR-027: "The provider key is read from the environment and appears in no
    record and no output"."""
    result = make(run_command, world, env={"OPENAI_API_KEY": KNOWN_KEY})
    assert KNOWN_KEY not in result.stdout and KNOWN_KEY not in result.stderr
    assert result.settings_printed == ()
    for name, data in world.files().items():
        assert KNOWN_KEY.encode() not in data, f"{name} holds the key"


# --- Replies off price (added on 2026-11-30) -----------------------------------------------------


@pytest.mark.parametrize(
    ("usage", "counted"),
    [
        ({"service_tier": "flex"}, 1),
        ({"cached_tokens": 100}, 1),
        ({"cache_write_tokens": 50}, 1),
        ({"reasoning_tokens": 30}, 0),
        ({"service_tier": "default", "cached_tokens": 0, "cache_write_tokens": 0}, 0),
    ],
    ids=["tier-flex", "cached", "cache-write", "reasoning-only", "as-without-usage"],
)
def test_a_reply_off_price_is_counted(run_command, world, usage, counted):
    """research.md, section 13: "a reply with the tier `flex`, one with `cached_tokens` above 0
    and one with `cache_write_tokens` above 0 each count 1 in `replies off price` and in
    `replies_off_price`; one with `reasoning_tokens` above 0 counts 0". contracts/cli.md:
    "`replies off price` counts the replies that report another service tier than the
    config's, or cached or cache-write tokens". The reply is still judged."""
    world.change_stand_in(lambda d: prescription(d, ITEM_IDS[0]).update(usage=usage))
    result = make(run_command, world)
    assert value_of(result.lines, "replies off price") == str(counted)
    document = read_json(world.judging_file(world.only_judging(), "judging.json"))
    assert document["replies_off_price"] == counted
    items, _ = entries(world)
    assert items[ITEM_IDS[0]]["status"] == "judged"
    assert "judging complete: yes" in result.lines and result.last_line == "judge make: done"


def test_the_replies_off_price_of_items_and_answers_are_added_up(run_command, world):
    """Each reply is counted once: three items off price in the three ways, one item with
    reasoning tokens only, and one request of a run answer with cached tokens give 4."""

    def change(document):
        prescription(document, ITEM_IDS[0])["usage"] = {"service_tier": "flex"}
        prescription(document, ITEM_IDS[5])["usage"] = {"cached_tokens": 100}
        prescription(document, ITEM_IDS[9])["usage"] = {"cache_write_tokens": 50}
        prescription(document, ITEM_IDS[12])["usage"] = {"reasoning_tokens": 30}
        prescription(document, "hxa-001", "correct")["usage"] = {"cached_tokens": 10}

    world.change_stand_in(change)
    result = make(run_command, world)
    assert value_of(result.lines, "replies off price") == "4"
    document = read_json(world.judging_file(world.only_judging(), "judging.json"))
    assert document["replies_off_price"] == 4


# --- A failure about the whole judging (added on 2026-11-30) -------------------------------------


@pytest.mark.parametrize(
    ("unit", "received"),
    [((ITEM_IDS[3], None), 4), (("hxa-002", "grounded"), 20)],
    ids=["at-the-fourth-item", "at-the-grounded-request-of-hxa-002"],
)
def test_a_failure_about_the_whole_judging_writes_no_record(run_command, world, unit, received):
    """contracts/cli.md, "`judge make`": "A failure about the whole judging ...: the output ends
    with the three lines `spent_usd:`, `reason:` with the `reason` of the failure as it stands
    (... with the stand-in's `fails: "for the whole judging"`, `the stand-in prescribes a
    failure of the whole judging`), and `judge make: not carried out`, exit code 2, no record;
    `judgings.writing` is removed; the requests the stand-in received stay in
    `data/stand-in-requests/`". The requests before the failure and the failing one are
    received: 4 at the fourth item; 16 items, 2 of `hxa-001` and 2 of `hxa-002` at the
    *grounded* request of `hxa-002`."""
    world.change_stand_in(lambda d: fail(prescription(d, *unit), "for the whole judging"))
    runs_before = {k: v for k, v in world.files().items() if k.startswith(f"{world.RUNS_DIR}/")}
    result = make(run_command, world, expected_exit=2)
    assert result.last_line == "judge make: not carried out", output(result)
    assert len(result.lines) >= 3 and result.lines[-3].startswith("spent_usd: "), output(result)
    assert re.fullmatch(r"spent_usd: \d+\.\d{8}", result.lines[-3]), result.lines[-3]
    assert result.lines[-2:] == [
        "reason: the stand-in prescribes a failure of the whole judging",
        "judge make: not carried out",
    ], output(result)
    assert world.judgings() == [], "no record"
    assert not (world.run_dir / "judgings.writing").exists(), "`judgings.writing` is removed"
    assert not (world.root / "data" / "rejected-judgings").exists()
    runs_after = {k: v for k, v in world.files().items() if k.startswith(f"{world.RUNS_DIR}/")}
    assert runs_after == runs_before, "nothing is left in the runs directory"
    logs = sorted((world.root / "data" / "stand-in-requests").glob("*.jsonl"))
    assert len(logs) == 1, logs
    assert len(logs[0].read_text(encoding="utf-8").splitlines()) == received


# --- The progress lines (added on 2026-11-30) ----------------------------------------------------


def progress_lines(result) -> list[str]:
    return [line for line in result.stderr.splitlines() if re.match(r"\d+ of \d+: ", line)]


def expected_progress(item_statuses: dict[str, str], question_statuses: dict[str, str]) -> list:
    units = [(i, item_statuses[i]) for i in ITEM_IDS] + [
        (q, question_statuses[q]) for q in QUESTION_ORDER
    ]
    return [f"{n} of {len(units)}: {unit} {status}" for n, (unit, status) in enumerate(units, 1)]


def test_one_progress_line_per_item_and_per_question_numbered_over_both(run_command, world):
    """contracts/cli.md, "`judge make`": "one line per item and per question of the run's
    question set, `<n> of <N>: <item id or question id> <judging status>`, in the order of
    judging ... *N* is the number of items plus the number of questions of the run's set, 24
    in the example (16 + 8); *n* counts from 1 over both. Every unit gets its line: a question
    that is `not_answered` too". Output of AC-004: `1 of 24: hxa-002/correct/known-good judged`
    to `24 of 24: hxb-003 judged`."""
    result = make(run_command, world)
    expected = expected_progress(
        dict.fromkeys(ITEM_IDS, "judged"),
        {q: ("judged" if q in ANSWERED else "not_answered") for q in QUESTION_ORDER},
    )
    assert expected[0] == "1 of 24: hxa-002/correct/known-good judged"
    assert expected[15] == "16 of 24: hxb-001/grounded/known-bad judged"
    assert expected[-1] == "24 of 24: hxb-003 judged"
    assert progress_lines(result) == expected, result.stderr


def test_after_a_stop_at_the_budget_every_unit_still_gets_its_progress_line(run_command, world):
    """contracts/cli.md: "after a stop at the budget each unit that is `not_judged`, so that the
    last line is `<N> of <N>: …`". With the budget B of AC-008 (0.015) the 16 items and
    `hxa-001` and `hxa-002` are judged, `hxa-003` and `hxb-003` are `not_judged`, and the four
    questions the run did not answer are `not_answered`."""
    result = make(run_command, world, extra="--budget-usd 0.015", expected_exit=3)
    assert result.last_line == "judge make: stopped", output(result)
    statuses = {q: "not_answered" for q in QUESTION_ORDER if q not in ANSWERED}
    statuses |= {"hxa-001": "judged", "hxa-002": "judged"}
    statuses |= {"hxa-003": "not_judged", "hxb-003": "not_judged"}
    expected = expected_progress(dict.fromkeys(ITEM_IDS, "judged"), statuses)
    assert expected[-1] == "24 of 24: hxb-003 not_judged"
    assert progress_lines(result) == expected, result.stderr


def test_after_a_stop_before_the_first_item_every_unit_is_listed_as_not_judged(run_command, world):
    """The budget of 0.002 stops before the first item (research.md, section 6): 24 lines, the
    16 items and the four answered questions `not_judged`, the four others `not_answered`."""
    result = make(run_command, world, extra="--budget-usd 0.002", expected_exit=3)
    expected = expected_progress(
        dict.fromkeys(ITEM_IDS, "not_judged"),
        {q: ("not_judged" if q in ANSWERED else "not_answered") for q in QUESTION_ORDER},
    )
    assert progress_lines(result) == expected, result.stderr


# --- J1 and J2 (issue #38; the order of steps of a judging, registry of the study only) ----------

OTHER_RUN = "20261203T154719Z-baseline-k10"
KEYLESS = "env -u OPENAI_API_KEY"
COMPLETE_ID = "20261201T093000Z-harness"
INCOMPLETE_ID = "20261201T093100Z-harness"


def j1_reason(current: str) -> str:
    return (
        f"the run {RUN} is not the current baseline {current} of evals/baseline.json; "
        "a judging of another run needs --other-than-baseline"
    )


def j2_reason(judging_id: str, name: str = "harness") -> str:
    return f"the run {RUN} already has a complete judging {judging_id} with the judge config {name}"


def stand_in_judging(world: JudgeWorld, judging_id: str, *, name: str, complete: bool) -> None:
    """A stand-in judging of the example run in the registry of the temporary root: only
    `judging.json` (naming the judge config) and `summary.json` (saying whether it is
    complete), as much as J2 reads. Called after `registry_world`."""
    folder = world.root / "evals" / "runs" / RUN / "judgings" / judging_id
    folder.mkdir(parents=True)
    (folder / "judging.json").write_text(json.dumps({"judge_config": {"name": name}}), "utf-8")
    (folder / "summary.json").write_text(json.dumps({"complete": complete}), "utf-8")


def keyless(world: JudgeWorld, **options) -> str:
    """The command of `registry_world` for the example calibration set, typed without a key."""
    return f"{KEYLESS} {registry_world(world, PROJECT_EXAMPLE, **options)}"


def goes_on_to_step_13(run_command, world: JudgeWorld, command: str) -> None:
    """J1 and J2 did not stop the command: it ends at step 13, without the key."""
    refused_or_not_carried_out(run_command, world, command, "not carried out", "OPENAI_API_KEY")


@pytest.mark.parametrize(
    "baselines",
    [baseline_file(OTHER_RUN), baseline_file(RUN, OTHER_RUN)],
    ids=["the-file-names-another-run", "the-run-is-a-former-baseline"],
)
def test_j1_a_run_that_is_not_the_current_baseline_is_refused(run_command, world, baselines):
    """J1: "the run is the current baseline of `evals/baseline.json`, unless the new option
    `--other-than-baseline` is given"; otherwise `refused`, exit code 2, one `reason:` line
    with the words of the contract, naming the run and the current baseline."""
    command = keyless(world, baseline=baselines)
    result = refused_or_not_carried_out(run_command, world, command, "refused")
    assert result.reasons == [j1_reason(OTHER_RUN)]


def test_j1_passes_with_the_option(run_command, world):
    """J1: "unless the new option `--other-than-baseline` is given": the command goes on, here
    to step 13."""
    command = keyless(world, baseline=baseline_file(OTHER_RUN), extra="--other-than-baseline")
    goes_on_to_step_13(run_command, world, command)


def test_j1_the_option_stands_anywhere_among_the_options(run_command, world):
    """The option is a flag without a value; it may stand before the others."""
    command = keyless(world, baseline=baseline_file(OTHER_RUN))
    command = command.replace(" judge make ", " judge make --other-than-baseline ", 1)
    goes_on_to_step_13(run_command, world, command)


@pytest.mark.parametrize("extra", ["", "--other-than-baseline"], ids=["no-option", "option"])
def test_j1_the_current_baseline_passes_with_or_without_the_option(run_command, world, extra):
    """J1: the run is the current baseline: it passes, the option changes nothing."""
    command = keyless(world, baseline=baseline_file(OTHER_RUN, RUN), extra=extra)
    goes_on_to_step_13(run_command, world, command)


@pytest.mark.parametrize(
    "baselines",
    [
        None,
        "{not json\n",
        "[]\n",
        '{"baselines": []}\n',
        '{"baselines": [{"run": "not-a-run", "accepted": "2026-11-30", "replaced": null}]}\n',
        json.dumps({"baselines": [{"run": RUN, "accepted": "2026-11-01", "replaced": None}] * 2}),
    ],
    ids=["missing", "not-json", "not-an-object", "empty-list", "not-a-run-id", "run-named-twice"],
)
def test_j1_a_baseline_file_that_cannot_be_read_is_not_carried_out(run_command, world, baselines):
    """J1: "If `evals/baseline.json` cannot be read or breaks its form, the command ends `not
    carried out` with the reason `evals/baseline.json: <what is wrong>`"."""
    command = keyless(world, baseline=baselines)
    result = refused_or_not_carried_out(run_command, world, command, "not carried out")
    assert result.reasons[0].startswith("evals/baseline.json: "), result.reasons
    assert len(result.reasons[0]) > len("evals/baseline.json: "), "it says what is wrong"


def test_j2_a_run_with_a_complete_judging_of_the_same_judge_config_is_refused(run_command, world):
    """J2: "the run has no complete judging (`summary.json` with `"complete": true`) whose
    `judging.json` names a judge config of the same `name`"; otherwise `refused`, exit code 2,
    with the reason `the run <run> already has a complete judging <judging id> with the judge
    config <name>`."""
    command = keyless(world)
    stand_in_judging(world, COMPLETE_ID, name="harness", complete=True)
    result = refused_or_not_carried_out(run_command, world, command, "refused")
    assert result.reasons == [j2_reason(COMPLETE_ID)]


def test_j2_names_the_complete_judging_among_others(run_command, world):
    """An incomplete judging of the same config and a complete one of another config lie beside
    the complete judging of the same config: the reason names the one that stops it."""
    command = keyless(world)
    stand_in_judging(world, INCOMPLETE_ID, name="harness", complete=False)
    stand_in_judging(world, "20261201T093200Z-other", name="other", complete=True)
    stand_in_judging(world, COMPLETE_ID, name="harness", complete=True)
    result = refused_or_not_carried_out(run_command, world, command, "refused")
    assert result.reasons == [j2_reason(COMPLETE_ID)]


def test_j2_holds_with_the_option_too(run_command, world):
    """The option is for J1 alone: with it, a run that is not the current baseline passes J1
    and J2 still refuses a second judging with the judge config of a complete one."""
    command = keyless(world, baseline=baseline_file(OTHER_RUN), extra="--other-than-baseline")
    stand_in_judging(world, COMPLETE_ID, name="harness", complete=True)
    result = refused_or_not_carried_out(run_command, world, command, "refused")
    assert result.reasons == [j2_reason(COMPLETE_ID)]


@pytest.mark.parametrize(
    "judgings",
    [
        [(INCOMPLETE_ID, "harness", False)],
        [(COMPLETE_ID, "other", True)],
        [(INCOMPLETE_ID, "harness", False), (COMPLETE_ID, "other", True)],
    ],
    ids=["incomplete-same-config", "complete-other-config", "both"],
)
def test_j2_does_not_stop_for_an_incomplete_judging_or_another_judge_config(
    run_command, world, judgings
):
    """J2: "An incomplete judging, or one made with another judge config, does not stop it":
    the command goes on, here to step 13."""
    command = keyless(world)
    for judging_id, name, complete in judgings:
        stand_in_judging(world, judging_id, name=name, complete=complete)
    goes_on_to_step_13(run_command, world, command)


@pytest.mark.parametrize(
    "judge_config",
    ["judge-001", ["harness"], 7, None],
    ids=["text", "list", "number", "null"],
)
def test_j2_a_complete_judging_whose_judge_config_is_not_an_object_does_not_stop_it(
    run_command, world, judge_config
):
    """J2 reads `judging.json` of each judging (issue #38, code review of the pull request): a
    `judge_config` that is not an object names no judge config, so that judging is not counted
    as complete with the config of the command; J2 does not stop for it, and the command goes
    on, here to step 13, with a verdict line and no traceback."""
    command = keyless(world)
    folder = world.root / "evals" / "runs" / RUN / "judgings" / COMPLETE_ID
    folder.mkdir(parents=True)
    (folder / "judging.json").write_text(json.dumps({"judge_config": judge_config}), "utf-8")
    (folder / "summary.json").write_text(json.dumps({"complete": True}), "utf-8")
    result = refused_or_not_carried_out(
        run_command, world, command, "not carried out", "OPENAI_API_KEY"
    )
    assert "Traceback" not in output(result), output(result)


def test_j2_a_run_without_a_judging_goes_on(run_command, world):
    """The run has no folder `judgings`: J2 holds."""
    goes_on_to_step_13(run_command, world, keyless(world))


# The order of the steps ---------------------------------------------------------------------------


def test_j1_comes_before_j2(run_command, world):
    """A run that is not the current baseline and has a complete judging of the same judge
    config: J1 is named."""
    command = keyless(world, baseline=baseline_file(OTHER_RUN))
    stand_in_judging(world, COMPLETE_ID, name="harness", complete=True)
    result = refused_or_not_carried_out(run_command, world, command, "refused")
    assert result.reasons == [j1_reason(OTHER_RUN)]


def test_step_3_comes_before_j1(run_command, world):
    """A run that is not in the registry and a file that names another baseline: the run
    that does not exist is named."""
    command = keyless(world, baseline=baseline_file(OTHER_RUN)).replace(
        f"--run {RUN}", "--run 20261101T100000Z-absent"
    )
    result = refused_or_not_carried_out(
        run_command, world, command, "refused", "20261101T100000Z-absent"
    )
    assert "current baseline" not in result.reasons[0]


def test_step_4_comes_before_j1(run_command, world):
    """An incomplete run of the registry that is not the current baseline: the incomplete run
    is named (steps 3 and 4 refuse as before)."""
    incomplete = "20261105T100000Z-example-e"
    command = keyless(world, baseline=baseline_file(OTHER_RUN)).replace(
        f"--run {RUN}", f"--run {incomplete}"
    )
    shutil.copytree(RUNS_INVALID_003 / incomplete, world.root / "evals" / "runs" / incomplete)
    result = refused_or_not_carried_out(run_command, world, command, "refused", "incomplete")
    assert "current baseline" not in result.reasons[0]


def test_step_5_comes_before_j1(run_command, world):
    """A run on the held-out set that is not the current baseline: the held-out set is named."""
    held_out = "20261103T100000Z-example-c"
    command = keyless(world, baseline=baseline_file(OTHER_RUN)).replace(
        f"--run {RUN}", f"--run {held_out}"
    )
    shutil.copytree(
        world.root / world.RUNS_DIR / held_out, world.root / "evals" / "runs" / held_out
    )
    result = refused_or_not_carried_out(run_command, world, command, "refused", "harness-hxc")
    assert "current baseline" not in result.reasons[0]


@pytest.mark.parametrize("judged", [False, True], ids=["j1", "j2"])
def test_step_6_comes_before_j1_and_j2(run_command, world, judged):
    """A broken judge config, with a run that is not the current baseline (J1) or with a
    complete judging of the same judge config (J2): the field of the config is named."""
    world.change_config(lambda d: d.update(layout="judge-v2"))
    command = keyless(world, baseline=baseline_file(RUN if judged else OTHER_RUN))
    if judged:
        stand_in_judging(world, COMPLETE_ID, name="harness", complete=True)
    result = refused_or_not_carried_out(run_command, world, command, "refused", "layout")
    assert "baseline" not in result.reasons[0] and "complete judging" not in result.reasons[0]


def break_by_the_generation_model(world: JudgeWorld) -> None:
    """The judge model of the config is the generation model of the example run (step 7)."""
    world.change_config(
        lambda d: d.update(model="example-model") or d["prices"][0].update(model="example-model")
    )


def test_j1_comes_before_step_7(run_command, world):
    """The judge model is the run's generation model and the run is not the current baseline:
    J1 is named."""
    break_by_the_generation_model(world)
    command = keyless(world, baseline=baseline_file(OTHER_RUN))
    result = refused_or_not_carried_out(run_command, world, command, "refused")
    assert result.reasons == [j1_reason(OTHER_RUN)]


def test_j2_comes_before_step_7(run_command, world):
    """The judge model is the run's generation model and the run has a complete judging of
    the same judge config (the config is named `harness`): J2 is named."""
    break_by_the_generation_model(world)
    command = keyless(world)
    stand_in_judging(world, COMPLETE_ID, name="harness", complete=True)
    result = refused_or_not_carried_out(run_command, world, command, "refused")
    assert result.reasons == [j2_reason(COMPLETE_ID)]


def test_step_7_still_follows_j1_and_j2(run_command, world):
    """With J1 and J2 held, the judge model that is the generation model is named as before."""
    break_by_the_generation_model(world)
    command = keyless(world)
    result = refused_or_not_carried_out(run_command, world, command, "refused", "example-model")
    assert "baseline" not in result.reasons[0]


@pytest.mark.parametrize("judged", [False, True], ids=["j1", "j2"])
def test_j1_and_j2_come_before_step_11(run_command, world, judged):
    """A `PROJECT.md` without the line `- Calibration set:` (step 11) and a run that is not the
    current baseline (J1) or that has a complete judging of the same config (J2): J1 or J2 is
    named."""
    project = "# P\n\n### Decided\n\n- Other line.\n"
    command = f"{KEYLESS} " + registry_world(
        world, project, baseline=baseline_file(RUN if judged else OTHER_RUN)
    )
    if judged:
        stand_in_judging(world, COMPLETE_ID, name="harness", complete=True)
    result = refused_or_not_carried_out(run_command, world, command, "refused")
    assert result.reasons == [j2_reason(COMPLETE_ID) if judged else j1_reason(OTHER_RUN)]


# No call and nothing written ---------------------------------------------------------------------


@pytest.mark.parametrize("judged", [False, True], ids=["j1", "j2"])
def test_a_refusal_of_j1_or_j2_is_made_before_any_call_with_a_key_set(run_command, world, judged):
    """With a key that is not a key and a provider address at which nothing listens, J1 and J2
    still end the command before any call: the same reason, nothing written (no judging, no
    `judgings.writing`, no record) and no request received by a stand-in."""
    command = registry_world(
        world, PROJECT_EXAMPLE, baseline=baseline_file(RUN if judged else OTHER_RUN)
    )
    if judged:
        stand_in_judging(world, COMPLETE_ID, name="harness", complete=True)
    reason = ended_before_any_call(run_command, world, command, NO_PROVIDER, "refused")
    assert reason == (j2_reason(COMPLETE_ID) if judged else j1_reason(OTHER_RUN))


# Outside the registry of the study ---------------------------------------------------------------


def test_outside_the_registry_j1_and_j2_do_not_apply(run_command, world):
    """ "These steps apply to the registry of the study only, like step 11": a runs directory
    that is not `evals/runs`, with an `evals/baseline.json` that names another run and a
    complete judging of the same judge config, makes its judging."""
    (world.root / "evals").mkdir()
    (world.root / "evals" / "baseline.json").write_text(baseline_file(OTHER_RUN), "utf-8")
    folder = world.run_dir / "judgings" / COMPLETE_ID
    folder.mkdir(parents=True)
    (folder / "judging.json").write_text(json.dumps({"judge_config": {"name": "harness"}}), "utf-8")
    (folder / "summary.json").write_text(json.dumps({"complete": True}), "utf-8")
    make(run_command, world)
    assert len(world.judgings()) == 2, world.judgings()


def test_outside_the_registry_a_baseline_file_that_is_missing_or_broken_is_not_read(
    run_command, world
):
    """Outside the registry the file is not read: no `evals/baseline.json` is no reason."""
    assert not (world.root / "evals" / "baseline.json").exists()
    make(run_command, world)
    assert len(world.judgings()) == 1


def without_timings(value):
    """A record without what differs by nature between two judgings: the measured time of each
    request (`latency_seconds`, at any depth)."""
    if isinstance(value, dict):
        return {k: without_timings(v) for k, v in value.items() if k != "latency_seconds"}
    if isinstance(value, list):
        return [without_timings(v) for v in value]
    return value


def test_outside_the_registry_the_option_is_accepted_and_changes_nothing(run_command, tmp_path):
    """ "`--other-than-baseline` changes nothing": the same judging with and without the option
    ends the same way and records the same verdicts and summary; the measured times, which
    differ between any two judgings, are left out of the comparison."""
    plain, flagged = JudgeWorld(tmp_path / "plain"), JudgeWorld(tmp_path / "flagged")
    first = make(run_command, plain)
    second = make(run_command, flagged, extra="--other-than-baseline")

    def lines(result) -> list[str]:
        return [line for line in result.lines if not line.startswith(("judging:", "record:"))]

    assert lines(first) == lines(second)
    for name in ("items.jsonl", "questions.jsonl"):
        left = read_lines(plain.judging_file(plain.only_judging(), name))
        right = read_lines(flagged.judging_file(flagged.only_judging(), name))
        assert without_timings(left) == without_timings(right), (
            f"{name}: the verdicts, statuses, hashes, usage and costs are the same with and "
            "without the option"
        )
    summary = "summary.json"
    assert read_json(plain.judging_file(plain.only_judging(), summary)) == read_json(
        flagged.judging_file(flagged.only_judging(), summary)
    )
