# Install dependencies


# Start the backend locally

From the repository root, set `POSTGRES_PASSWORD` in the git-ignored `.env` file
and start the Docker dependencies:

```powershell
docker compose up -d db rabbitmq
```

Select **Debug uvicorn** in VS Code and press F5. The local backend uses
`127.0.0.1:5433`; the Compose backend uses `db:5432`. An explicit `DATABASE_URL`
overrides these defaults.

# Set environment if needed
[Environment]::SetEnvironmentVariable('Path', $env:Path + ';C:\Program Files\PostgreSQL\17\bin', 'User')

# Login DB
psql -U postgres

# Execute sql
psql -U postgres -d wallet -f migrate_user_id.sql

# Ideas
workers
load balancer
rate limiting
monitoring
Circruit break
fraud detection

# applies
idempotency
backpressure: `POST /transfer` returns 503 + `Retry-After` when `TRANSFER_MAX_IN_FLIGHT` (default 50, per process) transfers are already running

# Transfer benchmark

Fraud checks are always on. For load tests, turn off the **Fraud detection**
switch on the Load Test page: those requests send `X-Skip-Fraud: 1`, which the
backend honours only from a loopback client (`127.0.0.1`/`::1`) with a local
database, otherwise it returns 403. Balance checks, row locks and idempotency
still apply, and the load test changes balances in the local `wallet` test
database; use test data only.

Compare `completed/s`, p95 latency, and the count of HTTP 503 responses at client
concurrency 5, 10, 20 and 50, restoring the same starting data before each run.
The benchmark also reports the elapsed database path and wallet-lock query;
the latter includes query time as well as any lock wait. Only try raising
`TRANSFER_MAX_IN_FLIGHT` if the current limit is reached and the database has
headroom. Keep a higher limit only if completed throughput improves without
an unacceptable increase in p95 latency.

# Multiple workers

The Docker backend already runs 3 workers (`backend\Dockerfile`). Locally, from
`backend`:

```powershell
uvicorn main:app --workers 3
```

- No `--reload` with `--workers`; restart after code changes.
- Each worker has its own connection pool (SQLAlchemy default: 15 max), so keep
  `workers x 15` below PostgreSQL `max_connections` (100).
- `TRANSFER_MAX_IN_FLIGHT` and the RabbitMQ consumer are per worker: the 503
  limit becomes `workers x 50`, and user/wallet events may be processed out of order.
- Add workers only when the Uvicorn process is CPU-bound; if PostgreSQL is the
  bottleneck, more workers just add waiting requests.
- Keep one worker for benchmarks and the admin demo wallet chat.

# Chat

Set `OPENROUTER_API_KEY` and `OPENROUTER_MODEL` in the backend process environment.
Never commit API keys. Revoke the previously exposed OpenRouter key.

```powershell
$env:ADMIN_DEMO_MODE = "true"
.\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --no-proxy-headers --reload
```

Demo only: no real authentication. Run locally with one worker; never expose publicly.

# Migrations (existing DB, back up first)

```powershell
psql -U postgres -d wallet -v ON_ERROR_STOP=1 -f migrate_transfer_review.sql
psql -U postgres -d wallet -v ON_ERROR_STOP=1 -f migrate_assistant_features.sql
```

For Docker PostgreSQL, run the migrations from the repository root instead:

```powershell
Get-Content -Raw .\backend\migrate_transfer_review.sql | docker compose exec -T db psql -U postgres -d wallet -v ON_ERROR_STOP=1
Get-Content -Raw .\backend\migrate_assistant_features.sql | docker compose exec -T db psql -U postgres -d wallet -v ON_ERROR_STOP=1
```

Fresh Docker databases get the schema from `db-init/01_schema.sql`.

# Tests

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s unittest -p "test_*.py"
```

Frontend check (from `frontend`): `node src\utils\assistant.check.js`