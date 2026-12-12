# Wallet

## Architecture

![Meteor Wallet architecture](docs/architecture.png)

- **Frontend**: wallet, transfer, management and Technologies demo pages, plus the chat assistant.
- **Backend**: transfer rules, idempotency, fraud detection and assistant tools. Transfers and reads go straight to PostgreSQL.
- **PostgreSQL**: stores users, wallets and transfers.
- **RabbitMQ**: user and wallet changes are published, then written by one consumer running inside the backend. Failed messages are parked in dead-letter queues without automatic retry.
- **AI assistant**: receives only prompts typed by the user. Wallet data stays in the backend, and category suggestions send only text the user approves.

## Run

Set `POSTGRES_PASSWORD` in the git-ignored `.env` file at the repository root. For an existing Docker volume, use the database's current password.

```powershell
docker compose up -d --build
```

Backend details: `backend/README.md`.