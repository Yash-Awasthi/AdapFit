# One place for the commands in docs/ONBOARDING.md and CI. Each target wraps an
# existing command; nothing here is a second implementation (plan m3.4).
#
# Windows: run from Git Bash. `make` is not installed by default there
# (`winget install ezwinports.make` or use WSL) — the raw commands still work.

SHELL := /bin/sh
BACKEND := backend
MOBILE := mobile

.PHONY: help dev test lint verify e2e seed migrate docs changelog hooks clean

help:
	@echo "make dev      start Postgres + backend (docker compose) and Expo"
	@echo "make test     backend test suite with coverage gate"
	@echo "make lint     ruff + mypy manifest + biome + tsc"
	@echo "make verify   everything CI runs on a push (except the emulator job)"
	@echo "make e2e      Maestro flows on an attached Android device"
	@echo "make seed     demo data through the running API"
	@echo "make docs     regenerate docs that must not drift"
	@echo "make migrate  apply supabase/migrations to DATABASE_URL"
	@echo "make changelog regenerate the Unreleased section from commits"
	@echo "make hooks    point git at .githooks (commit message check)"

dev:
	docker compose up --build -d
	cd $(MOBILE) && npx expo start

test:
	cd $(BACKEND) && uv run python -m pytest tests -q -p no:warnings \
		--cov=app --cov-branch --cov-report=json:coverage-summary.json
	cd $(BACKEND) && uv run python -m scripts.coverage_gate coverage-summary.json

lint:
	cd $(BACKEND) && uv run ruff check app scripts tests
	cd $(BACKEND) && uv run ruff format --check app scripts tests
	cd $(BACKEND) && uv run python -m scripts.typecheck
	cd $(MOBILE) && npx tsc --noEmit
	cd $(MOBILE) && npx biome lint --diagnostic-level=error .

verify: lint
	cd $(BACKEND) && uv run python -m scripts.audit_service_state --check
	cd $(MOBILE) && npm run verify

e2e:
	cd $(MOBILE) && sh e2e/run.sh

seed:
	cd $(BACKEND) && uv run python scripts/seed_demo.py
	curl -fsS -X POST http://localhost:8000/seed-demo || true

migrate:
	cd $(BACKEND) && uv run python -m scripts.apply_migrations

docs:
	cd $(BACKEND) && uv run python -m scripts.openapi_contract --write
	cd $(BACKEND) && uv run python -m scripts.gen_api_fixtures
	cd $(BACKEND) && uv run python -m scripts.gen_ts_types
	cd $(MOBILE) && npm run check:api

changelog:
	node scripts/changelog.mjs --write

hooks:
	git config core.hooksPath .githooks
