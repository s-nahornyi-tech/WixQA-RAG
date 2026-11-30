"""The option `--splitting` of `index build` and the keyword `rule` of the build (task T012 of
specs/005-exp-title-in-passage/tasks.md): `build_parser` and `main` of
`src/wixqa_rag/cli.py`, and `build` and `build_with_stand_ins` of `src/wixqa_rag/index.py`,
in a temporary repository root with a double for the store.

Covers:

- contracts/cli.md, "`index build --splitting RULE`": the option with the two choices
  `line-pack-v1` and `title-line-pack-v1` and the default `line-pack-v1`; a rule that is not
  one of the two is a wrong argument of spec 1, rule 7: a `reason:` line that names the value
  given and the two rules, then `index build: not carried out`, exit code 2, and nothing else
  is examined;
- contracts/cli.md, "Python names": `index.build(index, data_dir, embedder,
  rule="line-pack-v1")` and `index.build_with_stand_ins(index, data_dir, stand_in,
  rule="line-pack-v1")`; the command passes the rule to both;
- FR-004 and data-model.md, "The build record of an index with this rule": the record that
  `index.build` writes for each rule has `splitting` `{"rule": <rule>, "max_chars": 2000}`,
  and the line `splitting rule:` names that rule; the passages stored are those of the rule;
  an index that exists with the other rule is refused as one that "exists with other
  settings"; a build without a rule writes `line-pack-v1`, as before this feature.

The store is replaced by doubles of `store.connect`, `store.state_of`, `store.create_index`,
`store.insert_passages` and `store.insert_build_row`, the names through which a build reaches
it; the embedder is the stand-in of `tests/data/stand-in`; the data directory is
`tests/data/titled`. The temporary root is a Git checkout, so that a record can name the
commit of its code; `data/` is ignored there. No provider and no store is reached.

What fails before spec 5 is implemented: the parser does not know `--splitting`, and the two
build functions take no keyword `rule`. The test of a build without a rule passes today; it is
kept because FR-004 requires that this stays so.
"""

import argparse
import json
from pathlib import Path

import pytest
from _skeleton_helpers import ConnectionDouble, make_checkout

from wixqa_rag import cli, index, standin, store

DATA = Path(__file__).resolve().parents[1] / "data"
TITLED = DATA / "titled"
STAND_IN = DATA / "stand-in"
RULES = ("line-pack-v1", "title-line-pack-v1")
TITLE = "Move a site to another account"


# --- The parser --------------------------------------------------------------------------------


def index_build_parser() -> argparse.ArgumentParser:
    """The parser of `index build`, found through the groups of `build_parser`."""

    def commands(parser):
        (action,) = [a for a in parser._actions if isinstance(a, argparse._SubParsersAction)]
        return action.choices

    return commands(commands(cli.build_parser())["index"])["build"]


def splitting_action(parser: argparse.ArgumentParser):
    found = [action for action in parser._actions if "--splitting" in action.option_strings]
    if not found:
        pytest.fail("`index build` has no option `--splitting` yet (contracts/cli.md)")
    return found[0]


def test_index_build_has_the_option_splitting_with_the_two_rules_and_the_default():
    """contracts/cli.md: `--splitting RULE`, `line-pack-v1` (the default) or
    `title-line-pack-v1`."""
    action = splitting_action(index_build_parser())
    assert set(action.choices) == set(RULES)
    assert action.default == "line-pack-v1"
    assert action.metavar == "RULE"


@pytest.mark.parametrize("rule", RULES)
def test_the_option_takes_each_rule(rule):
    splitting_action(index_build_parser())
    arguments = cli.build_parser().parse_args(
        ["index", "build", "--index", "titled-b", "--splitting", rule]
    )
    assert arguments.splitting == rule


def test_without_the_option_the_rule_is_line_pack_v1():
    splitting_action(index_build_parser())
    arguments = cli.build_parser().parse_args(["index", "build", "--index", "titled-a"])
    assert arguments.splitting == "line-pack-v1"


def main(argv: list[str]) -> int:
    """`cli.main`, with the exit code of a wrong argument that ends the program."""
    try:
        return cli.main(argv)
    except SystemExit as stop:
        return stop.code


@pytest.fixture
def root(temporary_root, monkeypatch):
    """The temporary root as the current directory, with no key and an invented store."""
    monkeypatch.chdir(temporary_root)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.setenv("DATABASE_URL", "postgresql://nobody@invalid.example/none")
    return temporary_root


def test_an_unknown_rule_is_a_wrong_argument_that_names_it_and_the_two_rules(
    root, monkeypatch, capsys
):
    """contracts/cli.md: "standard output gets a `reason:` line that names the value given and
    the two rules, then `index build: not carried out`, exit code 2. Nothing else is
    examined, nothing is embedded and no file is written"."""
    splitting_action(index_build_parser())
    called = []
    monkeypatch.setattr(index, "build", lambda *a, **k: called.append("build") or 0)
    monkeypatch.setattr(index, "build_with_stand_ins", lambda *a, **k: called.append("s") or 0)
    before = sorted(path.name for path in root.rglob("*"))

    code = main(
        [
            "index",
            "build",
            "--data-dir",
            str(TITLED),
            "--index",
            "titled-x",
            "--splitting",
            "no-such-rule",
            "--stand-in",
            str(STAND_IN),
        ]
    )

    lines = capsys.readouterr().out.splitlines()
    assert code == 2
    assert lines[-1] == "index build: not carried out"
    reasons = [line for line in lines if line.startswith("reason: ")]
    assert len(reasons) == 1, lines
    for word in ("no-such-rule", *RULES):
        assert word in reasons[0], f"the reason names `{word}`; got {reasons[0]!r}"
    assert not [line for line in lines if line.startswith("tokens embedded:")]
    assert called == [], "nothing else is examined: no build function is called"
    assert sorted(path.name for path in root.rglob("*")) == before, "no file is written"


@pytest.mark.parametrize("rule", RULES)
@pytest.mark.parametrize("with_stand_in", [True, False], ids=["stand-in", "provider"])
def test_the_command_passes_the_rule_to_the_build(root, monkeypatch, capsys, rule, with_stand_in):
    """contracts/cli.md: the option is "passed to both build functions" (tasks.md, T020)."""
    splitting_action(index_build_parser())
    seen = []

    def build(index_id, data_dir, embedder, rule="line-pack-v1"):
        seen.append(("build", index_id, rule))
        return cli.verdict("index build", "done")

    def build_with_stand_ins(index_id, data_dir, stand_in, rule="line-pack-v1"):
        seen.append(("build_with_stand_ins", index_id, rule))
        return cli.verdict("index build", "done")

    monkeypatch.setattr(index, "build", build)
    monkeypatch.setattr(index, "build_with_stand_ins", build_with_stand_ins)
    argv = ["index", "build", "--data-dir", str(TITLED), "--index", "titled-b"]
    argv += ["--splitting", rule]
    if with_stand_in:
        argv += ["--stand-in", str(STAND_IN)]

    assert main(argv) == 0, capsys.readouterr().out
    name = "build_with_stand_ins" if with_stand_in else "build"
    assert seen == [(name, "titled-b", rule)]


# --- The build -----------------------------------------------------------------------------------


class StoreDouble:
    """What a build sends to the store, and the state of the index that it finds there."""

    def __init__(self, state: str = store.ABSENT, stored: dict | None = None) -> None:
        self.state = state
        self.stored = stored
        self.created: list[tuple[str, int]] = []
        self.passages: list[tuple[str, int, str]] = []
        self.build_rows: list[dict] = []

    def settle(self, monkeypatch) -> None:
        monkeypatch.setattr(store, "connect", lambda *a, **k: ConnectionDouble())
        monkeypatch.setattr(store, "state_of", lambda connection, name: (self.state, self.stored))
        monkeypatch.setattr(
            store, "create_index", lambda c, name, size: self.created.append((name, size))
        )
        monkeypatch.setattr(
            store,
            "insert_passages",
            lambda c, name, rows: self.passages.extend((a, n, t) for a, n, t, _ in rows),
        )
        monkeypatch.setattr(
            store, "insert_build_row", lambda c, name, record: self.build_rows.append(record)
        )


@pytest.fixture
def checkout(root):
    """The temporary root as a Git checkout of one commit, with `data/` ignored."""
    make_checkout(root, ignore=("data/",))
    return root


def build(index_id: str, **keywords) -> int:
    """`index.build` with the stand-in embedder of `tests/data/stand-in`, from
    `tests/data/titled`; fails clearly while the build takes no keyword `rule`."""
    embedder = standin.read(STAND_IN).index_embedder
    try:
        return index.build(index_id, TITLED, embedder, **keywords)
    except TypeError as error:
        if "rule" in str(error):
            pytest.fail(f"index.build takes no keyword `rule` yet: {error}")
        raise


def passages_of(rule: str) -> list[tuple[str, int, str]]:
    """The passages of `tests/data/titled` under a rule, worked out from `split` and
    data-model.md, "The splitting rule `title-line-pack-v1`"."""
    from wixqa_rag import splitting

    found = []
    for line in (TITLED / "tt.jsonl").read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        texts = splitting.split(row["contents"])
        if rule == "title-line-pack-v1" and texts:
            title = texts[0].split("\n", 1)[0]
            texts = [texts[0], *(f"{title}\n{text}" for text in texts[1:])]
        found.extend((row["id"], number, text) for number, text in enumerate(texts))
    return found


@pytest.mark.parametrize("rule", RULES)
def test_the_record_and_the_line_name_the_rule_of_the_build(checkout, monkeypatch, capsys, rule):
    """FR-004 and data-model.md: the record's `splitting` is `{"rule": <rule>, "max_chars":
    2000}`, in the file and in the store; the line `splitting rule:` names the rule; the
    passages stored are those of the rule, three under each."""
    double = StoreDouble()
    double.settle(monkeypatch)

    code = build("titled-b", rule=rule)

    lines = capsys.readouterr().out.splitlines()
    assert code == 0, lines
    assert lines[-1] == "index build: done"
    assert f"splitting rule: {rule} (max_chars=2000)" in lines
    assert "passages: 3" in lines
    record = json.loads((checkout / "data/indexes/titled-b/build.json").read_text("utf-8"))
    assert record["splitting"] == {"rule": rule, "max_chars": 2000}
    assert list(record["splitting"]) == ["rule", "max_chars"]
    assert [row["splitting"] for row in double.build_rows] == [record["splitting"]]
    assert double.passages == passages_of(rule)


def test_the_titled_index_holds_the_title_before_the_second_passage_only(
    checkout, monkeypatch, capsys
):
    """SC-001 at unit level: the second passage of `tt-001` starts with its title under
    `title-line-pack-v1` and not under `line-pack-v1`; every other passage is the same."""
    plain_store, titled_store = StoreDouble(), StoreDouble()
    plain_store.settle(monkeypatch)
    assert build("titled-a", rule="line-pack-v1") == 0
    titled_store.settle(monkeypatch)
    assert build("titled-b", rule="title-line-pack-v1") == 0
    capsys.readouterr()

    plain, titled = plain_store.passages, titled_store.passages
    assert [(a, n) for a, n, _ in plain] == [(a, n) for a, n, _ in titled]
    differing = [(a, n) for (a, n, x), (_, _, y) in zip(plain, titled, strict=True) if x != y]
    assert differing == [("tt-001", 1)]
    assert titled[1][2] == f"{TITLE}\n{plain[1][2]}"


def test_a_build_without_a_rule_records_line_pack_v1_as_before(checkout, monkeypatch, capsys):
    """FR-004: "Without it, the rule is `line-pack-v1` and the build does exactly what it did
    before this feature." Passes today, and must keep passing."""
    double = StoreDouble()
    double.settle(monkeypatch)
    embedder = standin.read(STAND_IN).index_embedder

    code = index.build("titled-a", TITLED, embedder)

    lines = capsys.readouterr().out.splitlines()
    assert code == 0, lines
    assert "splitting rule: line-pack-v1 (max_chars=2000)" in lines
    record = json.loads((checkout / "data/indexes/titled-a/build.json").read_text("utf-8"))
    assert record["splitting"] == {"rule": "line-pack-v1", "max_chars": 2000}
    assert double.passages == passages_of("line-pack-v1")


@pytest.mark.parametrize(
    "stored_rule, rule",
    [("line-pack-v1", "title-line-pack-v1"), ("title-line-pack-v1", "line-pack-v1")],
)
def test_an_index_that_exists_with_the_other_rule_is_refused(
    checkout, monkeypatch, capsys, stored_rule, rule
):
    """contracts/cli.md: "an index that exists with the other rule is refused with `reason:
    index <ID> exists with other settings` and `index build: refused`"; nothing is created
    or embedded."""
    first = StoreDouble()
    first.settle(monkeypatch)
    assert build("titled-a", rule=stored_rule) == 0
    stored = first.build_rows[0]
    capsys.readouterr()

    again = StoreDouble(state=store.COMPLETE, stored=stored)
    again.settle(monkeypatch)
    code = build("titled-a", rule=rule)

    lines = capsys.readouterr().out.splitlines()
    assert code == 2
    assert lines[-2:] == [
        "reason: index titled-a exists with other settings",
        "index build: refused",
    ]
    assert again.created == [] and again.passages == [] and again.build_rows == []


@pytest.mark.parametrize("rule", RULES)
def test_an_index_that_exists_with_the_same_rule_is_already_complete(
    checkout, monkeypatch, capsys, rule
):
    """contracts/cli.md: "an index that exists with the same rule is reported as already
    complete, as today"."""
    first = StoreDouble()
    first.settle(monkeypatch)
    assert build("titled-b", rule=rule) == 0
    stored = first.build_rows[0]
    capsys.readouterr()

    again = StoreDouble(state=store.COMPLETE, stored=stored)
    again.settle(monkeypatch)
    code = build("titled-b", rule=rule)

    lines = capsys.readouterr().out.splitlines()
    assert code == 0, lines
    assert lines[0] == "index: titled-b (already complete)"
    assert "tokens embedded: 0" in lines
    assert again.passages == []


@pytest.mark.parametrize("rule", RULES)
def test_the_stand_in_build_takes_the_rule(checkout, monkeypatch, capsys, rule):
    """contracts/cli.md, "Python names": `index.build_with_stand_ins(index, data_dir,
    stand_in, rule="line-pack-v1")`, "the same for the stand-in build"."""
    double = StoreDouble()
    double.settle(monkeypatch)
    try:
        code = index.build_with_stand_ins("titled-b", TITLED, STAND_IN, rule=rule)
    except TypeError as error:
        if "rule" in str(error):
            pytest.fail(f"index.build_with_stand_ins takes no keyword `rule` yet: {error}")
        raise

    lines = capsys.readouterr().out.splitlines()
    assert code == 0, lines
    assert f"splitting rule: {rule} (max_chars=2000)" in lines
    record = json.loads((checkout / "data/indexes/titled-b/build.json").read_text("utf-8"))
    assert record["splitting"] == {"rule": rule, "max_chars": 2000}
    assert double.passages == passages_of(rule)
