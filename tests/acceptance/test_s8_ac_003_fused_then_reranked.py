"""Acceptance test of check AC-003 (specs/008-exp-combination/spec.md, "Acceptance Checks").

    the commands of AC-001

→ exit code 0; in `results.jsonl` of the run `comb`, recomputed from that file alone, for
every entry whose `candidates` is not `null`: the fused list computed from `candidates.dense`
and `candidates.keyword` by spec 006, FR-002, steps 3 and 4, with exact fractions, has six
passages, and they are the passages of `retrieved` in the same order, each with the
`dense_place`, `keyword_place` and `fused_score` of the recomputation; `retrieved_list` is
their article ids; and `generation_list` is the article ids of the first four of `retrieved`
ordered by their recorded `score`, higher first, equal scores by the earlier place in
`retrieved`.

Covers US2, FR-009, FR-010, FR-011, FR-012 and FR-013.

The fused list is computed in tests/acceptance/_combination.py with `fractions.Fraction`,
with no code of the package: each passage of either list once, 1/(60 + place) for each list it
is in, ordered by score, then by the dense place, then by the keyword place. `fused_score` is
the `float` of the exact score (spec 006, data-model.md). The example has eight questions; the
embedding of `hxa-005` fails, so seven entries have lists (spec.md, the table of the example;
spec 006, AC-002).

**Red until User Story 2**, as AC-001: the commands of AC-001 end at the run `comb`, which the
guard of spec 006 refuses until T027.

The test needs the store, carries the marker `store` and runs in the tier `checks`; the
records go to `data/runs/` of the checkout, which the fixture `made_runs` removes before and
after the test.
"""

import pytest
from _combination import AC_001, AC_001_BLOCKS, check_retrieved_against_fusion, fused, run_of

pytestmark = pytest.mark.store


def test_ac_003_the_candidates_are_the_fused_list_and_the_generation_list_its_reranked_head(
    run_command, made_runs, combination_indexes_absent
):
    """AC-003: recomputed from `results.jsonl` of the run `comb` alone."""
    result = run_command(AC_001)
    assert result.exit_code == 0, (
        f"AC-003: exit code 0 expected, got {result.exit_code}. Standard output:\n"
        f"{result.stdout}\nStandard error:\n{result.stderr}"
    )
    blocks = result.blocks()
    assert len(blocks) == AC_001_BLOCKS, f"AC-003: the commands of AC-001; got {blocks}"
    comb = run_of(blocks[-1])
    assert comb.endswith("Z-comb")

    entries = [entry for entry in made_runs.entries(comb) if entry["candidates"] is not None]
    assert len(entries) == 7, "AC-003: seven questions of the example have lists"
    failures = []
    for entry in entries:
        assert len(fused(entry)) == 6, (
            f"AC-003: the fused list of {entry['question_id']} has six passages; got {fused(entry)}"
        )
        failures.extend(check_retrieved_against_fusion(entry, n=6, k=4))
    assert failures == [], "AC-003:\n" + "\n".join(failures)
