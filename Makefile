TOOLS := docker compose run --rm tools
TEST_COMPOSE := docker compose -p nevis-test -f docker-compose.yml -f docker-compose.test.yml
TEST_OLLAMA_VOLUME := nevis-test-ollama-models

.DEFAULT_GOAL := help
.PHONY: help build env up down clean logs ps shell lint format typecheck test-unit test-component test-integration check lock

help:
	@printf '%s\n' \
		'make help              List the targets' \
		'make build             Build the dev and runtime images' \
		'make env               Create .env with a random API key (never overwrites)' \
		'make up                Create .env if missing, build the api image and start the stack, waiting until opensearch, ollama and the api are healthy' \
		'make down              Stop the stack, keeping data' \
		'make clean             Stop the stack and delete all data and models' \
		'make logs              Follow the service logs' \
		'make ps                Show service status' \
		'make shell             Shell in the tools container' \
		'make lint              ruff check and ruff format --check' \
		'make format            ruff format' \
		'make typecheck         mypy in strict mode' \
		'make test-unit         Unit tests' \
		'make test-component    Component tests' \
		'make test-integration  Integration tests against a separate stack; Ollama models are kept in nevis-test-ollama-models' \
		'make check             lint, typecheck, unit and component tests, 90% coverage minimum' \
		'make lock              Regenerate uv.lock after changing pyproject.toml'

build:
	docker compose build tools api

env: .env

.env:
	key=$$(docker compose run --rm -T tools python -c 'import secrets; print(secrets.token_hex(32))') && \
		sed "s/^API_KEYS=.*/API_KEYS=$$key/" .env.example > .env

up: .env
	docker compose build api
	docker compose up -d --wait --force-recreate api
	docker compose up -d --wait

down:
	docker compose down

clean:
	docker compose down -v

logs:
	docker compose logs -f

ps:
	docker compose ps

shell:
	$(TOOLS) bash

lint:
	$(TOOLS) ruff check
	$(TOOLS) ruff format --check

format:
	$(TOOLS) ruff format

typecheck:
	$(TOOLS) mypy

test-unit:
	$(TOOLS) pytest -m unit

test-component:
	$(TOOLS) pytest -m component

test-integration:
	docker volume create $(TEST_OLLAMA_VOLUME) >/dev/null
	$(TEST_COMPOSE) up -d --wait opensearch ollama && \
		$(TEST_COMPOSE) run --rm tools pytest -m integration; \
		status=$$?; $(TEST_COMPOSE) down -v; exit $$status

check: lint typecheck
	$(TOOLS) pytest -m "unit or component" --cov

lock:
	$(TOOLS) uv lock
