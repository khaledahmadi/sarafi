# Free deployment: Vercel + Neon

Everything runs on free tiers:

| Part | Host |
|------|------|
| Frontend (TanStack Start) | Vercel project #1, root = repo root |
| Backend (FastAPI) | Vercel project #2, root = `backend/` (Python functions) |
| Database | Neon Postgres (free) |
| Uploaded images | Vercel Blob (free) |

The browser only talks to the frontend domain; `src/routes/api/$.ts` proxies `/api/*` to the
backend, so auth cookies stay first-party.

## 1. Database (Neon)

1. Create a project at https://neon.tech (or Vercel → Storage → Neon, which creates the same thing).
2. Copy two connection strings:
   - **Pooled** (host contains `-pooler`) → used by the backend at runtime.
   - **Direct** (no `-pooler`) → used for migrations.
   Both should end with `?sslmode=require`.

## 2. Migrate + seed (from your machine)

Functions have no startup hook, so `start.sh` doesn't run on Vercel. Run this once now, and again
whenever you add an Alembic migration:

```bash
cd backend
DATABASE_URL="<neon DIRECT url>" .venv/bin/alembic upgrade head
DATABASE_URL="<neon DIRECT url>" SEED_ADMIN_PASSWORD="<strong password>" .venv/bin/python -m app.services.seed
```

## 3. Backend project on Vercel

1. Vercel → Add New → Project → import this repo.
2. **Root Directory:** `backend`. Framework preset: FastAPI (auto-detected via `backend/index.py`).
3. Storage → Create **Blob** store → connect it to this project (adds `BLOB_READ_WRITE_TOKEN`).
4. Environment variables:

   ```
   DATABASE_URL=<neon POOLED url>
   SECRET_KEY=<openssl rand -hex 32>
   ENVIRONMENT=production
   DEBUG=false
   FRONTEND_URL=https://<frontend>.vercel.app
   BACKEND_CORS_ORIGINS=https://<frontend>.vercel.app
   COOKIE_SECURE=true
   COOKIE_SAMESITE=lax
   ```

5. Deploy, then open `https://<backend>.vercel.app/api/health` → `{"status":"ok",...}`.

## 4. Frontend project on Vercel

Use your existing frontend project (Root Directory = repo root) and set:

```
API_URL=https://<backend>.vercel.app
VITE_API_URL=same-origin
```

Redeploy so the new value is used.

## How it differs from Docker / Railway

- **Rate sync:** the 30 s background loop can't run on serverless. On Vercel (`RATE_SYNC_MODE=auto`
  → `on_demand`) `GET /api/v1/rates` refreshes from sarafi.af when the data is older than
  `RATE_SYNC_INTERVAL_SECONDS` (capped at `RATE_SYNC_ON_DEMAND_TIMEOUT_SECONDS`, falls back to
  cached rows on failure).
- **Images:** stored in Vercel Blob (public `https://…blob.vercel-storage.com/editor/…` URLs).
  Images uploaded to the old Railway disk are not migrated — re-upload them.
- **DB connections:** `NullPool` on Vercel; Neon's pooler handles connection reuse.
- Docker Compose and the Dockerfile still work unchanged for local dev or another host.

## Free-tier limits to keep in mind

- Neon free databases suspend when idle; the first query after a pause adds ~1 s.
- Vercel Hobby is for non-commercial use; check current limits on vercel.com/pricing.
