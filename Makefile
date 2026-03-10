# ============================================================
# Lindner Bid Intelligence - Development Makefile
# ============================================================

.PHONY: help dev test test-unit test-integration lint format type-check \
        build-api build-worker build-web seed crawl score digest bootstrap deploy destroy

PYTHON ?= python3
PIP ?= pip3
GCP_PROJECT_ID ?= $(shell gcloud config get-value project 2>/dev/null)

help: ## Show this help message
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | \
		awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-25s\033[0m %s\n", $$1, $$2}'

# ---- Local Development ----

dev: ## Start full stack with docker-compose
	bash scripts/run_local.sh

dev-api: ## Run only the API (requires local Firestore emulator)
	cd apps/api && uvicorn main:app --reload --host 0.0.0.0 --port 8000

dev-web: ## Run only the Next.js frontend
	cd apps/web && npm run dev

dev-firestore: ## Start Firestore emulator
	gcloud emulators firestore start --host-port=localhost:8080

# ---- Package Installation ----

install-packages: ## Install all shared packages in editable mode
	$(PIP) install -e packages/schemas
	$(PIP) install -e packages/config
	$(PIP) install -e packages/logging
	$(PIP) install -e packages/auth
	$(PIP) install -e packages/storage
	$(PIP) install -e packages/connectors
	$(PIP) install -e packages/parser
	$(PIP) install -e packages/normalizer
	$(PIP) install -e packages/dedupe
	$(PIP) install -e packages/scoring
	$(PIP) install -e packages/ai
	$(PIP) install -e packages/alerts
	$(PIP) install -e apps/api
	$(PIP) install -e apps/worker

install-dev: install-packages ## Install everything including dev dependencies
	$(PIP) install pytest pytest-asyncio pytest-cov httpx bandit ruff mypy

install-web: ## Install frontend dependencies
	cd apps/web && npm install

# ---- Testing ----

test: test-unit test-integration ## Run all tests

test-unit: ## Run unit tests
	ENVIRONMENT=dev pytest tests/unit -v --tb=short

test-integration: ## Run integration tests
	ENVIRONMENT=dev pytest tests/integration -v --tb=short -x

test-coverage: ## Run tests with coverage report
	ENVIRONMENT=dev pytest tests/ --cov=packages --cov-report=html --cov-report=term

# ---- Code Quality ----

lint: ## Run ruff linter
	ruff check packages/ apps/api/ apps/worker/ tests/

format: ## Format code with ruff
	ruff format packages/ apps/api/ apps/worker/ tests/

type-check: ## Run mypy type checking
	mypy packages/schemas/lindner_schemas \
		 packages/auth/lindner_auth \
		 apps/api/app/ \
		 --ignore-missing-imports

security-scan: ## Run bandit security scanner
	bandit -r packages/ apps/ -ll -ii --skip B101

# ---- Workers ----

seed: ## Seed demo data into local Firestore emulator
	FIRESTORE_EMULATOR_HOST=localhost:8080 USE_LOCAL_STORAGE=true \
		$(PYTHON) scripts/seed_demo_data.py --local

crawl: ## Run crawl job locally
	USE_LOCAL_STORAGE=true FIRESTORE_EMULATOR_HOST=localhost:8080 \
		$(PYTHON) -m jobs.entrypoint --job crawl

enrich: ## Run enrich job locally
	USE_LOCAL_STORAGE=true FIRESTORE_EMULATOR_HOST=localhost:8080 \
		$(PYTHON) -m jobs.entrypoint --job enrich

score: ## Run score job locally
	USE_LOCAL_STORAGE=true FIRESTORE_EMULATOR_HOST=localhost:8080 \
		$(PYTHON) -m jobs.entrypoint --job score

digest: ## Run digest job locally (logs to console)
	USE_LOCAL_STORAGE=true FIRESTORE_EMULATOR_HOST=localhost:8080 \
		$(PYTHON) -m jobs.entrypoint --job digest

# ---- Docker Builds ----

build-api: ## Build API Docker image
	docker build -f apps/api/Dockerfile -t lindner-bid-api:local .

build-worker: ## Build Worker Docker image
	docker build -f apps/worker/Dockerfile -t lindner-bid-worker:local .

build-web: ## Build Web Docker image
	docker build -f apps/web/Dockerfile -t lindner-bid-web:local .

build-all: build-api build-worker build-web ## Build all Docker images

# ---- GCP Deployment ----

bootstrap: ## Bootstrap GCP project (run once)
	bash scripts/bootstrap_gcp.sh

create-secrets: ## Create/populate Secret Manager secrets
	bash scripts/create_secret.sh

terraform-init: ## Initialize Terraform
	cd infra/terraform && terraform init

terraform-plan: ## Plan Terraform changes
	cd infra/terraform && terraform plan \
		-var="project_id=$(GCP_PROJECT_ID)" \
		-var="alert_email=$(ALERT_EMAIL)"

terraform-apply: ## Apply Terraform changes
	cd infra/terraform && terraform apply \
		-var="project_id=$(GCP_PROJECT_ID)" \
		-var="alert_email=$(ALERT_EMAIL)"

deploy: ## Build and deploy all services to GCP
	bash scripts/deploy_all.sh

destroy: ## DANGER: Destroy all GCP resources
	bash scripts/destroy_all.sh
