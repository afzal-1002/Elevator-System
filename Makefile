.PHONY: docker-up docker-down docker-clean migrate seed test lint typecheck

docker-up docker\:up:
	bash scripts/docker.sh up

docker-down docker\:down:
	bash scripts/docker.sh down

docker-clean docker\:clean:
	bash scripts/docker.sh clean

migrate:
	docker compose exec api alembic upgrade head

seed:
	docker compose exec api python -m app.database.seed

test:
	docker compose exec api pytest -q
	npm test

lint:
	docker compose exec api ruff check app tests
	npm run lint

typecheck:
	npm run typecheck
	docker compose exec api python -m compileall app
