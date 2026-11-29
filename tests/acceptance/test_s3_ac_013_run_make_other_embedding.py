"""Acceptance test of check AC-013 (specs/003-end-to-end-skeleton/spec.md, "Acceptance
Checks").

    env -u OPENAI_API_KEY python -m wixqa_rag index build --data-dir tests/data/harness
      --index harness --stand-in tests/data/stand-in
    && env -u OPENAI_API_KEY python -m wixqa_rag run make --config
      tests/data/configs/harness-other-embedding.json --data-dir tests/data/harness
      --sets-dir tests/data/sets --set harness --stand-in tests/data/stand-in --runs-dir
      data/runs --name other-embedding

(one line)

→ exit code 2 and the line `run make: refused`, with a reason that names `other-embedding`
and `stand-in-embedding`.

Covers US1 and FR-003.

`harness-other-embedding.json` is `harness.json` with the embedding model `other-embedding`
and a price for it, so it is sound as a config and passes step 4 of FR-012. The index
`harness` was built with `stand-in-embedding`. A question has to be embedded by the model of
the index (FR-003), so step 10 refuses the run, after the audit has passed and before anything
is retrieved. data-model.md, "The steps before a run", fixes the reason: `the config names the
embedding model <a>, the index <index> was built with <b>`.

The test needs the store, carries the marker `store` and runs in the tier `checks`;
`data/runs/` is removed before and after the test by the fixture `made_runs`.
"""

import pytest

pytestmark = pytest.mark.store

COMMAND = (
    "env -u OPENAI_API_KEY python -m wixqa_rag index build --data-dir tests/data/harness"
    " --index harness --stand-in tests/data/stand-in"
    " && env -u OPENAI_API_KEY python -m wixqa_rag run make --config"
    " tests/data/configs/harness-other-embedding.json --data-dir tests/data/harness"
    " --sets-dir tests/data/sets --set harness --stand-in tests/data/stand-in --runs-dir"
    " data/runs --name other-embedding"
)

REASON = (
    "the config names the embedding model other-embedding, the index harness was built with"
    " stand-in-embedding"
)


def test_ac_013_a_run_with_another_embedding_model_than_the_index_is_refused(
    run_command, made_runs
):
    """AC-013: a config that names another embedding model than the build record of the index
    is refused, with a reason that names both models; nothing is recorded."""
    result = run_command(COMMAND)

    assert result.exit_code == 2, (
        f"AC-013: exit code 2 expected, got {result.exit_code}. Standard output:\n"
        f"{result.stdout}\nStandard error:\n{result.stderr}"
    )
    blocks = result.blocks()
    assert len(blocks) == 2 and blocks[0][-1] == "index build: done", (
        f"AC-013: the build is done, and the run follows it; got {blocks}"
    )
    run = blocks[1]
    assert "run make: refused" in run, (
        f"AC-013: the output contains the line `run make: refused`; got {run}"
    )
    assert run[-1] == "run make: refused"
    reasons = [line[len("reason: ") :] for line in run if line.startswith("reason: ")]
    assert [
        reason
        for reason in reasons
        if "other-embedding" in reason and "stand-in-embedding" in reason
    ], f"AC-013: the reason names `other-embedding` and `stand-in-embedding`; got {reasons}"
    assert reasons == [REASON], (
        f'data-model.md, "The steps before a run", step 10: the reason is `{REASON}`; got {reasons}'
    )
    assert "audit outcome: passed" in run, (
        "FR-012: step 10 comes after the audit of step 9, which passed"
    )
    assert made_runs.run_ids() == [], (
        f"FR-012: no record is written; `data/runs/` holds {made_runs.run_ids()}"
    )
