# Data Model: Agent Credit Control

One SQLite file. Table names `clientes` and `credit_contracts` were chosen here, since the owner
provided only their columns.

## Tables

### `clientes` (read-only for the app)

| Column | Type | Rules |
|--------|------|-------|
| id | INTEGER | primary key |
| nome_cliente | TEXT | required, unique |

### `usuarios` (read-only for the app)

| Column | Type | Rules |
|--------|------|-------|
| id | INTEGER | primary key |
| company_id | INTEGER | references `clientes.id`; required unless `is_admin` = 1 |
| login | TEXT | required, unique |
| name | TEXT | required |
| password | TEXT | required, scrypt format (research.md R6) |
| is_admin | INTEGER | 0 or 1, default 0 |
| created_at | TEXT | UTC timestamp |

Only users with `is_admin` = 1 can sign in. Users with a `company_id` can receive user contracts.

### `credit_contracts` (the only table the app writes)

| Column | Type | Rules |
|--------|------|-------|
| id | INTEGER | primary key |
| company_id | INTEGER | required, references `clientes.id` |
| user_id | INTEGER | references `usuarios.id`; null for a client contract |
| type | TEXT | `BASE_QUOTA` or `ADDON_CREDIT` |
| credits | INTEGER | >= 1 for client contracts, >= 0 for user contracts |
| start_date | TEXT | `YYYY-MM-DD`, first day of a month |
| end_date | TEXT | `YYYY-MM-DD`, last day of a month, >= `start_date` |
| created_at | TEXT | UTC timestamp |
| created_by | INTEGER | required, references `usuarios.id` |
| updated_at | TEXT | null until the first edit |
| updated_by | INTEGER | null until the first edit, references `usuarios.id` |

- A user contract's `company_id` must equal the user's `company_id`.
- After creation only `credits`, `start_date`, and `end_date` can change. Rows are never deleted.

### `credits_usage` (read-only for the app, written by the agent service)

| Column | Type | Rules |
|--------|------|-------|
| id | INTEGER | primary key |
| company_id | INTEGER | required |
| user_id | INTEGER | required; may not match a known user |
| spent_credit | REAL | >= 0, may be fractional |
| created_at | TEXT | UTC timestamp of the usage |

## Calculated values (never stored)

For a day `d`, a contract is in force when `start_date <= d <= end_date`. Contracts cover whole months,
so these values only change at the start of a month or when an admin saves a change.

| Value | Calculation |
|-------|-------------|
| cap(client, d) | sum of `credits` of its client contracts in force on `d` |
| quota(user, d) | sum of `credits` of the user's contracts in force on `d` |
| allocated(client, d) | sum of `credits` of all its user contracts in force on `d` |
| unallocated(client) | max(0, cap - allocated), today |
| excess(client) | max(0, allocated - cap), today; above 0 means over-allocated |
| spent(user) | sum of `spent_credit` in the current month |
| available(user) | max(0, quota - spent), today |

**Contract status**: `upcoming` (starts after today), `in force`, or `ended` (ended before today).

**About to end**: in force, with more than 0 credits, and `end_date - today` <= 30 days for
`BASE_QUOTA`, or <= 7 days for `ADDON_CREDIT`. The home screen considers only client contracts.

**Highlighted user**: spent >= quota, except when both are 0.

## Rules for saving

"Before" and "after" compare the same month without and with the change. All checks run inside the
write transaction.

**Months checked**: the current month, plus every later month in which a user contract of the client
starts, considering the contracts both before and after the change. No other month needs a check,
because allocation can only grow when a user contract starts.

### Client contract (FR-011)

- For each month checked, accept if cap after >= allocated, or if the excess after is not greater than
  the excess before.
- The form shows the minimum cap for the current month: allocated(today). A rejection caused by a
  later month states that month and its minimum.

### User contract (FR-019, FR-020, FR-025)

1. **Current month**, only if the change alters quota(today):
   - Maximum: quota before + unallocated. When over-allocated, unallocated is 0, so quotas can only be
     lowered.
   - Minimum: spent, rounded up to a whole credit.
   - Spending cannot be read: reject reductions; check only the maximum for increases.
2. **Later months checked**: accept if allocated after <= cap, or if allocated after is not greater than
   allocated before. There is no minimum.

The form shows limits for the user's total quota in the current month. When the user has several
contracts in force, it also shows the matching range for the contract being edited. A rejection caused
by a later month states that month and its maximum.

### Ending a quota (FR-027 to FR-029)

Requires current spending. In one transaction:

1. `target` = min(quota today, spent rounded up).
2. Go through the user's contracts in force by `id`, keeping in each as many credits as fit until
   `target` is reached and 0 in the rest. Set `end_date` of all of them to the last day of the month.
3. Set `credits` to 0 in the user's upcoming contracts.
4. Fill in `updated_at` and `updated_by` in every changed row.

The confirmation shows `quota - target` as returned now and `quota` as returned from next month. For
the amount returned now, when the client has an excess, it shows separately min(returned, excess),
which reduces the excess, and the remainder, which becomes unallocated.
