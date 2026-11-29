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

- [ ] No [NEEDS CLARIFICATION] markers remain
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

- Validation run on 2026-11-30. One [NEEDS CLARIFICATION] marker remains, by design: FR-003, the choice of the reranker, which is the owner's. The options, with cost, latency, reproducibility and what each adds, are in section 2 of `experiment.md`; the recommendation is A1, `ce-minilm-l6-n50`. The spec is not ready for `/speckit-plan` until the owner answers and approves it.
- Option-dependent checks: AC-007 applies to a local reranker only. If the owner chooses B or C, the spec is updated with that answer: AC-007 is removed, and checks of the reranking call (its tokens, its cost, its place in the limit of 4 calls, an unreadable reply) are added on the example data before the approval. Option C also needs an amendment of spec 2 (the price list counts as a parameter; a price per search does not fit it) and of spec 3 (FR-008 names two providers).
- "No implementation details": the sections above "Acceptance Checks" name GitHub Actions, a pull request and a repository secret (FR-015, FR-016); these are the owner's decision of 2026-11-24 on where paid commands run, as in specs 3 and 004. The model names appear in the clarification and in `experiment.md`, because the choice of a model is the decision the owner is asked to make.
- "Written for non-technical stakeholders": *candidate*, *reranker*, *reranking recipe*, *retrieved list* and *generation list* are defined at the head of the user scenarios; the last two are the constitution's.
- "Requirements are testable": FR-013, FR-014 and the estimate obligations are checked at the plan's constitution check, not by a command; FR-015 to FR-017 by AC-008 and AC-009 after the paid run; FR-019 by AC-007; FR-022 and FR-023 by AC-010 and by the owner's decision in `experiment.md`.
- The one parameter is the existing leaf `reranking.enabled` (value `false` in the baseline run), not a new leaf, because spec 2 counts a leaf that only one config has as a difference and the record of the baseline cannot be edited (spec, Assumptions).
- The record format of specs 2 and 3 already allows a retrieved list longer than the generation list (spec 2, data-model.md: no rule ties their lengths; rule 2 only requires a retrieved list wherever there is a generation list), and the summary already computes both lists. The additions of this feature are fields of an entry (scores, positions) and one rule of the check (FR-009).
- No numeric quality target: the decision rule is relative to the baseline run `20261129T223523Z-baseline`. N = 50 and the reranker are recorded as chosen as a starting point, no run.
