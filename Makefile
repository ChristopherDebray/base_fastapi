.PHONY: install db run migrate migration migration-check lint format security test test-cov

SOURCES = src tests scripts alembic
BIN = .venv/bin

install:
	python3 -m venv .venv
	$(BIN)/pip install -r requirements-dev.txt

db:
	docker compose up -d --wait

run:
	$(BIN)/uvicorn src.main:app --reload --host 127.0.0.1 --port 8000

migrate:
	$(BIN)/alembic upgrade head

migration:
	@read -p "Migration message: " message; $(BIN)/alembic revision --autogenerate -m "$$message"

migration-check:
	$(BIN)/alembic check

lint:
	$(BIN)/isort --check-only $(SOURCES)
	$(BIN)/black --check $(SOURCES)
	$(BIN)/ruff check $(SOURCES)
	$(BIN)/flake8 $(SOURCES)
	$(BIN)/mypy
	$(BIN)/lint-imports

format:
	$(BIN)/isort $(SOURCES)
	$(BIN)/black $(SOURCES)
	$(BIN)/ruff check $(SOURCES) --fix

security:
	$(BIN)/bandit -q -r src scripts
	$(BIN)/pip-audit -r requirements.txt

test:
	$(BIN)/pytest

test-cov:
	$(BIN)/pytest --cov --cov-report=term-missing
