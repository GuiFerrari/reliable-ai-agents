-- Domain schema (synthetic data only). Amounts are integers in minor currency units.
-- The ledger deliberately has NO uniqueness on purchase_id: only requests that send an
-- idempotency key are deduplicated, exactly like a real PSP (see ADR 0001, ADR 0004).

CREATE TABLE IF NOT EXISTS customers (
    id   text PRIMARY KEY,
    name text NOT NULL
);

CREATE TABLE IF NOT EXISTS purchases (
    id           text PRIMARY KEY,
    customer_id  text NOT NULL REFERENCES customers (id),
    amount_minor integer NOT NULL CHECK (amount_minor > 0),
    currency     text NOT NULL,
    status       text NOT NULL CHECK (status IN ('completed', 'pending', 'cancelled', 'refunded')),
    eligible     boolean NOT NULL,
    purchased_at timestamptz NOT NULL
);

CREATE TABLE IF NOT EXISTS ledger_entries (
    id              bigserial PRIMARY KEY,
    kind            text NOT NULL CHECK (kind = 'refund'),
    purchase_id     text NOT NULL REFERENCES purchases (id),
    customer_id     text NOT NULL REFERENCES customers (id),
    amount_minor    integer NOT NULL CHECK (amount_minor > 0),
    idempotency_key text,
    created_at      timestamptz NOT NULL
);

CREATE UNIQUE INDEX IF NOT EXISTS ledger_entries_idempotency_key_uq
    ON ledger_entries (idempotency_key)
    WHERE idempotency_key IS NOT NULL;
