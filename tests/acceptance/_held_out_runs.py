"""The runs on held-out sets that the registry may hold (spec 021,
specs/021-baseline-held-out/spec.md, "Amended checks of earlier specs").

The checks of specs 003 to 010 that read `runs on held-out sets: 0` from `run check` were
written before any held-out set was run. By the owner's decision of 2026-12-16 they expect
exactly the runs listed here: one more run on a held-out set still fails them.
"""

HELD_OUT_RUNS = (
    "20261216T175230Z-baseline-large-held-out",
    "20261216T180657Z-baseline-large-synthetic",
)
HELD_OUT_LINE = f"runs on held-out sets: {len(HELD_OUT_RUNS)}"
