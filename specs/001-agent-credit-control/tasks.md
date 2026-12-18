---

description: "Task list for the Agent Credit Control feature"
---

# Tasks: Agent Credit Control

**Input**: Design documents from `/specs/001-agent-credit-control/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included only for credit rules and contract transactions, as decided in plan.md and
research.md R9. They use `unittest`. Screens are validated with quickstart.md.

**Organization**: Tasks are grouped by user story so that each story can be delivered and checked on
its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on unfinished tasks)
- **[Story]**: The user story the task belongs to
- Paths are relative to the repository root
- Text shown to the admin is in Brazilian Portuguese (FR-032), using the names in
  contracts/ui-screens.md and the formats in `views/formats.py`

## Phase 1: Setup

**Purpose**: Project initialization

- [X] T001 Create `pyproject.toml` for Python 3.13 with Streamlit >= 1.40 as the only dependency and no package build, then run `uv sync` to generate `uv.lock`
- [X] T002 [P] Create `.gitignore` covering `data/`, `.venv/`, and `__pycache__/`
- [X] T003 [P] Create empty package files `credit_control/__init__.py` and `views/__init__.py`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Database, sign-in, and screen routing used by every story

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T004 [P] Create the four tables in `scripts/schema.sql`, enforcing with keys, NOT NULL, UNIQUE, and CHECK the rules of these fields: data-model.md `clientes.id`, data-model.md `clientes.nome_cliente`, data-model.md `usuarios.id`, data-model.md `usuarios.company_id`, data-model.md `usuarios.login`, data-model.md `usuarios.name`, data-model.md `usuarios.password`, data-model.md `usuarios.is_admin`, data-model.md `usuarios.created_at`, data-model.md `credit_contracts.id`, data-model.md `credit_contracts.company_id`, data-model.md `credit_contracts.user_id`, data-model.md `credit_contracts.type`, data-model.md `credit_contracts.credits`, data-model.md `credit_contracts.start_date`, data-model.md `credit_contracts.end_date`, data-model.md `credit_contracts.created_at`, data-model.md `credit_contracts.created_by`, data-model.md `credit_contracts.updated_at`, data-model.md `credit_contracts.updated_by`, data-model.md `credits_usage.id`, data-model.md `credits_usage.company_id`, data-model.md `credits_usage.user_id`, data-model.md `credits_usage.spent_credit`, data-model.md `credits_usage.created_at`
- [X] T005 [P] Implement in `credit_control/db.py`: the database path (`data/credits.db`, replaceable by tests), a read-only connection, a `BEGIN IMMEDIATE` write transaction with foreign keys on and a 5-second lock wait (research.md R5), and the `America/Sao_Paulo` helpers for today, first and last day of a month, UTC now, and the current month's UTC limits (research.md R4)
- [X] T006 [P] Implement in `credit_control/auth.py` password hashing and verification in the format of data-model.md `usuarios.password`, and sign-in that returns only users allowed by data-model.md `usuarios.is_admin`, giving the same failure for wrong login, wrong password, and non-admin (research.md R6)
- [X] T007 Implement `scripts/init_db.py` (run as `python -m scripts.init_db`): create the database from `scripts/schema.sql`, insert the quickstart.md test data in whole months relative to today, print a random admin password once, and refuse to replace an existing file without `--reset` (depends on T004, T005, T006)
- [X] T008 [P] Implement the sign-in screen in `views/login.py` per contracts/ui-screens.md (depends on T006)
- [X] T009 Implement `app.py`: check sign-in before drawing any screen, route by session state, and provide sign-out and back actions (research.md R7; depends on T008)

**Checkpoint**: The database is created and only an admin can get past sign-in

---

## Phase 3: User Story 1 - Distribute a client's credits among its users (Priority: P1) 🎯 MVP

**Goal**: The admin opens a client, sets its credits, and distributes them without exceeding the cap.

**Independent Test**: In client Gama, add a base contract of 100 in force today and give Fabio a quota.
100 is accepted, 101 is refused, and the cards show the right totals.

### Tests for User Story 1

- [X] T010 [P] [US1] Test in `tests/test_rules.py` the cap, quota, allocated, and unallocated calculations, including the first and last day of a contract month, overlapping contracts, and no contract in force
- [X] T011 [P] [US1] Test in `tests/test_contracts.py`, on a temporary database built from `scripts/schema.sql`: adding and editing both kinds of contract, quota at and above the maximum, cap at and below the allocated total, dates that are not whole months, isolation between clients, two simultaneous quota changes of which only one fits, and each saved change read through a separate connection with the queries in contracts/agent-service-data.md

### Implementation for User Story 1

- [X] T012 [US1] Implement in `credit_control/rules.py` the pure calculations from data-model.md "Calculated values" for cap, quota, allocated, unallocated, and excess
- [X] T013 [US1] Implement in `credit_control/contracts.py` the read functions: clients with total credits, one client's totals, its users with and without contracts, and contracts by holder (depends on T012)
- [X] T014 [US1] Implement in `credit_control/contracts.py` adding and editing contracts: validate data-model.md `credit_contracts.credits`, data-model.md `credit_contracts.type`, data-model.md `credit_contracts.start_date`, data-model.md `credit_contracts.end_date`, and that data-model.md `credit_contracts.user_id` belongs to the client; check the client contract rule and the maximum for user contracts in the current month inside the write transaction; fill in the created and updated fields; report the violated limit on rejection (depends on T013)
- [X] T015 [P] [US1] Create the contract list and add/edit form shared by both contract screens in `views/contract_form.py`, with start and end month selection, showing the limits received and keeping the typed values after a rejection
- [X] T016 [P] [US1] Implement the client list with total credits in `views/home.py`, opening the selected client (depends on T013)
- [X] T017 [P] [US1] Implement in `views/client.py` the total and unallocated credits cards, the list of users with contracts and their quotas, the empty-list guidance, and the first-contract action (depends on T013)
- [X] T018 [P] [US1] Implement `views/client_contracts.py`, opened by the total credits card, with the minimum cap shown in the form (depends on T014, T015)
- [X] T019 [P] [US1] Implement `views/user_contracts.py` with the user's quota and its maximum shown in the form (depends on T014, T015)
- [X] T020 [US1] Connect the four screens in `app.py` following the navigation in contracts/ui-screens.md (depends on T016, T017, T018, T019)

**Checkpoint**: Credits can be distributed within the cap. The minimum based on spending arrives in
User Story 3, so until then quotas can be lowered below what was spent: use test data only.

---

## Phase 4: User Story 2 - Manage credit contracts (Priority: P2)

**Goal**: The admin sees the status of contracts, notices those about to end, and handles
over-allocated clients.

**Independent Test**: With fresh data, Beta shows 100 credits, an excess of 30, and a contract about to
end. Raising a quota is refused and lowering one by 10 reduces the excess to 20.

### Tests for User Story 2

- [X] T021 [P] [US2] Test in `tests/test_rules.py` the contract status, the about-to-end limits (30 and 31 days for BASE_QUOTA, 7 and 8 for ADDON_CREDIT, never with 0 credits), and the cap in the months before, during, and after an additional contract
- [X] T022 [P] [US2] Test in `tests/test_contracts.py` the over-allocated cases (raising refused, lowering accepted, adding a client contract accepted even if an excess remains) and the later-month checks: adding an upcoming user contract, raising a quota today, and lowering an upcoming client contract when another user's contract starts in a later month

### Implementation for User Story 2

- [X] T023 [US2] Add contract status and about-to-end calculations to `credit_control/rules.py` per data-model.md
- [X] T024 [US2] Add to `credit_control/contracts.py` the checks of later months for client and user contracts per data-model.md "Rules for saving", and the alerts per client for over-allocation and for client contracts about to end (depends on T023)
- [X] T025 [P] [US2] Show status, about-to-end highlight, and who created and last changed each contract, and when, in `views/contract_form.py` (depends on T023)
- [X] T026 [P] [US2] Show over-allocation and about-to-end alerts in `views/home.py` (depends on T024)
- [X] T027 [P] [US2] Show the excess and how to resolve it on the unallocated credits card in `views/client.py` (depends on T024)

**Checkpoint**: Stories 1 and 2 work together

---

## Phase 5: User Story 3 - See spending and reallocate safely (Priority: P3)

**Goal**: The admin sees monthly spending and cannot lower a quota below what was spent.

**Independent Test**: With fresh data, Ana shows 50/20/30. Her quota accepts 20 and 60 and refuses 19
and 61.

### Tests for User Story 3

- [X] T028 [P] [US3] Test in `tests/test_rules.py` the available credits and the quota range, including fractional spending, spending above the quota, no valid value, and which users are highlighted
- [X] T029 [P] [US3] Test in `tests/test_contracts.py` the minimum quota, spending near the month change in UTC, and unreadable spending (reductions refused, increases within the maximum accepted)

### Implementation for User Story 3

- [X] T030 [P] [US3] Implement in `credit_control/usage.py` the monthly spending queries from research.md R3 (one user, and grouped by user for a client), spending by people outside the client's users, spending of unknown clients, and a distinct result when spending cannot be read
- [X] T031 [P] [US3] Add available credits and the minimum and maximum quota to `credit_control/rules.py` per data-model.md "User contract"
- [X] T032 [US3] Enforce the minimum quota and the unreadable-spending rule in `credit_control/contracts.py`, reading spending inside the write transaction (depends on T030, T031)
- [X] T033 [P] [US3] Add to `views/client.py` spent and available per user, the highlight for spent quotas, spending outside the list, the reading time, the refresh action, and the unavailable state (depends on T030, T031)
- [X] T034 [P] [US3] Add to `views/user_contracts.py` spent, available, and the full allowed range, including the range for the contract being edited and the explanation when no value is valid (depends on T032)
- [X] T035 [P] [US3] List spending of unknown clients in `views/home.py` (depends on T030)

**Checkpoint**: Quotas respect both limits; the app is safe for real reallocation

---

## Phase 6: User Story 4 - End a user's quota and recover the credits (Priority: P4)

**Goal**: The admin ends a quota in one action and the unspent credits return to the client.

**Independent Test**: With fresh data, end Ana's quota. Alfa's unallocated credits go from 10 to 40 and
her contract becomes 20, ending on the last day of the month.

### Tests for User Story 4

- [X] T036 [P] [US4] Test in `tests/test_contracts.py` ending a quota: normal case and the following month, nothing spent, spending above the quota, several contracts in force, upcoming contracts, an over-allocated client, and unreadable spending

### Implementation for User Story 4

- [X] T037 [US4] Implement in `credit_control/contracts.py` the preview of returned credits, separating what reduces an excess, and the ending transaction per data-model.md "Ending a quota"
- [X] T038 [US4] Add the "End quota" action with its preview and confirmation to `views/user_contracts.py`, unavailable in the cases listed in contracts/ui-screens.md (depends on T037)

**Checkpoint**: All user stories work

---

## Phase 7: Polish & Cross-Cutting Concerns

- [X] T039 Show a clear message and accept no changes when the database is missing or cannot be read, in `app.py`
- [X] T040 Check with temporary data for 50 clients and 1,000 users that each screen loads in under 2 seconds (SC-010), fixing slow queries in `credit_control/contracts.py` or `credit_control/usage.py` if needed
- [X] T041 Run the full test suite and all scenarios in `specs/001-agent-credit-control/quickstart.md`, timing SC-001, SC-002, and SC-008 along the way, and fixing any difference found

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup** → **Foundational** → **User stories** → **Polish**

### User Story Dependencies

- **US1 (P1)**: depends only on Foundational. Provides the screens the other stories extend.
- **US2 (P2)**: depends on US1.
- **US3 (P3)**: depends on US1. Does not need US2.
- **US4 (P4)**: depends on US3, because ending a quota needs spending.

US2 and US3 change some of the same files, so one after the other is simpler than both at once.

### Parallel Opportunities

- **Setup**: T002 and T003
- **Foundational**: T004, T005, and T006
- **US1**: T010 and T011; T015, T016, and T017 once T013 is done; then T018 and T019
- **US2**: T021 and T022; then T025, T026, and T027
- **US3**: T028 and T029; T030 and T031 (different files); then T033, T034, and T035
- **US4**: none of note, since the tasks build on each other

## Parallel Example: User Story 1

```text
After T013 and T014:
Task T015: shared contract list and form in views/contract_form.py
Task T016: client list in views/home.py
Task T017: cards and user list in views/client.py
```

## Implementation Strategy

### MVP First

1. Complete Setup, Foundational, and US1 (T001 to T020).
2. Stop and run the US1 independent test.

The MVP shows the distribution flow but does not protect credits already spent. Finish US3 before using
real data.

### Incremental Delivery

Add US2, US3, and US4 in order, running each independent test before moving on. Finish with Polish.

## Notes

- `tests/test_rules.py`, `tests/test_contracts.py`, and several views are extended by more than one
  story; [P] applies only within the same phase.
- Tests are listed first in each story, but the constitution does not require writing them first.
