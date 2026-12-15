"""Two baselines in the section `## Results` of the README (specs/010-baseline-k10-judged,
amendment D: FR-020, SC-006; contracts/results.md; tasks.md, T021a).

`scripts/render_results.py` builds the section from the run registry and
`evals/results-manifest.json`. These tests run it on a temporary registry, manifest and README
written here (the module's `RUNS_DIR`, `MANIFEST` and `README` replaced for the test), never on
the files of the checkout. They cover:

- the roles `candidate` and `former-baseline` and their rules: at most one of each, never both
  together, no experiment and no combination in `run.json`, `decision` null;
- the field `compared_with` and its rules: absent for `change` and `combination`; for the other
  roles a run of the manifest with the role `baseline` or `former-baseline`, not the run itself,
  or null;
- a `change` or `combination` row compared with the baseline that its own `run.json` names,
  which must be an entry of the manifest;
- the column `Compared with`, the heading `### Retrieval: baselines and changes`, the line "Best
  single change" and the words of "How the numbers are measured";
- the three states of the manifest (contracts/results.md, "The three states of the manifest"),
  and that a `change` or `combination` row keeps its `Δ` and gained / lost when a candidate or a
  replacement is added.

The registry of the tests (written here, not taken from the study's records): 200 questions
`q001` to `q200`; a run is described by its retrieval misses (the questions without every gold
article found on the generation list), and its share of questions with every gold article found
is (200 - misses) / 200.

| Run | Kind in `run.json` | Misses | Found | Against `base-a`: Δ, gained / lost |
|---|---|---|---|---|
| `base-a` | none | `q001`-`q080` | 60.0% | — |
| `base-a-repeat` | none | `q002`-`q080`, `q090` | 60.0% | +0.0 pp, 1 / 1 |
| `exp-one` | experiment on `base-a` | `q011`-`q080` | 65.0% | +5.0 pp, 10 / 0 |
| `exp-two` | experiment on `base-a` | `q005`-`q080`, `q100`-`q105` | 59.0% | -1.0 pp, 4 / 6 |
| `exp-both` | combination on `base-a` | `q021`-`q080`, `q100`, `q101` | 69.0% | +9.0 pp, 20 / 2 |
| `base-b` | none (the new run) | `q013`-`q080`, `q120` | 65.5% | +5.5 pp, 12 / 1 |

Against `base-b`, `exp-one` would show -0.5 pp and 2 / 1: a row compared with the wrong
baseline is told apart.

**Readings not fixed by contracts/results.md** (reported to the orchestrator):

- A manifest that breaks a rule is refused as the checks of `912ce14` refuse one: `main` ends
  with `SystemExit`. Each refusal test first renders the valid manifest of the same state, so
  that a refusal for another reason (an unknown role) does not pass it.
- The table of retrieval is the first Markdown table after the heading that starts with
  `### Retrieval:`; its columns are found by their headers `Run`, `Compared with`,
  `Questions gained / lost`, `Decision`, and the one header that starts with `Δ`.
- The cells `Δ` and `Questions gained / lost` of every row have the form of `912ce14`
  (`+5.0 pp`, `10 / 0`), and `—` for a row with no run to compare with; the cell
  `Compared with` holds the label of that run linked as the run link is,
  `[<label>](evals/runs/<run id>/)`, or `—`; a row with no decision shows `—` in `Decision`.
- The line "Best single change" keeps the words of `912ce14`, with the numbers of the best
  change against the run it is compared with.
- Changed for T021c (contracts/results.md of `1296e76`): the field `compared_with` left out of
  an entry of the role `baseline`, `former-baseline`, `candidate` or `repeat` is refused, and
  `null` is refused for a `candidate` and a `repeat`, so the test that showed a candidate with
  `null` as `—` is removed and the candidate of the refusal tests names `base-a`; a refusal
  names the run in its error and leaves the README as it was; the header of the difference
  column is `Δ vs compared run`, and each state prints the heading and the sentence of
  contracts/results.md, "What each state prints".

What fails before T021b: the roles `candidate` and `former-baseline` are unknown, the field
`compared_with` is not read, and the table has no column `Compared with`.
"""

import importlib.util
import json
import re
import shutil
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "render_results.py"


def load_script():
    name = "render_results_baselines"
    spec = importlib.util.spec_from_file_location(name, SCRIPT)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module  # dataclasses look the module up by name
    spec.loader.exec_module(module)
    return module


def q(first: int, last: int) -> set[str]:
    return {f"q{number:03d}" for number in range(first, last + 1)}


BASE_A = "20261101T000000Z-base-a"
REPEAT = "20261101T010000Z-base-a-repeat"
EXP_ONE = "20261101T020000Z-exp-one"
EXP_TWO = "20261101T030000Z-exp-two"
EXP_BOTH = "20261101T040000Z-exp-both"
BASE_B = "20261101T050000Z-base-b"
BASE_C = "20261101T060000Z-base-c"

MISSES = {
    BASE_A: q(1, 80),
    REPEAT: q(2, 80) | {"q090"},
    EXP_ONE: q(11, 80),
    EXP_TWO: q(5, 80) | q(100, 105),
    EXP_BOTH: q(21, 80) | {"q100", "q101"},
    BASE_B: q(13, 80) | {"q120"},
    BASE_C: q(13, 80) | {"q120"},
}
EXPERIMENT = {
    EXP_ONE: {"baseline": BASE_A, "parameter": "retrieval.top_k", "baseline_value": 5, "value": 10},
    EXP_TWO: {"baseline": BASE_A, "parameter": "index", "baseline_value": "a", "value": "b"},
}
COMBINATION = {
    EXP_BOTH: {
        "baseline": BASE_A,
        "changes": [
            {"parameter": "index", "baseline_value": "a", "value": "b", "experiment_run": EXP_TWO},
            {
                "parameter": "retrieval.top_k",
                "baseline_value": 5,
                "value": 10,
                "experiment_run": EXP_ONE,
            },
        ],
    }
}

# The cells against `base-a` of the table above.
AGAINST_BASE_A = {
    REPEAT: ("+0.0 pp", "1 / 1"),
    EXP_ONE: ("+5.0 pp", "10 / 0"),
    EXP_TWO: ("-1.0 pp", "4 / 6"),
    EXP_BOTH: ("+9.0 pp", "20 / 2"),
    BASE_B: ("+5.5 pp", "12 / 1"),
}
LABELS = {
    BASE_A: "Base A",
    REPEAT: "Base A, repeated",
    EXP_ONE: "Change one",
    EXP_TWO: "Change two",
    EXP_BOTH: "Both changes",
    BASE_B: "Base B",
    BASE_C: "Base C",
}
NOTHING = "—"
README_TEXT = "# Title\n\nintro\n\n## Approach\n\nbody\n"


def breakdown(questions: int, found: float) -> dict:
    return {
        "questions": questions,
        "status": {
            "answered": questions,
            "no_answer": 0,
            "error": 0,
            "timeout": 0,
            "call_limit": 0,
        },
        "generation_list": {
            "questions": questions,
            "mean_share_found": found,
            "all_found": round(found * questions),
            "share_all_found": found,
        },
        "retrieved_list": {
            "questions": questions,
            "mean_share_found": found,
            "all_found": round(found * questions),
            "share_all_found": found,
        },
        "cost_usd": {"total": 0.05, "per_question": 0.00025},
        "latency_seconds": {"median": 1.0, "p95": 2.0},
    }


def entry(run: str, role: str, decision=None, **more) -> dict:
    return {
        "id": run,
        "role": role,
        "label": LABELS[run],
        "change": f"what {LABELS[run]} changed",
        "decision": decision,
        "spec": None,
        **more,
    }


def state_1() -> dict:
    """contracts/results.md, state 1: the former baseline alone, with `compared_with`."""
    return {
        "baseline": BASE_A,
        "runs": [
            entry(BASE_A, "baseline", compared_with=None),
            entry(REPEAT, "repeat", compared_with=BASE_A),
            entry(EXP_ONE, "change", "adopted"),
            entry(EXP_TWO, "change", "not adopted"),
            entry(EXP_BOTH, "combination", "not adopted"),
        ],
    }


def state_2() -> dict:
    """State 2: the new run as a candidate, compared with the baseline."""
    manifest = state_1()
    manifest["runs"].append(entry(BASE_B, "candidate", compared_with=BASE_A))
    return manifest


def state_3() -> dict:
    """State 3: the new run the baseline, the old one the former baseline."""
    manifest = state_2()
    manifest["baseline"] = BASE_B
    for item in manifest["runs"]:
        if item["id"] == BASE_A:
            item.update(role="former-baseline", compared_with=None)
        if item["id"] == BASE_B:
            item.update(role="baseline")
    return manifest


class World:
    """A temporary registry, manifest and README, with the module pointed at them."""

    def __init__(self, root: Path, monkeypatch) -> None:
        self.module = load_script()
        self.runs = root / "evals" / "runs"
        self.manifest = root / "evals" / "results-manifest.json"
        self.readme = root / "README.md"
        self.runs.mkdir(parents=True)
        self.readme.write_text(README_TEXT, encoding="utf-8")
        monkeypatch.setattr(self.module, "RUNS_DIR", self.runs)
        monkeypatch.setattr(self.module, "MANIFEST", self.manifest)
        monkeypatch.setattr(self.module, "README", self.readme)

    def write_runs(self, runs) -> None:
        for run in runs:
            folder = self.runs / run
            folder.mkdir(exist_ok=True)
            found = (200 - len(MISSES[run])) / 200
            config = {"experiment": EXPERIMENT.get(run)}
            if run in COMBINATION:
                config["combination"] = COMBINATION[run]
            (folder / "run.json").write_text(
                json.dumps({"run_id": run, "config": config}, indent=2) + "\n", encoding="utf-8"
            )
            summary = {
                "run_id": run,
                "questions": 200,
                "breakdowns": {
                    "all": breakdown(200, found),
                    "single_article": breakdown(160, found),
                    "multi_article": breakdown(40, found),
                },
                "retrieval_misses": sorted(MISSES[run]),
                "questions_without_gold_articles": 0,
            }
            (folder / "summary.json").write_text(
                json.dumps(summary, indent=2) + "\n", encoding="utf-8"
            )

    def write(self, manifest: dict) -> None:
        """The manifest, and a run folder for each of its entries and for no other run."""
        listed = {item["id"] for item in manifest["runs"]}
        for folder in self.runs.iterdir():
            if folder.name not in listed:
                shutil.rmtree(folder)
        self.write_runs(listed)
        self.manifest.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    def render(self, manifest: dict) -> str:
        self.write(manifest)
        assert self.module.main([]) == 0
        return self.readme.read_text(encoding="utf-8")


@pytest.fixture
def world(tmp_path, monkeypatch) -> World:
    return World(tmp_path, monkeypatch)


# --- Reading the section -----------------------------------------------------------------------

RUN_LINK = re.compile(r"\[(?P<label>[^\]]+)\]\(evals/runs/(?P<run>[^/)]+)/\)")


def retrieval_table(text: str) -> dict[str, dict[str, str]]:
    """The rows of the table of retrieval, by run identifier: header -> cell."""
    lines = text.split("\n")
    starts = [n for n, line in enumerate(lines) if line.startswith("### Retrieval:")]
    assert len(starts) == 1, f"one heading `### Retrieval:`; found {len(starts)}"
    table: list[list[str]] = []
    for line in lines[starts[0] + 1 :]:
        if line.startswith("|"):
            table.append([cell.strip() for cell in line.strip().strip("|").split("|")])
        elif table:
            break
    header, rows = table[0], table[2:]
    found: dict[str, dict[str, str]] = {}
    for row in rows:
        cells = dict(zip(header, row, strict=True))
        match = RUN_LINK.fullmatch(cells["Run"])
        assert match, f"the cell Run is a run link; got {cells['Run']!r}"
        found[match.group("run")] = cells
    return found


def delta(cells: dict[str, str]) -> str:
    names = [name for name in cells if name.startswith("Δ")]
    assert len(names) == 1, f"one column whose header starts with `Δ`; got {list(cells)}"
    return cells[names[0]]


def compared_with(cells: dict[str, str]) -> str | None:
    """The run that the cell `Compared with` links, or None for `—`."""
    assert "Compared with" in cells, (
        f"contracts/results.md: a column `Compared with`; {list(cells)}"
    )
    cell = cells["Compared with"]
    if cell == NOTHING:
        return None
    match = RUN_LINK.fullmatch(cell)
    assert match, f"the cell Compared with is a run link or `—`; got {cell!r}"
    assert match.group("label") == LABELS[match.group("run")], cell
    return match.group("run")


def expect_row(rows, run: str, against: str | None) -> None:
    cells = rows[run]
    assert compared_with(cells) == against, f"{run}: compared with {against}; got {cells}"
    if against is None:
        assert (delta(cells), cells["Questions gained / lost"]) == (NOTHING, NOTHING), cells
    else:
        assert against == BASE_A, "every comparison of these states is with base-a"
        assert (delta(cells), cells["Questions gained / lost"]) == AGAINST_BASE_A[run], (
            f"{run}: Δ and gained / lost against {against}; got {cells}"
        )


# --- The three states --------------------------------------------------------------------------


def test_state_1_every_row_is_compared_as_its_manifest_entry_or_run_json_says(world):
    rows = retrieval_table(world.render(state_1()))
    assert list(rows) == [BASE_A, REPEAT, EXP_ONE, EXP_TWO, EXP_BOTH]
    expect_row(rows, BASE_A, None)
    expect_row(rows, REPEAT, BASE_A)
    for run in (EXP_ONE, EXP_TWO, EXP_BOTH):
        expect_row(rows, run, BASE_A)
    assert rows[BASE_A]["Decision"] == NOTHING and rows[REPEAT]["Decision"] == NOTHING


def test_state_2_the_candidate_is_compared_with_the_baseline_and_carries_no_decision(world):
    rows = retrieval_table(world.render(state_2()))
    assert list(rows) == [BASE_A, REPEAT, EXP_ONE, EXP_TWO, EXP_BOTH, BASE_B]
    expect_row(rows, BASE_B, BASE_A)
    assert rows[BASE_B]["Decision"] == NOTHING, "the candidate carries no decision"
    expect_row(rows, BASE_A, None)
    expect_row(rows, REPEAT, BASE_A)


def test_state_3_the_changes_stay_compared_with_the_baseline_of_their_run_json(world):
    rows = retrieval_table(world.render(state_3()))
    expect_row(rows, BASE_A, None)
    expect_row(rows, BASE_B, BASE_A)
    expect_row(rows, REPEAT, BASE_A)
    for run in (EXP_ONE, EXP_TWO, EXP_BOTH):
        expect_row(rows, run, BASE_A)
    assert rows[BASE_B]["Decision"] == NOTHING


@pytest.mark.parametrize("state", [state_2, state_3], ids=["candidate", "replacement"])
def test_a_change_row_keeps_its_delta_and_gained_lost_when_a_run_is_added(world, state):
    """FR-020: the cells `Δ` and `Questions gained / lost` of every change and combination row
    are the same before and after the candidate or the replacement."""
    before = retrieval_table(world.render(state_1()))
    after = retrieval_table(world.render(state()))
    for run in (EXP_ONE, EXP_TWO, EXP_BOTH):
        assert (delta(after[run]), after[run]["Questions gained / lost"]) == (
            delta(before[run]),
            before[run]["Questions gained / lost"],
        ), f"{run}: its row is unchanged"


def test_the_heading_and_the_words_name_the_run_each_row_is_compared_with(world):
    text = world.render(state_3())
    assert "### Retrieval: baselines and changes" in text.split("\n")
    assert "### Retrieval: baseline vs changes" not in text
    assert "compared with the run named in the column `Compared with`" in text, (
        'contracts/results.md: in "How the numbers are measured", gained / lost are "compared '
        'with the run named in the column `Compared with`"'
    )


@pytest.mark.parametrize("state", [state_1, state_3], ids=["state-1", "state-3"])
def test_the_best_single_change_is_compared_with_the_run_it_is_compared_with(world, state):
    """The best change, `exp-one`, against `base-a` (60.0% to 65.0%, 10 gained, 0 lost), also
    once `base-b` is the baseline."""
    text = world.render(state())
    assert (
        "**Best single change:** Change one moved the share of questions with every gold "
        "article found from 60.0% to 65.0%: 10 questions gained, 0 lost"
    ) in text, text


# --- The rules of the manifest -----------------------------------------------------------------


def runs_of(manifest: dict) -> dict[str, dict]:
    return {item["id"]: item for item in manifest["runs"]}


def assert_refused(world: World, valid: dict, change, names: str | None = None) -> None:
    """The valid manifest renders; the same manifest with the change is refused, and the
    README is left as it was (contracts/results.md, "Refusals": "the script stops with an error
    that names the run, and writes nothing"). `names` is the run that the error names."""
    world.render(valid)
    changed = json.loads(json.dumps(valid))
    change(changed)
    world.write(changed)
    before = world.readme.read_bytes()
    with pytest.raises(SystemExit) as refused:
        world.module.main([])
    assert world.readme.read_bytes() == before, "a refusal writes nothing"
    if names is not None:
        assert names in str(refused.value), f"the error names {names}; got {refused.value!r}"


def test_two_candidates_are_refused(world):
    def change(manifest):
        manifest["runs"].append(entry(BASE_C, "candidate", compared_with=BASE_A))

    assert_refused(world, state_2(), change)


# Spec 013 (FR-010; plan.md, Decision 2, approved with the spec by the owner on 2026-12-15): a
# second replacement makes two former baselines, and a candidate waits next to a former
# baseline. The two tests that refused these manifests are replaced by the three below. They
# were `test_two_former_baselines_are_refused` and
# `test_a_candidate_and_a_former_baseline_together_are_refused`.


def state_4() -> dict:
    """Spec 013: state 3 with a second new run `base-c` as a candidate, compared with `base-b`."""
    manifest = state_3()
    manifest["runs"].append(entry(BASE_C, "candidate", compared_with=BASE_B))
    return manifest


def state_5() -> dict:
    """Spec 013: `base-c` the baseline, `base-b` and `base-a` former baselines."""
    manifest = state_4()
    manifest["baseline"] = BASE_C
    runs_of(manifest)[BASE_B].update(role="former-baseline")
    runs_of(manifest)[BASE_C].update(role="baseline")
    return manifest


def test_a_candidate_next_to_a_former_baseline_is_shown(world):
    rows = retrieval_table(world.render(state_4()))
    assert compared_with(rows[BASE_C]) == BASE_B, rows[BASE_C]
    assert rows[BASE_C]["Decision"] == NOTHING, rows[BASE_C]
    for run in (EXP_ONE, EXP_TWO, EXP_BOTH, REPEAT):
        expect_row(rows, run, BASE_A)


def test_two_former_baselines_are_shown(world):
    text = world.render(state_5())
    rows = retrieval_table(text)
    assert compared_with(rows[BASE_C]) == BASE_B, rows[BASE_C]
    assert compared_with(rows[BASE_B]) == BASE_A, rows[BASE_B]
    assert compared_with(rows[BASE_A]) is None, rows[BASE_A]
    for run in (EXP_ONE, EXP_TWO, EXP_BOTH, REPEAT):
        expect_row(rows, run, BASE_A)


@pytest.mark.parametrize(
    ("state", "sentences"),
    [("4", ["SENTENCE_1", "SENTENCE_2", "SENTENCE_3"]), ("5", ["SENTENCE_1", "SENTENCE_3"])],
)
def test_the_states_of_spec_013_print_the_heading_and_sentences_of_their_rows(
    world, state, sentences
):
    text = world.render({"4": state_4, "5": state_5}[state]())
    lines = text.split("\n")
    assert [line for line in lines if line in HEADINGS] == ["### Retrieval: baselines and changes"]
    wanted = [globals()[name] for name in sentences]
    assert flat(" ".join(wanted)) in flat(text), f"state {state}: {sentences}"
    if "SENTENCE_2" not in sentences:
        assert flat(SENTENCE_2) not in flat(text), f"state {state}: no candidate sentence"


def new_role_on(manifest: dict, run: str, role: str) -> None:
    """Give `run` the role, with every other entry kept valid: for `candidate`, on the manifest
    of state 2 without its candidate `base-b`; for `former-baseline`, on that of state 3 with
    `base-a` made a repeat of `base-b`, so that the manifest has one former baseline, `run`,
    and every `compared_with` names the baseline `base-b` or nothing."""
    if role == "candidate":
        manifest["runs"] = [item for item in manifest["runs"] if item["id"] != BASE_B]
    if role == "former-baseline":
        runs_of(manifest)[BASE_A].update(role="repeat", compared_with=BASE_B)
        runs_of(manifest)[REPEAT].update(compared_with=BASE_B)
        runs_of(manifest)[BASE_B].update(compared_with=None)
    against = BASE_A if role == "candidate" else None
    runs_of(manifest)[run].update(role=role, decision=None, compared_with=against)


@pytest.mark.parametrize("run", [EXP_TWO, EXP_BOTH], ids=["experiment", "combination"])
@pytest.mark.parametrize("role", ["candidate", "former-baseline"])
def test_a_new_role_on_a_run_that_names_an_experiment_or_a_combination_is_refused(world, role, run):
    valid = state_2() if role == "candidate" else state_3()
    assert_refused(world, valid, lambda manifest: new_role_on(manifest, run, role))


@pytest.mark.parametrize(
    ("state", "run"), [(state_2, BASE_B), (state_3, BASE_A)], ids=["candidate", "former-baseline"]
)
def test_a_decision_on_a_new_role_is_refused(world, state, run):
    def change(manifest):
        runs_of(manifest)[run]["decision"] = "adopted"

    assert_refused(world, state(), change)


@pytest.mark.parametrize("run", [EXP_ONE, EXP_BOTH], ids=["change", "combination"])
@pytest.mark.parametrize("value", [BASE_A, None], ids=["a-run", "null"])
def test_compared_with_on_a_change_or_a_combination_is_refused(world, run, value):
    def change(manifest):
        runs_of(manifest)[run]["compared_with"] = value

    assert_refused(world, state_1(), change, names=run)


def test_compared_with_a_run_not_in_the_manifest_is_refused(world):
    def change(manifest):
        runs_of(manifest)[REPEAT]["compared_with"] = "20261101T090000Z-absent"

    assert_refused(world, state_1(), change, names=REPEAT)


@pytest.mark.parametrize("target", [EXP_ONE, REPEAT], ids=["a-change", "a-repeat"])
def test_compared_with_a_run_that_is_no_baseline_is_refused(world, target):
    def change(manifest):
        runs_of(manifest)[BASE_B]["compared_with"] = target

    assert_refused(world, state_2(), change, names=BASE_B)


@pytest.mark.parametrize(("state", "run"), [(state_1, BASE_A), (state_3, BASE_B)])
def test_a_run_compared_with_itself_is_refused(world, state, run):
    def change(manifest):
        runs_of(manifest)[run]["compared_with"] = run

    assert_refused(world, state(), change, names=run)


def test_a_change_whose_run_json_names_a_baseline_outside_the_manifest_is_refused(world):
    """contracts/results.md: the baseline of `config.experiment` "must be an entry of the
    manifest". `exp-two` here names `base-b`, which the manifest of state 1 does not list."""
    world.render(state_1())
    EXPERIMENT[EXP_TWO]["baseline"] = BASE_B
    try:
        world.write(state_1())
        with pytest.raises(SystemExit):
            world.module.main([])
    finally:
        EXPERIMENT[EXP_TWO]["baseline"] = BASE_A


@pytest.mark.parametrize(
    ("state", "run"),
    [(state_1, BASE_A), (state_3, BASE_A), (state_2, BASE_B), (state_1, REPEAT)],
    ids=["baseline", "former-baseline", "candidate", "repeat"],
)
def test_an_entry_without_compared_with_is_refused(world, state, run):
    """contracts/results.md, "Refusals": "an entry of the role `baseline`, `former-baseline`,
    `candidate` or `repeat` without the key `compared_with`" (T021c, point 3)."""

    def change(manifest):
        del runs_of(manifest)[run]["compared_with"]

    assert_refused(world, state(), change, names=run)


@pytest.mark.parametrize(
    ("state", "run"), [(state_2, BASE_B), (state_1, REPEAT)], ids=["candidate", "repeat"]
)
def test_a_candidate_or_a_repeat_compared_with_nothing_is_refused(world, state, run):
    """contracts/results.md, "Refusals": "a `candidate` or a `repeat` whose `compared_with` is
    `null`"; `null` is allowed for `baseline` and `former-baseline` only."""

    def change(manifest):
        runs_of(manifest)[run]["compared_with"] = None

    assert_refused(world, state(), change, names=run)


# --- What each state prints (contracts/results.md, T021c points 1 and 4) -----------------------

SENTENCE_1 = (
    "Each change alters **one** setting of the baseline it names and is compared with it; the "
    "combination row alters all four changes together."
)
SENTENCE_2 = (
    "The row of the run that waits for the owner's acceptance as the baseline compares it with "
    "the baseline and carries no decision."
)
# Changed by spec 013 (FR-010; plan.md, Decision 3): it was "The row of the baseline compares
# it with the former baseline and carries no decision; the changes stay compared with the
# former baseline, which they name."
SENTENCE_3 = (
    "The row of the baseline compares it with the former baseline that it replaced and carries "
    "no decision; each change and the combination stay compared with the baseline that they "
    "name."
)
PRINTS = {
    # state: (heading, sentences in their order, words of no other state)
    "1": ("### Retrieval: baseline vs changes", [SENTENCE_1], ["former baseline", "acceptance"]),
    "2": ("### Retrieval: baseline vs changes", [SENTENCE_1, SENTENCE_2], ["former baseline"]),
    "3": ("### Retrieval: baselines and changes", [SENTENCE_1, SENTENCE_3], ["acceptance"]),
}
STATES = {"1": state_1, "2": state_2, "3": state_3}
HEADINGS = ("### Retrieval: baseline vs changes", "### Retrieval: baselines and changes")


def flat(text: str) -> str:
    return re.sub(r"\s+", " ", text)


@pytest.mark.parametrize("state", ["1", "2", "3"])
def test_the_difference_column_is_delta_vs_compared_run(world, state):
    """contracts/results.md: "The header of the difference column is `Δ vs compared run` in
    every state" (it was `Δ vs baseline`)."""
    rows = retrieval_table(world.render(STATES[state]()))
    headers = [name for name in next(iter(rows.values())) if name.startswith("Δ")]
    assert headers == ["Δ vs compared run"], f"the header of the difference column; {headers}"


@pytest.mark.parametrize("state", ["1", "2", "3"])
def test_each_state_prints_its_heading_and_its_sentence_and_none_of_another_state(world, state):
    """contracts/results.md, "What each state prints". Reading: a sentence that follows another
    ("the sentence of state 1, then ...") stands after it with nothing but white space between
    them; the words of another state are looked for in the whole section, in any letter case:
    `former baseline` in states 1 and 2, `acceptance` in states 1 and 3 (the labels of the
    registry of these tests hold neither)."""
    heading, sentences, absent = PRINTS[state]
    text = world.render(STATES[state]())
    lines = text.split("\n")
    assert [line for line in lines if line in HEADINGS] == [heading], (
        f"state {state}: the heading `{heading}`"
    )
    assert flat(" ".join(sentences)) in flat(text), (
        f"state {state}: the sentence under the chart is {sentences}"
    )
    others = [sentence for sentence in (SENTENCE_2, SENTENCE_3) if sentence not in sentences]
    assert not [sentence for sentence in others if flat(sentence) in flat(text)], (
        f"state {state}: no sentence about a row of another state"
    )
    found = [words for words in absent if words in text.lower()]
    assert found == [], f"state {state}: nothing about a row of another state; found {found}"


@pytest.mark.parametrize("state", ["1", "2", "3"])
def test_gained_and_lost_are_explained_against_the_column_compared_with(world, state):
    """contracts/results.md: in "How the numbers are measured", gained / lost are "compared with
    the run named in the column `Compared with`" in every state."""
    text = world.render(STATES[state]())
    assert "compared with the run named in the column `Compared with`" in flat(text)
