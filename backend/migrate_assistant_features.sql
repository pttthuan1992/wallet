BEGIN;

ALTER TABLE transfers ADD COLUMN IF NOT EXISTS note VARCHAR(500) NOT NULL DEFAULT '';
ALTER TABLE transfers ADD COLUMN IF NOT EXISTS category VARCHAR(32) NOT NULL DEFAULT 'Uncategorized';
CREATE INDEX IF NOT EXISTS ix_transfers_from_created ON transfers (from_wallet_id, created_at);
CREATE INDEX IF NOT EXISTS ix_transfers_to_created ON transfers (to_wallet_id, created_at);

COMMIT;
