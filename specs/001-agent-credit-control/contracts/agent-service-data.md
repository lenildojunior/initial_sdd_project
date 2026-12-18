# Contract: Data Shared with the Agent Service

The agent service reads the same SQLite file and decides by itself whether to allow usage. Columns are
described in [data-model.md](../data-model.md).

## Responsibilities

| Table | This application | Agent service |
|-------|------------------|---------------|
| `credit_contracts` | creates and edits | reads only |
| `credits_usage` | reads only | writes |
| `clientes`, `usuarios` | reads only | reads only |

## What the agent service can rely on

- Changes are visible as soon as the app confirms them to the admin.
- A contract is valid from `start_date` through `end_date`, both included, by the date in
  `America/Sao_Paulo`.
- `start_date` is always the first day of a month and `end_date` the last day of a month.
- Client contracts have `user_id` null; user contracts have it filled in.
- Several contracts can be in force at once and must be summed.
- A user contract with 0 credits grants nothing.
- Quotas can exceed the client's cap after a contract ends. The app does not correct this by itself.

Quota of a user, with `:today` as `YYYY-MM-DD`:

```sql
SELECT COALESCE(SUM(credits), 0)
FROM credit_contracts
WHERE company_id = :company_id AND user_id = :user_id
  AND :today BETWEEN start_date AND end_date
```

Cap of a client: the same query with `user_id IS NULL`.

## What this application relies on

- Each usage adds a `credits_usage` row with `company_id`, `user_id`, `spent_credit` in credits, and
  `created_at` in UTC as `YYYY-MM-DD HH:MM:SS`.
- The service keeps write transactions short, so that neither side waits more than 5 seconds.
