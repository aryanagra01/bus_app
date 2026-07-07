# Bus Arrival App

Singapore bus arrival app — DevOps learning sandbox.

See **[PLAN.md](./PLAN.md)** for the full roadmap.

## Phase 1 — Quick start (API smoke test)

### 1. Get an LTA API key

Register at [LTA DataMall](https://datamall.lta.gov.sg/content/datamall/en.html) and copy your `AccountKey`.

### 2. Configure environment

```bash
cp .env.example .env
```

Edit `.env` and set your key:

```env
LTA_ACCOUNT_KEY=your-real-key-here
```

### 3. Start the API (terminal 1)

```powershell
cd apps/api
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Check: http://localhost:8000/health

### 4. Start the React UI (terminal 2)

```powershell
cd apps/web
npm install
npm run dev
```

Open: http://localhost:5173

### 5. Test in the browser

1. Click **Check backend** — should show backend is up
2. Leave stop code as `83139` (or try another 5-digit code)
3. Click **Fetch arrivals** — you should see bus services and ETAs
4. Expand **Raw JSON response** to confirm the full API payload

If you see `LTA_ACCOUNT_KEY is not set`, your `.env` file is missing or in the wrong place. It should live at the **project root** (`bus app/.env`).

## Project structure

```text
apps/
  api/          FastAPI backend
  web/          React + Vite frontend
packages/
  lta/          Shared LTA API client
PLAN.md         Full build plan
```

## Useful API URLs (dev)

| URL | Purpose |
|-----|---------|
| http://localhost:8000/health | Backend liveness |
| http://localhost:8000/docs | FastAPI Swagger UI |
| http://localhost:8000/api/arrivals/83139 | Direct API test |

## Phase 3 — Postgres + stop search + favorites

**Prerequisite:** Docker Desktop running.

Start Postgres + API together:

```powershell
cd "c:\Users\aryan\OneDrive\Desktop\bus app"
docker compose up -d
```

Postgres runs on **port 5433** (avoids conflict with local Postgres on 5432).

Seed bus stops from LTA (first time, or to refresh):

```powershell
$env:DATABASE_URL="postgresql+psycopg2://bus:bus@127.0.0.1:5433/busapp"
.\apps\api\.venv\Scripts\python scripts\seed_bus_stops.py
```

React (separate terminal):

```powershell
cd apps\web
npm run dev
```

Open http://localhost:5173 — search stops by name, save favorites.

### New API endpoints

| URL | Purpose |
|-----|---------|
| `/ready` | API + Postgres health |
| `/api/stops/search?q=orchard` | Search stops by name/road/code |
| `/api/stops/{code}` | Stop details |
| `/api/favorites` | List / add favorites |
| `/api/favorites/{code}` | Delete favorite |

## Phase 2 — Run API in Docker

**Prerequisite:** Docker Desktop must be running.

Build from the **project root** (needs `packages/lta` + `apps/api`):

```powershell
cd "c:\Users\aryan\OneDrive\Desktop\bus app"
docker build -f apps/api/Dockerfile -t bus-api .
```

Run the container (passes your LTA key from `.env`):

```powershell
docker run -p 8000:8000 --env-file .env bus-api
```

Check: http://localhost:8000/health

React still runs locally with Vite (`npm run dev` in `apps/web`) — it proxies `/api` to port 8000 whether the API is in Docker or not.

Stop the container with `Ctrl+C`, or in another terminal:

```powershell
docker ps
docker stop <container_id>
```
