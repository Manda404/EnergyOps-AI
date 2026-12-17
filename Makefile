.DEFAULT_GOAL := help
.PHONY: help run stop build status logs docker-up docker-stop \
        install run-backend run-frontend test lint \
        seed index-docs smoke-chat evaluate

##@ Docker (toute l'application dans des conteneurs)

run: ## Démarre l'app avec les images déjà construites (aucune reconstruction)
	docker compose up

stop: ## Arrête et supprime les conteneurs (les données sont conservées)
	docker compose down

build: ## Reconstruit les images : seulement après un changement de code, de dépendances ou de Dockerfile
	docker compose build

status: ## Affiche l'état de chaque conteneur (running, healthy…)
	docker compose ps

logs: ## Suit les logs du backend et du frontend (Ctrl+C pour quitter)
	docker compose logs -f backend frontend

docker-up: run
docker-stop: stop

##@ Développement local (sans Docker pour le code ; bases via Docker)

install: ## Installe les dépendances Python dans .venv
	.venv/bin/python -m pip install -e ".[dev]"

run-backend: ## Lance l'API en local avec rechargement auto (port 8002)
	.venv/bin/uvicorn backend.app.main:app --reload --host 0.0.0.0 --port 8002

run-frontend: ## Lance le site en local avec rechargement auto (port 3002)
	cd frontend && npm run dev

##@ Qualité

test: ## Lance les tests backend (pytest)
	.venv/bin/python -m pytest

lint: ## Vérifie le style du code Python (ruff)
	.venv/bin/ruff check backend/app backend/tests scripts

##@ Données et évaluation

seed: ## Génère les données synthétiques (stations, incidents, paiements…)
	.venv/bin/python scripts/generate_synthetic_data.py

index-docs: ## Indexe les documents d'exemple dans Elasticsearch (RAG)
	.venv/bin/python scripts/index_sample_docs.py

smoke-chat: ## Envoie une question test à l'API pour vérifier le chat
	.venv/bin/python scripts/smoke_chat.py

evaluate: ## Évalue le RAG et le routage des agents
	.venv/bin/python scripts/evaluate_rag_and_agents.py

##@ Aide

help: ## Affiche cette aide (commande par défaut : `make`)
	@awk 'BEGIN {FS = ":.*## "} \
		/^##@/ {printf "\n\033[1m%s\033[0m\n", substr($$0, 5)} \
		/^[a-zA-Z_-]+:.*## / {printf "  \033[36mmake %-14s\033[0m %s\n", $$1, $$2}' $(MAKEFILE_LIST)
	@printf "\nURLs : site http://localhost:3002  ·  API http://localhost:8002/docs\n"
	@printf "Premier lancement : make build puis make run. Ensuite : make run suffit.\n\n"
