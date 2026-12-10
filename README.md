# Wallet

## Architecture

```mermaid
flowchart LR
  U[Browser] --> FE["Frontend<br/>React + Vite :4173"]
  FE -->|REST| BE["Backend<br/>FastAPI :8000"]
  BE --> R["Routers<br/>users, wallets, transfers,<br/>chat, demo_wallet_chat"]
  R --> S[Services] --> RP[Repository] --> DB[("PostgreSQL :5432")]
  S -->|publish| MQ[["RabbitMQ :5672<br/>user_events, wallet_events"]]
  MQ -->|consume| C[Consumer in backend] --> S
  S -->|prompt only, no DB data| LLM[OpenRouter LLM]
```

## Run

```powershell
docker compose up -d --build
```

Backend details: `backend/README.md`.