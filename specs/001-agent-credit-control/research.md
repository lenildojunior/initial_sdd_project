# Research: Agent Credit Control

The design uses established features of Python, SQLite, and Streamlit. Open questions were answered
by the owner on 2026-12-17.

## R1. Interface and backend in one process

- **Decision**: Streamlit calls the Python backend package directly.
- **Rationale**: there is one interface and few admins. The agent service reads the database, so
  nothing needs an HTTP API.
- **Alternatives considered**: FastAPI backend plus Streamlit: a second process and dependency with
  no requirement behind it.

## R2. Link between users and clients

- **Decision**: add `company_id` to `usuarios`. It is empty only for admins.
- **Rationale**: chosen by the owner. The columns first provided had no link, so the app could not
  tell which users may receive a given client's credits.
- **Alternatives considered**: inferring the link from the first contract (risk of choosing a user of
  the wrong client); a link table (the spec allows only one client per user).

## R3. Monthly spending

- **Decision**: extend the query provided by the owner with a date range on `created_at`:

  ```sql
  SELECT COALESCE(SUM(spent_credit), 0) AS total_credits_usage
  FROM credits_usage
  WHERE user_id = ? AND company_id = ?
    AND created_at >= ? AND created_at < ?
  ```

  The client screen uses the same filter grouped by `user_id`, to avoid one query per user.
- **Rationale**: without dates the sum covers all history and spending would never reset. Bound
  parameters (`?`) replace `{1}` and `{2}` to prevent SQL injection.
- **Alternatives considered**: comparing formatted months in SQL: ignores the time zone at month
  boundaries.

## R4. Time zone

- **Decision**: timestamps are stored in UTC as `YYYY-MM-DD HH:MM:SS` (the format of SQLite's
  `CURRENT_TIMESTAMP`). Contract dates are plain `YYYY-MM-DD`. "Today" and month limits are
  calculated in `America/Sao_Paulo` and converted to UTC for the query.
- **Rationale**: usage late on the last day of a month is counted in the right month.
- **Alternatives considered**: storing local time: depends on every writer's machine settings.

## R5. Keeping limits under simultaneous changes

- **Decision**: every write runs in a `BEGIN IMMEDIATE` transaction that re-reads the contracts,
  checks the limits, and only then saves. Reads use a read-only connection. Connections wait up to 5
  seconds for a lock.
- **Rationale**: SQLite allows one writer at a time, so the second of two conflicting changes sees
  the first and is rejected if it no longer fits.
- **Alternatives considered**: checking only in the screen: two admins could exceed the cap.

## R6. Passwords and session

- **Decision**: `hashlib.scrypt` with a random salt per password, stored as
  `scrypt$n$r$p$salt$hash` (salt and hash in hexadecimal; n=16384, r=8, p=1) and compared with
  `hmac.compare_digest`. The signed-in admin is kept in Streamlit's session state.
- **Rationale**: chosen by the owner; no new dependency. Reloading the browser page requires signing
  in again, which is acceptable for a spike.
- **Alternatives considered**: bcrypt (extra dependency); plain text (exposes every password).

## R7. Navigation

- **Decision**: the current screen and the selected client and user are kept in session state, and
  `app.py` draws the matching view after checking sign-in. The total credits card is a bordered
  container whose button opens the contracts.
- **Rationale**: one sign-in check protects every screen. Streamlit has no clickable card, so a button
  inside the card does that job.
- **Alternatives considered**: Streamlit multipage files: need a check on each page and expose
  screens that make no sense without a selected client. Custom component: extra code for appearance
  only.

## R8. Up-to-date figures

- **Decision**: no caching. Each interaction reads the database again and shows the reading time;
  the refresh button simply triggers a new reading.
- **Rationale**: the data is small and local, and stale limits would mislead the admin.
- **Alternatives considered**: Streamlit's cache: needs invalidation rules.

## R9. Automated tests

- **Decision**: test limits, contract dates, ending a quota, and simultaneous changes. Do not
  automate screen tests.
- **Rationale**: the constitution leaves testing to each plan. These rules have exact limits where
  mistakes are easy and hard to notice by eye.
- **Alternatives considered**: no tests (SC-003 and SC-004 would be hard to verify); pytest (extra
  dependency for a small suite).

## R10. Test database

- **Decision**: `scripts/init_db.py` creates all tables and sample data with dates relative to today,
  and prints a randomly generated admin password once. It refuses to replace an existing file unless
  `--reset` is given.
- **Rationale**: chosen by the owner, as no database exists yet. A random password avoids a known
  default.
- **Alternatives considered**: a fixed admin password: tends to survive into real use.
