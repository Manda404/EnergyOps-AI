.PHONY: install test lint run-backend run-frontend seed smoke-chat evaluate docker-up

install:
	.venv/bin/python -m pip install -e ".[dev]"

test:
	.venv/bin/python -m pytest

lint:
	.venv/bin/ruff check backend/app backend/tests scripts

run-backend:
	.venv/bin/uvicorn backend.app.main:app --reload --host 0.0.0.0 --port 8000

run-frontend:
	cd frontend && npm run dev

seed:
	.venv/bin/python scripts/generate_synthetic_data.py

smoke-chat:
	.venv/bin/python scripts/smoke_chat.py

evaluate:
	.venv/bin/python scripts/evaluate_rag_and_agents.py

docker-up:
	docker compose up --build
