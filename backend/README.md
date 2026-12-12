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

# Chat

Set `OPENROUTER_API_KEY` and `OPENROUTER_MODEL` in the backend process environment.
Never commit API keys. Revoke the previously exposed OpenRouter key.

# Local admin demo wallet chat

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