# Specification Quality Checklist: End-to-end skeleton

**Purpose**: Validate specification completeness and quality before proceeding to planning
**Created**: 2026-11-29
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

- Validated on 2026-11-29, first iteration: every item passed except "No [NEEDS CLARIFICATION] markers remain"; three markers stood, in FR-005, FR-020 and FR-027.
- Validated again on 2026-11-29, after the owner's answers of that day: all items pass. The answers are recorded in the spec under "Clarifications": a run that stopped at its budget is recorded, and its unasked questions have the sixth status `not_asked`; at the baseline only `golden-001` is run; the reasoning effort of the baseline is `none`. The spec is still a draft; the owner has not approved it.
- The owner confirmed one requirement with the approval of the spec on 2026-11-29: FR-032, which makes a run with a `not_asked` question an incomplete run that is neither the baseline, nor the baseline of an experiment, nor compared. It is flagged under "Clarifications" with its reason and with the other reading of spec 2 that was not taken.
- Changed for the answers: User Stories 2, 3 and 4, the edge cases, FR-002, FR-005, FR-007, FR-010, FR-011, FR-013, FR-017 to FR-021, FR-026, FR-027, FR-029, the new FR-032 to FR-034, SC-002, SC-003, SC-006, SC-008, SC-009 and the new SC-010, the example data, the checks of the budget, of the baseline and of the rules that the run check learns (the two checks of held-out runs of the first draft are gone, and seven checks are new), "Evidence", "Assumptions", and the new section "Changes to the constitution and to earlier specs".
- The budget is now compared before a question and not before a call, with the bound of a whole question, so that a question is either asked with every call it may need or not asked at all. That keeps `not_asked` to questions that the pipeline never received.
- The spec is written against the constitution in version 1.3.0. The owner approved that amendment together with this spec on 2026-11-29; it is in `.specify/memory/constitution.md` on this branch; `PROJECT.md` carries the facts that follow from it. Nothing under `specs/001-corpus-and-audit/` or `specs/002-evaluation-harness/` was edited: the spec lists each sentence of those documents that changes.
- The example records of spec 2 were checked against the new rules on the repository as it is: all 13 are complete runs, keep the order of the set and have a context for every answered and `no_answer` entry, and their summaries have five status keys. No number of an acceptance check of spec 2 changes.
- Revised on 2026-11-29 after the translator's reading, without a change to the owner's answers or to a value: a run that stopped at its budget ends with an exit code of its own, 3, so that a program can tell by the exit code whether a record exists and whether the run is complete (FR-029); FR-012 lists the eleven steps before a run in their order, each with its verdict; the limits for waiting on the store are stated as fixed for every command and are no longer listed among the parameters of the pipeline config (FR-002, FR-022); the limit of 1 US dollar is tied to what the run spent, which the record now states next to the budget (FR-021, SC-008); the additional fields of an entry are stated for every status (FR-006, FR-010); every number of another spec in "Changes to the constitution and to earlier specs" carries its spec; the acceptance checks are numbered in the order in which they appear, AC-001 to AC-034. After the revision every functional requirement and every success criterion is still named by at least one acceptance check.
- "Acceptance Checks" names commands, files and exit codes by design (`PROJECT.md`, "Process", addition 3). The items about implementation details were applied to every other section. FR-002 and FR-005 name the two models, the reasoning effort and the texts of the request because they are the pipeline's config, which Principle X asks every spec to state; FR-022 names the store because issue #10 is about it.
- "User value and business needs" was read as the needs of the operator and of a reader who repeats the study: the study has no customers and operates no service (constitution, "Scope and Non-Goals").
- 4 user stories, 34 functional requirements, 10 success criteria, 34 acceptance checks. Every functional requirement and every success criterion is named by at least one acceptance check. FR-014 asks that a run for the study's registry is refused when the code differs from its commit, and that a run is refused when the registry holds its identifier; no acceptance check makes these two refusals happen, because the first would have to change a tracked file of the checkout and the second would need two runs that start in the same second. AC-034 reads the recorded statement about the commit, and the refusal is left to the tests that the plan lists.
- The numbers of the example in "Acceptance Checks" were computed by hand from the example's table and agree with the lines the checks expect: the status counts, both retrieval metrics in the three breakdowns, the retrieval misses, the costs under both example configs, the question at which a budget of 0.012 stops the run, the numbers of that incomplete run, and what a run with a budget of 0.05 spends. They are illustrations with a known answer, not results: no run exists.
- The spec states no numeric quality target (constitution, Principle X). The budget of 1.00 US dollar is a limit on spending.
- Items marked incomplete require spec updates before `/speckit-clarify` or `/speckit-plan`
- Corrected on 2026-11-29 after the approval, with the owner's answer of that day (spec.md, "Clarifications", the fourth point after the approval): AC-034 finds the baseline by one line of `PROJECT.md` (FR-026), no longer requires a registry without an incomplete run or a run directory without a further file, and adds the check of the run's own record. FR-026, SC-008 and User Story 4 were changed with it. The counts stay: 4 user stories, 34 functional requirements, 10 success criteria, 34 acceptance checks, and every functional requirement and success criterion is still named by at least one check; AC-034 names the same requirements as before.
