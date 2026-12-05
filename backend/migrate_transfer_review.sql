BEGIN;

ALTER TABLE transfers ADD COLUMN IF NOT EXISTS review_reason VARCHAR(255);
CREATE TABLE IF NOT EXISTS transfer_attempts (
    id SERIAL PRIMARY KEY,
    from_wallet_id INTEGER NOT NULL,
    created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_transfer_attempts_wallet_time
    ON transfer_attempts (from_wallet_id, created_at);

COMMIT;
