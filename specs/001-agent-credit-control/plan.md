# Implementation Plan: Agent Credit Control

**Branch**: `001-agent-credit-control` | **Date**: 2026-12-17 | **Spec**: [spec.md](./spec.md)

## Summary

An admin-only application to manage credit contracts per client and distribute credits among each
client's users. A Streamlit interface calls a plain Python backend package in the same process,
which reads and writes one local SQLite file. Caps, quotas, and unallocated credits are always
calculated from the contracts in force, never stored. The agent service reads the same file.

## Technical Context

**Language/Version**: Python 3.13

**Primary Dependencies**: Streamlit (>= 1.40). Everything else uses the standard library.

**Storage**: one local SQLite file, `data/credits.db`. Only `credit_contracts` is written by the app.

**Testing**: yes, limited to the credit rules and contract transactions, with the standard library's
`unittest`. Screens are validated manually with [quickstart.md](./quickstart.md).

**Target Platform**: local machine (macOS/Linux), desktop browser

**Project Type**: single-process web application

**Performance Goals**: each screen loads in under 2 seconds at the expected scale

**Constraints**: usage, client, and user data are read-only for the app; limits must hold under
simultaneous changes; contracts cover whole calendar months; dates follow the `America/Sao_Paulo` time zone, set in one place

**Scale/Scope**: up to 50 clients and 1,000 users; 5 screens including sign-in

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Rule | Before research | After design |
|------|-----------------|--------------|
| I. Spec and plan approved before code | PASS: planning was requested on the finished spec; this plan still needs approval before implementation | PASS, same condition |
| I. Behavior changes update the spec first | PASS | PASS: user identification was corrected in the spec |
| II. Simplest solution | PASS: one process, one file, no HTTP API or ORM | PASS: one table written, no stored totals |
| II. New dependencies justified | PASS: Streamlit only, requested by the owner | PASS: see research.md R1 and R6 |
| Artifacts in English | PASS | PASS (table and column names given by the owner are kept as they are) |
| Technologies recorded | PASS | PASS |
| Testing stated | PASS: see Technical Context | PASS |

No violations.

## Project Structure

### Documentation (this feature)

```text
specs/001-agent-credit-control/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── agent-service-data.md   # What the agent service can rely on
│   └── ui-screens.md           # Screens, actions, and navigation
├── checklists/requirements.md
└── tasks.md                    # Created later by /speckit-tasks
```

### Source Code (repository root)

```text
.streamlit/config.toml      # Local access only
app.py                      # Streamlit entry: sign-in guard and screen routing
views/
├── login.py
├── home.py
├── client.py
├── client_contracts.py
├── user_contracts.py
├── contract_form.py        # Contract list and form shared by the two screens above
└── formats.py              # Brazilian number, date, and contract type formats
credit_control/             # Backend: never imports Streamlit
├── db.py                   # Connections, time zone, date helpers
├── auth.py                 # Password hashing and admin sign-in
├── rules.py                # Pure calculations and limits
├── contracts.py            # Contract queries and write transactions
└── usage.py                # Read-only spending queries
scripts/
├── schema.sql
└── init_db.py              # Creates the database with test data
tests/
├── test_rules.py
└── test_contracts.py
data/                       # Database file, git-ignored
pyproject.toml
```

**Structure Decision**: a single project. `views/` is the interface and `credit_control/` the
backend, called directly as functions. Rules live only in the backend, so they can be tested without
the interface.

## Complexity Tracking

No constitution violations to justify.
