# Install dependencies


# Start wallet
uvicorn main:app --reload
docker compose up -d --build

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

Fresh Docker databases get the schema from `db-init/01_schema.sql`.

# Tests

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s unittest -p "test_*.py"
```

Frontend check (from `frontend`): `node src\utils\assistant.check.js`