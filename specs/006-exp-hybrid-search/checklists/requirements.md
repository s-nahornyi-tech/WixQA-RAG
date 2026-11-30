# Specification Quality Checklist: Experiment 3, hybrid retrieval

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

- Validation run on 2026-11-30, and again after the owner's answer of the same day. The one [NEEDS CLARIFICATION] marker, the number of candidates per list (FR-002, step 1), was answered: first a depth check of retrieval alone on `golden-001`, then the owner chooses the number from its result before the paid run (Clarifications; User Story 2; FR-021 to FR-028; SC-008, SC-009; AC-010 to AC-012). The marker is replaced by "*N* = not chosen yet", which FR-027 requires to be filled by an amendment that the owner approves before the experiment run, and which AC-012 checks. No marker remains. The owner approved the spec on 2026-11-30 (text of commit `2c0588d`).
- The depth check is a diagnostic, not a run: its result lives under `evals/diagnostics/`, the registry check does not read it, no run is compared with it, and its numbers are not reported as retrieval metrics (FR-024, FR-025). Choosing *N* on the golden set uses the questions on which the experiment is decided; FR-028 and section 5 of `experiment.md` say so next to the verdict.
- "No implementation details": FR-002 names the database's built-in text-search configuration `english`, its frequency ranking and the fusion formula. They are the definition of the value `hybrid-rrf-v1` of the one changed parameter, which the owner approves before the run; a recipe that the spec left to the plan could change without a new name, and the run would then not measure the parameter the record names. The spec names no table, column, function or query; where the keyword side is kept during a run is the plan's choice within FR-004 and FR-005. GitHub Actions and the pull request (FR-012) are the owner's decision of 2026-11-24, as in specs 3 and 004.
- "Requirements are testable": FR-014 is an obligation of the plan, checked at its constitution check and by the line `bound of a question:` of AC-007. FR-018 and FR-019 are checked by AC-009 and by the owner's decision in `experiment.md`.
- The example of "Acceptance Checks" fixes two questions by hand (`hxb-002`, `hxa-004`), whose keyword lists depend only on which passages hold their stems. The stems and the matches were computed on PostgreSQL 16 while this spec was written; the workflows run PostgreSQL 18, and the testing agent confirms them there before writing the tests. The lists of the other six questions depend on rank values and are checked only by the recomputation of AC-002.
- One parameter: the record of the baseline has no `retrieval.method`, so the check of spec 2 finds the one changed parameter `retrieval.method` with the baseline value `null`. A config that writes `dense` is refused (FR-001), so two configs that do the same thing never differ in a parameter.
- No numeric quality target: the decision rule is relative to the baseline run `20261129T223523Z-baseline` (constitution, Principle X). Every value of the recipe is recorded as chosen as a starting point, no run, except the constant 60, whose origin is the paper.
- After the plan (2026-11-30): the consistency check of spec, plan and tasks found no gap that needs an amendment. One wording point is left to the owner: the spec's "Terms" say that keyword search ranks by how often "and how densely" words occur, while the recipe (FR-002, step 2) fixes the frequency ranking, which does not use density; the recipe governs (plan.md, "Points the spec leaves open", point 10).
