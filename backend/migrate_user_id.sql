-- Migrate users.id: integer -> 12-digit numeric string backed by a bigint sequence.
-- The sequence (bigserial-style) guarantees uniqueness; stored as text to keep a
-- 12-digit string id. Run once: psql -d wallet -f backend/migrate_user_id.sql
BEGIN;

CREATE SEQUENCE IF NOT EXISTS user_id_seq START 100000000000;

-- 1. Renumber existing users from the sequence (100000000000, ...).
ALTER TABLE users ADD COLUMN new_id varchar(12);
UPDATE users SET new_id = nextval('user_id_seq')::text;

-- 2. Carry the new id onto the wallets FK.
ALTER TABLE wallets ADD COLUMN new_user_id varchar(12);
UPDATE wallets w SET new_user_id = u.new_id FROM users u WHERE w.user_id = u.id;

-- 3. Drop old FK + PK by their actual names (whatever they are).
DO $$
DECLARE cname text;
BEGIN
  SELECT conname INTO cname FROM pg_constraint
   WHERE conrelid = 'wallets'::regclass AND contype = 'f' AND confrelid = 'users'::regclass;
  IF cname IS NOT NULL THEN EXECUTE format('ALTER TABLE wallets DROP CONSTRAINT %I', cname); END IF;

  SELECT conname INTO cname FROM pg_constraint
   WHERE conrelid = 'users'::regclass AND contype = 'p';
  IF cname IS NOT NULL THEN EXECUTE format('ALTER TABLE users DROP CONSTRAINT %I', cname); END IF;
END $$;

-- 4. Swap columns.
ALTER TABLE users DROP COLUMN id;
ALTER TABLE users RENAME COLUMN new_id TO id;
ALTER TABLE users ALTER COLUMN id SET NOT NULL;
ALTER TABLE users ADD PRIMARY KEY (id);
ALTER TABLE users ALTER COLUMN id SET DEFAULT nextval('user_id_seq')::text;
ALTER SEQUENCE user_id_seq OWNED BY users.id;

ALTER TABLE wallets DROP COLUMN user_id;
ALTER TABLE wallets RENAME COLUMN new_user_id TO user_id;
ALTER TABLE wallets ALTER COLUMN user_id SET NOT NULL;
ALTER TABLE wallets ADD CONSTRAINT wallets_user_id_fkey FOREIGN KEY (user_id) REFERENCES users(id);
CREATE INDEX IF NOT EXISTS ix_wallets_user_id ON wallets (user_id);

COMMIT;