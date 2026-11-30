# Specification Quality Checklist: The combination run, the four retrieval changes together

**Purpose**: Validate specification completeness and quality before proceeding to planning
**Created**: 2026-11-30
**Feature**: [spec.md](../spec.md)

## Content Quality

- [x] No implementation details (languages, frameworks, APIs)
- [x] Focused on user value and business needs
- [x] Written for non-technical stakeholders
- [x] All mandatory sections completed

## Requirement Completeness

- [x] No [NEEDS CLARIFICATION] markers remain
- [x] Requirements are testable and unambiguous
- [x] Success criteria are measurable
- [x] Success criteria are technology-agnostic (no implementation details)
- [x] All acceptance scenarios are defined
- [x] Edge cases are identified
- [x] Scope is clearly bounded
- [x] Dependencies and assumptions identified

## Feature Readiness

- [x] All functional requirements have clear acceptance criteria
- [x] User scenarios cover primary flows
- [x] Feature meets measurable outcomes defined in Success Criteria
- [x] No implementation details leak into specification

## Notes

- The three questions of the draft were answered by the owner on 2026-11-30 and are recorded under "Clarifications": Q1, option A, the reranker gets exactly the first 50 of the fused list (FR-010); Q2, the comparison with the k = 10 run is reported next to the verdict for information only (FR-024); Q3, the two differences from the experiment template are approved for this document only (FR-028). No marker remains. The spec waits for the owner's approval; `/speckit-plan` starts only after it.
- Checked against `main` at commit `4103189` on 2026-11-30: the run identifiers, the gained and lost counts of the four experiment runs (`run compare` against the baseline: 23/0, 6/9, 12/24, 18/26), their decisions, the SHA-256 fingerprints of the five `run.json` files of AC-010, the registry check (6 runs, 0 failed), the depth-check counts of experiment.md, section 1 (106/118, 125/141, 179/186, 189), the token counts and costs of the cost estimate, the medians of the latency, the sizes of the records, the 11,656 passages of `wixqa-002`, and the bound 0.00889776 and the largest request of 24,641 tokens, both computed from the recorded bounds. The draft's 24,896 tokens rested on spec 004's earlier upper limit and is corrected.
- Design kept as small as the constitution allows: no new option of `run make` (the command finds the measuring runs in the registry, so the workflow and its requests stay as they are); no new field in an entry of `results.jsonl` (the fused list and its length are restored from the two recorded lists); no new run-check rule for fusion (the acceptance checks recompute it, as spec 006 does); the combination entry is written only in a combination run. The draft's option `--measured-by`, the field `fused_length` and the line `composition:` are dropped.
- "No implementation details": the sections other than "Acceptance Checks" name the recipes, the index and the runs by their recorded names, and GitHub Actions as the place where paid runs are made, as specs 004 to 007 do; these are decisions recorded in `PROJECT.md` and in the approved specs, not choices made here. Commands, files and record fields appear only under "Acceptance Checks".
- "Written for non-technical stakeholders": the spec keeps the study's measuring words (`all_found`, gained, lost), which the constitution defines; the plain summary for the owner is given outside the repository.
- "Success criteria are measurable": SC-001 and SC-004 to SC-006 are counts or equalities with records; no numeric quality target is stated (constitution, Principle X).
- Constitution check of the spec: Principle VI (the run is a combination run: four parameters, each with its measuring run on the same baseline and question set; its decision is about the four together; the comparison with the k = 10 run decides nothing), Principle II (retrieved list = the 50 candidates, generation list = the first 10; no metric on the dense, keyword or whole fused list), Principle III (compared only when complete; on `golden-001`), Principles VII and IX (statuses, cost and latency reported), Principle X (Evidence table; no numeric target), "Run Record Format" (the combination entry names the baseline and, for each parameter, its two values and its experiment run).
- Consistency with earlier specs: FR-003 and FR-004 change spec 004's refusal of a config that differs in two or more parameters into "refused unless it is a combination run"; a config none of whose changes was measured alone is still refused with spec 004's line word for word, so spec 004's AC-003 stays. FR-008 removes the guard of the merge of spec 006 with its two tests and its config. FR-010 is a reading of step 5 of `hybrid-rrf-v1` (spec 006) and of "N candidates" of spec 007, FR-006. FR-017 lists every approved text that is marked as changed; the marks are written only after the owner approves this spec, not before.
