"""The record of a calibration set and its check (task T014 of
specs/009-judge-and-calibration/tasks.md): `calibration build` and `calibration check` beyond
the acceptance checks AC-001 to AC-003.

Covers:

- contracts/records.md, "`evals/calibration/<name>.json`": the canonical form of spec 2 and the
  key order of the record, of an item and of each kind's `change`; data-model.md, "The
  calibration set record": the counts;
- data-model.md, "Refusals of `calibration build`" (nothing written): a name of the wrong form,
  a rule that does not draw from exactly two parts, Q odd or below 2, and the order in which
  they are examined (the name before the role, the role before Q);
- data-model.md, "The check of a calibration set": one `difference:` line per top-level field
  that differs, naming it; one line per item that differs, naming the item and every field
  that differs with both values; a record, a question set or a dataset copy that cannot be
  read ends the check as `not carried out` with exit code 2;
- (task T078, S1) data-model.md, "The check of a calibration set" and "The revision at the
  build": a dataset copy at another revision than the record's, or than the question set's,
  ends the check or the build as `not carried out` with its reason, before anything is made and
  with nothing written;
- contracts/records.md, "Python names": `calibration.py` "Reads files only; imports neither the
  store nor a provider".

Every command is typed in a temporary repository root (the fixture `harness_copy` of
tests/conftest.py: `data/harness` and `data/sets`); records are written to `data/cal`. No file
of the checkout is written.

What fails before the feature is implemented: the command group `calibration` is unknown
(exit code 2), and `src/wixqa_rag/calibration.py` does not exist.
"""

import ast
import json
import shutil
from pathlib import Path

import pytest
from _calibration_world import ARTICLES, Row, RuleWorld, canonical

SOURCE = Path(__file__).resolve().parents[2] / "src" / "wixqa_rag" / "calibration.py"
EXAMPLE = Path(__file__).resolve().parents[1] / "data" / "calibration-sets" / "harness-s7.json"

TOP_LEVEL = [
    "name",
    "rule",
    "question_set",
    "dataset",
    "draw",
    "context_layout",
    "skipped",
    "counts",
    "items",
]
ITEM_KEYS = [
    "id",
    "question_id",
    "part",
    "articles",
    "criterion",
    "known_label",
    "kind",
    "change",
    "answer_sha256",
    "context_sha256",
]
CHANGE_KEYS = {
    "gold": None,
    "step_removed": ["step", "number", "removed"],
    "fact_changed": ["occurrence", "number", "replacement"],
    "other_answer": ["question_id"],
    "gold_with_articles": ["article_ids"],
    "statement_added": ["question_id", "sentence", "text", "place"],
    "other_context": ["question_id", "article_ids"],
}


def build_line(question_set="harness", size=4, seed=7, name="example", out_dir="data/cal"):
    return (
        f"python -m wixqa_rag calibration build --question-set {question_set} --size {size}"
        f" --seed {seed} --name {name} --out-dir {out_dir} --data-dir data/harness"
        " --sets-dir data/sets"
    )


def check_line(name="example", calibration_dir="data/cal", data_dir="data/harness"):
    return (
        f"python -m wixqa_rag calibration check --name {name} --calibration-dir"
        f" {calibration_dir} --data-dir {data_dir} --sets-dir data/sets"
    )


def files(root: Path) -> dict[str, bytes]:
    return {
        f.relative_to(root).as_posix(): f.read_bytes()
        for f in sorted(root.rglob("*"))
        if f.is_file()
    }


def output(result) -> str:
    return f"{result.stdout}\n{result.stderr}"


# --- The form of the record ----------------------------------------------------------------------


@pytest.mark.parametrize(("size", "seed"), [(6, 11), (2, 0), (4, 20261130)])
def test_the_record_is_canonical_with_its_keys_in_order_and_its_counts(
    run_command, harness_copy, size, seed
):
    """contracts/records.md: the canonical form, the key order of the record, of `counts`, of
    an item and of `change` by kind; data-model.md: `counts.items` is 4 × the questions taken,
    `known_good` = `known_bad` = the questions taken for each criterion, and the counts of the
    kinds add up to the known-bad items, the known-good kind to the known-good items."""
    result = run_command(build_line(size=size, seed=seed), cwd=harness_copy.root)
    assert result.exit_code == 0, output(result)
    file = harness_copy.root / "data" / "cal" / "example.json"
    data = file.read_bytes()
    document = json.loads(data)
    assert data == canonical(document), "the canonical form of spec 2"
    assert list(document) == TOP_LEVEL
    assert list(document["question_set"]) == ["version", "role", "fingerprint"]
    assert list(document["dataset"]) == ["name", "revision"]
    assert list(document["draw"]) == ["method", "seed", "questions", "parts"]
    assert document["draw"]["seed"] == seed and document["draw"]["questions"] == size
    counts = document["counts"]
    assert list(counts) == ["items", "correct", "grounded"]
    assert list(counts["correct"]) == ["known_good", "known_bad", "kinds"]
    assert list(counts["correct"]["kinds"]) == [
        "gold",
        "step_removed",
        "fact_changed",
        "other_answer",
    ]
    assert list(counts["grounded"]["kinds"]) == [
        "gold_with_articles",
        "statement_added",
        "other_context",
    ]
    items = document["items"]
    assert counts["items"] == len(items) == 4 * size
    for criterion, good_kind in (("correct", "gold"), ("grounded", "gold_with_articles")):
        of = counts[criterion]
        assert of["known_good"] == of["known_bad"] == size
        assert of["kinds"][good_kind] == size
        assert sum(of["kinds"].values()) == 2 * size
        for kind, number in of["kinds"].items():
            assert number == sum(
                1 for i in items if i["criterion"] == criterion and i["kind"] == kind
            )
    for item in items:
        assert list(item) == ITEM_KEYS, item["id"]
        keys = CHANGE_KEYS[item["kind"]]
        assert (item["change"] is None) if keys is None else list(item["change"]) == keys
        assert (
            item["id"] == f"{item['question_id']}/{item['criterion']}/known-{item['known_label']}"
        )
        assert (item["context_sha256"] is None) == (item["criterion"] == "correct")
    # Four items per question in this order.
    order = [item["id"].split("/", 1)[1] for item in items[:4]]
    assert order == [
        "correct/known-good",
        "correct/known-bad",
        "grounded/known-good",
        "grounded/known-bad",
    ]


def test_a_build_with_another_seed_passes_its_check(run_command, harness_copy):
    """FR-013: the check of a set made by the build itself passes, whatever the seed."""
    result = run_command(f"{build_line(size=6, seed=11)} && {check_line()}", cwd=harness_copy.root)
    assert result.exit_code == 0, output(result)
    assert result.last_line == "calibration check: passed"
    assert "items: 24" in result.lines


# --- Refusals -----------------------------------------------------------------------------------


@pytest.mark.parametrize("name", ["Example", "an_example", "-example", "example-", "a" * 41])
def test_a_name_of_the_wrong_form_is_refused_and_nothing_is_written(
    run_command, harness_copy, name
):
    """data-model.md, "Refusals of `calibration build`": "a name of the wrong form" (the form
    of a run name of spec 2: lower-case letters, digits, single hyphens, at most 40
    characters). data-model.md, row 1: "The tests ask of rows 1, 3, 4 and 5 only that one
    `reason:` line stands before the verdict and that row 1 names the name".

    The name is typed as `--name=<name>`: typed as a separate word, `-example` would be read
    as an option by the parser and the line would be a wrong argument (spec 1, contracts/
    cli.md, rule 7: `not carried out`), not the refusal of row 1."""
    before = files(harness_copy.root)
    line = build_line(name=f"'{name}'").replace(f"--name '{name}'", f"--name='{name}'")
    assert f"--name='{name}'" in line
    result = run_command(line, cwd=harness_copy.root)
    assert result.exit_code == 2, output(result)
    assert result.last_line == "calibration build: refused", output(result)
    assert len(result.reasons) == 1, "one `reason:` line stands before the verdict"
    assert result.lines[-2] == f"reason: {result.reasons[0]}", output(result)
    assert name in result.reasons[0], f"row 1 names the name: {result.reasons[0]!r}"
    assert files(harness_copy.root) == before


@pytest.mark.parametrize("size", [3, 0, 1])
def test_q_odd_or_below_2_is_refused_and_nothing_is_written(run_command, harness_copy, size):
    """ "Q odd or below 2"; FR-009: "Q/2 from each part". data-model.md, row 4: one `reason:`
    line stands before the verdict."""
    before = files(harness_copy.root)
    result = run_command(build_line(size=size), cwd=harness_copy.root)
    assert result.exit_code == 2, output(result)
    assert result.last_line == "calibration build: refused", output(result)
    assert len(result.reasons) == 1, output(result)
    assert result.lines[-2] == f"reason: {result.reasons[0]}", output(result)
    assert files(harness_copy.root) == before


def test_a_rule_that_does_not_draw_from_two_parts_is_refused(run_command, tmp_path):
    """ "a rule that does not draw from exactly two parts" (plan.md, "Points the spec leaves
    open", 10). The golden set `rules` here draws from `pa` alone."""
    rows = [Row("Open the editor.", ["kb-001"]), Row("Pick a font.", ["kb-002"])]
    world = RuleWorld(tmp_path, 1, ARTICLES, {"pa": rows, "pb": list(rows)}, take=["pa"])
    before = world.files()
    result = run_command(world.build_command(2), cwd=world.root)
    assert result.exit_code == 2, output(result)
    assert result.last_line == "calibration build: refused", output(result)
    assert len(result.reasons) == 1, "data-model.md, row 3: one `reason:` line"
    assert result.lines[-2] == f"reason: {result.reasons[0]}", output(result)
    assert world.files() == before


def test_the_name_is_examined_before_the_role_and_the_role_before_q(run_command, harness_copy):
    """data-model.md: the refusals are "examined in this order: a name of the wrong form; a
    question set that is not `golden` …; a rule …; Q odd or below 2; …"."""
    result = run_command(
        build_line(question_set="harness-hxc", name="Bad_Name", size=3), cwd=harness_copy.root
    )
    assert result.exit_code == 2, output(result)
    assert len(result.reasons) == 1 and "Bad_Name" in result.reasons[0], output(result)
    assert "held-out" not in result.reasons[0]
    result = run_command(build_line(question_set="harness-hxc", size=3), cwd=harness_copy.root)
    assert result.exit_code == 2
    assert result.reasons == [
        "the question set harness-hxc is a held-out set; a calibration set is made from the"
        " golden set only"
    ]


# --- The check ----------------------------------------------------------------------------------


@pytest.fixture
def example_dir(harness_copy) -> Path:
    """`data/cal` of the temporary root with a copy of `harness-s7.json` as `example.json`."""
    folder = harness_copy.root / "data" / "cal"
    folder.mkdir()
    shutil.copyfile(EXAMPLE, folder / "example.json")
    return folder


def change_record(folder: Path, change) -> None:
    file = folder / "example.json"
    document = json.loads(file.read_text(encoding="utf-8"))
    change(document)
    file.write_bytes(canonical(document))


def test_the_check_passes_on_the_example_record(run_command, harness_copy, example_dir):
    result = run_command(check_line(), cwd=harness_copy.root)
    assert result.exit_code == 0, output(result)
    assert result.lines == [
        "calibration set: example",
        "question set: harness (golden)",
        "items: 16",
        "calibration check: passed",
    ]


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("context_layout", "passages-other"),
        ("skipped", [{"question_id": "hxa-001", "part": "hxa", "reason": "made up"}]),
    ],
)
def test_a_changed_top_level_field_gives_one_line_naming_it(
    run_command, harness_copy, example_dir, field, value
):
    """ "Each top-level field that differs gives one `difference:` line naming the field."""
    change_record(example_dir, lambda d: d.update({field: value}))
    result = run_command(check_line(), cwd=harness_copy.root)
    assert result.exit_code == 1, output(result)
    assert result.last_line == "calibration check: failed"
    assert len(result.differences) == 1 and field in result.differences[0], result.differences


def test_a_changed_count_gives_one_line_naming_counts(run_command, harness_copy, example_dir):
    """`counts` is a top-level field; changing a count of a kind is one difference."""
    change_record(example_dir, lambda d: d["counts"]["correct"]["kinds"].update(fact_changed=3))
    result = run_command(check_line(), cwd=harness_copy.root)
    assert result.exit_code == 1, output(result)
    assert len(result.differences) == 1 and "counts" in result.differences[0]


def test_an_item_with_two_changed_fields_gives_one_line_with_both_values(
    run_command, harness_copy, example_dir
):
    """ "each item whose fields differ from the item made again gives one `difference:` line
    that names the item's identifier in the record and every field that differs, with both
    values"; the other items give none."""
    new_hash = "0" * 64

    def change(document):
        item = document["items"][7]  # hxa-003/grounded/known-bad, of the kind other_context
        assert item["id"] == "hxa-003/grounded/known-bad"
        # Under `known-labels-v2` the record names `hxa-002` (data-model.md, the table of the
        # items); the change names the other unrelated question, `hxa-005`.
        item["change"] = {"question_id": "hxa-005", "article_ids": ["hx-005"]}
        item["context_sha256"] = new_hash

    change_record(example_dir, change)
    result = run_command(check_line(), cwd=harness_copy.root)
    assert result.exit_code == 1, output(result)
    assert len(result.differences) == 1, result.differences
    line = result.differences[0]
    assert line.startswith("hxa-003/grounded/known-bad: ")
    for text in (
        "change",
        "context_sha256",
        new_hash,
        "f6e1fd6ee93c70729391ca813c7fc40b4117860721f392292f7873f99058e489",
        "hxa-002",
        "hxa-005",
    ):
        assert text in line, f"the line names {text!r}; got {line!r}"


def test_two_changed_items_give_one_line_each_in_the_order_of_the_set(
    run_command, harness_copy, example_dir
):
    def change(document):
        document["items"][13]["answer_sha256"] = "1" * 64
        document["items"][2]["kind"] = "gold"

    change_record(example_dir, change)
    result = run_command(check_line(), cwd=harness_copy.root)
    assert result.exit_code == 1, output(result)
    assert [line.split(": ", 1)[0] for line in result.differences] == [
        "hxa-002/grounded/known-good",
        "hxb-001/correct/known-bad",
    ]


@pytest.mark.parametrize("case", ["not-json", "no-record", "no-question-set", "no-data"])
def test_what_cannot_be_read_ends_the_check_as_not_carried_out(
    run_command, harness_copy, example_dir, case
):
    """contracts/cli.md, "`calibration check`": "A record or a question set or a dataset copy
    that cannot be read: `reason:` and `calibration check: not carried out`, exit code 2"."""
    line = check_line()
    if case == "not-json":
        (example_dir / "example.json").write_text("{not json", encoding="utf-8")
    elif case == "no-record":
        line = check_line(name="absent")
    elif case == "no-question-set":
        (harness_copy.root / "data" / "sets" / "harness.json").unlink()
    else:
        line = check_line(data_dir="data/absent")
    result = run_command(line, cwd=harness_copy.root)
    assert result.exit_code == 2, output(result)
    assert result.last_line == "calibration check: not carried out", output(result)
    assert result.reasons, "a `reason:` line stands before `not carried out`"


# --- The revision of the dataset copy (task T078, S1) --------------------------------------------

# A full commit hash that is neither the revision `null` of the example data nor any pinned one.
OTHER_REVISION = "0123456789abcdef0123456789abcdef01234567"


def set_manifest_revision(harness_copy, revision: str | None) -> None:
    file = harness_copy.data_dir / "manifest.json"
    manifest = json.loads(file.read_text(encoding="utf-8"))
    manifest["revision"] = revision
    file.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


def test_a_dataset_copy_at_another_revision_ends_the_check_as_not_carried_out(
    run_command, harness_copy, example_dir
):
    """data-model.md, "The check of a calibration set"; contracts/cli.md, "`calibration
    check`" (FR-013, "from the dataset copy at the recorded revision"): a copy whose manifest
    names another revision than the record's `dataset.revision` ends the check as `not carried
    out`, exit code 2, "before any item is made again", with `reason: the dataset copy <DIR> is
    at the revision <a>, and the calibration set <NAME> was made at the revision <b>` (`none`
    for `null`), and no `difference:` line."""
    assert json.loads((example_dir / "example.json").read_text())["dataset"]["revision"] is None
    set_manifest_revision(harness_copy, OTHER_REVISION)
    before = files(harness_copy.root)
    result = run_command(check_line(), cwd=harness_copy.root)
    assert result.exit_code == 2, output(result)
    assert result.last_line == "calibration check: not carried out", output(result)
    assert result.reasons == [
        f"the dataset copy data/harness is at the revision {OTHER_REVISION}, and the"
        " calibration set example was made at the revision none"
    ], output(result)
    assert result.lines[-2].startswith("reason: "), "the reason stands before the verdict"
    assert result.differences == [], "no item is made again, so no `difference:` line"
    assert files(harness_copy.root) == before, "the check writes nothing"


@pytest.mark.parametrize(
    ("set_revision", "copy_revision"),
    [(OTHER_REVISION, None), (None, OTHER_REVISION)],
    ids=["question-set-at-another-revision", "copy-at-another-revision"],
)
def test_a_build_from_a_question_set_of_another_revision_is_not_carried_out(
    run_command, harness_copy, set_revision, copy_revision
):
    """data-model.md, "The revision at the build"; contracts/cli.md, "`calibration build`": a
    dataset copy at another revision than the question set's `dataset.revision` ends the build
    as `not carried out`, exit code 2, with `reason: the dataset copy <DIR> is at the revision
    <a>, and the question set <V> was drawn at the revision <b>`, and nothing is written."""
    if set_revision is not None:
        harness_copy.change_record(
            "harness", lambda document: document["dataset"].update(revision=set_revision)
        )
    if copy_revision is not None:
        set_manifest_revision(harness_copy, copy_revision)
    before = files(harness_copy.root)
    result = run_command(build_line(), cwd=harness_copy.root)
    assert result.exit_code == 2, output(result)
    assert result.last_line == "calibration build: not carried out", output(result)
    assert result.reasons == [
        f"the dataset copy data/harness is at the revision {copy_revision or 'none'}, and the"
        f" question set harness was drawn at the revision {set_revision or 'none'}"
    ], output(result)
    assert result.lines[-2].startswith("reason: "), "the reason stands before the verdict"
    assert files(harness_copy.root) == before, "nothing is written"
    assert not (harness_copy.root / "data" / "cal").exists()


# --- The module ---------------------------------------------------------------------------------


def test_calibration_imports_neither_the_store_nor_a_provider():
    """contracts/records.md, "Python names": `wixqa_rag.calibration` "Reads files only; imports
    neither the store nor a provider"; plan.md: it depends on `pipeline.compose_context` and
    `questionsets` "and on nothing that opens a connection"."""
    assert SOURCE.is_file(), f"{SOURCE} exists"
    tree = ast.parse(SOURCE.read_text(encoding="utf-8"))
    imported: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported |= {alias.name for alias in node.names}
        elif isinstance(node, ast.ImportFrom):
            module = node.module or ""
            imported.add(module)
            imported |= {f"{module}.{alias.name}" for alias in node.names}
    forbidden = {"store", "providers", "openai", "psycopg", "reranking", "embedding"}
    found = {name for name in imported if set(name.split(".")) & forbidden}
    assert not found, f"calibration.py imports {sorted(found)}"
