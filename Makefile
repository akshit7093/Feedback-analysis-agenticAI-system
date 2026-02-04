# Feedback Analysis System - Makefile
# ===================================

.PHONY: help install install-dev test lint format clean docker-build docker-up docker-down ui demo

# Default target
help:
	@echo "Feedback Analysis System - Available Commands"
	@echo "============================================="
	@echo ""
	@echo "Setup Commands:"
	@echo "  make install       - Install production dependencies"
	@echo "  make install-dev   - Install development dependencies"
	@echo ""
	@echo "Development Commands:"
	@echo "  make test          - Run all tests"
	@echo "  make test-coverage - Run tests with coverage report"
	@echo "  make lint          - Run linter (flake8)"
	@echo "  make format        - Format code with black"
	@echo ""
	@echo "Application Commands:"
	@echo "  make ui            - Launch Streamlit UI"
	@echo "  make demo          - Run demo with sample data"
	@echo "  make process       - Process feedback files"
	@echo ""
	@echo "Docker Commands:"
	@echo "  make docker-build  - Build Docker image"
	@echo "  make docker-up     - Start Docker containers"
	@echo "  make docker-down   - Stop Docker containers"
	@echo "  make docker-logs   - View Docker logs"
	@echo ""
	@echo "Utility Commands:"
	@echo "  make clean         - Clean generated files"
	@echo "  make setup         - Initial project setup"

# Setup Commands
install:
	pip install -r requirements.txt

install-dev: install
	pip install pytest pytest-cov black flake8 mypy

setup:
	cp .env.example .env
	mkdir -p data/output data/logs
	@echo "Setup complete! Edit .env file with your API keys."

# Development Commands
test:
	python -m pytest tests/ -v

test-coverage:
	python -m pytest tests/ --cov=src --cov-report=html --cov-report=term

lint:
	flake8 src/ tests/ --max-line-length=100 --ignore=E203,W503

format:
	black src/ tests/ --line-length=100

format-check:
	black src/ tests/ --line-length=100 --check

# Application Commands
ui:
	streamlit run src/ui/streamlit_app.py

demo:
	python src/main.py demo

process:
	python src/main.py process \
		--reviews data/input/app_store_reviews.csv \
		--emails data/input/support_emails.csv \
		--output data/output

test-provider:
	python src/main.py test-provider

# Docker Commands
docker-build:
	docker build -t feedback-analysis:latest .

docker-up:
	docker-compose up -d

docker-down:
	docker-compose down

docker-logs:
	docker-compose logs -f feedback-analysis

docker-clean:
	docker-compose down -v
	docker rmi feedback-analysis:latest

# Utility Commands
clean:
	rm -rf __pycache__
	rm -rf src/__pycache__
	rm -rf tests/__pycache__
	rm -rf .pytest_cache
	rm -rf htmlcov
	rm -rf .coverage
	rm -f *.log
	rm -f feedback_analysis.log
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete 2>/dev/null || true

# Data Management
data-clean:
	rm -f data/output/*.csv
	rm -f data/logs/*.log

data-reset:
	make data-clean
	cp data/input/expected_classifications.csv data/output/ 2>/dev/null || true

# Documentation
docs-serve:
	mkdocs serve

docs-build:
	mkdocs build

# Release
release-check:
	make test
	make lint
	make format-check

# CI/CD Helpers
ci-test:
	python -m pytest tests/ -v --tb=short

ci-lint:
	flake8 src/ tests/ --max-line-length=100 --ignore=E203,W503 --exit-zero
