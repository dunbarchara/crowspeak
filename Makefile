# Local mirror of the CI jobs in .github/workflows/ci.yml.
# CI is still the source of truth; these targets just let you catch failures before pushing.
#
# Usage:
#   make install           # one-time: npm ci, uv sync + install git hooks
#   make api               # run the engine server on localhost:8000 (needs apps/api/.env)
#   make web               # run the web app on localhost:5173
#   make check             # everything CI runs
#   make check-pre-commit  # hooks only (gitleaks, hygiene)
#   make check-web         # lint, format check, build (tsc), vitest, npm audit
#   make check-api         # ruff, pytest (offline; no model calls)
#
# Prerequisites: node/npm, uv, pre-commit.

ifeq ($(OS),Windows_NT)
SHELL := C:/Program Files/Git/bin/bash.exe
endif

.PHONY: install api web check check-pre-commit check-web check-api

install:
	npm --prefix apps/web ci
	uv sync --frozen --project apps/api
	pre-commit install

check: check-pre-commit check-web check-api

# ─── run ──────────────────────────────────────────────────────────────────────
# Two terminals. `make api` with LLM_PROVIDER=azure spends real money per message.
api:
	uv run --project apps/api python -m crowspeak_api

web:
	npm --prefix apps/web run dev

# ─── api ──────────────────────────────────────────────────────────────────────
check-api:
	cd apps/api && uv run ruff check . && uv run ruff format --check . && uv run pytest

# ─── pre-commit ───────────────────────────────────────────────────────────────
check-pre-commit:
	pre-commit run --all-files

# ─── web ──────────────────────────────────────────────────────────────────────
check-web:
	@echo "── oxlint ──"
	npm --prefix apps/web run lint
	@echo "── prettier ──"
	npm --prefix apps/web run format:check
	@echo "── build (tsc + vite) ──"
	npm --prefix apps/web run build
	@echo "── vitest ──"
	npm --prefix apps/web test
	@echo "── npm audit ──"
	npm --prefix apps/web audit --audit-level=high --omit=dev
