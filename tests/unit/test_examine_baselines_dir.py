"""Where the check of a record looks for the baseline of an experiment run: the keyword
`baselines_dir` of `examine` in `src/wixqa_rag/runs.py` (finding S1 of the code review of the
pull request of specs/004-exp-more-passages).

Covers the docstring of `examine` and spec 3's research.md, section 13: `run make` checks a
new record in the working place next to the registry, `<runs directory>.writing`, and "the
baseline of an experiment run is looked for in `baselines_dir`, or without it in the runs
directory". So:

- the record of an experiment run in `data/runs.writing` passes its check when
  `baselines_dir` names the registry `data/runs`, where its baseline is;
- the same call without the keyword looks for the baseline in `data/runs.writing` and reports
  `the baseline <ID> does not exist in data/runs.writing`;
- a baseline that exists only in the working place is not found when it is looked for in the
  registry: `the baseline <ID> does not exist in data/runs`.

The records are those of spec 2's example registry, `tests/data/runs/`: `example-b` is an
experiment run on `example-a` (`reranking.enabled`, false to true); both pass their check
there. Every directory is a temporary copy (the fixture `registry_copy` of tests/conftest.py),
given as a relative path from the temporary root, so the differences name `data/runs` and
`data/runs.writing` as `run make` names them.
"""

import importlib
import shutil
from pathlib import Path

import pytest

RUN_A = "20261101T100000Z-example-a"
RUN_B = "20261102T100000Z-example-b"

REGISTRY = Path("data/runs")
WRITING = Path("data/runs.writing")
SETS = Path("data/sets")


def load_runs():
    return importlib.import_module("wixqa_rag.runs")


@pytest.fixture
def places(registry_copy, monkeypatch):
    """The temporary root as the current directory, with an empty `data/runs.writing`."""
    monkeypatch.chdir(registry_copy.root)
    (registry_copy.root / WRITING).mkdir()
    return registry_copy


def move_to_writing(places, run: str) -> None:
    """The record of `run` stands in the working place and no longer in the registry."""
    shutil.move(str(places.root / REGISTRY / run), str(places.root / WRITING / run))


def copy_to_writing(places, run: str) -> None:
    shutil.copytree(places.root / REGISTRY / run, places.root / WRITING / run)


def test_the_example_experiment_passes_its_check_in_the_registry(places):
    """The starting point: `example-b` and its baseline `example-a` side by side pass."""
    assert list(load_runs().examine(RUN_B, REGISTRY, SETS).differences) == []


def test_a_record_in_the_writing_place_passes_with_the_baseline_in_the_registry(places):
    """`baselines_dir=registry`: the baseline is looked for where it is."""
    move_to_writing(places, RUN_B)
    examination = load_runs().examine(RUN_B, WRITING, SETS, baselines_dir=REGISTRY)
    assert list(examination.differences) == []


def test_without_the_keyword_the_baseline_is_looked_for_in_the_writing_place(places):
    """Without `baselines_dir` the baseline is looked for in the runs directory of the
    record, here the working place, which does not hold it."""
    move_to_writing(places, RUN_B)
    differences = list(load_runs().examine(RUN_B, WRITING, SETS).differences)
    assert f"the baseline {RUN_A} does not exist in {WRITING.as_posix()}" in differences, (
        differences
    )


def test_a_baseline_only_in_the_writing_place_is_not_found_in_the_registry(places):
    """The baseline and the experiment stand in the working place only; looked for in the
    registry, the baseline does not exist."""
    move_to_writing(places, RUN_A)
    move_to_writing(places, RUN_B)
    differences = list(
        load_runs().examine(RUN_B, WRITING, SETS, baselines_dir=REGISTRY).differences
    )
    assert f"the baseline {RUN_A} does not exist in {REGISTRY.as_posix()}" in differences, (
        differences
    )


def test_the_keyword_does_not_change_where_the_record_itself_is_read(places):
    """`baselines_dir` names the place of the baseline only: the record is read from the
    runs directory given, and a record that is only in the registry is not found in the
    working place."""
    copy_to_writing(places, RUN_A)
    with pytest.raises(load_runs().RunNotFound):
        load_runs().examine(RUN_B, WRITING, SETS, baselines_dir=REGISTRY)
