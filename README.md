# EnergyOps AI

Agent IA multi-agent pour le support technique et les operations energetiques.

EnergyOps AI fournit une interface conversationnelle unique pour interroger des manuels
techniques, des procedures operationnelles et des donnees de stations. Le projet est concu comme
une application portfolio GenAI end-to-end: FastAPI, LangGraph, RAG local, PostgreSQL, MongoDB,
Next.js, Docker, tests et CI.

## Probleme Metier

Les equipes support doivent souvent passer entre PDFs, SQL, fichiers CSV et outils de monitoring.
Cela ralentit le diagnostic des incidents: terminaux offline, refus de paiement, problemes de
settlement, anomalies par region ou station.

## Solution

EnergyOps AI route automatiquement chaque question vers un ou plusieurs agents:

- **RAG Agent**: recherche dans la documentation technique avec citations.
- **SQL Agent**: interroge PostgreSQL en lecture seule.
- **Data Analysis Agent**: calcule des KPI et tendances avec Pandas.
- **Response Synthesis**: produit une reponse finale structuree.

## Architecture

```mermaid
flowchart LR
  U[Utilisateur] --> F[Next.js]
  F --> API[FastAPI]
  API --> S[LangGraph Supervisor]
  S --> R[RAG Agent]
  S --> Q[SQL Agent]
  S --> A[Analysis Agent]
  R --> V[Local Vector Store]
  Q --> P[(PostgreSQL)]
  A --> P
  API --> M[(MongoDB)]
  R --> SYN[Response Synthesis]
  Q --> SYN
  A --> SYN
  SYN --> API
```

## Alignement Avec TECTICA

Le projet implemente la vision de l'etude de faisabilite
`docs/TECTICA-FS-DA.docx`: un assistant conversationnel pour support technique combinant
documentation, SQL et analyse operationnelle. Le mapping detaille est disponible dans
`docs/tectica_alignment.md`.

## Stack Technique

| Couche | Technologies |
|---|---|
| Backend | Python 3.12, FastAPI, Pydantic, Uvicorn |
| Agents | LangGraph, LangChain Core compatible |
| RAG | PyMuPDF, retriever local, metadata citations |
| SQL | PostgreSQL, SQLAlchemy, sqlglot validator |
| Analyse | Pandas, NumPy, Matplotlib |
| Memoire | MongoDB Community avec fallback en memoire |
| Frontend | Next.js, React, TypeScript, Recharts, Lucide icons |
| Qualite | pytest, Ruff, GitHub Actions |
| Infra | Docker, Docker Compose |

## Cout 0 Euro

Le fonctionnement de base ne necessite aucune cle OpenAI, Anthropic ou API LLM payante.
La V1 utilise un routing deterministe, un RAG local et des outils analytiques controles. Des
modeles open source Hugging Face peuvent etre branches ensuite via la couche `backend/app/llm`.

## Installation Locale

```bash
python3 -m venv .venv
source .venv/bin/activate
make install
cp .env.example .env
.venv/bin/python scripts/generate_synthetic_data.py
.venv/bin/python scripts/index_sample_docs.py
make run-backend
```

Dans un autre terminal:

```bash
make run-frontend
```

API: `http://localhost:8000/docs`

Frontend: `http://localhost:3000`

## Docker

```bash
cp .env.example .env
docker compose up --build
```

Services:

- Backend FastAPI: `http://localhost:8000`
- Frontend Next.js: `http://localhost:3000`
- PostgreSQL: `localhost:5432`
- MongoDB: `localhost:27017`

## API

- `GET /health`
- `POST /api/v1/chat`
- `POST /api/v1/documents/upload`
- `GET /api/v1/documents`
- `DELETE /api/v1/documents/{document_id}`
- `GET /api/v1/conversations`
- `GET /api/v1/conversations/{conversation_id}`
- `POST /api/v1/feedback`
- `GET /api/v1/metrics`

## Securite

- SQL read-only uniquement.
- Rejet de `INSERT`, `UPDATE`, `DELETE`, `DROP`, `ALTER`, `TRUNCATE`, `CREATE`, `GRANT`, `REVOKE`.
- Allowlist des tables operationnelles.
- `LIMIT` automatique.
- Upload limite aux PDFs et fichiers texte.
- Configuration par variables d'environnement.
- Pas de secrets dans le repository.
- Pas d'execution de code Python genere par LLM.

## Evaluation

Le fichier `data/evaluation/rag_eval.csv` contient un premier jeu de questions de reference.
La roadmap prevoit le calcul automatise de Recall@K, Hit Rate@K, MRR, groundedness et citation
correctness.

## Tests

```bash
make test
make lint
```

Les tests couvrent deja:

- routing agentique;
- validation SQL read-only;
- refus des requetes destructrices;
- retrieval documentaire local;
- endpoint `/health`.

## Deploiement Gratuit

Mode recommande: Docker Compose local, fiable et sans cout.

Options cloud gratuites possibles, a verifier avant de figer une demo publique:

- Next.js sur Render Static/Web Service, Vercel ou Docker sur Hugging Face Spaces;
- FastAPI sur Render Free Web Service;
- PostgreSQL sur Neon Free;
- MongoDB Atlas Free Cluster.

Le README garde le local comme reference parce que les free tiers changent et ont des limites:
spin down, stockage reduit, disque ephemere ou quotas mensuels.

## Roadmap

- Ajouter embeddings `sentence-transformers` + FAISS reel.
- Ajouter BM25 et recherche hybride.
- Ajouter evaluation RAG automatisee.
- Ajouter graphiques Matplotlib exposes via API.
- Ajouter MLflow local pour experiences RAG.
- Ajouter authentification optionnelle pour demo partagee.
