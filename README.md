# Ridgeline-Foods-Accruals

Finance Engineer Cup project for a freight accrual system at Ridgeline Foods.

This repo contains the first executable slice of the Ridgeline freight accrual architecture:

- A static prototype dashboard at the repo root.
- A Vite React frontend shell under `frontend/`.
- A Python backend package under `backend/`.
- A deterministic rating engine using the real Ridgeline CSVs in `../plan/raw_data`.
- Docker Compose services for the frontend, FastAPI, Postgres, Redis, and an RQ worker.

## Run With Docker

Open Docker Desktop first, then run from this repo root:

```bash
docker compose up --build
```

Services:

- Frontend: http://localhost:5173
- API: http://localhost:8000
- API health check: http://localhost:8000/health
- Postgres: localhost:5432
- Redis: localhost:6379

If the terminal says `docker: command not found`, Docker Desktop is installed but its CLI tools are not on your shell path yet. In Docker Desktop, enable/install the command-line tools, then open a new terminal and retry:

```bash
docker --version
docker compose version
```

Stop the stack with `Ctrl+C`, or from another terminal:

```bash
docker compose down
```

To reset database state completely:

```bash
docker compose down -v
```

## Backend Tests

The preferred path is to run tests inside the backend container once Docker is available:

```bash
docker compose run --rm api python -m unittest discover backend/tests
```

The lightweight local-Python path also works for the deterministic core because those tests do not require FastAPI:

```bash
PYTHONPATH=backend python3 -m unittest discover backend/tests
```

## March Backtest

Create the March shipment-like fixture from historical invoice rows:

```bash
PYTHONPATH=backend python3 -m ridgeline.cli create-march-fixture
```

Run raw and calibrated March backtests:

```bash
PYTHONPATH=backend python3 -m ridgeline.cli backtest-march
PYTHONPATH=backend python3 -m ridgeline.cli backtest-march --calibrated
```

Or run the same commands through Docker:

```bash
docker compose run --rm api python -m ridgeline.cli backtest-march
docker compose run --rm api python -m ridgeline.cli backtest-march --calibrated
```

The backtest write-up is in `../plan/march_backtest_results.md`.

## Prototype Dashboard

The original static prototype still exists at the repo root. It is useful as a visual reference, but the active MVP direction is the Dockerized Vite/FastAPI app.

## Current Backend Scope

The first backend slice includes:

- CSV parsers for shipments, historical invoices, and Denise baselines.
- Hand-verified initial carrier configs for Peak, Heartland, and Coastal.
- Shared deterministic rating engine.
- April 2026 demo accrual endpoint.
- CSV export helpers.

Persistence, real upload handling, AI config drafting, and frontend/API integration are the next implementation slices.
