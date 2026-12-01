"""Helpers shared by the unit tests of spec 8 (tasks T013 to T015 of
specs/008-exp-combination/tasks.md). Nothing here is a test, and nothing here imports the
package at import time: a test that needs a module of the package imports it itself and
fails on its own while the module or the name does not exist.

`Pool` makes, once for a test module, the runs that the unit tests of spec 8 read, on the
example with stand-ins and without the store: `making.command` is typed in a temporary
repository root with the doubles of spec 7's `RerankWorld` (tests/unit/_rerank_helpers.py),
which answer for the index `harness` by dense search. Every config is a copy of an example
config with the short limits of `World.quick_config`, which changes no list, so that each run
takes about half a second. The runs, by their names:

- `base`: `harness.json`, no baseline; the baseline of the example;
- `k4`: `harness-k4.json` on `base`; the measuring run of `retrieval.top_k`, 3 -> 4;
- `rerank`: `harness-rerank.json` on `base`; the measuring run of `reranking.enabled`,
  `false` -> `"stand-in-rerank-n6"`;
- `comb`: `harness-rerank-k4.json` on `base`; a combination run of `reranking.enabled` and
  `retrieval.top_k`, made while the registry holds `base`, `k4` and `rerank` alone;
- `tokens`: `harness.json` with `generation.max_output_tokens` 200, on `base`; the measuring
  run of that parameter, 300 -> 200;
- `k4b`: `harness-k4.json` on `base`; a second measuring run of `retrieval.top_k`;
- `k4small`: `harness-k4.json` on `base` with the budget 0.01; an incomplete experiment run of
  `retrieval.top_k`, which stops after one question;
- `small`: `harness.json` with the budget 0.01, no baseline; an incomplete run;
- `base2`: `harness.json`, no baseline; another baseline;
- `k4on2`: `harness-k4.json` on `base2`; an experiment run of `retrieval.top_k` on the other
  baseline;
- `hxc`: `harness.json` on the held-out set `harness-hxc`, no baseline; a run on another
  question set.

`comb` can be made only once spec 8 is implemented; until then `Pool.problems` names why it
was not, and a test that needs it fails with that reason. Every other run is made as specs 3
to 007 make it. A test copies the runs it needs into a registry of its own
(`Pool.registry`) and changes the copies, never the pool.

The documents named are in specs/008-exp-combination/.
"""

import contextlib
import importlib
import io
import json
import re
import shutil
from pathlib import Path

import pytest
from _rerank_helpers import RerankWorld
from _skeleton_helpers import example_config, make_checkout

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]

# name -> (source config, changes of leaves, baseline name, other arguments)
RUNS = (
    ("base", "harness", {}, None, {}),
    ("k4", "harness-k4", {}, "base", {}),
    ("rerank", "harness-rerank", {}, "base", {}),
    ("comb", "harness-rerank-k4", {}, "base", {}),
    ("tokens", "harness", {"generation.max_output_tokens": 200}, "base", {}),
    ("k4b", "harness-k4", {}, "base", {}),
    ("k4small", "harness-k4", {}, "base", {"budget_usd": "0.01"}),
    ("small", "harness", {}, None, {"budget_usd": "0.01"}),
    ("base2", "harness", {}, None, {}),
    ("k4on2", "harness-k4", {}, "base2", {}),
    ("hxc", "harness", {}, None, {"question_set": "harness-hxc"}),
)
QUICK_LIMITS = {"timeout_seconds": 0.3, "max_calls": 4, "retry_wait_seconds": 0.01}


def write_quick_config(world: RerankWorld, source: str, name: str, changes: dict) -> Path:
    """A copy of an example config with the short limits and the changes of its row."""
    document = example_config(source)
    document["name"] = f"{name}-quick"
    document["limits"] = dict(QUICK_LIMITS)
    for path, value in changes.items():
        target = document
        *parents, last = path.split(".")
        for key in parents:
            target = target[key]
        target[last] = value
    return world.write_config(document)


class Pool:
    """The runs of the table of the module's text, made once."""

    def __init__(self, tmp_path_factory, label: str) -> None:
        root = tmp_path_factory.mktemp(label) / "repository-root"
        root.mkdir()
        shutil.copyfile(REPOSITORY_ROOT / "dataset.json", root / "dataset.json")
        self.world = RerankWorld(root)
        self.root = root
        make_checkout(root, ignore=("data/",))
        self.patch = pytest.MonkeyPatch()
        self.ids: dict[str, str] = {}
        self.outputs: dict[str, str] = {}
        self.exit_codes: dict[str, int] = {}
        self.problems: dict[str, str] = {}
        self.sets = root / "data" / "sets"
        try:
            self.world.settle(self.patch)
        except ImportError as error:
            self.problems["*"] = f"a module of the pipeline does not exist: {error}"
            return
        for name, source, changes, baseline, others in RUNS:
            self._make(name, source, changes, baseline, others)

    def close(self) -> None:
        self.patch.undo()

    def _make(self, name, source, changes, baseline, others) -> None:
        making = importlib.import_module("wixqa_rag.making")
        if baseline is not None and baseline not in self.ids:
            self.problems[name] = f"its baseline {baseline} was not made"
            return
        config_file = write_quick_config(self.world, source, name, changes)
        before = set(self.held_runs())
        output = io.StringIO()
        arguments = self.world.arguments(config_file=config_file, name=name, **others)
        if baseline is not None:
            arguments["baseline"] = self.ids[baseline]
        with contextlib.redirect_stdout(output):
            exit_code = making.command(**arguments)
        self.outputs[name] = output.getvalue()
        self.exit_codes[name] = exit_code
        made = sorted(set(self.held_runs()) - before)
        expected_code = 3 if "budget_usd" in others else 0
        if exit_code != expected_code or len(made) != 1:
            self.problems[name] = (
                f"the run {name} was not made (exit code {exit_code}, expected "
                f"{expected_code}):\n{output.getvalue()}"
            )
            return
        self.ids[name] = made[0]

    def held_runs(self) -> list[str]:
        if not self.world.runs_dir.is_dir():
            return []
        return sorted(path.name for path in self.world.runs_dir.iterdir())

    def id(self, name: str) -> str:
        """The identifier of a run of the pool; the test fails when it was not made."""
        if "*" in self.problems:
            pytest.fail(self.problems["*"], pytrace=False)
        if name not in self.ids:
            pytest.fail(self.problems.get(name, f"no run {name} in the pool"), pytrace=False)
        return self.ids[name]

    def registry(self, directory: Path, *names: str) -> Path:
        """A registry with copies of the named runs of the pool."""
        directory.mkdir(parents=True, exist_ok=True)
        for name in names:
            shutil.copytree(self.world.runs_dir / self.id(name), directory / self.id(name))
        return directory

    def run_document(self, name: str) -> dict:
        file = self.world.runs_dir / self.id(name) / "run.json"
        return json.loads(file.read_text(encoding="utf-8"))

    def config_of(self, name: str) -> dict:
        """The `config` object of the record of a run of the pool."""
        return self.run_document(name)["config"]


def read_run(registry: Path, run: str) -> dict:
    return json.loads((registry / run / "run.json").read_text(encoding="utf-8"))


def write_run(registry: Path, run: str, document: dict) -> None:
    """Write `run.json` of a run again, as the record writes it."""
    text = json.dumps(document, indent=2, ensure_ascii=False) + "\n"
    (registry / run / "run.json").write_text(text, encoding="utf-8")


def change_run(registry: Path, run: str, change) -> dict:
    document = read_run(registry, run)
    change(document)
    write_run(registry, run, document)
    return document


def change_summary(registry: Path, run: str, change) -> None:
    file = registry / run / "summary.json"
    document = json.loads(file.read_text(encoding="utf-8"))
    change(document)
    file.write_text(json.dumps(document, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def copy_run(registry: Path, source: str, run: str) -> str:
    """A further record under the identifier `run`: the three files of `source` with `run_id`
    and the summary's `run_id` of its own. The record is the copy of a run made at another
    second with the same outcome."""
    time = re.fullmatch(r"(\d{4})(\d{2})(\d{2})T(\d{2})(\d{2})(\d{2})Z-[a-z0-9-]+", run)
    assert time, f"{run} does not have the form of a run identifier"
    year, month, day, hour, minute, second = time.groups()
    shutil.copytree(registry / source, registry / run)
    change_run(
        registry,
        run,
        lambda document: document.update(
            run_id=run, started_at=f"{year}-{month}-{day}T{hour}:{minute}:{second}Z"
        ),
    )
    change_summary(registry, run, lambda document: document.update(run_id=run))
    return run


def copy_with_a_combination_entry(registry: Path, source: str, entry: dict) -> str:
    """A copy of the experiment run `source` of the registry, under the identifier of `source`
    with `-comb` added to its name, whose `config` has the key `combination` with `entry`
    beside its experiment entry. Its own check fails by difference 22 ("a combination run has
    an experiment entry", data-model.md, "The check of a run record: difference 22"), while
    every one of differences 1 to 21 still holds for it as for `source`."""
    run = copy_run(registry, source, f"{source}-comb")
    change_run(registry, run, lambda document: document["config"].update(combination=entry))
    return run


def with_leaf(config: dict, path: str, value) -> dict:
    """A deep copy of a config with one leaf set."""
    result = json.loads(json.dumps(config))
    target = result
    *parents, last = path.split(".")
    for key in parents:
        target = target[key]
    target[last] = value
    return result


def as_made(config: dict) -> dict:
    """The `config` object that a run would record before step 10a: the config of a record
    without its experiment and combination entries, with `experiment` `null`."""
    result = json.loads(json.dumps(config))
    result.pop("combination", None)
    result["experiment"] = None
    return result
