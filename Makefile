SHELL := /bin/bash
.DEFAULT_GOAL := help

VENV := .venv
BIN := $(VENV)/bin
PY_PACKAGES := apps/api apps/worker apps/ussd apps/device-sim packages/rules/python
PY_SOURCES := apps packages/rules/python infra
COMPOSE := docker compose --env-file .env -f infra/docker-compose.yml

.PHONY: help install install-py install-js lock up up-docker down-docker migrate check check-py check-js format

help:
	@grep -E '^[a-z-]+:.*##' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  %-14s %s\n", $$1, $$2}'

install: install-py install-js ## Install every dependency from the lockfiles

install-py:
	test -d $(VENV) || python3 -m venv $(VENV)
	$(BIN)/pip install -q --require-hashes -r requirements/dev.txt
	$(BIN)/pip install -q --no-deps $(foreach p,$(PY_PACKAGES),-e $(p))

install-js:
	npm ci

lock: ## Rebuild the Python lockfile from requirements/*.in
	$(BIN)/pip-compile -q --generate-hashes --allow-unsafe --strip-extras -o requirements/dev.txt requirements/dev.in

up: ## Check that the services named in .env are reachable (native install)
	cd apps/api && ../../$(BIN)/python ../../infra/check_services.py

up-docker: ## Start postgres, redis and mailpit in containers instead
	$(COMPOSE) up -d --wait

down-docker:
	$(COMPOSE) down

migrate: ## Apply database migrations
	cd apps/api && ../../$(BIN)/alembic upgrade head

format: ## Rewrite files to the house format
	$(BIN)/ruff format .
	$(BIN)/ruff check --fix .
	npm run format

.PHONY: contracts contracts-check
contracts: ## Regenerate the OpenAPI file and the types in packages/contracts
	node packages/contracts/scripts/contracts.mjs write

contracts-check: ## Fail when packages/contracts is out of date with the API
	node packages/contracts/scripts/contracts.mjs check

check: check-py check-js contracts-check ## Format, lint, types and tests for every app

check-py:
	$(BIN)/ruff format --check .
	$(BIN)/ruff check .
	$(BIN)/mypy $(PY_SOURCES)
	$(BIN)/lint-imports
	$(BIN)/pytest

check-js:
	npm run format:check
	npm run lint
	npm run types
	npm test
