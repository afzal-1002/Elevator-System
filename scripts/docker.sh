#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

COMPOSE=(docker compose -f docker-compose.yml --project-name cityfix)

ensure_env() {
  if [[ ! -f .env ]]; then
    echo "No .env found. Copying .env.example..."
    cp .env.example .env
  fi
}

wait_for_postgres() {
  echo "Waiting for PostgreSQL to become healthy..."
  local retries=40
  until "${COMPOSE[@]}" exec -T postgres pg_isready -U "${POSTGRES_USER:-liftuj}" -d "${POSTGRES_DB:-liftuj}" >/dev/null 2>&1; do
    retries=$((retries - 1))
    if [[ $retries -le 0 ]]; then
      echo "PostgreSQL did not become ready in time." >&2
      exit 1
    fi
    sleep 2
  done
  echo "PostgreSQL is healthy."
}

cmd_up() {
  ensure_env
  set -a
  # shellcheck disable=SC1091
  source .env
  set +a

  echo "Building and starting Liftuj services..."
  "${COMPOSE[@]}" build
  "${COMPOSE[@]}" up -d postgres
  wait_for_postgres

  echo "Running database migrations..."
  "${COMPOSE[@]}" run --rm --no-deps api alembic upgrade head

  echo "Seeding development data if needed..."
  "${COMPOSE[@]}" run --rm --no-deps api python -m app.database.seed

  echo "Starting API, portal, and backoffice..."
  "${COMPOSE[@]}" up -d api portal backoffice

  if [[ -n "${TELEGRAM_BOT_TOKEN:-}" ]]; then
    echo "Starting the Telegram bot..."
    "${COMPOSE[@]}" up -d bot
  else
    echo "TELEGRAM_BOT_TOKEN is not set — skipping the Telegram bot. Set it in .env and run"
    echo "'docker compose up -d bot' (or re-run this script) once you have one from @BotFather."
  fi

  echo
  echo "Liftuj is starting."
  echo "  Portal:     http://localhost:3000"
  echo "  Backoffice: http://localhost:3001"
  echo "  API:        http://localhost:8000"
  echo "  API docs:   http://localhost:8000/docs"
}

cmd_down() {
  echo "Stopping Liftuj services (PostgreSQL data is preserved)..."
  "${COMPOSE[@]}" stop
  "${COMPOSE[@]}" rm -f
  echo "Stopped. Volume cityfix_pgdata was left intact."
}

cmd_clean() {
  echo "This will stop Liftuj, remove containers, networks, volumes, and local build artifacts."
  read -r -p "Type 'yes' to continue: " confirm
  if [[ "$confirm" != "yes" ]]; then
    echo "Aborted."
    exit 0
  fi
  "${COMPOSE[@]}" down -v --remove-orphans --rmi local || true
  docker volume rm cityfix_pgdata cityfix_uploads 2>/dev/null || true
  rm -rf apps/portal/.next apps/backoffice/.next apps/api/.pytest_cache apps/api/.ruff_cache
  echo "Liftuj Docker environment has been reset."
}

usage() {
  echo "Usage: $0 {up|down|clean}"
  exit 1
}

case "${1:-}" in
  up) cmd_up ;;
  down) cmd_down ;;
  clean) cmd_clean ;;
  *) usage ;;
esac
