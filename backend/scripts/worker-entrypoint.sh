#!/usr/bin/env bash
# =============================================================================
# Worker entrypoint: wait for DB, pre-warm OCR (if enabled), then start RQ.
# =============================================================================
set -euo pipefail

python -c "
import os, socket, sys, time
host = os.environ.get('DOCAI_POSTGRES_HOST', 'postgres')
port = int(os.environ.get('DOCAI_POSTGRES_PORT', '5432'))
for i in range(60):
    try:
        with socket.create_connection((host, port), timeout=2):
            print(f'[worker-entrypoint] postgres reachable at {host}:{port}')
            break
    except OSError:
        time.sleep(2)
else:
    print('[worker-entrypoint] postgres not reachable after 120s', file=sys.stderr)
    sys.exit(1)
"

# Optional OCR pre-warm (loads Surya + GOT-OCR2 once at boot).
if [ "${DOCAI_OCR_PREWARM:-false}" = "true" ]; then
  echo "[worker-entrypoint] pre-warming OCR models ..."
  python -m app.infrastructure.ocr.prewarm || echo "[worker-entrypoint] prewarm failed (continuing)"
fi

exec "$@"
