# Docker Runtime

Docker is the intended local runtime for the full MVP stack.

## Verify Docker Desktop

Open Docker Desktop first, then verify the CLI is available:

```bash
docker --version
docker compose version
```

If `docker` is not found, Docker Desktop is installed but the CLI tools are not on your shell path. Enable/install command-line tools from Docker Desktop, then open a new terminal.

## Run Ridgeline Locally

From the project `code` folder:

```bash
docker compose up --build
```

Services:

- Frontend: http://localhost:5173
- API: http://localhost:8000
- Postgres: localhost:5432
- Redis: localhost:6379

## Smoke Test API

After the stack is running:

```bash
curl http://localhost:8000/health
curl -X POST http://localhost:8000/accrual-runs
```

## Run Tests

```bash
docker compose run --rm api python -m unittest discover backend/tests
```

## Run March Backtest

```bash
docker compose run --rm api python -m ridgeline.cli backtest-march
docker compose run --rm api python -m ridgeline.cli backtest-march --calibrated
```

## Stop Services

```bash
docker compose down
```

To remove database volumes too:

```bash
docker compose down -v
```

