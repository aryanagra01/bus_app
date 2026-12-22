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
