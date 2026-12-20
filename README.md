# Wallet

## Architecture

![Meteor Wallet architecture](docs/architecture.png)

## Tech Stack

| Layer | Stack |
|---|---|
| Frontend | React, Vite, Ant Design, React Router |
| Backend | Python, FastAPI, Uvicorn |
| Database | PostgreSQL, SQLAlchemy |
| Messaging | RabbitMQ |
| AI assistant | OpenRouter, NVIDIA Nemotron free |
| Local environment | Docker |

## Technologies & Demos

### Load Test & Backpressure

Run 10,000 or 100,000 transfer requests and inspect the results.

[![Load Test & Backpressure](docs/loadtest.jpg)](docs/loadtest.jpg)

### Idempotency

Send the same transfer ID twice and verify that only one record is stored.

[![Idempotency](docs/idemp.jpg)](docs/idemp.jpg)

### Fraud Detection

Trigger a fraud rule, then review the held transfer in Management.

[![Fraud Detection](docs/fraud.jpg)](docs/fraud.jpg)

### AI Assistant

Ask about your wallet balance or prepare a transfer draft.

[![AI Assistant](docs/chatbot2.jpg)](docs/chatbot2.jpg)

### Guardrail

Ask an off-topic question to see how the chatbot responds.

[![Guardrail](docs/guard.jpg)](docs/guard.jpg)

## Run

Set `POSTGRES_PASSWORD` in the git-ignored `.env` file at the repository root. For an existing Docker volume, use the database's current password.

```powershell
docker compose up -d --build
```

Backend details: `backend/README.md`.