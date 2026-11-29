# Specification Quality Checklist: Experiment 2, the article title at the start of each passage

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

- Validation run on 2026-11-30, and again after the owner's answers of the same day. The two [NEEDS CLARIFICATION] markers were answered with the recommended answers: Q1 in FR-007, answer "A" (one check of this spec compares the two build records, AC-008); Q2 in FR-001, answer "A" (the title is the first line of `contents`). Both are recorded under "Clarifications"; the spec had been written for these answers, so no other requirement changed. The owner approved the spec on 2026-11-30; it is ready for `/speckit-plan`.
- "No implementation details": the sections above "Acceptance Checks" name GitHub Actions, a pull request, a release and a snapshot. These are the owner's decision of 2026-11-24 on where paid commands run and the way spec 1 keeps an index; they are constraints, not a design. The names `line-pack-v1`, `title-line-pack-v1`, `wixqa-002` and `exp-title` are names of recorded things, as `wixqa-001` and `baseline-001` are in specs 1 and 3. Commands and files appear only in "Acceptance Checks".
- "Written for non-technical stakeholders": the terms *passage*, *index*, *build record*, *parameter*, *generation list*, *gained* and *lost* are those of the constitution and of specs 1 and 2.
- "Requirements are testable": FR-005 and FR-012 are checked by AC-006 and AC-007 after the paid steps; FR-008 to FR-010 and FR-014 are obligations of the plan, checked at its constitution check, not by a command; FR-018 to FR-020 by AC-010 and the owner's decision in `experiment.md`; FR-021 by the code review agent against the history of the branch.
- "Dependencies identified": the feature depends on spec 004 being merged first (FR-021, "Assumptions"): its option of a run that names its baseline, its workflow for a run of a named config, and its repeat run.
- No numeric quality target: the decision rule is relative to the baseline run `20261129T223523Z-baseline` (constitution, Principle X). The rule `title-line-pack-v1` is recorded as chosen as a starting point, no run. The numbers about titles (509 articles seen, 412 and 496 matches with the url, 364 passages without a title in the baseline's lists) are counted from the baseline run's `results.jsonl`; the cost figures are estimates and are written as such.
