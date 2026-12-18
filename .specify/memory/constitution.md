# Initial SDD Project Constitution

## Core Principles

### I. Spec Before Code

- Every feature MUST have a specification (`spec.md`) and a plan (`plan.md`) approved by the
  project owner before implementation starts.
- The specification MUST describe what will be built and why; technical decisions belong in the
  plan.
- If the desired behavior changes during implementation, the specification MUST be updated before
  the code.

**Rationale**: the goal of this spike is to learn spec-driven development. Skipping the
specification removes the very thing being evaluated.

### II. Simplicity (YAGNI)

- The implementation MUST be the simplest solution that satisfies the approved specification.
- Code, abstractions, and configuration options without a corresponding requirement in the
  specification MUST NOT be added.
- Every new dependency or added complexity MUST be justified in the plan, including the simplest
  alternative considered and why it was rejected.

**Rationale**: a spike exists to produce fast learning; unnecessary complexity slows that learning
and makes the code harder to discard or redo.

## Additional Constraints

- All Spec Kit artifacts (constitution, specifications, plans, tasks, checklists, and supporting
  documents) MUST be written in English, regardless of the language used in the request or
  conversation.
- This project is a learning spike. Its code MUST NOT be treated as production-ready.
- This constitution does not mandate a programming language or stack; each feature's plan MUST
  record the chosen technologies.
- This constitution does not require automated tests; each feature's plan MUST state whether tests
  will be included.

## Development Workflow

1. **Specify**: create the specification with `/speckit-specify` and obtain approval.
2. **Plan**: create the plan with `/speckit-plan`, check compliance with this constitution, and
   obtain approval.
3. **Break down**: generate the tasks with `/speckit-tasks`.
4. **Implement**: execute the tasks with `/speckit-implement`.

## Governance

- This constitution supersedes all other project practices in case of conflict.
- **Amendments**: every change MUST be made with `/speckit-constitution`, approved by the project
  owner, and accompanied by a version and date update.
- **Versioning**: semantic versioning applies. MAJOR for removals or incompatible redefinitions of
  principles; MINOR for new principles, sections, or materially expanded guidance; PATCH for
  clarifications and wording fixes.
- **Compliance**: every plan MUST be checked against the principles before implementation.
  Deviations MUST be justified in the plan itself or resolved through an amendment.

**Version**: 1.1.0 | **Ratified**: 2026-12-16 | **Last Amended**: 2026-12-16
