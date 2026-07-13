SHELL := /bin/bash

.PHONY: help up down logs ps restart build pull-models samples migrate shell-app shell-worker clean

help:
	@echo "Targets:"
	@echo "  up           - docker compose up -d --build"
	@echo "  down         - docker compose down"
	@echo "  logs         - tail logs from app + worker"
	@echo "  ps           - docker compose ps"
	@echo "  restart      - restart app + worker"
	@echo "  build        - rebuild app + worker images"
	@echo "  pull-models  - re-run ollama-init (idempotent)"
	@echo "  migrate      - run alembic upgrade head in app container"
	@echo "  samples      - generate synthetic GST invoice PDFs"
	@echo "  shell-app    - bash into app container"
	@echo "  shell-worker - bash into worker container"
	@echo "  clean        - remove containers + volumes (DESTRUCTIVE)"

up:
	docker compose up -d --build

down:
	docker compose down

logs:
	docker compose logs -f app worker

ps:
	docker compose ps

restart:
	docker compose restart app worker

build:
	docker compose build app worker

pull-models:
	docker compose run --rm ollama-init

migrate:
	docker compose exec app alembic upgrade head

samples:
	docker compose exec app python -m scripts.make_samples

shell-app:
	docker compose exec app /bin/bash

shell-worker:
	docker compose exec worker /bin/bash

clean:
	docker compose down -v
