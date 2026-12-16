"""The limits of the depth check, steps 1a and 5a of `retrieval depth` (task T058 of
specs/006-exp-hybrid-search/tasks.md; contracts/cli.md, "`retrieval depth`", as amended on
2026-11-30 after the code review of `f9cd878`).

Covers:

- contracts/cli.md, step 1a (spec.md, FR-026 and FR-028; constitution, Principle III; finding
  S2): the first limit that does not hold prints its one line, in this order, then the verdict
  `depth check: refused` and the exit code 2, and nothing is written:
  - `reason: the budget <X> is above the limit 1.00`, `<X>` as it was typed, whatever the
    directory of results (`--budget-usd 1.5` and `1.01`, with the default `--out-dir` and with
    `--out-dir data/diagnostics`); `--budget-usd 1.00` passes the step;
  - `reason: a depth check with stand-ins is not written to evals/diagnostics`, with
    `--out-dir` absent and with `evals/diagnostics` named by a relative path, by the absolute
    path of that directory and by `evals/../evals/diagnostics`;
  - `reason: a depth check on other data than the pinned dataset is not written to
    evals/diagnostics`, for `--data-dir tests/data/harness` with `--out-dir` absent;
  - both `--stand-in` and `--data-dir`: the line of the stand-ins only; a budget of 1.5 with
    `--stand-in`: the line of the budget only;
  - "A directory inside `evals/diagnostics` is another directory of results":
    `--stand-in` with `--out-dir data/diagnostics` and with `--out-dir evals/diagnostics/sub`
    is not refused by step 1a;
- contracts/cli.md, step 5a (FR-028; finding S3): with the directory of results
  `evals/diagnostics`, a question set whose role is not golden gives `reason: a depth check on
  the held-out set <V> is not written to evals/diagnostics` and `depth check: refused`; the
  store is not yet reached and nothing is spent.

**Readings these tests rest on.** The command is run through the command line of the package,
`wixqa_rag.cli.main`, in this process and from the root of the repository, as `python -m
wixqa_rag retrieval depth ...` runs it; its standard output is read. "Prints exactly its one
`reason:` line and then `depth check: refused`" is read as: the output holds one line that
begins with `reason: `, it is that line, and it is followed by the verdict, the last line;
other result lines before them (such as `depth:`) are not fixed by the step. "Writes nothing
in the directory of results" is read as: `evals/diagnostics` and `data/diagnostics` hold the
same files after the command as before it (neither need exist). "Passes the step" is read as:
no line of step 1a is printed and the command goes on to step 2; there the settings are
removed from the environment, so step 2 ends it with `depth check: not carried out` before the
store, a provider or a file is reached. The cases that step 1a refuses run without the
settings too: step 1a comes before step 2, so the refusal is printed in place of the missing
settings.

Step 5a is reached only with the pinned dataset (step 1a refuses `--data-dir`), a question set
that passes its check against it (step 5) and a checkout that does not differ from its commit
(step 3, with the default `--out-dir`). Its test carries the marker `real_data` and runs in
`acceptance`, scope `full`, as the task states.

**A gap reported with this file.** T058 names `--sets-dir tests/data/sets --set harness-hxc`
for step 5a. That record names the dataset `harness`, so its check against the pinned dataset
(step 5) has differences and the command ends at step 5 with `not carried out`; step 5a is
never reached with it. The test of step 5a below uses instead the held-out set of the study,
`held-out-001` of `evals/golden`, which passes step 5 with the pinned dataset; it reads that
record and writes nothing.

None of these tests needs the store, a key or the network, but the one marked `real_data`.
"""

from pathlib import Path

import pytest

from wixqa_rag import cli

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
DIAGNOSTICS = REPOSITORY_ROOT / "evals" / "diagnostics"
DATA_DIAGNOSTICS = REPOSITORY_ROOT / "data" / "diagnostics"

STAND_IN = "tests/data/stand-in"
HARNESS = "tests/data/harness"

VERDICT_REFUSED = "depth check: refused"
VERDICT_NOT_CARRIED_OUT = "depth check: not carried out"

STAND_INS_LINE = "reason: a depth check with stand-ins is not written to evals/diagnostics"
OTHER_DATA_LINE = (
    "reason: a depth check on other data than the pinned dataset is not written to"
    " evals/diagnostics"
)
LINES_OF_STEP_1A = ("is above the limit 1.00", STAND_INS_LINE, OTHER_DATA_LINE)


def budget_line(typed: str) -> str:
    return f"reason: the budget {typed} is above the limit 1.00"


def held_out_line(version: str) -> str:
    return (
        f"reason: a depth check on the held-out set {version} is not written to evals/diagnostics"
    )


def files_of(directory: Path) -> list[str]:
    if not directory.exists():
        return []
    return sorted(path.relative_to(directory).as_posix() for path in directory.rglob("*"))


@pytest.fixture
def depth_check(monkeypatch, capsys):
    """Runs `retrieval depth` with the given options from the root of the repository, without
    the settings, and returns its exit code and its lines of standard output. Asserts that the
    directories of results hold the same files after it as before it."""
    monkeypatch.chdir(REPOSITORY_ROOT)
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    def run(*options: str) -> tuple[int, list[str]]:
        before = (files_of(DIAGNOSTICS), files_of(DATA_DIAGNOSTICS))
        capsys.readouterr()
        argv = [
            "retrieval",
            "depth",
            "--set",
            "harness",
            "--index",
            "harness",
            "--name",
            "depth",
            *options,
        ]
        exit_code = cli.main(argv)
        lines = capsys.readouterr().out.splitlines()
        after = (files_of(DIAGNOSTICS), files_of(DATA_DIAGNOSTICS))
        assert after == before, f"nothing is written in the directory of results: {after}"
        return exit_code, lines

    return run


def assert_refused_with(found: tuple[int, list[str]], line: str) -> None:
    exit_code, lines = found
    reasons = [text for text in lines if text.startswith("reason: ")]
    assert reasons == [line], f"exactly the one line `{line}`; got {lines}"
    assert lines[-2:] == [line, VERDICT_REFUSED], f"the line, then `{VERDICT_REFUSED}`; {lines}"
    assert exit_code == 2


def assert_not_refused_by_step_1a(found: tuple[int, list[str]]) -> None:
    """The command went past step 1a and ended at step 2, the settings being absent."""
    exit_code, lines = found
    for text in lines:
        for line in LINES_OF_STEP_1A:
            assert line not in text, f"step 1a does not refuse; got {lines}"
    reasons = [text for text in lines if text.startswith("reason: ")]
    assert reasons and all(
        "DATABASE_URL" in text or "OPENAI_API_KEY" in text for text in reasons
    ), f"the command goes on to step 2, which names the missing settings; got {lines}"
    assert lines[-1] == VERDICT_NOT_CARRIED_OUT, lines
    assert exit_code == 2


# --- Step 1a, the budget --------------------------------------------------------------------


@pytest.mark.parametrize("typed", ["1.5", "1.01"])
@pytest.mark.parametrize("out_dir", [None, "data/diagnostics"], ids=["default", "data"])
def test_a_budget_above_1_is_refused_whatever_the_directory_of_results(depth_check, typed, out_dir):
    """Step 1a, first limit (FR-026: the budget of a run): `reason: the budget <X> is above
    the limit 1.00`, `<X>` as it was typed, with the default `--out-dir` and with
    `data/diagnostics`."""
    options = ["--budget-usd", typed] + ([] if out_dir is None else ["--out-dir", out_dir])
    assert_refused_with(depth_check(*options), budget_line(typed))


def test_a_budget_of_1_passes_step_1a(depth_check):
    """Step 1a: "The budget is not above 1.00": 1.00 is the limit itself."""
    assert_not_refused_by_step_1a(depth_check("--budget-usd", "1.00"))


def test_a_budget_above_1_with_stand_ins_gives_the_line_of_the_budget_only(depth_check):
    """Step 1a, "the first that does not hold prints its one line, in this order": the
    budget before the stand-ins, with `--out-dir` absent."""
    assert_refused_with(
        depth_check("--budget-usd", "1.5", "--stand-in", STAND_IN), budget_line("1.5")
    )


# --- Step 1a, the stand-ins and the data directory --------------------------------------------


@pytest.mark.parametrize(
    "out_dir",
    [
        None,
        "evals/diagnostics",
        str(REPOSITORY_ROOT / "evals" / "diagnostics"),
        "evals/../evals/diagnostics",
    ],
    ids=["absent", "relative", "absolute", "dot-dot"],
)
def test_stand_ins_are_not_written_to_evals_diagnostics(depth_check, out_dir):
    """Step 1a, second limit: `evals/diagnostics` is the directory of results "when
    `--out-dir` is absent or names that directory by any path that, read from the root of the
    repository ..., leads to it"."""
    options = ["--stand-in", STAND_IN] + ([] if out_dir is None else ["--out-dir", out_dir])
    assert_refused_with(depth_check(*options), STAND_INS_LINE)


def test_other_data_is_not_written_to_evals_diagnostics(depth_check):
    """Step 1a, third limit: `--data-dir` without `--stand-in`, `--out-dir` absent."""
    assert_refused_with(depth_check("--data-dir", HARNESS), OTHER_DATA_LINE)


def test_stand_ins_and_other_data_give_the_line_of_the_stand_ins_only(depth_check):
    """Step 1a: "When `--stand-in` and `--data-dir` are both given together with
    `evals/diagnostics`, the one line is that of the stand-ins"."""
    assert_refused_with(depth_check("--stand-in", STAND_IN, "--data-dir", HARNESS), STAND_INS_LINE)


@pytest.mark.parametrize(
    "out_dir", ["data/diagnostics", "evals/diagnostics/sub"], ids=["data", "inside"]
)
def test_stand_ins_with_another_directory_of_results_pass_step_1a(depth_check, out_dir):
    """Step 1a: another directory of results is not refused; "A directory inside
    `evals/diagnostics` is another directory of results"."""
    assert_not_refused_by_step_1a(depth_check("--stand-in", STAND_IN, "--out-dir", out_dir))


# --- Step 5a, the role of the question set -----------------------------------------------------


@pytest.mark.real_data
def test_a_held_out_set_is_not_written_to_evals_diagnostics(monkeypatch, capsys):
    """Step 5a (FR-028: no held-out set is used for the choice of *N*): with `--out-dir`
    absent, the pinned dataset and a held-out set that passes step 5, `reason: a depth check
    on the held-out set held-out-001 is not written to evals/diagnostics`, `depth check:
    refused`, exit code 2; the store is not reached and no provider is called. The key that
    step 2 needs is set to a value that is not a key, and `DATABASE_URL` to an address where
    no store answers; the store, the audit gate and the embedder are replaced by stand-ins
    that record a call. See the module docstring for the set: T058 names `harness-hxc` of
    `tests/data/sets`, which cannot pass step 5 with the pinned dataset."""
    from wixqa_rag import audit, index, providers, store

    monkeypatch.chdir(REPOSITORY_ROOT)
    # Step 3 reads the working tree; a run of `acceptance:full` that builds a new index leaves
    # its records untracked before this test, so the checkout is taken as clean here.
    commit, _ = index._code_commit()
    monkeypatch.setattr(index, "_code_commit", lambda: (commit, False))
    monkeypatch.setenv("OPENAI_API_KEY", "not-a-key")
    monkeypatch.setenv("DATABASE_URL", "postgresql://nobody@/none?host=/nonexistent-depth-5a")
    reached: list[str] = []

    def record(what: str):
        def called(*arguments, **keywords):
            reached.append(what)
            raise RuntimeError(f"step 5a: the {what} is reached")

        return called

    monkeypatch.setattr(store, "connect", record("store"))
    monkeypatch.setattr(audit, "require_passed_audit", record("audit gate"))
    monkeypatch.setattr(providers.OpenAIQuestionEmbedder, "embed", record("embedding provider"))

    before = files_of(DIAGNOSTICS)
    capsys.readouterr()
    exit_code = cli.main(
        ["retrieval", "depth", "--set", "held-out-001", "--index", "wixqa-001", "--name", "depth"]
    )
    lines = capsys.readouterr().out.splitlines()

    assert reached == [], f"the store is not yet reached and nothing is spent: {reached}; {lines}"
    assert_refused_with((exit_code, lines), held_out_line("held-out-001"))
    assert files_of(DIAGNOSTICS) == before
