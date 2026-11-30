# Specification Quality Checklist: Experiment 4, a reranker over a wider set of candidates

**Purpose**: Validate specification completeness and quality before proceeding to planning
**Created**: 2026-11-30
**Feature**: [spec.md](../spec.md), with [experiment.md](../experiment.md)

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

- Validation run on 2026-11-30, and again after the owner's answer of the same day. The one [NEEDS CLARIFICATION] marker, the choice of the reranker (FR-003), was answered by the owner (answer "A": option A1, `cross-encoder/ms-marco-MiniLM-L6-v2` at revision `233902d25c440f23af6f7d6e94d2946bac0bee0a`, N = 50, k = 5, recipe `ce-minilm-l6-n50`) and replaced. What applied only to options B and C was removed from the spec (FR-012, FR-013, FR-016, an edge case, a scenario clause and an assumption); `experiment.md` keeps one note of why they were set aside. No marker remains. The owner approved the spec on 2026-11-30 (commit `cc21a66`); the plan, its documents and the task list follow from that text.
- Left to the plan: the runtime that executes the model (FR-014) and the SHA-256 digests of the model files, taken from a download before any run (FR-003). AC-007, the timing check on the runner at no cost, stays.
- "No implementation details": the sections above "Acceptance Checks" name GitHub Actions and a pull request (FR-015), and the key of the existing provider through the conditions of spec 004; these are the owner's decision of 2026-11-24 on where paid commands run, as in specs 3 and 004. The model and its revision appear in FR-003 and the clarification, because the reranker is the one change of the experiment and the constitution requires the most specific identifier of each model.
- "Written for non-technical stakeholders": *candidate*, *reranker*, *reranking recipe*, *retrieved list* and *generation list* are defined at the head of the user scenarios; the last two are the constitution's.
- "Requirements are testable": FR-014 and the estimate obligations are checked at the plan's constitution check, not by a command; FR-015 to FR-017 by AC-008 and AC-009 after the paid run; FR-019 by AC-007; FR-022 and FR-023 by AC-010 and by the owner's decision in `experiment.md`.
- The one parameter is the existing leaf `reranking.enabled` (value `false` in the baseline run, so `baseline_value` is `false`, not the `null` that spec 2 writes for a parameter the baseline lacks), not a new leaf, because spec 2 counts a leaf that only one config has as a difference and the record of the baseline cannot be edited (spec, Assumptions).
- The record format of specs 2 and 3 already allows a retrieved list longer than the generation list (spec 2, data-model.md: no rule ties their lengths; rule 2 only requires a retrieved list wherever there is a generation list), and the summary already computes both lists. The additions of this feature are fields of an entry (scores, positions) and one rule of the check (FR-009).
- No numeric quality target: the decision rule is relative to the baseline run `20261129T223523Z-baseline`. N = 50 and the reranker are recorded as chosen as a starting point, no run.
