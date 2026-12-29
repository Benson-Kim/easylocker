SHELL := /bin/bash
.DEFAULT_GOAL := help

VENV := .venv
BIN := $(VENV)/bin
PY_PACKAGES := apps/api apps/worker apps/ussd apps/device-sim packages/rules/python
PY_SOURCES := apps packages/rules/python infra
TOOLS := .make
PART_REPORT := $(TOOLS)/part.json
TOOLS_BIN := $(TOOLS)/bin
TOOLS_VENV := $(TOOLS)/dist/venv
TOOLS_READY := $(TOOLS_VENV)/.installed
PIP_COMPILE := $(BIN)/pip-compile -q --generate-hashes --allow-unsafe --strip-extras $(foreach p,$(UPGRADE),--upgrade-package $(p))
COMPOSE := docker compose --env-file .env -f infra/docker-compose.yml

.PHONY: app-and-server check-code tests count-tests test-times
.PHONY: help install install-py install-js lock up up-docker down-docker db-start db-stop migrate check check-py check-js format lock-tools tools build-web audit secrets workflows verify-pins ci

help:
	@grep -E '^[a-z-]+:.*##' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  %-14s %s\n", $$1, $$2}'

install: install-py install-js ## Install every dependency from the lockfiles

install-py:
	test -d $(VENV) || python3 -m venv $(VENV)
	$(BIN)/pip install -q --require-hashes -r requirements/dev.txt
	$(BIN)/pip install -q --no-deps --no-build-isolation $(foreach p,$(PY_PACKAGES),-e $(p))

install-js:
	npm ci

lock: ## Rebuild the Python lockfile; UPGRADE="name ..." moves those packages
	$(PIP_COMPILE) -o requirements/dev.txt requirements/dev.in

lock-tools: ## Rebuild the CI tools lockfile; takes UPGRADE like lock
	$(PIP_COMPILE) -o .github/requirements/tools.txt .github/requirements/tools.in

up: ## Check that the services named in .env are reachable (native install)
	cd apps/api && ../../$(BIN)/python ../../infra/check_services.py

up-docker: ## Start postgres, redis and mailpit in containers instead
	$(COMPOSE) up -d --wait

down-docker:
	$(COMPOSE) down

db-start: ## Start a project-local Postgres under .local/ (DB_PORT overrides the port)
	cd apps/api && ../../$(BIN)/python -m devdb.local start

db-stop: ## Stop the project-local Postgres; its data is kept
	cd apps/api && ../../$(BIN)/python -m devdb.local stop

migrate: ## Apply database migrations as the owner role in MIGRATION_DATABASE_URL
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

check-py: check-code tests

check-code: ## Format, lint, types and import rules of the Python code
	$(BIN)/ruff format --check .
	$(BIN)/ruff check .
	$(BIN)/mypy $(PY_SOURCES)
	$(BIN)/lint-imports

tests: ## Run the Python tests; PART=2/4 runs the second of four parts
	$(if $(PART),PYTHONPATH=.github/scripts) $(BIN)/pytest $(if $(PART),-p part_of_tests --durations=20 --part $(PART) --part-times .github/test-times.json --part-report $(PART_REPORT))

count-tests: ## Print how many Python tests there are
	@set -o pipefail; $(BIN)/pytest -q --collect-only | awk -F': ' '/^[^ ]+\.py: [0-9]+$$/ { n += $$2 } END { print n }'

app-and-server: ## Run the field app, screens and all, against this server
	cd apps/api && ../../$(BIN)/python -m devdb.stage npx vitest run --project field apps/field/src/realServer.test.tsx

test-times: ## Take the times that divide the tests from a run on GitHub, RUN=<id>
	set -o pipefail; gh run view $(RUN) --log | python3 .github/scripts/read_test_times.py > $(TOOLS)/test-times.json
	mv $(TOOLS)/test-times.json .github/test-times.json

check-js:
	npm run format:check
	npm run lint
	npm run types
	npm test

$(TOOLS_READY): .github/requirements/tools.txt
	test -d $(TOOLS_VENV) || python3 -m venv $(TOOLS_VENV)
	$(TOOLS_VENV)/bin/pip install -q --only-binary :all: --require-hashes -r $<
	touch $@

tools: $(TOOLS_READY) ## Install the pinned CI tools, including pre-commit

build-web: ## Build the web app
	npm run build --workspace @easylocker/web

audit: $(TOOLS_READY) ## Fail on open advisories, pre-releases and a broken lockfile
	$(TOOLS_VENV)/bin/python .github/scripts/check_stable_versions.py
	$(TOOLS_VENV)/bin/python .github/scripts/check_node_lockfile.py
	mkdir -p $(TOOLS)/reports
	npm audit --json > $(TOOLS)/reports/npm.json || true
	$(TOOLS_VENV)/bin/pip-audit --disable-pip --require-hashes -r requirements/dev.txt -f json > $(TOOLS)/reports/python.json || true
	$(TOOLS_VENV)/bin/python .github/scripts/check_audits.py --npm $(TOOLS)/reports/npm.json --python $(TOOLS)/reports/python.json --exceptions .github/audit-exceptions.json

secrets: ## Scan commits and working files with gitleaks
	.github/scripts/install-tool.sh gitleaks $(TOOLS_BIN)
	.github/scripts/scan-secrets.sh $(TOOLS_BIN)/gitleaks

workflows: $(TOOLS_READY) ## Lint workflows and fail on unpinned actions and images
	$(TOOLS_VENV)/bin/python .github/scripts/check_action_pins.py
	.github/scripts/install-tool.sh actionlint $(TOOLS_BIN)
	$(TOOLS_BIN)/actionlint

verify-pins: $(TOOLS_READY) ## Compare every action pin with its tag on GitHub
	set -o pipefail; $(TOOLS_VENV)/bin/python .github/scripts/check_action_pins.py --list | .github/scripts/verify-pins.sh

ci: check build-web secrets audit workflows ## Run everything the pull-request workflow runs
