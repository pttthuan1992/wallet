# Zeus — History

## Project Context

- **Project:** wallet — FastAPI wallet API with fund transfers
- **Stack:** Python, FastAPI, SQLAlchemy (async), PostgreSQL, asyncpg, SQLModel, Pandas, Playwright
- **Owner:** Brady
- **Universe:** Greek Mythology

## Key Files

- `app/main.py` — FastAPI app entry point, all routes
- `app/services/base_services.py` — business logic layer
- `app/models/` — SQLModel/SQLAlchemy models
- `app/repository/` — database access layer

## Learnings

- The `Unknown PG numeric type` failure is not caused by `Wallet.balance = Numeric(12, 2, asdecimal=False)` itself; the real risk is custom asyncpg numeric codec registration in `app/repository/database.py`, which should be removed so SQLAlchemy's asyncpg dialect can handle PostgreSQL `NUMERIC` natively.
