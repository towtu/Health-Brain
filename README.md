# HealthBrain

ML-powered infrastructure health monitoring for TrackBing, Lakbay, and Genesis apps. Part of the [SentinelStack](https://github.com/towtu) ecosystem.

![Python](https://img.shields.io/badge/Python-3.11+-blue) ![FastAPI](https://img.shields.io/badge/FastAPI-0.115-green) ![React](https://img.shields.io/badge/React-18-61dafb) ![scikit-learn](https://img.shields.io/badge/scikit--learn-1.6-orange)

## What it does

HealthBrain monitors your deployed apps in real-time and detects anomalies using machine learning:

- **Vercel** — TrackBing, Lakbay, Genesis frontends (deploy status, response time, uptime)
- **Supabase** — TrackBing & Lakbay databases (REST/Auth/Storage latency, availability)
- **Render** — Genesis backend (deploy status, suspension state, response time)

### Features

- **Real-time monitoring** — Collects metrics every 15 seconds from Vercel, Supabase, and Render APIs
- **Anomaly detection** — Isolation Forest ML model + rule-based fallback scoring (0-100 scale)
- **3D service graph** — Interactive dependency visualization with health-colored nodes
- **WebSocket live updates** — Dashboard updates in real-time without page refresh
- **Alert system** — Auto-creates/resolves alerts when anomaly scores cross thresholds
- **Time-to-failure prediction** — Exponential curve fitting to predict when a service might fail

### Architecture

```
┌─────────────┐    ┌──────────────┐    ┌──────────────┐
│   Vercel    │    │   Supabase   │    │    Render    │
│  (3 apps)   │    │   (2 DBs)    │    │  (1 backend) │
└──────┬──────┘    └──────┬───────┘    └──────┬───────┘
       │                  │                   │
       └──────────┬───────┴───────────────────┘
                  │
         ┌────────▼────────┐
         │  FastAPI Backend │  ← Collectors + ML Scorer
         │    (port 8001)   │
         └────────┬────────┘
                  │ WebSocket
         ┌────────▼────────┐
         │  React Frontend  │  ← 3D Graph + Dashboard
         │    (port 3001)   │
         └─────────────────┘
```

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | Python, FastAPI, SQLAlchemy (async), SQLite/PostgreSQL |
| ML | scikit-learn (Isolation Forest), scipy (TTF prediction) |
| Frontend | React 18, 3d-force-graph, Recharts, Vite |
| Real-time | WebSocket (native) |
| Infra | Docker Compose, Celery + Redis (optional) |

## Quick Start

### 1. Clone and configure

```bash
git clone https://github.com/towtu/Health-Brain.git
cd Health-Brain
cp .env.example backend/.env
```

Edit `backend/.env` and add your API keys:

```env
VERCEL_TOKEN=your_vercel_token
SUPABASE_TRACKBING_ANON_KEY=your_key
SUPABASE_LAKBAY_ANON_KEY=your_key
RENDER_API_KEY=your_render_key
```

### 2. Install dependencies

```bash
# Backend
cd backend
pip install -r requirements.txt

# Frontend
cd ../frontend
npm install
```

### 3. Run

**Terminal 1 — Backend:**
```bash
cd backend
python -m uvicorn app.main:app --host 0.0.0.0 --port 8001
```

**Terminal 2 — Frontend:**
```bash
cd frontend
npm run dev
```

Open **http://localhost:3001**

### Docker (alternative)

```bash
docker compose up --build
```

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/services` | List all services with health |
| GET | `/api/services/{id}/health` | Detailed health + TTF prediction |
| GET | `/api/services/{id}/history` | Metric history (default 60 min) |
| GET | `/api/graph` | Service dependency graph |
| GET | `/api/alerts` | Active/resolved alerts |
| POST | `/api/alerts/{id}/acknowledge` | Acknowledge an alert |
| WS | `/ws/graph` | Real-time graph updates |

## Scoring

Services are scored 0-100 (0 = healthy, 100 = critical):

| Score | Status | Meaning |
|-------|--------|---------|
| 0-14 | Healthy | All systems normal |
| 15-39 | Degraded | Minor issues detected |
| 40-69 | Warning | Significant problems |
| 70-100 | Critical | Service failure likely |

**Rule-based triggers:**
- Service down → +40
- HTTP 500+ → +30
- Response time > 5s → +35
- Response time > 3s → +20
- Deploy failed → +15
- Render suspended → +40

## Apps Monitored

| App | Platform | What's tracked |
|-----|----------|---------------|
| [TrackBing](https://track-bing.vercel.app) | Vercel + Supabase | Food/fitness tracker |
| [Lakbay](https://lakbay-eosin.vercel.app) | Vercel + Supabase | Travel planner |
| [Genesis](https://genesis-woad.vercel.app) | Vercel + Render | Todo/project management |

## License

MIT
