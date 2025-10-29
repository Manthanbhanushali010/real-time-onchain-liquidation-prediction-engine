# LiquidWatch Pro

Real-time on-chain liquidation prediction engine with a FastAPI backend and a React/TypeScript dashboard. Uses Kafka, Redis, and ClickHouse for streaming, caching, and analytics. Includes Prometheus and Grafana for monitoring.

## Features

- Real-time blockchain ingest (demo and prod variants)
- Position tracking and alerting endpoints
- ONNX-based ML inference service (wiring present; model optional)
- React dashboard with live data via REST/WebSocket
- Docker Compose stacks for dev and production

## Tech Stack

- Backend: Python, FastAPI, WebSockets
- Data Infra: Kafka, Redis, ClickHouse
- Frontend: React, TypeScript, Tailwind CSS
- ML: scikit-learn, LightGBM, onnxruntime
- Monitoring: Prometheus, Grafana

## Repository Layout

- `src/`: FastAPI app, services, models
- `frontend/`: React dashboard
- `docker-compose.yml`: Dev/local stack
- `docker-compose.prod.yaml`: Production stack with nginx
- `prometheus-config/`, `grafana-config/`, `clickhouse-config/`, `clickhouse-users/`: infra config
- `models/`: place ML models (e.g., `liquidation_predictor.onnx`)

## Prerequisites

- Python 3.9+
- Node.js 18+
- Docker + Docker Compose

## Quickstart (Development)

1) Install backend deps

```bash
pip install -r requirements.txt
```

2) Start infra (optional for demo-only run)

```bash
docker-compose up -d zookeeper kafka redis clickhouse prometheus grafana
```

3) Run the API

```bash
python -m src.main
# or: uvicorn src.main:app --reload --host 0.0.0.0 --port 8000
```

4) Run the frontend

```bash
cd frontend
npm install
npm run dev
```

5) Open the dashboard: http://localhost:3000

API docs: http://localhost:8000/docs

## Quickstart (Production)

1) Copy env and set secrets

```bash
cp env.prod.example .env
# Edit .env to set ETHEREUM_RPC_URL, ETHEREUM_WS_URL, COINGECKO_API_KEY, JWT_SECRET_KEY, etc.
```

2) Start the full stack

```bash
docker-compose -f docker-compose.prod.yaml --env-file .env up -d --build
# or: ./start-prod.sh
# for local TLS-less reverse proxy: ./start-prod-local.sh
```

3) Access services

- Dashboard: http://localhost
- API: http://localhost/api (proxied) or http://localhost:8000
- API Docs: http://localhost:8000/docs
- Prometheus: http://localhost:9090
- Grafana: http://localhost:3001 (admin/admin)
- ClickHouse: http://localhost:8123

## Configuration

Common environment variables (see `.env` and compose files):

```env
# Blockchain
ETHEREUM_RPC_URL=
ETHEREUM_WS_URL=

# External APIs
COINGECKO_API_KEY=

# API/Auth
JWT_SECRET_KEY=
API_HOST=0.0.0.0
API_PORT=8000

# Frontend
REACT_APP_API_URL=http://localhost:8000
```

Service URLs inside Docker use container names (`kafka`, `redis`, `clickhouse`). Local development uses host ports.

## Useful Endpoints

- Health: `GET /health`
- System status: `GET /system/status`
- Login (demo): `POST /auth/login` → returns `demo_token` for admin/admin
- Alerts: `GET /alerts` (Bearer `demo_token`)
- Positions: `GET /positions` (Bearer `demo_token`)
- Model performance: `GET /model/performance` (Bearer `demo_token`)
- WebSockets: `/ws/alerts`, `/ws/market`

## Notes

- The repo includes both demo data flows and production-ready wiring. Some production features (e.g., on-chain ingest, model files) require valid API keys and a populated `models/` directory.
- ClickHouse, Prometheus, and Grafana dashboards are provision-ready; customize configs in their respective folders.

## License

MIT

## Troubleshooting

- Services won’t start
  - Ensure Docker Desktop is running and ports 8000, 3000, 9090, 3001, 8123 are free
  - Check logs: `docker-compose -f docker-compose.prod.yaml logs -f`
- API unhealthy in prod
  - Verify `.env` values (RPC URLs, keys) and that Kafka/Redis/ClickHouse are healthy
  - Hit health: `curl http://localhost:8000/health`
- No data on dashboard
  - For dev, endpoints serve demo data—open API docs and test endpoints
  - For prod, confirm RPC connectivity and credentials; check backend logs

## Useful Commands

```bash
# Dev stack (select services)
docker-compose up -d zookeeper kafka redis clickhouse prometheus grafana

# Full prod stack
docker-compose -f docker-compose.prod.yaml --env-file .env up -d --build

# Logs
docker-compose -f docker-compose.prod.yaml logs -f api
docker-compose -f docker-compose.prod.yaml logs -f kafka

# Stop and clean
docker-compose -f docker-compose.prod.yaml down -v
```

## API Examples

```bash
# Login (demo)
curl -s -X POST http://localhost:8000/auth/login \
  -H 'content-type: application/json' \
  -d '{"username":"admin","password":"admin"}'

# Use the returned access_token as Bearer token
TOKEN=demo_token

# System status
curl -s http://localhost:8000/system/status | jq

# Alerts (protected)
curl -s http://localhost:8000/alerts -H "authorization: Bearer $TOKEN" | jq

# Positions (protected)
curl -s 'http://localhost:8000/positions?limit=20' -H "authorization: Bearer $TOKEN" | jq
```

## Monitoring

- Prometheus: http://localhost:9090
- Grafana: http://localhost:3001 (admin/admin)
- ClickHouse UI (HTTP): http://localhost:8123

## Data & Storage

- Volumes are defined in the compose files for Kafka, Redis, ClickHouse, Prometheus, Grafana
- ClickHouse database: `liquidwatch` (see compose). You can query via HTTP:

```bash
curl 'http://localhost:8123/?query=SHOW%20DATABASES'
```

## Frontend Notes

- The frontend reads `REACT_APP_API_URL`; in containers it defaults to `http://localhost:8000`
- During local dev, ensure CORS is open (it is in `src/main.py`); lock down for production

## Security

- Change `JWT_SECRET_KEY` in `.env` for production
- Put nginx with TLS in front (already included in prod compose; add certs under `ssl/`)