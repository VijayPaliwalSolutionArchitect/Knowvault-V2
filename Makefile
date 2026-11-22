# =============================================================================
# KnowVault V3 — Makefile
# Owner: SHIVAM ITCS (Vijay) · Doctrine: Every repeatable action is a target.
# =============================================================================

.PHONY: help install dev dev-web simulate test evals lint db-init docker-up docker-down

help: ## Show available Makefile targets
	@grep -E '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-16s\033[0m %s\n", $$1, $$2}'

install: ## Install pinned Python dependencies
	python -m pip install --upgrade pip
	python -m pip install -r services/api/requirements.txt

dev: ## Run Python API in SIMULATE mode (port 8090)
	python -m uvicorn services.api.app.main:app --host 0.0.0.0 --port 8090 --reload

dev-web: ## Run React + Vite frontend on :5173
	cd frontend && npm run dev

dev-dotnet: ## Run .NET 8 Edge Gateway (port 8085)
	cd apps/gateway-dotnet && dotnet run

simulate: ## Launch API & Web in zero-dependency local simulation mode
	python -m uvicorn services.api.app.main:app --host 0.0.0.0 --port 8090

test: ## Run 24-test integration test suite (100% passing)
	python -m pytest tests/ -v

evals: ## Run release-blocking Evals Gate (Recall@5, Faithfulness, Refusal)
	python -m evals.run_evals

guardrails-check: ## Self-check all guardrails
	python -m guardrails.selfcheck

db-init: ## Apply database migrations and seed data
	python -m db.db_apply

docker-up: ## Boot full production compose stack (PG, Qdrant, Redis, .NET, API, Web, n8n)
	docker compose up --build -d

docker-down: ## Stop all container services
	docker compose down
