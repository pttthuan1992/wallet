-- Generated from backend/models (SQLAlchemy). Keep in sync when models change.
CREATE SEQUENCE IF NOT EXISTS user_id_seq START 100000000000;

CREATE TABLE users (
	id VARCHAR(12) DEFAULT nextval('user_id_seq')::text NOT NULL,
	name VARCHAR,
	PRIMARY KEY (id)
);
CREATE INDEX ix_users_name ON users (name);
CREATE INDEX ix_users_id ON users (id);

CREATE TABLE wallets (
	id SERIAL NOT NULL,
	user_id VARCHAR(12) NOT NULL,
	balance NUMERIC(15, 2) NOT NULL,
	PRIMARY KEY (id),
	FOREIGN KEY(user_id) REFERENCES users (id)
);
CREATE INDEX ix_wallets_user_id ON wallets (user_id);
CREATE INDEX ix_wallets_id ON wallets (id);

CREATE TABLE transfers (
	id SERIAL NOT NULL,
	transfer_id VARCHAR(255) NOT NULL,
	from_wallet_id INTEGER NOT NULL,
	to_wallet_id INTEGER NOT NULL,
	amount NUMERIC(15, 2) NOT NULL,
	status VARCHAR(50),
	created_at TIMESTAMP WITHOUT TIME ZONE,
	PRIMARY KEY (id),
	FOREIGN KEY(from_wallet_id) REFERENCES wallets (id),
	FOREIGN KEY(to_wallet_id) REFERENCES wallets (id)
);
CREATE UNIQUE INDEX ix_transfers_transfer_id ON transfers (transfer_id);
CREATE INDEX ix_transfers_id ON transfers (id);
