# Mercenary Growth Operator - Development Makefile
# Provides common development tasks and automation

.PHONY: help install install-dev clean test test-coverage lint format setup run build docker-build docker-run deploy

# Default target
help: ## Show this help message
	@echo "Mercenary Growth Operator - Development Commands"
	@echo "================================================"
	@awk 'BEGIN {FS = ":.*##"} /^[a-zA-Z_-]+:.*##/ {printf "  \033[36m%-15s\033[0m %s\n", $$1, $$2}' $(MAKEFILE_LIST)

# Environment and Dependencies
install: ## Install production dependencies
	pip install -r requirements.txt

install-dev: ## Install development dependencies with Poetry
	poetry install --with dev,docs
	pre-commit install

install-pip: ## Install with pip (alternative to Poetry)
	pip install -r requirements.txt
	pip install -e .

# Environment Setup
setup: install-dev ## Complete development environment setup
	@echo "Creating directories..."
	mkdir -p logs data exports reports temp
	@if [ ! -f .env ]; then \
		echo "Creating .env from template..."; \
		cp .env.example .env; \
		echo "⚠️  Please edit .env with your actual API keys"; \
	fi
	@echo "✅ Development environment setup complete"

clean: ## Clean temporary files and caches
	@echo "Cleaning temporary files..."
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete 2>/dev/null || true
	find . -type f -name "*.pyo" -delete 2>/dev/null || true
	find . -type d -name "*.egg-info" -exec rm -rf {} + 2>/dev/null || true
	rm -rf build/ dist/ .pytest_cache/ .coverage htmlcov/ .mypy_cache/
	@echo "✅ Cleanup complete"

# Testing
test: ## Run unit tests
	pytest tests/ -v

test-coverage: ## Run tests with coverage report
	pytest tests/ --cov=src --cov-report=term-missing --cov-report=html
	@echo "📊 Coverage report generated in htmlcov/"

test-integration: ## Run integration tests
	pytest tests/ -m integration -v

test-all: ## Run all tests including slow tests
	pytest tests/ -v --runslow

# Code Quality
lint: ## Run linting with flake8 and mypy
	@echo "Running flake8..."
	flake8 src/ tests/
	@echo "Running mypy..."
	mypy src/
	@echo "✅ Linting complete"

format: ## Format code with black and isort
	@echo "Running black..."
	black src/ tests/
	@echo "Running isort..."
	isort src/ tests/
	@echo "✅ Code formatting complete"

format-check: ## Check code formatting without making changes
	black --check src/ tests/
	isort --check-only src/ tests/

pre-commit: ## Run pre-commit hooks on all files
	pre-commit run --all-files

security: ## Run security checks with bandit
	bandit -r src/ -f json -o bandit-report.json
	bandit -r src/

# Application Management
run: ## Run the growth operator
	python -m src.main

run-cli: ## Run the CLI interface
	python -m src.cli

run-dev: ## Run in development mode with debug logging
	GROWTH_DEBUG=true GROWTH_LOG_LEVEL=DEBUG python -m src.main

daemon: ## Run as background daemon
	python -m src.cli run --host 0.0.0.0 --port 8000

# Database Management
db-init: ## Initialize the database
	python -c "from src.utils.config import ConfigManager; print('Database initialization would go here')"

db-migrate: ## Run database migrations
	alembic upgrade head

db-reset: ## Reset database (WARNING: destroys all data)
	@read -p "Are you sure you want to reset the database? [y/N]: " confirm && [ "$$confirm" = "y" ]
	rm -f growth_operator.db
	$(MAKE) db-init

# Docker Operations
docker-build: ## Build Docker image
	docker build -t mercenary-growth-operator:latest .

docker-run: ## Run Docker container
	docker run -p 8000:8000 --env-file .env mercenary-growth-operator:latest

docker-dev: ## Run Docker container in development mode
	docker-compose up -d
	@echo "🐳 Development containers started"

docker-stop: ## Stop Docker containers
	docker-compose down
	@echo "🐳 Containers stopped"

docker-logs: ## Show Docker container logs
	docker-compose logs -f

# Build and Distribution
build: clean ## Build distribution packages
	python -m build
	@echo "📦 Distribution packages built in dist/"

build-poetry: ## Build with Poetry
	poetry build

wheel: ## Build wheel package only
	python setup.py bdist_wheel

# Documentation
docs: ## Generate documentation
	cd docs && mkdocs build
	@echo "📚 Documentation built in docs/site/"

docs-serve: ## Serve documentation locally
	cd docs && mkdocs serve

docs-deploy: ## Deploy documentation
	cd docs && mkdocs gh-deploy

# Monitoring and Analysis
monitor: ## Monitor the running application
	@echo "Monitoring growth operator (Ctrl+C to stop)..."
	tail -f logs/growth_operator.log

analyze: ## Run code analysis and metrics
	@echo "Running code analysis..."
	flake8 src/ --statistics --tee --output-file=flake8-report.txt
	@echo "📊 Analysis complete"

performance: ## Run performance profiling
	python -m cProfile -o profile.stats -m src.main
	@echo "🚀 Performance profile saved to profile.stats"

# Deployment
deploy-staging: ## Deploy to staging environment
	@echo "🚀 Deploying to staging..."
	# Add your staging deployment commands here

deploy-prod: ## Deploy to production environment
	@echo "🚀 Deploying to production..."
	@read -p "Are you sure you want to deploy to production? [y/N]: " confirm && [ "$$confirm" = "y" ]
	# Add your production deployment commands here

# Backup and Maintenance
backup: ## Create backup of data and configuration
	@echo "Creating backup..."
	mkdir -p backups/$(shell date +%Y-%m-%d)
	cp -r data/ backups/$(shell date +%Y-%m-%d)/ 2>/dev/null || true
	cp .env backups/$(shell date +%Y-%m-%d)/ 2>/dev/null || true
	@echo "💾 Backup created in backups/$(shell date +%Y-%m-%d)/"

logs: ## Show recent application logs
	tail -n 50 logs/growth_operator.log

logs-error: ## Show recent error logs
	grep -i error logs/growth_operator.log | tail -n 20

# Quick Development Tasks
dev-setup: setup ## Alias for setup
dev-start: run-dev ## Alias for run-dev
quick-test: ## Quick test run (fast tests only)
	pytest tests/ -v -x --tb=short

# Environment Information
info: ## Show environment information
	@echo "Environment Information"
	@echo "======================"
	@echo "Python Version: $(shell python --version)"
	@echo "Poetry Version: $(shell poetry --version 2>/dev/null || echo 'Not installed')"
	@echo "Git Branch: $(shell git branch --show-current 2>/dev/null || echo 'Not a git repository')"
	@echo "Working Directory: $(PWD)"
	@echo ""
	@echo "Installed Packages:"
	@pip list | grep -E "(mercenary|growth|operator)" || echo "No packages found"

# Maintenance Tasks
update-deps: ## Update all dependencies
	poetry update
	pip list --outdated

check-deps: ## Check for security issues in dependencies
	safety check -r requirements.txt

# Development Utilities
shell: ## Start Python shell with project context
	python -c "import sys; sys.path.insert(0, 'src'); print('Growth Operator development shell loaded'); exec(open('src/__init__.py').read() if open('src/__init__.py').read() else '')" -i

notebook: ## Start Jupyter notebook for experimentation
	jupyter notebook --notebook-dir=notebooks

# Default Python and Poetry commands
python-%: ## Run any Python module (e.g., make python-pytest)
	python -m $*

poetry-%: ## Run any Poetry command (e.g., make poetry-show)
	poetry $*