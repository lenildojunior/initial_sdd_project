CREATE TABLE clientes (
    id           INTEGER PRIMARY KEY,
    nome_cliente TEXT NOT NULL UNIQUE
);

CREATE TABLE usuarios (
    id         INTEGER PRIMARY KEY,
    company_id INTEGER REFERENCES clientes (id),
    login      TEXT NOT NULL UNIQUE,
    name       TEXT NOT NULL,
    password   TEXT NOT NULL,
    is_admin   INTEGER NOT NULL DEFAULT 0 CHECK (is_admin IN (0, 1)),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CHECK (is_admin = 1 OR company_id IS NOT NULL)
);

-- user_id is null for a client contract (cap) and filled in for a user contract (quota).
CREATE TABLE credit_contracts (
    id         INTEGER PRIMARY KEY,
    company_id INTEGER NOT NULL REFERENCES clientes (id),
    user_id    INTEGER REFERENCES usuarios (id),
    type       TEXT NOT NULL CHECK (type IN ('BASE_QUOTA', 'ADDON_CREDIT')),
    credits    INTEGER NOT NULL CHECK (typeof(credits) = 'integer'),
    start_date TEXT NOT NULL CHECK (start_date IS date(start_date, 'start of month')),
    end_date   TEXT NOT NULL
        CHECK (end_date IS date(end_date, 'start of month', '+1 month', '-1 day')),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    created_by INTEGER NOT NULL REFERENCES usuarios (id),
    updated_at TEXT,
    updated_by INTEGER REFERENCES usuarios (id),
    CHECK (credits >= CASE WHEN user_id IS NULL THEN 1 ELSE 0 END),
    CHECK (end_date >= start_date)
);

-- Written by the agent service. user_id may not match a known user, so it has no foreign key.
CREATE TABLE credits_usage (
    id           INTEGER PRIMARY KEY,
    company_id   INTEGER NOT NULL,
    user_id      INTEGER NOT NULL,
    spent_credit REAL NOT NULL CHECK (spent_credit >= 0),
    created_at   TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
