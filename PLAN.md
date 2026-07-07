# Bus Arrival App — Project Plan

> Singapore bus-arrival web app built as a hands-on sandbox to learn DevOps end to end:
> **Docker → CI/CD → Kubernetes → monitoring → load testing**
>
> Build a working app first, then add DevOps layers one at a time. Break things freely — that's the point of a sandbox.

---

## Table of contents

1. [What this is](#what-this-is)
2. [Guiding principles](#guiding-principles)
3. [Stack](#stack)
4. [Target architecture](#target-architecture)
5. [LTA DataMall API](#lta-datamall-api)
6. [MVP scope & UI](#mvp-scope--ui)
7. [Why caching matters](#why-caching-matters)
8. [Backend design](#backend-design)
9. [Repo layout](#repo-layout)
10. [Local dev workflow](#local-dev-workflow)
11. [Deployment strategy (later)](#deployment-strategy-later)
12. [DevOps toolchain](#devops-toolchain)
13. [Build phases](#build-phases)
14. [Graduation project](#graduation-project)
15. [Key decisions log](#key-decisions-log)

---

## What this is

A **multi-service** bus arrival app that:

- Lets users search for a Singapore bus stop and see live arrival times
- Uses the **LTA DataMall API** as its only external dependency
- Runs **locally first** (no cloud provider required for learning)
- Progressively gains DevOps layers: containers, CI/CD, Kubernetes, observability, load testing

**Learning focus:** backend architecture and operations — not a polished consumer app.

---

## Guiding principles

1. **Build a working app first**, then devopify it layer by layer
2. **Containerize early** so everything runs the same way everywhere
3. **Keep the MVP small** — stop search + arrival list only (no map)
4. **Don't gold-plate the frontend** — React is fine, but keep it simple
5. **Everything runs locally** — cloud/domain deferred until Part 2
6. **Bus app = sandbox** (safe to break); guard monitoring app = graduation project at the end

---

## Stack

| Layer | Choice | Notes |
|-------|--------|-------|
| **Frontend** | React + Vite + TypeScript | Minimal UI; deploy to Cloudflare Pages later |
| **Backend API** | Python + FastAPI | REST API, holds LTA API key |
| **Background worker** | Python (separate service) | Polls LTA, writes arrival history |
| **Cache** | Redis 7 | ~30s TTL per stop |
| **Database** | Postgres 16 | Stops, favorites, arrival snapshots |
| **HTTP client** | httpx (async) | LTA API calls |
| **Migrations** | Alembic | Schema versioning |
| **Tests** | pytest + respx | Mock LTA in CI (no real API key needed) |
| **Linting** | ruff | Python |
| **Containers** | Docker + Compose | Local multi-service |
| **CI (managed)** | GitHub Actions | Test + build on every PR |
| **CI (self-hosted)** | Jenkins | Same pipeline, different runner |
| **Orchestration** | Kubernetes (kind/minikube) | Local cluster |
| **Monitoring** | Prometheus + Grafana | Latency, traffic, cache hit rate |
| **Load testing** | k6 | Cached vs uncached under load |

---

## Target architecture

```mermaid
flowchart TB
  subgraph clients [Clients]
    Browser[Browser]
  end

  subgraph frontend [React app]
    UI[Vite / static build]
  end

  subgraph web [api service - FastAPI]
    Routes[REST routes]
    LTAClient[LTA HTTP client]
    CacheLayer[Cache layer]
    Repo[DB repositories]
  end

  subgraph worker [worker service]
    Scheduler[Poll loop every 60s]
    Historian[Write arrival snapshots]
  end

  subgraph data [Data layer]
    Redis[(Redis)]
    PG[(Postgres)]
  end

  LTA[LTA DataMall API]

  Browser --> UI
  UI -->|fetch /api/*| Routes
  Routes --> CacheLayer
  CacheLayer --> Redis
  CacheLayer --> LTAClient
  Routes --> Repo
  Repo --> PG
  LTAClient --> LTA

  Scheduler --> LTAClient
  Scheduler --> Historian
  Historian --> PG
  Historian --> Redis
```

### Services

| Service | Role |
|---------|------|
| **React app (`web`)** | User-facing UI — stop search, arrival list, favorites |
| **API (`api`)** | REST backend — reads cache/DB, calls LTA on cache miss |
| **Worker** | Background job — polls LTA every minute, logs arrival history |
| **Redis** | Caches each stop's arrivals ~30s — speed + protects LTA API |
| **Postgres** | Bus stops reference data, user favorites, historical arrival logs |

---

## LTA DataMall API

**Provider:** [LTA DataMall](https://datamall.lta.gov.sg/content/datamall/en.html) (Singapore). Free — register to get an `AccountKey`.

**Base URL:** `https://datamall2.mytransport.sg/ltaodataservice/`

**Auth:** `AccountKey` header on every request. **Never commit this key** — use `.env` / GitHub Secrets / K8s Secrets.

### Endpoints we use

| API | URL | Purpose | Update freq |
|-----|-----|---------|-------------|
| **Bus Arrival v3** | `/v3/BusArrival?BusStopCode={code}&ServiceNo={optional}` | Live ETAs at a stop | ~20 seconds |
| **Bus Stops** | `/BusStops?$skip={n}` | All stop codes, names, coordinates | Ad hoc (paginated, 500/page) |
| **Bus Services** | `/BusServices?$skip={n}` | Service metadata | Ad hoc |
| **Bus Routes** | `/BusRoutes?$skip={n}` | Stops per route, first/last bus times | Ad hoc |

### Important behaviors

- **Query by stop CODE, not coordinates.** No lat/long converter needed for MVP.
- **Bus Arrival returns nothing** (not even empty JSON) when buses aren't running or during LTA maintenance — the backend must handle this explicitly.
- **LTA asks developers not to call excessively** — shared resource, usage is monitored. This is a real reason the Redis cache layer matters.
- Static datasets (Bus Stops, etc.) return **500 records per page** — use `$skip=0,500,1000,...` until empty.

### Bus Arrival response (simplified)

Per service, up to 3 upcoming buses (`NextBus`, `NextBus2`, `NextBus3`) with:

- `EstimatedArrival` — ISO datetime (SST / GMT+8)
- `Load` — `SEA` (seats), `SDA` (standing), `LSD` (limited standing)
- `Feature` — `WAB` if wheelchair accessible
- `Type` — `SD` (single deck), `DD` (double deck), `BD` (bendy)
- `Monitored` — `1` = GPS-based ETA, `0` = schedule-based
- `Latitude` / `Longitude` — bus live position (available but **not shown on map in MVP**)

---

## MVP scope & UI

### In scope (MVP)

- Search/select bus stop by name or code
- List upcoming buses: service number, ETA, load, wheelchair access
- Auto-refresh every ~30 seconds
- Save/remove favorite stops
- Loading, error, and "no buses running" states

### Out of scope (for now)

- Map with bus locations
- User authentication (single default user is fine for MVP)
- Last-bus timings, route planning, notifications
- Polished design / dark mode / animations

### React components (MVP)

| Component | Purpose |
|-----------|---------|
| `StopSearch` | Autocomplete from `GET /api/stops/search?q=...` |
| `ArrivalList` | Services, ETAs, load badges, wheelchair icon |
| `FavoriteButton` | Save/remove stop |
| `RefreshIndicator` | "Updated 12s ago", polling interval |

### Wireframe

```text
┌─────────────────────────────────────────┐
│  Bus Arrivals                           │
├─────────────────────────────────────────┤
│  Search stop: [ Orchard Rd        ▼ ]   │
│  Selected: 83139 — Orchard Stn Exit   │
├─────────────────────────────────────────┤
│  Service 15 (GAS)                       │
│    • 3 min  — Seats available  ♿       │
│    • 11 min — Standing avail.           │
│    • 19 min — Limited standing          │
│                                         │
│  Service 36 (SBST)                      │
│    • 5 min  — ...                       │
├─────────────────────────────────────────┤
│  Updated 12s ago · Auto-refresh 30s     │
│  [ ★ Save as favorite ]                 │
└─────────────────────────────────────────┘
```

Styling: plain CSS or Tailwind — keep it minimal.

---

## Why caching matters

Three practical reasons:

1. **LTA asks you not to hammer the API** — it's a shared resource with monitored usage
2. **Same stop gets requested by many users** — arrivals update every ~20s; a 30s Redis cache means many requests share one LTA call and respond faster
3. **Core DevOps lesson** — k6 load tests will show cached vs uncached latency diverge dramatically; Grafana can chart cache hit rate

```text
Without cache: 50 users × 1 req/sec = 50 LTA calls/sec  (bad)
With 30s cache:  50 users × 1 req/sec ≈ 1 LTA call per 30s per stop  (good)
```

Bonus: stale cache can serve as a **fallback** when LTA is briefly unavailable.

---

## Backend design

### REST API surface

| Method | Endpoint | Purpose |
|--------|----------|---------|
| `GET` | `/health` | Liveness — process is up |
| `GET` | `/ready` | Readiness — Postgres + Redis reachable |
| `GET` | `/api/stops/search?q=orchard` | Search stops by name/road/code |
| `GET` | `/api/stops/{code}` | Stop metadata |
| `GET` | `/api/arrivals/{stop_code}?service=15` | Live arrivals (cache-backed) |
| `GET` | `/api/favorites` | List saved stops |
| `POST` | `/api/favorites` | `{ "stop_code": "83139" }` |
| `DELETE` | `/api/favorites/{stop_code}` | Remove favorite |
| `GET` | `/api/history/{stop_code}?hours=24` | Historical snapshots (after worker) |

### Normalized arrival response

```json
{
  "stop_code": "83139",
  "fetched_at": "2026-07-03T10:00:00+08:00",
  "cache_hit": true,
  "status": "in_service",
  "services": [
    {
      "service_no": "15",
      "operator": "GAS",
      "buses": [
        {
          "estimated_arrival": "2026-07-03T10:05:12+08:00",
          "minutes_away": 5,
          "load": "SEA",
          "wheelchair_accessible": true,
          "type": "SD",
          "monitored": true
        }
      ]
    }
  ]
}
```

`status`: `in_service` | `no_buses` | `lta_unavailable`

### Postgres schema

```sql
bus_stops (
  stop_code     VARCHAR(5) PRIMARY KEY,
  road_name     TEXT NOT NULL,
  description   TEXT NOT NULL,
  latitude      DOUBLE PRECISION,
  longitude     DOUBLE PRECISION,
  synced_at     TIMESTAMPTZ
);

users (
  id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  created_at    TIMESTAMPTZ DEFAULT now()
);

favorites (
  user_id       UUID REFERENCES users(id),
  stop_code     VARCHAR(5) REFERENCES bus_stops(stop_code),
  created_at    TIMESTAMPTZ DEFAULT now(),
  PRIMARY KEY (user_id, stop_code)
);

arrival_snapshots (
  id            BIGSERIAL PRIMARY KEY,
  stop_code     VARCHAR(5) NOT NULL,
  fetched_at    TIMESTAMPTZ NOT NULL,
  payload       JSONB NOT NULL,
  source        TEXT DEFAULT 'worker'
);
```

### Redis keys

| Key | TTL | Value |
|-----|-----|-------|
| `arrivals:{stop_code}` | 30s | Normalized arrival JSON |
| `arrivals:{stop_code}:{service_no}` | 30s | Filtered view |
| `active_stops` | — | Set of recently viewed stops (for worker) |
| `lta:circuit_open` | 60s | Fail-fast flag when LTA errors spike |

### Cache flow

```
GET /api/arrivals/{code}
  → Redis hit?  return (cache_hit: true)
  → Redis miss? call LTA v3 → normalize → store Redis → return
  → LTA fails?  return stale cache if available, else 503
```

### Worker design

**Polls every 60 seconds.** Only polls:

- All favorited stops (across users)
- Stops in the `active_stops` Redis set (recently viewed)

Does **not** poll all ~5,000+ stops in Singapore — that would violate LTA usage norms.

```
stops = favorites ∪ active_stops
for stop in stops:
    fetch from LTA (or reuse fresh Redis cache)
    INSERT INTO arrival_snapshots
sleep until next minute
```

---

## Repo layout

```text
bus-app/
├── apps/
│   ├── web/                    # React + Vite + TypeScript
│   │   ├── src/
│   │   │   ├── components/     # StopSearch, ArrivalList, FavoriteButton
│   │   │   ├── api/            # fetch wrapper → backend
│   │   │   └── App.tsx
│   │   ├── Dockerfile          # build → nginx (K8s / compose)
│   │   └── vite.config.ts
│   └── api/                    # FastAPI
│       ├── Dockerfile
│       ├── pyproject.toml
│       └── app/
│           ├── main.py
│           ├── routes/
│           ├── services/
│           └── dependencies.py
├── services/
│   └── worker/
│       ├── Dockerfile
│       └── app/
├── packages/
│   └── lta/                    # shared LTA client, Pydantic models, settings
├── migrations/                 # Alembic
├── scripts/
│   └── seed_bus_stops.py       # sync Bus Stops from LTA → Postgres
├── docker-compose.yml
├── .env.example
├── .github/workflows/
│   └── ci.yml
├── PLAN.md                     # this file
└── README.md
```

---

## Local dev workflow

**Two terminals during development:**

| Service | URL | Command |
|---------|-----|---------|
| React (Vite) | `http://localhost:5173` | `npm run dev` |
| FastAPI | `http://localhost:8000` | `uvicorn app.main:app --reload` |

Vite dev proxy (avoids CORS during dev):

```ts
// apps/web/vite.config.ts
server: {
  proxy: { '/api': 'http://localhost:8000' }
}
```

**Full stack (after Docker phases):**

```bash
docker compose up
# web → localhost:3000 (nginx)
# api → localhost:8000
# postgres → localhost:5432
# redis → localhost:6379
# worker → (no exposed port)
```

### Environment variables

```env
LTA_ACCOUNT_KEY=your-key-here
DATABASE_URL=postgresql://bus:bus@postgres:5432/busapp
REDIS_URL=redis://redis:6379/0
CACHE_TTL_SECONDS=30
WORKER_POLL_INTERVAL_SECONDS=60
```

---

## Deployment strategy (later)

Everything runs **locally first**. When ready for a public URL:

```text
yourdomain.com          → Cloudflare Pages (React static build)
api.yourdomain.com      → Backend (Docker / K8s / VPS / Cloudflare Tunnel)
```

```mermaid
flowchart LR
  User[User browser]
  CF[Cloudflare Pages]
  API[FastAPI backend]
  LTA[LTA DataMall]

  User --> CF
  CF -->|static HTML/JS/CSS| User
  User -->|fetch /api/*| API
  API --> LTA
```

**GitHub Actions can handle both:**

- **Frontend job:** `npm run build` → deploy `dist/` to Cloudflare Pages
- **Backend job:** pytest → build Docker image → push to registry → deploy to K8s

**Linking React to backend:**

```ts
// apps/web/src/api/client.ts
const API_BASE = import.meta.env.VITE_API_URL ?? '';  // empty = Vite proxy in dev

fetch(`${API_BASE}/api/arrivals/${stopCode}`)
```

- Dev: `VITE_API_URL` unset → Vite proxy handles it
- Prod: `VITE_API_URL=https://api.yourdomain.com` set in GitHub Actions / Cloudflare build env
- FastAPI CORS allows `https://yourdomain.com`
- LTA `AccountKey` stays on the backend only — never in the browser

---

## DevOps toolchain

| Tool | When | Purpose |
|------|------|---------|
| **Docker** | Phase 2+ | Package api, web, worker; `docker compose` for local |
| **GitHub Actions** | Phase 6 | Managed CI — lint, test, build images on PR |
| **Jenkins** | Phase 6 | Self-hosted CI — same pipeline, feel the difference |
| **Kubernetes (kind/minikube)** | Phase 7 | Deploy web, api, worker, postgres, redis |
| **Prometheus + Grafana** | Phase 8 | Latency, traffic, cache hit rate dashboards |
| **k6** | Phase 9 | Load test cached vs uncached; find bottlenecks |
| **Cloudflare Pages** | After Part 2 | Static React hosting with custom domain |

### CI pipeline sketch

```yaml
# On every PR:
- ruff check (Python)
- eslint (React)
- pytest with mocked LTA (no AccountKey in CI)
- docker build api + worker + web (no push)

# On merge to main:
- build + tag Docker images
- push to local registry (or ghcr.io)
- deploy to kind cluster (or docker compose integration test)
```

### Kubernetes targets

| Deployment | Replicas | Notes |
|------------|----------|-------|
| `web` | 1–2 | nginx + React static files |
| `api` | 1–3 | FastAPI, scale under load |
| `worker` | 1 | single instance (avoid duplicate polling) |
| `postgres` | 1 | StatefulSet or Helm chart |
| `redis` | 1 | Deployment |

---

## Build phases

### Part 1 — Get it working (local, plain code)

#### Phase 1 — Minimal API + React shell
- [x] Scaffold FastAPI project (`apps/api`)
- [x] Shared LTA client in `packages/lta`
- [x] `GET /api/arrivals/{stop_code}` — call LTA v3, return normalized JSON
- [x] `GET /health`
- [x] Scaffold React app (`apps/web`) with Vite + TypeScript
- [x] Simple smoke-test UI (stop code input + arrival list + raw JSON)
- [x] Vite proxy to FastAPI
- [x] Register LTA DataMall API key; test with stop `83139`
- [x] 2 pytest tests with fixture JSON (mock LTA)
- [x] `.env.example`, `.gitignore`, README

**DevOps concept:** external API integration, env secrets, structured API design

---

#### Phase 2 — Containerize API
- [x] Dockerfile for `apps/api`
- [x] `.dockerignore`
- [x] Run API in Docker: `docker run -p 8000:8000 --env-file .env bus-api`
- [x] React still on Vite dev server (no Docker for frontend yet)

**DevOps concept:** containers, image layers, env injection

---

#### Phase 3 — Postgres + stop search + favorites
- [x] Add Postgres to `docker-compose.yml`
- [x] Alembic migrations for schema
- [x] `scripts/seed_bus_stops.py` — paginate LTA Bus Stops → Postgres
- [x] `GET /api/stops/search?q=...`
- [x] `GET /api/stops/{code}`
- [x] Favorites CRUD endpoints
- [x] Wire React `StopSearch` to real search API
- [x] Add `FavoriteButton` component

**DevOps concept:** multi-container compose, database migrations, data seeding

---

#### Phase 4 — Redis caching
- [ ] Add Redis to `docker-compose.yml`
- [ ] Cache layer in API: check Redis → LTA on miss → store with 30s TTL
- [ ] `cache_hit` field in response
- [ ] Track `active_stops` in Redis on each arrivals request
- [ ] Stale fallback when LTA is down
- [ ] Log cache hits/misses

**DevOps concept:** TTL caching, protecting external APIs, graceful degradation

---

#### Phase 5 — Background worker + history
- [ ] Worker service in `services/worker`
- [ ] Poll favorited + active stops every 60s
- [ ] Write to `arrival_snapshots` table
- [ ] `GET /api/history/{stop_code}?hours=24`
- [ ] Add worker to `docker-compose.yml`
- [ ] Full stack: `docker compose up` runs web + api + worker + postgres + redis

**DevOps concept:** background jobs, multi-service architecture, shared packages

---

#### Phase 5b — Containerize React
- [ ] Dockerfile for `apps/web` (build → nginx)
- [ ] Add `web` service to `docker-compose.yml`
- [ ] nginx proxies `/api` to `api` service internally
- [ ] Single entry point: `localhost:3000`

**DevOps concept:** multi-stage Docker builds, reverse proxy

---

### Part 2 — Devopify it

#### Phase 6 — CI/CD (GitHub Actions + Jenkins)
- [ ] GitHub Actions: lint + test + docker build on PR
- [ ] GitHub Actions: build + push images on merge to main
- [ ] Set up Jenkins locally (Docker agent)
- [ ] Replicate same pipeline in Jenkins
- [ ] Compare: managed (GitHub) vs self-hosted (Jenkins) trade-offs

**DevOps concept:** pipeline as code, automated testing, image registry

---

#### Phase 7 — Kubernetes
- [ ] Install kind or minikube locally
- [ ] K8s manifests (or Helm chart) for all services
- [ ] ConfigMaps for non-secret config
- [ ] Secrets for `LTA_ACCOUNT_KEY`, DB credentials
- [ ] Services + Ingress for routing
- [ ] Scale `api` to 2 replicas; observe load balancing

**DevOps concept:** orchestration, scaling, self-healing, declarative infra

---

#### Phase 8 — Monitoring
- [ ] Add Prometheus metrics to FastAPI (`/metrics`)
  - Request latency histogram
  - Cache hit/miss counter
  - LTA error counter
- [ ] Deploy Prometheus + Grafana to cluster
- [ ] Dashboard: latency, RPS, cache hit rate, LTA errors

**DevOps concept:** observability, SLIs, dashboards

---

#### Phase 9 — Load testing
- [ ] k6 script: hammer `/api/arrivals/{code}` — uncached (flush Redis first)
- [ ] k6 script: same test with warm cache
- [ ] Compare latency P50/P95/P99
- [ ] Watch Grafana during test — find bottleneck
- [ ] Document results

**DevOps concept:** performance testing, capacity planning, cache impact measurement

---

#### Phase 10 — Public deployment (optional)
- [ ] Buy domain
- [ ] Cloudflare Pages for React (`yourdomain.com`)
- [ ] Backend at `api.yourdomain.com` (K8s Ingress, Cloudflare Tunnel, or VPS)
- [ ] GitHub Actions deploys frontend to Cloudflare Pages on merge
- [ ] GitHub Actions deploys backend images to production cluster
- [ ] CORS + `VITE_API_URL` configured

**DevOps concept:** production deployment, DNS, TLS, split frontend/backend hosting

---

## Graduation project

After completing the bus app pipeline, apply the full toolchain to the existing **security-guard monitoring app** (already Dockerized and deployed):

- Same CI/CD patterns
- Same K8s deployment approach
- Same monitoring stack

Bus app = greenfield sandbox. Guard app = real portfolio payoff.

---

## Key decisions log

| Decision | Choice | Rationale |
|----------|--------|-----------|
| Bus app vs URL shortener vs photo sorter | Bus app | URL shortener too trivial; photo sorter had phone→web detour |
| Backend style | Real multi-service backend | Learning goal is DevOps, not a toy app |
| Frontend | React + Vite + TypeScript | User preference; deploys to Cloudflare Pages later |
| Backend language | Python + FastAPI | Great ecosystem for Prometheus, Alembic, async HTTP |
| Map in MVP | No | Scope guardrail; lat/long data exists but map is a separate feature |
| Cloud provider | Deferred | Everything local first; domain + Cloudflare Pages in Phase 10 |
| CI platforms | GitHub Actions + Jenkins | Compare managed vs self-hosted |
| Caching TTL | 30 seconds | Balances freshness (LTA updates every 20s) with API protection |
| Worker poll interval | 60 seconds | History doesn't need sub-minute granularity |
| Auth in MVP | Single default user | Keeps scope small; add real auth later if needed |
| LTA API version | v3 Bus Arrival | Current version per API guide v6.8 |
| Guard app timing | After bus app complete | Real deployed app = graduation, not sandbox |

---

## Next action

Start **Phase 1**: scaffold FastAPI + React, wire up one call to LTA Bus Arrival v3, show arrivals for a stop code in the browser.
