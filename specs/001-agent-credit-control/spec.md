# Feature Specification: Agent Credit Control

**Feature Branch**: `001-agent-credit-control`

**Created**: 2026-12-16

**Status**: Draft

**Input**: User description: "Quero criar uma aplicação com interface em streamlit e backend em python para poder controlar a quantidade de créditos para utilização em agentes disponíveis para cada usuário de cada um dos meus clientes"

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Distribute a client's credits among its users (Priority: P1)

The admin (the business owner who provides agents to clients, or a member of their team) selects an
existing client, adds its base contract, and gives each of its existing users a monthly quota. The
client's contracts in force form its cap. A user's quota is also granted through contracts, assigned
to that user, and the cap limits how much can be distributed this way.

The admin starts on a home screen listing all clients and opens one to see its total credits, its
unallocated credits, and the users who have contracts. From there the admin opens the client's
contracts or a user's contracts.

**Why this priority**: This is the core need. Without contracts and quotas there is nothing to
control.

**Independent Test**: For an existing client with two users, add a base contract of 100 credits in force,
distribute quotas, and confirm that the total can reach but not exceed 100.

**Acceptance Scenarios**:

1. **Given** an existing client with one user and no contracts, **When** the admin adds a BASE_QUOTA
   client contract of 100 credits in force today, **Then** the client
   shows 100 total and 100 unallocated credits, and the user can be chosen to receive a first
   contract.
2. **Given** a client with a cap of 100 and 100 unallocated credits, **When** the admin gives
   user A a first contract of 60 credits in force today, **Then** the client shows 40 unallocated
   credits and user A appears in its user list with a quota of 60.
3. **Given** user A with a quota of 60 and 40 unallocated credits, **When** the admin sets user
   B's quota from 0 to 41, **Then** the change is rejected, the message states the maximum of 40,
   and nothing changes.
4. **Given** a client whose only contract grants 100 credits and whose quotas add up to 60,
   **When** the admin lowers the contract to 59 credits, **Then** the change is rejected and the
   message states the minimum of 60.
5. **Given** two clients, **When** the admin changes a quota in one, **Then** the other client's
   quotas and unallocated credits do not change.
6. **Given** several clients, **When** the admin opens the application, **Then** every client is
   listed with the total credits of its client contracts in force today.
7. **Given** the home screen, **When** the admin selects a client, **Then** the client screen shows one
   card with the total credits in force, one card with the unallocated credits, and below them the
   users who have contracts, each with their current quota.
8. **Given** the client screen, **When** the admin selects a user from the list, **Then** that user's
   contracts are shown and the admin can add a contract or edit an existing one.

---

### User Story 2 - Manage credit contracts (Priority: P2)

From the total credits card of a client, the admin opens the list of that client's contracts, notices
those about to end, and adds or edits contracts. The client's cap follows the contracts in force
each day. If a contract ends and the quotas no longer fit the cap, the client is highlighted until an
admin adjusts the quotas or contracts.

**Why this priority**: Clients buy extra credits and renew contracts, so the cap must follow what
was sold. A single base contract is already enough for basic control.

**Independent Test**: Register a base contract and an overlapping additional contract, and confirm
the cap and the highlights on days before, during, and after the additional contract.

**Acceptance Scenarios**:

1. **Given** a client with a BASE_QUOTA contract of 100 credits in force, **When** the admin
   registers an ADDON_CREDIT contract of 30 credits in force today, **Then** the cap becomes 130
   and the unallocated credits rise by 30.
2. **Given** a base contract of 100 and an additional contract of 30 for March only, **When** the
   admin views the client in February, on March 1, on March 31, and in April, **Then** the cap is
   100, 130, 130, and 100.
3. **Given** a cap of 130 fully distributed, **When** the additional contract of 30 ends, **Then**
   the cap becomes 100, no quota changes, and the client is highlighted as over-allocated by 30.
4. **Given** a client over-allocated by 30, **When** the admin tries to raise a quota, **Then**
   it is rejected; **When** the admin lowers a quota by 10, without going below the credits
   spent, **Then** it is accepted and the over-allocation becomes 20.
5. **Given** a client over-allocated by 20, **When** the admin lowers quotas by 20 in total
   or adds a contract of 20 credits in force today, **Then** the client
   is no longer highlighted as over-allocated.
6. **Given** the client screen, **When** the admin clicks the total credits card, **Then** all client
   contracts of that client (upcoming, in force, and ended) are listed with type, monthly credits,
   start date, end date, and status, and the admin can add or edit one.
7. **Given** a BASE_QUOTA and an ADDON_CREDIT client contract ending on March 31, each of a different
   client, **When** the admin views the home screen and each contract list, **Then** neither is
   highlighted on February 28, only the BASE_QUOTA one from March 1 to 23, and both from March 24,
   together with their clients.
8. **Given** a contract in force, **When** the admin changes its credits or its dates, **Then** the
   cap immediately reflects the new values.
9. **Given** a cap of 130 fully distributed, of which 30 come from an additional client contract and
   30 are granted by a user contract ending in the same month, **When** both end, **Then** the cap and
   the sum of quotas both become 100 and the client is not over-allocated.
10. **Given** a client with no contract in force, **When** the admin views it, **Then** the cap
    is 0.

---

### User Story 3 - See spending and reallocate safely (Priority: P3)

The admin sees how much each user has spent in the current month, as reported by the existing
usage database, and moves credits between users without taking away credits already spent. Users who
have spent their whole quota are highlighted.

**Why this priority**: Spending shows who needs more credits and who has some to spare, but it is
only meaningful once quotas exist.

**Independent Test**: With known spending in the usage database, confirm the figures shown and
that a quota can be set to exactly its minimum and maximum, but not beyond either.

**Acceptance Scenarios**:

1. **Given** a user with a quota of 50 who has spent 20 this month, **When** the admin views the
   client, **Then** the user shows quota 50, spent 20, and available 30.
2. **Given** a user with a quota of 50 and 20 spent, in a client with 10 unallocated credits,
   **When** the admin edits the quota, **Then** the allowed range is shown as 20 to 60.
3. **Given** the same user, **When** the admin sets the quota to 19 or to 61, **Then** the change
   is rejected and the quota stays at 50.
4. **Given** the same user, **When** the admin sets the quota to 20, **Then** it is accepted and
   the client's unallocated credits rise from 10 to 40.
5. **Given** a user with a quota of 50 and 20 spent, **When** a new month starts, **Then** the user
   shows quota 50, spent 0, and available 50, with no carry-over of the 30 unused credits.
6. **Given** a user with a quota of 50 whose spending reaches 50, **When** the admin views or
   refreshes the client, **Then** the user shows 0 available and is highlighted.

---

### User Story 4 - End a user's quota and recover the credits (Priority: P4)

The admin ends the quota of a user who no longer needs agents. The credits that user has not spent
become available to the client immediately; from the next month on, the user's whole quota does.

**Why this priority**: It keeps credits from being stuck with people who left, but it depends on
quotas and spending being known.

**Independent Test**: End the quota of a user with known quota and spending, and confirm the
client's unallocated credits right afterwards and at the start of the next month.

**Acceptance Scenarios**:

1. **Given** a client with a cap of 100 and 10 unallocated credits, and a user with a quota of 50
   and 20 spent, **When** the admin ends the user's quota, **Then** the user's quota becomes 20 until
   the end of the month and the client's unallocated credits become 40 (10 + 30 unspent).
2. **Given** that action and no other changes, **When** the next month starts, **Then** the user's
   quota is 0 and the client's unallocated credits become 60 (10 + the full quota of 50).
3. **Given** a user with a quota of 50 and 20 spent, **When** the admin asks to end the quota,
   **Then** the system shows that 30 credits return now and 50 from next month, and proceeds only
   after confirmation.
4. **Given** a user whose quota was ended, **When** the admin later adds a user contract for them,
   **Then** it is accepted under the same limits as any other quota change.
5. **Given** a client over-allocated by 20 and a user with 30 unspent credits, **When** the admin ends
   that user's quota, **Then** the confirmation shows that 20 reduce the excess and 10 become
   unallocated, and the result matches.

### Edge Cases

- Contract credits that are negative or not a whole number are rejected with a clear message. Zero is
  accepted only for user contracts, to withdraw a quota.
- A contract whose end month is before its start month is rejected. Equal months mean one month in
  force.
- A contract is added for the current month after it has begun: it counts from the first day of the
  month, with its full credits.
- A quota is raised today while another user's contract starts in a later month: the change is rejected
  if the quotas would exceed the cap in that later month.
- Several contracts of the same type and holder overlap: all of them count toward the cap or quota.
- A contract ends after the client's users have already spent more than the new cap: lowering quotas
  alone cannot resolve it, so the client stays over-allocated until a contract is added or edited, or
  a new month resets spending and the admin lowers the quotas. The system explains this to the admin.
- A user contract outlasts the client contract that made room for it: it stays in force, and the
  client becomes over-allocated if the remaining cap is not enough.
- Spending exceeds the quota (usage is measured after the fact, or a user contract ended): the user shows 0 available and is
  highlighted as over quota. The minimum quota is still the amount spent.
- Spending exceeds even the maximum possible quota: no quota value is valid, so the system explains
  that more contracted credits are needed or another user's quota must be lowered first.
- The usage database is unavailable: the system says so, shows no outdated spending as current, and
  rejects quota reductions, including ending a quota, because the credits spent cannot be verified.
  Increases remain possible.
- The usage data contains a person who is not among the existing users: their spending is
  listed separately as unrecognized, not silently ignored.
- An existing user is absent from the usage data: their spending is 0.
- Two quota changes made at the same time that together exceed the cap: only one is accepted.
- A quota is ended for a user who spent more than it: no credits return in the current month, and the
  full quota returns in the next.
- A quota is ended for a user who spent nothing: the full quota returns immediately.
- A quota is ended for a user with contracts that start later: those contracts grant no credits.
- A client has no user with contracts: the user list is empty and guides the admin to give a first
  contract to a user.
- A user has only ended or upcoming contracts: they stay in the user list with a quota of 0.
- A client is over-allocated: the unallocated credits card shows 0 and the excess amount.
- The client and user records are unavailable: the system says so and accepts no changes.

## Requirements *(mandatory)*

### Functional Requirements

**Clients and users**

- **FR-001**: The system MUST obtain clients and their users from the existing records, using read-only
  access, and MUST NOT create, change, or delete them.
- **FR-002**: The admin MUST be able to choose any existing client or user to receive a contract,
  including those that have none.

**Screens and navigation**

- **FR-003**: The home screen MUST list all clients, each with its total credits (its cap today), and
  highlight clients that are over-allocated or have contracts about to end. Selecting a client MUST
  open its client screen.
- **FR-004**: The client screen MUST show one card with the client's total credits in force today and one
  card with its unallocated credits. Below them, it MUST list the client's users who have at least one
  contract, each with their current quota, and offer a way to give a first contract to a user who has
  none.
- **FR-005**: Clicking the total credits card MUST open the client contracts screen, which lists all
  client contracts of that client and lets the admin add or edit them.
- **FR-006**: Selecting a user on the client screen MUST open the user contracts screen, which lists all
  contracts of that user and lets the admin add or edit them, or end the user's quota.
- **FR-007**: From any screen, the admin MUST be able to return to the previous level, and totals MUST
  reflect changes just made.

**Contracts, caps, and quotas**

- **FR-008**: The admin MUST be able to add credit contracts and edit their credits and dates. Each
  contract belongs to a client, has a type, a monthly amount of whole credits, a start date, and an
  end date, and is either a client contract (forms the cap) or a user contract (grants a quota to one
  user of that client). Contracts cover whole calendar
  months: they MUST start on the first day of a month and end on the last day of the same or a later
  month. The admin chooses the start and end months.
- **FR-009**: Each contract MUST be of one type: BASE_QUOTA (base contract, usually long-term)
  or ADDON_CREDIT (an additional credit package, usually short-term). Both types apply to client
  contracts and user contracts.
- **FR-010**: The system MUST calculate a client's cap on any day as the sum of the monthly credits of
  all its client contracts in force on that day, regardless of type. A contract is in force from its start
  date through its end date, both included. The cap MUST NOT be entered directly.
- **FR-011**: The system MUST reject a client contract edit that would lower the cap below the sum of
  its users' quotas, and MUST show that minimum when a client contract is edited. The check applies to
  the current month and to every later month in which a user contract of that client starts.
- **FR-012**: Contract lists MUST show the type, monthly credits, start and end dates, and status
  (upcoming, in force, or ended) of each contract.
- **FR-013**: Contract lists MUST visually highlight contracts in force that are about to end: 30 days
  or less before the end date for BASE_QUOTA, and 7 days or less for ADDON_CREDIT. Contracts with 0
  credits are never highlighted. On the home screen, a client is highlighted when one of its client
  contracts is about to end; its user contracts do not count.
- **FR-014**: When a client contract ending leaves the cap below the sum of the quotas, the
  system MUST keep the quotas unchanged and highlight the client as over-allocated, with the excess
  amount. The system MUST NOT adjust quotas automatically.
- **FR-015**: The system MUST store contracts and user quotas so that the agent service can consult
  them, and every accepted change MUST be visible to that service as soon as it is saved.
- **FR-016**: The system MUST NOT block, authorize, or otherwise intervene in the use of agents.
- **FR-017**: The system MUST calculate a user's quota on any day as the sum of the monthly credits of
  all that user's contracts in force on that day. It is valid for all agents, and is 0 when the user
  has no contract in force. The admin changes a quota by adding or editing user contracts.
- **FR-018**: The system MUST calculate a client's unallocated credits as its cap minus the sum of
  its users' quotas.
- **FR-019**: The system MUST accept a new quota only if it is at least the credits the user has
  already spent in the current month and at most the user's current quota plus the client's
  unallocated credits. While the client is over-allocated, the maximum is the user's current quota,
  so quotas can only be lowered. The maximum applies to
  the current month and to every later month in which a user contract of that client starts. The
  minimum based on spending applies only to the current month.
- **FR-020**: The system MUST show the allowed minimum and maximum when a quota is edited, and state
  the violated limit when a change is rejected.
  In later months, the changes of FR-011 and FR-019 are rejected if they leave the quotas above the
  cap, unless they do not increase the excess.
- **FR-021**: A contract's credits MUST be granted in full in each calendar month in which it is in
  force. Unused credits MUST NOT carry over.

**Spending**

- **FR-022**: The system MUST obtain each user's spending in the current month from the existing
  usage database, using read-only queries, and MUST NOT create, change, or delete any usage
  data.
- **FR-023**: The system MUST show, for each user listed on the client screen, the quota, credits spent,
  and credits available (quota minus spent, never below 0), and highlight users who
  have spent their whole quota or more. Users with a quota of
  0 and no spending are not highlighted.
- **FR-024**: The system MUST show when spending was last obtained and let the admin refresh it.
- **FR-025**: The system MUST reject quota reductions, including ending a quota, while current spending
  cannot be obtained.
- **FR-026**: The system MUST list spending that does not match any existing user, and, on the
  client screen, spending by that client's users who have no contract.

**Ending a quota**

- **FR-027**: The admin MUST be able to end a user's quota in one action. The user's total quota then
  becomes the credits already spent in the current month, rounded up to a whole credit and never
  above the previous quota, and remains so until the last day of the month. The difference becomes
  unallocated immediately. If the client is over-allocated, returned credits first
  reduce the excess, and only the remainder becomes unallocated.
- **FR-028**: From the next month on, an ended quota MUST be 0, including any contracts of that user
  that were to start later.
- **FR-029**: Before ending a quota, the system MUST show the credits returned now and from next month,
  and require confirmation. If part of the credits only reduces an excess, both amounts MUST be
  shown.

**Records and access**

- **FR-030**: The system MUST record, for every contract, who created it and when, and who last changed
  it and when, and show this information.
- **FR-031**: The system MUST require sign-in and allow access only to the admin, who can see and
  manage all clients. The admin MUST be able to sign out from any screen.
- **FR-032**: All text shown to the admin, including messages and contract types, MUST be in Brazilian
  Portuguese, with dates as DD/MM/YYYY, months as MM/YYYY, and a dot as the thousands separator.

### Key Entities

- **Client**: a customer company. Comes from existing records and is read-only here. Has any number of
  client contracts, from which its cap is calculated.
- **Credit Contract**: grants monthly credits to a client (forming its cap) or to one user of that
  client (forming the user's quota). Has a type (BASE_QUOTA or ADDON_CREDIT), an amount of credits, a
  start date, an end date, and who created and last changed it, and when.
- **User**: a person at one client who uses agents. Comes from existing records and is read-only here.
  Has any number of user contracts, from which their quota is calculated.
- **Monthly Spending**: the credits a user has spent in a calendar month. Comes from the usage
  database and is read-only here.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: The admin can add a client contract and give a quota to one user in under 2 minutes.
- **SC-002**: The admin can find any user's quota, spending, and available credits in under 15
  seconds.
- **SC-003**: No admin action ever makes the sum of users' quotas exceed the
  client's cap, including under simultaneous changes. Only a contract ending can cause it, and in
  100% of those cases the client is highlighted.
- **SC-004**: 100% of quota changes outside the allowed range are rejected, and 100% of changes
  within it, including both limits, are accepted.
- **SC-005**: Displayed spending matches the usage database for 100% of existing users at the time
  of the last refresh.
- **SC-006**: After 100% of ended quotas, the client's unallocated credits match the rules for the
  current month and for the following month.
- **SC-007**: The cap shown equals the sum of the contracts in force for 100% of clients on any day,
  including the first and last day of each contract.
- **SC-008**: The admin can identify every client with a contract about to end in under 30 seconds, from
  the home screen alone.
- **SC-009**: 100% of accepted contract and quota changes are visible to the agent service as soon as
  the admin sees the confirmation.
- **SC-010**: Each screen loads in under 2 seconds with 50 clients and 1,000 users.

## Assumptions

- A contract's credits are a monthly amount: a contract in force across several months grants its
  full amount in each of them, including ADDON_CREDIT contracts. Unused credits are lost at the
  end of each month for both types.
- Contract prices, documents, approval, and automatic renewal are out of scope.
- Admin is the only role, and more than one person can hold it. Client-side managers and end users do
  not access the application.
- This application only manages contracts and the distribution of credits. Blocking users belongs
  entirely to the agent service, which consults the contracts and the credits used by itself. How it
  does so is out of scope.
- Usage data is written by other systems; this application only queries it.
- Client and user contracts are kept in one existing table, shared with the agent service. It is the
  only business data this application changes. Its structure is documented in the plan.
- The type of a user contract does not tie it to a client contract of the same type.
- A client's contract screen shows only client contracts; user contracts are shown on each user's
  screen.
- Contracts cannot be deleted; a mistake is corrected by editing.
- The usage data identifies the client, the user, the credits spent, and the date of each usage.
- Clients and users are registered and maintained outside this application, which can query them. Each
  user record states the client it belongs to and whether the user is an admin.
- For this spike, a test database with sample clients, users, and usage is created with the project.
- Only the creation and the latest change of each contract are kept; previous values are lost when a
  contract is edited. A full change history is out of scope.
- Months and contract dates follow one time zone for the whole application, that of the business.
- How many credits each usage costs is determined outside this system.
- Payments, invoicing, and converting credits to money are out of scope.
- Running, configuring, or granting access to specific agents is out of scope.
- Expected scale is small: up to 50 clients and 1,000 users in total.
- The technology preferences stated in the Input are to be addressed in the plan.
