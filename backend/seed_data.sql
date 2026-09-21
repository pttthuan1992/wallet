-- Seed: 10 users, 1 wallet each (VND), 50 transfers each for user1/user2/user3,
-- dated randomly between 2026-01-01 and now. Run: psql -d wallet -f backend/seed_data.sql
BEGIN;

TRUNCATE transfers, wallets, users RESTART IDENTITY CASCADE;

INSERT INTO users (name)
SELECT 'user' || i FROM generate_series(1, 10) AS i;

-- Opening balance in VND, deterministic per wallet so the reconcile below is idempotent.
INSERT INTO wallets (user_id, balance)
SELECT id, 40000000 + (id::bigint * 7919 % 61) * 1000000 FROM users;

INSERT INTO transfers (transfer_id, from_wallet_id, to_wallet_id, amount, status, created_at)
SELECT
    gen_random_uuid()::text,
    w.wid,
    t.id,
    round((random() * 490000 + 10000)::numeric, -3),
    (ARRAY['completed','completed','completed','pending','failed'])[floor(random() * 5 + 1)],
    TIMESTAMP '2026-01-01' + random() * (now() - TIMESTAMP '2026-01-01')
FROM generate_series(1, 3) AS w(wid)
CROSS JOIN generate_series(1, 50) AS n
CROSS JOIN LATERAL (SELECT id FROM wallets WHERE id <> w.wid ORDER BY random() LIMIT 1) t;

-- Reconcile: balance = opening + completed money in - completed money out.
-- Safe to run standalone and repeatedly.
UPDATE wallets w SET balance =
    40000000 + (w.user_id::bigint * 7919 % 61) * 1000000
    + COALESCE((SELECT sum(amount) FROM transfers WHERE to_wallet_id = w.id AND status = 'completed'), 0)
    - COALESCE((SELECT sum(amount) FROM transfers WHERE from_wallet_id = w.id AND status = 'completed'), 0);

DO $$ BEGIN
    IF EXISTS (SELECT 1 FROM wallets WHERE balance < 0) THEN
        RAISE EXCEPTION 'seed produced a negative balance';
    END IF;
END $$;

COMMIT;
