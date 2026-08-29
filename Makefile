.PHONY: install test lint run-backend run-frontend seed docker-up

install:
	.venv/bin/python -m pip install -e ".[dev]"

test:
	pytest

lint:
	ruff check backend frontend scripts

run-backend:
	uvicorn backend.app.main:app --reload --host 0.0.0.0 --port 8000

run-frontend:
	cd frontend && npm run dev

seed:
	.venv/bin/python scripts/generate_synthetic_data.py

docker-up:
	docker compose up --build
