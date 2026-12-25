# Bus Arrival App

A web app for checking live bus arrival times in Singapore. Search for a stop by name, road or stop code, see when the next buses are coming, and save the stops you use often.

The main point of this project is to learn DevOps by trying out the tools on a real app and seeing how they work together: Docker, PostgreSQL, Redis, CI/CD with Jenkins and GitHub Actions, and Kubernetes. The app is kept simple on purpose.

Docker and PostgreSQL are in place so far. Redis, CI/CD and Kubernetes are next. See [Progress](#progress) for what's done and [PLAN.md](./PLAN.md) for the full roadmap.

<!-- Add a screenshot here: put it in docs/screenshot.png, then delete this comment line and uncomment the next one -->
<!-- ![Bus Arrival App](docs/screenshot.png) -->

## What it does

- Live arrival times for up to the next three buses of each service, from the LTA DataMall API
- Stop search by name, road or 5-digit stop code
- Saved favourite stops
- Optional filter by bus service number

There are no user accounts yet, so all favourites are saved under one default user.

## Tech stack

| Part | Tools |
|---|---|
| Frontend | React, TypeScript, Vite |
| Backend | Python, FastAPI, SQLAlchemy, Alembic |
| Database | PostgreSQL |
| Containers | Docker Compose (API and database) |
| Tests | pytest |

## How it works

```mermaid
flowchart LR
  UI[React app] --> API[FastAPI backend]
  API --> DB[(PostgreSQL)]
  API --> LTA[LTA DataMall API]
```

The backend calls LTA, so the API key never reaches the browser. Bus stops are copied from LTA into PostgreSQL once, so searching doesn't call LTA each time.

## Run it locally

You need Docker Desktop, Python 3.12+, Node.js and a free [LTA DataMall](https://datamall.lta.gov.sg/content/datamall/en.html) API key. These commands are for Windows PowerShell and start from the project folder.

**1. Add your API key**

```powershell
copy .env.example .env
```

Open `.env` and set `LTA_ACCOUNT_KEY` to your key.

**2. Start the API and database**

```powershell
docker compose up -d --build
```

**3. Load the bus stops (first time only)**

```powershell
cd apps/api
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
cd ../..
python scripts/seed_bus_stops.py
```

**4. Start the frontend**

```powershell
cd apps/web
npm install
npm run dev
```

Open http://localhost:5173. The API docs are at http://localhost:8000/docs.

## Run the tests

With the virtual environment from step 3 active:

```powershell
cd apps/api
python -m pytest . ../../packages/lta
```

## Project structure

```text
apps/api/       FastAPI backend and database migrations
apps/web/       React frontend
packages/lta/   LTA DataMall client
scripts/        Bus stop import script
PLAN.md         Full roadmap
```

## Progress

| Stage | What it adds | Status |
|---|---|---|
| Live arrivals | FastAPI backend and React frontend using LTA data | Done |
| Docker | API runs in a container | Done |
| PostgreSQL | Stop search and saved favourites | Done |
| Redis | Caches arrivals so repeat requests don't all call LTA | Planned |
| Background worker | Records arrival history | Planned |
| GitHub Actions and Jenkins | Same test and build pipeline on both, to compare them | Planned |
| Kubernetes | Runs all the services together on a local cluster | Planned |
| Prometheus, Grafana and k6 | Monitoring and load testing | Planned |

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
| `/ready` | API + Postgres + Redis health |
| `/api/stops/search?q=orchard` | Search stops by name/road/code |
| `/api/stops/{code}` | Stop details |
| `/api/favorites` | List / add favorites |
| `/api/favorites/{code}` | Delete favorite |

## Phase 4 — Redis caching

**Prerequisite:** Docker Desktop running (or a local Redis on port 6379).

Start Postgres + Redis + API:

```powershell
cd "c:\Users\aryan\OneDrive\Desktop\bus app"
docker compose up -d
```

Redis runs on **port 6379**. Arrival responses now include `cache_hit` — repeat the same stop within 30s and LTA is not called again.

For local API dev (outside Docker), install the new dependency and ensure Redis is reachable:

```powershell
cd apps\api
.\.venv\Scripts\pip install -r requirements.txt
# REDIS_URL=redis://localhost:6379/0 in .env (default)
uvicorn app.main:app --reload --port 8000
```

If LTA is briefly down, the API serves the last cached snapshot with `"status": "lta_unavailable"` instead of failing immediately.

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

