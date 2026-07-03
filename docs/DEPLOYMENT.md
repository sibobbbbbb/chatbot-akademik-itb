# Deployment Guide — Chatbot Akademik ITB

## Server Prerequisites

| Requirement | Minimum | Recommended |
|-----------|---------|-------------|
| OS | Ubuntu 22.04 LTS | Ubuntu 22.04 LTS |
| RAM | 8 GB | 16 GB |
| Disk | 20 GB free | 50 GB free |
| Docker Engine | >= 24.x | Latest |
| Docker Compose Plugin | >= 2.x | Latest |
| Open firewall ports | 80 | 80, 443 (HTTPS) |

> Ports 8000 (backend), 8001 (AI engine), and 5432 (DB) **must not** be exposed to the internet — they should only run on the internal Docker network.

### Install Docker (Ubuntu)

```bash
curl -fsSL https://get.docker.com | sh
sudo usermod -aG docker $USER
newgrp docker
```

---

## Step 1 — Clone the Repository

```bash
git clone https://github.com/<repo>/chatbot-akademik-itb.git /opt/chatbot-akademik-itb
cd /opt/chatbot-akademik-itb
```

---

## Step 2 — Configure Environment Variables

### 2a. Backend (`backend/.env`)

```bash
cp backend/.env.example backend/.env
nano backend/.env
```

```env
# App identity
PROJECT_NAME="Chatbot Akademik ITB"
BASE_URL="http://<SERVER_IP_OR_DOMAIN>"
API_V1_STR="/api/v1"
ENVIRONMENT="production"                      # ← MUST be "production"

# AI Engine (internal Docker network — do not change)
CORE_AI_URL="http://ai-engine:8001"

# Database
POSTGRES_USER=postgres
POSTGRES_PASSWORD=<STRONG_PASSWORD>            # ← change this, do not use the default
POSTGRES_DB=chatbot_itb
POSTGRES_HOST=db
POSTGRES_PORT=5432
POSTGRES_URL=postgresql+asyncpg://postgres:<STRONG_PASSWORD>@db:5432/chatbot_itb

# Super Admin — NIM/NIP allowed to promote/demote admins (comma-separated)
SUPER_ADMINS=<SUPERADMIN_NIM_1>,<SUPERADMIN_NIM_2>

# JWT — generate a new one with: python3 -c "import secrets; print(secrets.token_hex(32))"
SECRET_KEY=<RANDOM_32_CHAR_SECRET_KEY>         # ← MUST be changed
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=1440              # 24 hours

# Microsoft Azure AD SSO
MICROSOFT_CLIENT_ID="<APP_CLIENT_ID>"
MICROSOFT_CLIENT_SECRET="<APP_SECRET>"
MICROSOFT_TENANT="<TENANT_ID>"

# CORS — frontend URL(s) allowed to access the backend
ORIGINS=["http://<SERVER_IP_OR_DOMAIN>"]

# Shared uploads (do not change if using Docker)
SHARED_UPLOADS_DIR=/app/uploads
```

### 2b. AI Engine (`ai-engine/.env`)

```bash
cp ai-engine/.env.example ai-engine/.env
nano ai-engine/.env
```

```env
# LLM provider: "openrouter" or "gemini"
LLM_PROVIDER=openrouter

# OpenRouter
OPENROUTER_API_KEY=<OPENROUTER_API_KEY>
OPENROUTER_MODEL=qwen/qwen-2.5-7b-instruct
OPENROUTER_SITE_URL=http://<SERVER_IP_OR_DOMAIN>
OPENROUTER_APP_NAME=chatbot-akademik-itb
OPENROUTER_TIMEOUT=60

# Google Gemini (optional, if LLM_PROVIDER=gemini)
GOOGLE_API_KEY=<GOOGLE_API_KEY>
GEMINI_MODEL=gemini-2.5-flash

# CORS — only allow the internal backend
CORS_ORIGINS=http://backend:8000
```

---

## Step 3 — Set Up Microsoft Azure AD (SSO)

1. Go to [portal.azure.com](https://portal.azure.com) → **App Registrations** → **New registration**

2. In the **Authentication** tab → add a Redirect URI:
   ```
   http://<SERVER_IP_OR_DOMAIN>/api/v1/auth/callback/microsoft
   ```

3. In the **Certificates & secrets** tab → create a new **Client Secret**
   Copy the Value into `MICROSOFT_CLIENT_SECRET` in `backend/.env`

4. In the **Overview** tab:
   - Copy the **Application (client) ID** → `MICROSOFT_CLIENT_ID`
   - Copy the **Directory (tenant) ID** → `MICROSOFT_TENANT`

5. In the **API permissions** tab → make sure the following is present:
   `Microsoft Graph` → `User.Read` (Delegated)

---

## Step 4 — Build and Run

```bash
cd /opt/chatbot-akademik-itb

# Build all images
# Default VITE_API_URL=/api/v1 (relative path) — works if you use a reverse proxy (Caddy/Nginx)
# Without a reverse proxy, override with the full URL reachable from the browser:
#   --build-arg VITE_API_URL=http://<SERVER_IP>:8000/api/v1
#   (and open port 8000 on the firewall + remove the 127.0.0.1 bind in docker-compose.prod.yml)
docker compose -f docker-compose.yml -f docker-compose.prod.yml build

# Run (detached mode)
docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d
```

Active ports after startup:

| Service | Port | Access |
|---------|------|-------|
| Frontend (Nginx) | 80 | Public |
| Backend (FastAPI) | 127.0.0.1:8000 | Localhost only |
| AI Engine | — | Internal Docker only |
| PostgreSQL | — | Internal Docker only |

---

## Step 5 — Database Migration

Must be run on first deployment (and whenever the schema changes):

```bash
docker compose exec backend alembic upgrade head
```

Verify the migration succeeded:

```bash
docker compose exec backend alembic current
```

---

## Step 6 — Verify Deployment

```bash
# Check all containers are running
docker compose -f docker-compose.yml -f docker-compose.prod.yml ps

# Check backend health
curl http://localhost:8000/
# Expected: {"status": "ok", "version": "v1"}

# Check the AI Engine from inside the backend container
docker compose exec backend curl http://ai-engine:8001/health

# Check the frontend
curl http://<SERVER_IP>/
# Expected: login page HTML
```

---

## Step 7 — Set Up a Super Admin

1. Log in to the app via Microsoft SSO → the account is automatically registered as a regular user
2. Add the NIM/NIP to `SUPER_ADMINS` in `backend/.env`
3. Restart the backend:
   ```bash
   docker compose restart backend
   ```
4. Log in again → the account now has Super Admin access

---

## Operations Management

### Update the application

```bash
git pull
docker compose -f docker-compose.yml -f docker-compose.prod.yml build
docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d
```

### Create and run a new database migration

```bash
# Create the migration file (after changing a model)
docker compose exec backend alembic revision --autogenerate -m "change_description"

# Apply the migration
docker compose exec backend alembic upgrade head
```

### Back up the database

```bash
docker compose exec db pg_dump -U postgres chatbot_itb > backup_$(date +%Y%m%d_%H%M).sql
```

### Restore the database

```bash
cat backup_20260101_1200.sql | docker compose exec -T db psql -U postgres chatbot_itb
```

### View real-time logs

```bash
docker compose logs backend -f
docker compose logs ai-engine -f
docker compose logs frontend -f
```

### Restart a specific service

```bash
docker compose restart backend
docker compose restart ai-engine
```

### Stop all services

```bash
docker compose -f docker-compose.yml -f docker-compose.prod.yml down
```

### Stop and delete all data (CAUTION — cannot be undone)

```bash
docker compose -f docker-compose.yml -f docker-compose.prod.yml down -v
```

---

## Troubleshooting

### AI Engine takes a long time to start / not responding
The HuggingFace model (~2 GB) needs time to download on first run. This is normal.
Monitor: `docker compose logs ai-engine -f`
Wait until you see: `Application startup complete`

### Backend fails to connect to the database
- Make sure `POSTGRES_PASSWORD` in `backend/.env` exactly matches the value used when the DB was first created
- Check: `docker compose logs db --tail=30`

### SSO callback error / redirect fails
- Make sure the Redirect URI in the Azure Portal matches **exactly** (including `http` vs `https`)
- Make sure `BASE_URL` in `backend/.env` has no trailing slash

### Frontend page is blank on refresh at certain routes
- Already handled by `nginx.conf` (SPA fallback to `index.html`)
- If it still happens: `docker compose restart frontend`

### Document upload fails / indexing stuck
- Check the AI Engine: `docker compose logs ai-engine --tail=50`
- If status is FAILED, delete the document from the Admin Dashboard and re-upload

### Audit log not recorded for a failed request
- Check the backend log for a `AUDIT LOG FAILED` message
- The DB may have been having issues while the request was in progress

---

## Production Security Notes

- **`SECRET_KEY`** — must be changed, at least 32 random hex characters
- **`POSTGRES_PASSWORD`** — use a strong password, not the default value
- **`.env` files** — never commit these to git (already in `.gitignore`)
- **Firewall** — only open port 80 (and 443 if using HTTPS) to the internet
- **HTTPS** — strongly recommended for production

### Setting Up HTTPS with Caddy (recommended)

```bash
# Install Caddy
sudo apt install -y debian-keyring debian-archive-keyring apt-transport-https curl
curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/gpg.key' | sudo gpg --dearmor -o /usr/share/keyrings/caddy-stable-archive-keyring.gpg
curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/debian.deb.txt' | sudo tee /etc/apt/sources.list.d/caddy-stable.list
sudo apt update && sudo apt install caddy
```

`/etc/caddy/Caddyfile` contents:

```
chatbot.example.com {
    # API and SSO — route to the FastAPI backend
    handle /api/* {
        reverse_proxy localhost:8000
    }

    # All other routes — route to the Nginx frontend
    handle {
        reverse_proxy localhost:80
    }
}
```

```bash
sudo systemctl reload caddy
```

Update `backend/.env` once HTTPS is active:

```env
BASE_URL=https://chatbot.example.com
ORIGINS=["https://chatbot.example.com"]
```

```bash
docker compose restart backend
```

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
