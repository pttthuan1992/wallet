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

| Demo | What to try | Screenshot |
|---|---|---|
| Load Test & Backpressure | Perform 10,000 or 100,000 requests to see the system measurement. | [![Load Test & Backpressure](docs/loadtest.jpg)](docs/loadtest.jpg) |
| Idempotency | Send the same transfer ID twice and verify that only one record is stored. | [![Idempotency](docs/idemp.jpg)](docs/idemp.jpg) |
| Fraud Detection | Trigger a fraud rule, then review the held transfer in Management. | [![Fraud Detection](docs/fraud.jpg)](docs/fraud.jpg) |
| AI Assistant | Ask the chat bot about your current balance or prepare a transfer . | [![AI Assistant](docs/chatbot2.jpg)](docs/chatbot2.jpg) |
| Guardrail | Ask the unrelevant questions to trigger guardrails. | [![Guardrail](docs/guard.jpg)](docs/guard.jpg) |
## Run

Set `POSTGRES_PASSWORD` in the git-ignored `.env` file at the repository root. For an existing Docker volume, use the database's current password.

```powershell
docker compose up -d --build
```

Backend details: `backend/README.md`.