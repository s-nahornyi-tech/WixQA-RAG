# Specification Quality Checklist: Judge and calibration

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

- The three questions to the owner were answered on 2026-11-30 and are recorded under "Clarifications": no hand labels, calibration on a made calibration set (question 1); `gpt-6.1-terra` with a budget of at most 2.00 US dollars for one judging (question 2); two verdicts (question 3). No [NEEDS CLARIFICATION] marker remains.
- The answer to question 1 replaced User Story 2 (the owner's label sheet) by the calibration set, and removed the label sheet, the label record and the checks on them. The human label format is out of scope (FR-028).
- The spec carries an amendment of the constitution and changes to `PROJECT.md`, listed place by place (C1 to C11, P1 to P11), approved together with the spec. The owner's answer named a MINOR amendment; under the constitution's versioning rule a redefined principle or metric definition is MAJOR, so it is written as 2.0.0 and the owner confirms the number (see "Clarifications").
- "No implementation details": the sections above "Acceptance Checks" name no command, file format or library. FR-018 names a model and its prices, which are the owner's decision under the constitution ("Stack"), not an implementation choice. FR-012 fixes the sentence of the calibration note, because the warning is a requirement on what a reader sees. The section "Acceptance Checks" names commands and files, as the project's template requires.
- Acceptance checks with values the plan has to fix by hand from the example data before the tests are written: the expected calibration set `tests/data/calibration-sets/harness-s7.json` (AC-001), which questions seed 7 draws and what each item changes; the breakdowns and the results for each kind (AC-010); the budget B at which exactly the 16 items and two answers are judged (AC-008). No value is guessed in the spec.
- AC-014 and AC-016 spend money and need the owner's go-ahead; AC-015 needs the pinned dataset copy on GitHub Actions; AC-018 needs the owner's threshold. They are red until those happen.
- The cost of judging (about 1.52 US dollars for the baseline run with `calibration-001`) is an estimate from recorded token counts and the prices read on 2026-11-30, not a measurement; the length of the gold articles is estimated from the corpus mean. The plan computes the bound before the go-ahead.
- Validation made on 2026-11-30, after the owner's answers; every item passed.
