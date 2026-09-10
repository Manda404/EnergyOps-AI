.PHONY: install test lint run run-backend run-frontend seed smoke-chat evaluate docker-up docker-stop stop

install:
	.venv/bin/python -m pip install -e ".[dev]"

test:
	.venv/bin/python -m pytest

lint:
	.venv/bin/ruff check backend/app backend/tests scripts

run: docker-up

run-backend:
	.venv/bin/uvicorn backend.app.main:app --reload --host 0.0.0.0 --port 8002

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

docker-stop:
	docker compose down

stop: docker-stop
