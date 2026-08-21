# Elevator System

Liftuj is an elevator service platform for a technician team maintaining elevators across housing co-op buildings. Residents report a problem by picking their building and elevator — no account, no login — and choosing Emergency ("someone is stuck", jumps the dispatch queue to the nearest technician) or Normal service (door issues, lights, noise, inspections). They can then track the report's live status with no login, just the link they were given.

## Architecture

Docker services:

- `cityfix-portal` — Next.js 16 public resident portal at http://localhost:3000
- `cityfix-backoffice` — Next.js 16 staff console at http://localhost:3001
- `cityfix-api` — FastAPI backend at http://localhost:8000
- `cityfix-bot` — Telegram bot, the same report flow as the portal but in chat; only starts if `TELEGRAM_BOT_TOKEN` is set
- `cityfix-postgres` — PostgreSQL 16

There is no AI in this system — dispatch is a plain nearest/least-busy rule (see `services/dispatch.py`).

```text
Resident browser (no login)      Staff browser (login required)      Telegram
        ↓                                ↓                              ↓
   portal :3000                  backoffice :3001                    bot
        ↓                                ↓                              ↓
                             api :8000
                                ↓
                             postgres
```

## Technology stack

- Next.js 16, TypeScript, App Router, Tailwind CSS, TanStack Query, Zustand
- Free Google Maps HTML embeds for building locations
- FastAPI, SQLAlchemy 2, Alembic, Pydantic, PostgreSQL, JWT HTTP-only cookies (staff auth only)

## Project structure

```text
cityfix-ai/
├── apps/portal
├── apps/backoffice
├── apps/api
├── apps/bot
├── infrastructure/postgres
├── scripts/docker.sh
├── docker-compose.yml
└── Makefile
```

## Requirements

- Docker and Docker Compose
- Node.js 20+ (for local frontend development)
- Python 3.12+ (for local API development)

## Environment setup

```bash
cp .env.example .env
```

Do not commit real secrets. Generate a unique `JWT_SECRET` before any shared or production use.

## Maps

Maps use a free Google Maps HTML embed. No API key is required.

## How to start everything

```bash
make docker:up
```

or

```bash
npm run docker:up
```

On Windows PowerShell:

```powershell
./scripts/docker.ps1 up
```

This builds images, starts PostgreSQL, waits for health, runs migrations, seeds development data, and starts the API and both frontends.

## How to stop everything

```bash
make docker:down
```

PostgreSQL data is preserved.

## How to reset everything

```bash
make docker:clean
```

This asks for confirmation, then removes containers, networks, volumes, and local build artifacts.

## Migrations

```bash
make migrate
```

## Seed data

```bash
make seed
```

Development seed data is created automatically on first API startup when `SEED_ON_STARTUP=true`.

## Testing

```bash
cd apps/api
pip install -e ".[dev]"
pytest
```

Frontend:

```bash
npm test
```

## Default development accounts

Password for every seeded staff account: `ElevatorFix!dev`

Never use these credentials in production. Residents never have accounts — the portal has no login.

| Role | Email |
|------|-------|
| Admin | admin@elevatorfix.local |
| Technician | marek.tech@elevatorfix.local |
| Technician | ola.tech@elevatorfix.local |
| Technician | piotr.tech@elevatorfix.local |
| Technician | kasia.tech@elevatorfix.local |
| Technician | tomek.tech@elevatorfix.local |

## API documentation

- OpenAPI UI: http://localhost:8000/docs
- Health: http://localhost:8000/health

## Local development without Docker

API:

```bash
cd apps/api
python -m venv .venv
.venv/Scripts/activate
pip install -e ".[dev]"
set DATABASE_URL=postgresql+asyncpg://elevatorfix:elevatorfix_dev_password@localhost:5432/elevatorfix
alembic upgrade head
python -m app.database.seed
uvicorn app.main:app --reload --port 8000
```

Frontends:

```bash
npm install
npm run dev:portal
npm run dev:backoffice
```
