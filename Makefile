.PHONY: help build format lint typecheck test test-watch security audit clean

help: ## Show this help menu
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}'

build: ## Build the development Docker images
	docker compose build

format: ## Run Ruff formatter and auto-fix imports/style
	docker compose run --rm tester ruff format .
	docker compose run --rm tester ruff check --fix --select I .

lint: ## Run Ruff linter
	docker compose run --rm tester ruff check .

security: ## Run Bandit security scanner
	docker compose run --rm tester bandit -r app/

audit: ## Run Vulture for dead code and Radon for metrics
	docker compose run --rm tester vulture app/ whitelist.py
	docker compose run --rm tester radon cc -a -s app/

typecheck: ## Run Mypy static type checker
	docker compose run --rm tester mypy app/

test: ## Run Pytest test suite with coverage
	docker compose run --rm tester pytest

test-watch: ## Run Pytest test suite in watch mode (requires pytest-watch)
	docker compose run --rm tester ptw

clean: ## Remove dangling docker containers and python artifacts
	docker compose down -v
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
	rm -rf .coverage htmlcov .pytest_cache .mypy_cache
