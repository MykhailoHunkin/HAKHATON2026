SHELL := /bin/bash
PY ?= python
VENV ?= .venv
BIN := $(VENV)/bin
ifeq ($(OS),Windows_NT)
BIN := $(VENV)/Scripts
endif
PYTHON := $(BIN)/python

.PHONY: help install lint format test test-unit test-integration test-eval cov \
        run db-up db-migrate db-migrate-fresh db-migrate-lint db-seed-test db-seed-demo \
        db-reset build ci hooks llm-check tasks gate all

help:
	@grep -E '^[a-z-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN{FS=":.*?## "}{printf "  %-20s %s\n", $$1, $$2}'

install: ## создать venv и поставить зависимости
	$(PY) -m venv $(VENV)
	$(PYTHON) -m pip install -U pip
	$(PYTHON) -m pip install -e ".[dev]"

lint: ## ruff check
	$(PYTHON) -m ruff check app tests scripts

format: ## ruff format
	$(PYTHON) -m ruff format app tests scripts

test: test-unit test-integration ## все быстрые тесты

test-unit: ## юнит-тесты без БД
	$(PYTHON) -m pytest tests/unit -m "not eval"

test-integration: ## тесты с БД (sqlite в памяти)
	$(PYTHON) -m pytest tests/integration

test-eval: ## golden-set качества guard-а
	$(PYTHON) -m pytest tests/eval -m eval

cov: ## покрытие
	$(PYTHON) -m pytest --cov --cov-report=term-missing

run: ## локальный сервер
	$(PYTHON) -m uvicorn app.main:app --reload --port 8000

build: ## проверка импорта приложения (аналог сборки)
	$(PYTHON) -c "from app.main import app; print(app.title, len(app.routes), 'routes')"

db-migrate: ## применить миграции
	$(PYTHON) -m alembic upgrade head

db-migrate-fresh: ## миграции с нуля на пустой БД
	$(PYTHON) scripts/db/guard.py fresh
	$(PYTHON) -m alembic upgrade head

db-migrate-lint: ## линтер миграций (деструктив без маркера)
	$(PYTHON) scripts/ci/migration_lint.py

db-seed-test: ## минимальные фикстуры
	$(PYTHON) -m scripts.seed_test

db-seed-demo: ## демо-данные для показа
	$(PYTHON) -m scripts.seed

db-reset: ## снести и пересоздать локальную БД (только *_local!)
	$(PYTHON) scripts/db/guard.py reset
	$(MAKE) db-migrate db-seed-demo

db-up: ## для docker-варианта; с OSPanel поднимается через панель
	docker compose up -d db

ci: lint test build ## то, что гоняет CI

hooks: ## включить git-хуки (core.hooksPath)
	git config core.hooksPath scripts/git

llm-check: ## список моделей на LLM gateway
	$(PYTHON) -c "from app.core.config import get_settings; from app.llm.openai_compatible import OpenAICompatibleProvider as P; s=get_settings(); p=P(s.llm_base_url, s.llm_api_key, s.llm_model, s.llm_timeout); print(s.llm_base_url); print(p.list_models())"

tasks: ## сводка задач и следующий номер
	$(PYTHON) scripts/ci/tasks_index.py

gate: ## проверка имени ветки и файла задачи
	$(PYTHON) scripts/ci/guard.py

all: ci
