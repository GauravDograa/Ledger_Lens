#!/usr/bin/env bash
# =============================================================================
# App entrypoint: wait for DB, run migrations, launch uvicorn.
# =============================================================================
set -euo pipefail

python -c "
import os, socket, sys, time
host = os.environ.get('DOCAI_POSTGRES_HOST', 'postgres')
port = int(os.environ.get('DOCAI_POSTGRES_PORT', '5432'))
for i in range(60):
    try:
        with socket.create_connection((host, port), timeout=2):
            print(f'[entrypoint] postgres reachable at {host}:{port}')
            break
    except OSError:
        time.sleep(2)
else:
    print('[entrypoint] postgres not reachable after 120s', file=sys.stderr)
    sys.exit(1)
"

# Apply migrations
alembic upgrade head

# Launch
exec "$@"
