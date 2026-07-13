# Deployment And Security Checklist

## Local Production-Like Run

```bash
cp .env.example .env
docker compose up -d --build
docker compose exec app alembic upgrade head
docker compose exec app python -m scripts.make_samples
```

Open:

- Frontend: `http://localhost:3000`
- API: `http://localhost:8000/api/v1`
- MinIO console: `http://localhost:9001`
- Qdrant: `http://localhost:6333`

## Required Secret Changes

Change these before any non-local deployment:

- `DOCAI_ADMIN_PASSWORD`
- `DOCAI_AUTH_SECRET`
- `DOCAI_POSTGRES_PASSWORD`
- `DOCAI_MINIO_SECRET_KEY`

## Security Notes

Current auth is intentionally lightweight for a portfolio/demo environment:

- HMAC-signed bearer token.
- Demo admin user from environment variables.
- Frontend role gating is cosmetic.

Production hardening:

- Replace demo auth with OAuth/OIDC or signed JWTs from a managed identity provider.
- Enforce roles in backend dependencies, not only frontend navigation.
- Store secrets in a managed secret store.
- Add audit logs for login, upload, review submission, export, and admin access.
- Add rate limits on login and upload endpoints.
- Restrict CORS to the deployed frontend origin.
- Scan uploaded PDFs and cap file size/page count.

## Deployment Options

Practical paths:

- Docker Compose on a VM for a self-contained demo.
- Frontend on Vercel plus backend/services on a VM or managed containers.
- Full container deployment on ECS, Cloud Run, Azure Container Apps, or Kubernetes.

The first production split should keep Postgres, Redis, and object storage as managed services while the API and worker run as containers.
