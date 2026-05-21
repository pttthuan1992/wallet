# Hephaestus — History

## Project Context

- **Project:** wallet — FastAPI wallet API with fund transfers
- **Stack:** Python, FastAPI, SQLAlchemy (async), PostgreSQL, asyncpg, SQLModel, Pandas, Playwright
- **Owner:** Brady
- **Universe:** Greek Mythology

## Key Files

- `app/main.py` — FastAPI app, all route definitions
- `app/services/base_services.py` — business logic: get_users, create_wallet, transfer_funds, etc.
- `app/models/user_models.py` — User, UserInfo models
- `app/models/wallet_models.py` — WalletCreate, WalletInfo, TransferRequest, TransferResult
- `app/repository/database.py` — async DB session (get_db dependency)

## Learnings

- Removed the custom asyncpg `numeric` codec from `app/repository/database.py` because SQLAlchemy's `postgresql+asyncpg` dialect already handles `NUMERIC` values correctly.
- Switched wallet balances and transfer amounts to `Decimal` in `app/models/wallet_models.py` and `app/services/base_services.py` to preserve money precision.
