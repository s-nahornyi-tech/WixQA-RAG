"""Acceptance test of check AC-004 (specs/008-exp-combination/spec.md, "Acceptance Checks").

    env -u OPENAI_API_KEY python -m wixqa_rag index build --data-dir tests/data/harness
      --index harness --stand-in tests/data/stand-in
    && MAKE --config tests/data/configs/harness-hybrid-rerank-n2.json --name cut
    && python -m wixqa_rag run check --runs-dir data/runs --sets-dir tests/data/sets
       --run ID(cut)

(one line; the shorthands written out word for word in tests/acceptance/_combination.py)

→ exit code 0; the output of the run contains `keyword side: hybrid-rrf-v1, 6 passages,
configuration english`, `reranking: stand-in-rerank-n2, 2 candidates, first 2 to
generation`, `record check: passed` and `run make: done`, and no line that starts with
`baseline:` or `combination:`; the check prints `run check: passed`; in `results.jsonl`,
recomputed from that file alone, for every entry whose `candidates` is not `null`: the fused
list computed from `candidates.dense` and `candidates.keyword` as in AC-003 has six
passages, `retrieved` holds exactly its first two, in the same order, each with a `score`,
and `generation_list` is their article ids ordered by their recorded `score`, higher first,
equal scores by the earlier place.

Covers US2, FR-008, FR-009, FR-010 and FR-013.

The fused list is computed in tests/acceptance/_combination.py, as for AC-003. FR-010: the
passages after the N-th are neither scored nor passed on, so the four last passages of each
fused list are not in `retrieved`. Seven questions of the example have lists.

**Red until User Story 2**: the config names both the method and a recipe, which the guard of
spec 006 refuses at step 4 until T027.

The test needs the store, carries the marker `store` and runs in the tier `checks`; the
records go to `data/runs/` of the checkout, which the fixture `made_runs` removes before and
after the test; the fixture `harness_index_absent` removes the index `harness` first.
"""

import pytest
from _combination import ID, MAKE, check_retrieved_against_fusion, fused, run_of

pytestmark = pytest.mark.store

BUILD_HARNESS = (
    "env -u OPENAI_API_KEY python -m wixqa_rag index build --data-dir tests/data/harness"
    " --index harness --stand-in tests/data/stand-in"
)
MAKE_CUT = f"{MAKE} --config tests/data/configs/harness-hybrid-rerank-n2.json --name cut"
CHECK = (
    "python -m wixqa_rag run check --runs-dir data/runs --sets-dir tests/data/sets"
    f" --run {ID('cut')}"
)
COMMAND = f"{BUILD_HARNESS} && {MAKE_CUT} && {CHECK}"


def test_ac_004_the_reranker_gets_the_first_two_of_the_fused_list(
    run_command, made_runs, harness_index_absent
):
    """AC-004: the run `cut` names its keyword side and its recipe of two candidates, names
    no baseline, passes its check, and every retrieved list is the first two of the fused list
    of six, its generation list their order by score."""
    result = run_command(COMMAND)
    assert result.exit_code == 0, (
        f"AC-004: exit code 0 expected, got {result.exit_code}. Standard output:\n"
        f"{result.stdout}\nStandard error:\n{result.stderr}"
    )
    blocks = result.blocks()
    assert len(blocks) == 3, f"AC-004: a build, a run and a check; got {blocks}"
    _, made, check = blocks
    for line in (
        "keyword side: hybrid-rrf-v1, 6 passages, configuration english",
        "reranking: stand-in-rerank-n2, 2 candidates, first 2 to generation",
        "record check: passed",
        "run make: done",
    ):
        assert line in made, f"AC-004: the output of the run contains `{line}`; got {made}"
    assert not [
        line for line in made if line.startswith("baseline:") or line.startswith("combination:")
    ], f"AC-004: the run names no baseline and no combination; got {made}"
    assert check[-1] == "run check: passed", f"AC-004: the check passes; it printed {check}"

    cut = run_of(made)
    assert cut.endswith("Z-cut")
    entries = [entry for entry in made_runs.entries(cut) if entry["candidates"] is not None]
    assert len(entries) == 7, "AC-004: seven questions of the example have lists"
    failures = []
    for entry in entries:
        assert len(fused(entry)) == 6, (
            f"AC-004: the fused list of {entry['question_id']} has six passages"
        )
        assert len(entry["retrieved"]) == 2, (
            f"AC-004: `retrieved` of {entry['question_id']} holds exactly two passages; got "
            f"{entry['retrieved']}"
        )
        failures.extend(check_retrieved_against_fusion(entry, n=2, k=2))
    assert failures == [], "AC-004:\n" + "\n".join(failures)
