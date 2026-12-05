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
rate limiting/backpressure
monitoring
Circruit break
fraud detection

# applies
idempotency

# Chat

Set `OPENROUTER_API_KEY` and `OPENROUTER_MODEL` in the backend process environment.
Never commit API keys. Revoke the previously exposed OpenRouter key.

# Local admin demo wallet chat

From `backend` in PowerShell:

```powershell
$env:ADMIN_DEMO_MODE = "true"
.\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --no-proxy-headers --reload
```

Open the frontend using `localhost` or `127.0.0.1`. Each user selection creates
a random wallet-scoped token held only in browser memory. The backend stores its
hash for 15 minutes; switching users revokes the previous token. Reselecting the
same user or clicking Renew selection issues a fresh token.

Use one chat input for questions such as "What is my balance?", "Summarize my
transfers", or general questions. Nemotron chooses an approved read-only tool.
The backend reads the selected wallet and returns results directly to the UI;
it never sends database results or the selection token to the external model.
Summaries cover all completed transfers, not a date range. Follow-up requests
send neutral placeholders instead of prior wallet results. Typed questions do
go to the external model: do not type personal or financial details into chat.
OpenRouter configuration is required for both wallet and general questions.

This is not authentication: any local operator can select any user. The existing
management and transfer APIs are still unauthenticated. Do not expose this app
publicly or put it behind a proxy or tunnel. Use one backend worker: tokens are
process-local and restarting the server invalidates them. Real authentication,
authorization across all APIs, and shared session storage are needed before
deployment. Demo mode is disabled unless `ADMIN_DEMO_MODE=true`.

# Technologies and suspicious-transfer review

For an existing database, back it up and apply the new schema before starting
this version of the backend. From `backend`:

```powershell
psql -U postgres -d wallet -f migrate_transfer_review.sql
```

Fresh Docker databases receive the schema from `db-init/01_schema.sql`; Docker
does not rerun initialization scripts for an existing volume.

The load test sends real transfers, can overload the service, and can create
large numbers of pending reviews. Its worker limit is client-side throttling,
not server-side backpressure. Failed requests may have been committed.

Transfers of at least 1,000,000,000 VND, or the fifth attributable outgoing
attempt in 60 seconds, are held for review. Failed validation and retries count
when a usable source-wallet ID can be extracted; malformed JSON or requests
without one cannot be attributed. The attempt ledger grows without automatic
retention. Pending transfers do not reserve funds; approval rechecks balances.
Rules are illustrative, not fraud verdicts.

Review endpoints, like the existing transfer APIs, are unauthenticated.
Anyone with access can approve or reject pending transfers. Keep this demo
private; real authentication and authorization are required before deployment.
The existing idempotency implementation does not reject a reused ID with
different transfer details.
