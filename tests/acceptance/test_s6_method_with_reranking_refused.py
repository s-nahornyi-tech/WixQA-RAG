"""Acceptance-style test: `run make` refuses a config of a method of spec 006 with a
reranking recipe of spec 007.

    env -u OPENAI_API_KEY python -m wixqa_rag index build --data-dir tests/data/harness
      --index harness --stand-in tests/data/stand-in
    && env -u OPENAI_API_KEY python -m wixqa_rag run make --config tests/data/configs/harness.json
      --data-dir tests/data/harness --sets-dir tests/data/sets --set harness
      --stand-in tests/data/stand-in --runs-dir data/runs --name dense
    && { env -u OPENAI_API_KEY python -m wixqa_rag run make --config
      tests/data/configs/harness-hybrid-rerank.json --data-dir tests/data/harness --sets-dir
      tests/data/sets --set harness --stand-in tests/data/stand-in --runs-dir data/runs
      --name hybrid-rerank; test $? -eq 2; }

(one line)

→ exit code 0; the refused command prints the line `reason: retrieval.method and
reranking.enabled together are not defined by any spec yet`, then `run make: refused`, and no
line that starts with `status,`; `data/runs/` holds the dense run alone, and nothing of the
refused run is written there or in `data/runs.writing`.

No spec has this check yet. It holds the behaviour that the merge of `main` with specs 005 and
007 into the branch of spec 006 added at step 4 of the steps before a run
(`src/wixqa_rag/pipelineconfig.py`): a config whose `retrieval.method` is not `dense` and
whose `reranking.enabled` is not `false` is not sound. It is built as AC-004 of spec 006
(tests/acceptance/test_s6_ac_004_method_refused.py): the index is built and a dense run is
made first, so the refusal cannot come from a missing index or an empty store; a config that
is not sound is refused at step 4, before any result line, so the refusal is the reason line
followed by the verdict.

The test needs the store, carries the marker `store` and runs in the tier `checks`; the
records go to `data/runs/` of the checkout, which the fixture `made_runs` removes before and
after the test. Nothing is written under `evals/`.
"""

import pytest

pytestmark = pytest.mark.store

BUILD = (
    "env -u OPENAI_API_KEY python -m wixqa_rag index build --data-dir tests/data/harness"
    " --index harness --stand-in tests/data/stand-in"
)
MAKE_DENSE = (
    "env -u OPENAI_API_KEY python -m wixqa_rag run make --config"
    " tests/data/configs/harness.json --data-dir tests/data/harness --sets-dir tests/data/sets"
    " --set harness --stand-in tests/data/stand-in --runs-dir data/runs --name dense"
)
MAKE_HYBRID_RERANK = (
    "env -u OPENAI_API_KEY python -m wixqa_rag run make --config"
    " tests/data/configs/harness-hybrid-rerank.json --data-dir tests/data/harness --sets-dir"
    " tests/data/sets --set harness --stand-in tests/data/stand-in --runs-dir data/runs"
    " --name hybrid-rerank"
)
COMMAND = f"{BUILD} && {MAKE_DENSE} && {{ {MAKE_HYBRID_RERANK}; test $? -eq 2; }}"

REASON = "retrieval.method and reranking.enabled together are not defined by any spec yet"


def test_run_make_refuses_a_method_with_a_reranking_recipe(run_command, made_runs):
    """The refused command ends with exit code 2 and prints the reason line and
    `run make: refused`, nothing else; `data/runs/` holds the dense run alone."""
    result = run_command(COMMAND)

    assert result.exit_code == 0, (
        f"exit code 0 expected, got {result.exit_code}: the refused run ends with exit code 2."
        f" Standard output:\n{result.stdout}\nStandard error:\n{result.stderr}"
    )
    blocks = result.blocks()
    assert len(blocks) == 3, (
        f"a build, a run and a refused run, each with its verdict line; got {blocks}."
        f" Standard error:\n{result.stderr}"
    )
    refused = blocks[2]
    assert refused == [f"reason: {REASON}", "run make: refused"], refused

    assert made_runs.run_ids() == [made_runs.run_named("dense")], (
        f"`data/runs/` holds the dense run alone; it holds {made_runs.run_ids()}"
    )
    writing = made_runs.directory.with_name(made_runs.directory.name + ".writing")
    assert not writing.exists() or not any(writing.iterdir()), (
        f"nothing of the refused run is left in {writing}"
    )
    assert result.settings_printed == ()
