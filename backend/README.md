# Install dependencies


# Start wallet
uvicorn main:app --reload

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
