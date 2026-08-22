# Deployment Guide — Chatbot Akademik ITB

## How Deployment Works

Deployment is automated. Pushing to `main` runs
[`.github/workflows/cd.yml`](../.github/workflows/cd.yml):

```
git push origin main
   │
   ├─ test ─────────── calls ci.yml (backend pytest + frontend lint/build)
   │
   ├─ build-and-push ─ builds backend / ai-engine / frontend in parallel
   │                   pushes each to GHCR as :latest and :sha-<commit>
   │
   └─ deploy ───────── scp docker-compose.prod.yml to the server
                       writes .env with IMAGE_TAG=sha-<commit>
                       docker compose pull && up -d --wait
                       smoke-checks backend and frontend, prunes old images
```

Two properties follow from this and are worth stating explicitly:

- **The server holds no application source.** The deploy directory contains
  only `docker-compose.prod.yml`, `backend.env`, `ai-engine.env`, and a
  generated `.env`. Nothing is built on the server, and there is no git clone
  to fall out of sync with the running images.
- **Releases are immutable.** Deploys pin `IMAGE_TAG` to `sha-<commit>` rather
  than `latest`, so a rollback is a one-line change and a redeploy of the same
  commit is byte-identical.

Database migrations run inside the backend container's entrypoint
([`backend/entrypoint.sh`](../backend/entrypoint.sh)), so the schema always
matches the image that is actually running.

---

## Server Prerequisites

| Requirement | Minimum | Recommended |
|-----------|---------|-------------|
| OS | Debian 12 / Ubuntu 22.04 LTS | Ubuntu 22.04 LTS |
| RAM | 4 GB | 8 GB |
| Disk | 20 GB free | 50 GB free |
| Docker Engine | >= 24.x | Latest |
| Docker Compose Plugin | >= 2.x | Latest |
| Open firewall ports | 80 | 80, 443 (HTTPS) |
| GPU | none — the AI engine ships a CPU-only PyTorch build | — |

> Ports 8000 (backend), 8001 (AI engine), and 5432 (DB) **must not** be exposed
> to the internet. The compose file binds the backend and frontend to
> `127.0.0.1` only; the reverse proxy is what faces the network.

### Install Docker (Debian/Ubuntu)

```bash
curl -fsSL https://get.docker.com | sh
sudo usermod -aG docker $USER
newgrp docker
```

---

## Step 1 — Bootstrap the Server (one time)

Create the deploy directory. This guide uses `/docker/app`; whatever you choose
must match the `DEPLOY_PATH` GitHub secret in Step 4.

```bash
mkdir -p /docker/app
cd /docker/app
```

Log in to GHCR so the server can pull the images. Use a Personal Access Token
with `read:packages` (the `GITHUB_TOKEN` used inside Actions is ephemeral and
will not work here). Alternatively, set the packages to **Public** and skip
this step.

```bash
echo "<GHCR_READ_PACKAGES_PAT>" | docker login ghcr.io -u <github-username> --password-stdin
```

Credentials persist in `~/.docker/config.json`, so this is needed only once.

---

## Step 2 — Environment Files

Both files live **next to** `docker-compose.prod.yml` in the deploy directory
and are never committed to git. Templates are in the repo at
`backend/.env.example` and `ai-engine/.env.example`.

### 2a. `/docker/app/backend.env`

```env
# App identity
PROJECT_NAME="Chatbot Akademik ITB"
BASE_URL="https://<DOMAIN>"
API_V1_STR="/api/v1"
ENVIRONMENT="production"                      # MUST be "production"

# AI Engine (internal Docker network — do not change)
CORE_AI_URL="http://ai-engine:8001"

# Database
POSTGRES_USER=postgres
POSTGRES_PASSWORD=<STRONG_PASSWORD>            # change this, do not use the default
POSTGRES_DB=chatbot_itb
POSTGRES_HOST=db
POSTGRES_PORT=5432
POSTGRES_URL=postgresql+asyncpg://postgres:<STRONG_PASSWORD>@db:5432/chatbot_itb

# Super Admin — NIM/NIP allowed to promote/demote admins (comma-separated)
SUPER_ADMINS=<SUPERADMIN_NIM_1>,<SUPERADMIN_NIM_2>

# JWT — generate a new one with: python3 -c "import secrets; print(secrets.token_hex(32))"
SECRET_KEY=<RANDOM_32_CHAR_SECRET_KEY>         # MUST be changed
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=1440              # 24 hours

# Microsoft Azure AD SSO
MICROSOFT_CLIENT_ID="<APP_CLIENT_ID>"
MICROSOFT_CLIENT_SECRET="<APP_SECRET>"
MICROSOFT_TENANT="<TENANT_ID>"

# CORS — frontend URL(s) allowed to access the backend
ORIGINS=["https://<DOMAIN>"]

# Shared uploads (do not change if using Docker)
SHARED_UPLOADS_DIR=/app/uploads
```

> `POSTGRES_PASSWORD` is only read when the database volume is first
> initialised. Changing it later does **not** change the existing role's
> password — the value must keep matching what the volume was created with.

### 2b. `/docker/app/ai-engine.env`

```env
# LLM provider: "openrouter" or "gemini"
LLM_PROVIDER=openrouter

# OpenRouter
OPENROUTER_API_KEY=<OPENROUTER_API_KEY>
OPENROUTER_MODEL=qwen/qwen-2.5-7b-instruct
OPENROUTER_SITE_URL=https://<DOMAIN>
OPENROUTER_APP_NAME=chatbot-akademik-itb
OPENROUTER_TIMEOUT=60

# Google Gemini (optional, if LLM_PROVIDER=gemini)
GOOGLE_API_KEY=<GOOGLE_API_KEY>
GEMINI_MODEL=gemini-2.5-flash

# CORS — only allow the internal backend
CORS_ORIGINS=http://backend:8000
```

Lock both files down:

```bash
chmod 600 /docker/app/*.env
```

---

## Step 3 — Set Up Microsoft Azure AD (SSO)

1. Go to [portal.azure.com](https://portal.azure.com) → **App Registrations** → **New registration**

2. In the **Authentication** tab → add a Redirect URI:
   ```
   https://<DOMAIN>/api/v1/auth/callback/microsoft
   ```
   It must match `BASE_URL` exactly, including `http` vs `https`.

3. In the **Certificates & secrets** tab → create a new **Client Secret**
   Copy the Value into `MICROSOFT_CLIENT_SECRET` in `backend.env`

4. In the **Overview** tab:
   - Copy the **Application (client) ID** → `MICROSOFT_CLIENT_ID`
   - Copy the **Directory (tenant) ID** → `MICROSOFT_TENANT`

5. In the **API permissions** tab → make sure the following is present:
   `Microsoft Graph` → `User.Read` (Delegated)

---

## Step 4 — GitHub Secrets

Settings → Secrets and variables → Actions:

| Secret | Value |
|---|---|
| `CR_PAT` | PAT with `write:packages`, used by CI to push images |
| `SERVER_HOST` | Server IP or hostname |
| `SERVER_USER` | SSH user (e.g. `root`) |
| `SERVER_SSH_KEY` | Private SSH key, full contents including the `-----BEGIN...` line |
| `DEPLOY_PATH` | Deploy directory, e.g. `/docker/app` |

---

## Step 5 — Reverse Proxy (Caddy)

The compose file publishes the frontend on `127.0.0.1:3000` and the backend on
`127.0.0.1:8080`. Caddy terminates TLS and routes between them.

```bash
sudo apt install -y debian-keyring debian-archive-keyring apt-transport-https curl
curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/gpg.key' | sudo gpg --dearmor -o /usr/share/keyrings/caddy-stable-archive-keyring.gpg
curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/debian.deb.txt' | sudo tee /etc/apt/sources.list.d/caddy-stable.list
sudo apt update && sudo apt install caddy
```

`/etc/caddy/Caddyfile`:

```
{
    email <ADMIN_EMAIL>
}

<DOMAIN> {
    # API and SSO — route to the FastAPI backend
    handle /api/* {
        reverse_proxy localhost:8080 {
            # Required for SSE chat streaming — without it Caddy buffers the
            # response and tokens arrive all at once at the end.
            flush_interval -1
        }
    }

    # Everything else — route to the frontend's Nginx
    handle {
        reverse_proxy localhost:3000
    }
}
```

```bash
sudo systemctl reload caddy
```

The frontend calls the API through the relative path `/api/v1`, so no rebuild
is needed when the domain changes — only `BASE_URL` and `ORIGINS` in
`backend.env`.

---

## Step 6 — First Deploy

Push to `main` and watch the Actions tab, or trigger the workflow manually via
**Actions → Continuous Deployment → Run workflow**.

The `deploy` job fails if any container does not become healthy or if the smoke
checks do not respond, so a green run means the stack is actually up.

### Verify

```bash
cd /docker/app

# All containers healthy, all on the same sha- tag
docker compose -f docker-compose.prod.yml ps

# Migrations ran in the entrypoint
docker compose -f docker-compose.prod.yml logs backend | grep entrypoint

# The retrieval indices loaded from their volumes (not rebuilt empty)
docker compose -f docker-compose.prod.yml logs ai-engine | grep BM25

curl http://127.0.0.1:8080/     # {"status":"ok","version":"v1"}
curl -I http://127.0.0.1:3000/  # HTTP/1.1 200 OK
```

Then open `https://<DOMAIN>`, sign in, and send one question that exercises
retrieval — that is the only check that covers the whole chain.

---

## Step 7 — Set Up a Super Admin

1. Log in to the app via Microsoft SSO → the account is registered as a regular user
2. Add the NIM/NIP to `SUPER_ADMINS` in `/docker/app/backend.env`
3. Restart the backend:
   ```bash
   docker compose -f docker-compose.prod.yml restart backend
   ```
4. Log in again → the account now has Super Admin access

---

## Operations Management

All commands run from the deploy directory (`/docker/app`).

### Deploy a change

```bash
git push origin main
```

That is the whole procedure. Do not build or pull manually on the server —
doing so puts the running containers out of step with `IMAGE_TAG` in `.env`.

### Roll back to a previous release

Every push is tagged `:sha-<commit>`, so any earlier commit can be restored:

```bash
cd /docker/app
echo "IMAGE_TAG=sha-<older_commit_sha>" > .env
docker compose -f docker-compose.prod.yml up -d --wait
```

A rollback does **not** revert database migrations. If the newer release added
one, roll the schema back deliberately before downgrading the image.

### Create and apply a new database migration

Migrations are authored locally and applied automatically on deploy:

```bash
# On your laptop, after changing a model
docker compose exec backend alembic revision --autogenerate -m "change_description"
git add backend/migrations && git commit && git push origin main
```

### Back up the database

```bash
cd /docker/app
# Read the credentials from the running container rather than guessing them
docker compose -f docker-compose.prod.yml exec db \
  sh -c 'pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" -F c -f /tmp/b.dump'
docker compose -f docker-compose.prod.yml cp db:/tmp/b.dump ./backup.dump
ls -lh backup.dump
```

Check the file size before trusting it — a failed `pg_dump` still leaves a
0-byte file behind.

### Restore the database

```bash
docker compose -f docker-compose.prod.yml cp ./backup.dump db:/tmp/restore.dump
docker compose -f docker-compose.prod.yml exec db \
  sh -c 'pg_restore -U "$POSTGRES_USER" -d "$POSTGRES_DB" --clean --if-exists /tmp/restore.dump'
```

### Back up the retrieval data

ChromaDB and the BM25 indices live in named volumes, not on the host filesystem:

```bash
docker run --rm -v chatbot-akademik-itb_ai_engine_chroma:/d -v "$PWD":/b \
  alpine tar czf /b/chroma_backup.tar.gz -C /d .
docker run --rm -v chatbot-akademik-itb_ai_engine_indices:/d -v "$PWD":/b \
  alpine tar czf /b/indices_backup.tar.gz -C /d .
```

### View real-time logs

```bash
docker compose -f docker-compose.prod.yml logs backend -f
docker compose -f docker-compose.prod.yml logs ai-engine -f
docker compose -f docker-compose.prod.yml logs frontend -f
```

Logs rotate at 10 MB by 3 files per service, so they cannot fill the disk.

### Restart a specific service

```bash
docker compose -f docker-compose.prod.yml restart backend
docker compose -f docker-compose.prod.yml restart ai-engine
```

### Stop all services

```bash
docker compose -f docker-compose.prod.yml down
```

Volumes are preserved — this is safe.

### Stop and delete all data (CAUTION — cannot be undone)

```bash
docker compose -f docker-compose.prod.yml down -v
```

The `-v` destroys the database, ChromaDB, indices, and uploads. Take a backup
first.

---

## Data and Volumes

All persistent state lives in Docker named volumes. The compose file sets an
explicit project name (`name: chatbot-akademik-itb`), which pins these names
regardless of the deploy directory — **do not remove that line**, or the stack
will come up against empty volumes.

| Volume | Contents | Rebuildable? |
|---|---|---|
| `chatbot-akademik-itb_postgres_data` | Users, chats, audit log, document metadata | No — back it up |
| `chatbot-akademik-itb_ai_engine_chroma` | ChromaDB vector store | Yes, by re-indexing every document |
| `chatbot-akademik-itb_ai_engine_indices` | BM25 lexical index | Yes, by re-indexing |
| `chatbot-akademik-itb_ai_engine_documents` | Source documents | No — back it up |
| `chatbot-akademik-itb_ai_engine_traces` | Per-query contextual snapshots (PS2) | No |
| `chatbot-akademik-itb_shared_uploads` | Uploads shared between backend and AI engine | No |
| `chatbot-akademik-itb_ai_engine_hf_cache` | HuggingFace model cache | Yes, re-downloaded on start |

Compose may warn that a volume "already exists but was not created by Docker
Compose" if it was created by hand. This is cosmetic. Do not silence it with
`external: true` — that would break first boot on a fresh server.

---

## Troubleshooting

### The deploy job fails at `up -d --wait`
A container never became healthy. Find the culprit with
`docker compose -f docker-compose.prod.yml ps`, then read its `logs`.

### Pulling images fails with `unauthorized` or `denied`
The server's GHCR login expired or the token lacks `read:packages`. Repeat the
`docker login` in Step 1, or set the packages to Public.

### AI Engine takes a long time to start
Cold start loads the embedding model and cross-encoder on CPU — roughly two and
a half minutes, longer on the very first run while the HuggingFace cache is
still empty. The healthcheck allows for this (`start_period: 180s`).
Wait for `RAG Engine fully initialized and ready to serve!`.

### The AI Engine starts but answers nothing
Check that the indices actually loaded:
`docker compose -f docker-compose.prod.yml logs ai-engine | grep BM25`.
A document count of 0 means it is running against an empty volume.

### Backend fails to connect to the database
`POSTGRES_PASSWORD` must match the value the volume was initialised with —
changing it in `backend.env` does not update the existing role.
Check `docker compose -f docker-compose.prod.yml logs db --tail=30`.

### SSO callback error / redirect fails
- The Redirect URI in the Azure Portal must match **exactly**, including `http` vs `https`
- `BASE_URL` in `backend.env` must have no trailing slash

### Chat replies arrive all at once instead of streaming
`flush_interval -1` is missing from the Caddy `/api/*` block.

### Frontend page is blank on refresh at certain routes
Handled by `frontend/nginx.conf` (SPA fallback to `index.html`).
If it persists: `docker compose -f docker-compose.prod.yml restart frontend`.

### Document upload fails / indexing stuck
Check `docker compose -f docker-compose.prod.yml logs ai-engine --tail=50`.
If the status is FAILED, delete the document from the Admin Dashboard and
re-upload.

---

## Production Security Notes

- **`SECRET_KEY`** — must be changed, at least 32 random hex characters
- **`POSTGRES_PASSWORD`** — use a strong password, not the default value
- **`.env` files** — never commit them; on the server keep them `chmod 600`
- **Firewall** — only open 80 and 443; the app ports bind to `127.0.0.1` only
- **HTTPS** — Caddy provisions and renews certificates automatically (Step 5)
- **GHCR token on the server** — use a `read:packages`-only PAT, never one with
  write or repo scope

---

## Development (Laptop)

```bash
# Run all services in development mode
docker compose up -d

# Or use the PowerShell helper
.\scripts\dev.ps1 up
```

| Service | URL | Notes |
|---------|-----|------------|
| Frontend | http://localhost:5173 | Vite dev server (hot reload) |
| Backend | http://localhost:8000 | FastAPI + Swagger UI at /api/v1/docs |
| AI Engine | http://localhost:8001 | Internal FastAPI |
| PostgreSQL | localhost:5435 | Directly accessible from the host |

### Running the backend tests

Tests need a Postgres on port 5434 with the schema applied — the same setup CI
uses:

```bash
cd backend
alembic upgrade head   # against TEST_DATABASE_URL
pytest -v
```
