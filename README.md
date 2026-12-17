# EnergyOps-AI

Agent IA multi-agent pour le support technique et les operations energetiques.

EnergyOps-AI fournit une interface conversationnelle unique pour interroger des manuels
techniques, des procedures operationnelles et des donnees de stations. Le projet est concu comme
une application portfolio GenAI end-to-end: FastAPI, LangGraph, RAG local, PostgreSQL, MongoDB,
Next.js, Docker, tests et CI.

## Probleme Metier

Les equipes support doivent souvent passer entre PDFs, SQL, fichiers CSV et outils de monitoring.
Cela ralentit le diagnostic des incidents: terminaux offline, refus de paiement, problemes de
settlement, ventes carburant, tickets support hors SLA, interventions terrain et anomalies par
region ou station.

## Solution

EnergyOps-AI route automatiquement chaque question vers un ou plusieurs agents:

- **RAG Agent**: recherche dans la documentation technique avec citations.
- **SQL Agent**: interroge PostgreSQL en lecture seule.
- **Data Analysis Agent**: calcule des KPI et tendances avec Pandas.
- **Web Search Agent**: emplacement prepare pour une recherche internet You.com ou Tavily.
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
  S --> W[Web Search Agent optional]

  R --> H[HybridRAGRetriever]
  H --> ES[(Elasticsearch BM25 + dense vectors)]

  Q --> P[(PostgreSQL)]
  A --> P
  API --> M[(MongoDB)]
  API --> RD[(Redis runtime events)]

  S -. traces .-> LS[(LangSmith)]
  R -. traces .-> LS
  Q -. traces .-> LS
  A -. traces .-> LS

  R --> SYN[Response Synthesis]
  Q --> SYN
  A --> SYN
  W --> SYN
  SYN --> API
```

## Apercu Frontend

L'interface met en avant le chat multi-agent, les actions d'ingestion, l'etat des services et les
informations complementaires retournees par les agents.

![Interface dashboard EnergyOps-AI](docs/images/arch.png)

## Alignement EnergyOps-AI

Le projet implemente une plateforme d'assistance EnergyOps-AI pour support technique combinant
documentation, SQL, analyse operationnelle et future recherche web. Le mapping detaille est
disponible dans `docs/energyops_alignment.md`.

## Stack Technique

| Couche | Technologies |
|---|---|
| Backend | Python 3.12, FastAPI, Pydantic, Uvicorn |
| Agents | LangGraph, LangChain, LangChain Groq, LangChain Core |
| RAG | PyMuPDF, chunking recursif, recherche hybride Elasticsearch BM25 + dense vectors, citations |
| SQL | PostgreSQL, SQLAlchemy, sqlglot validator |
| Analyse | Pandas, NumPy, Matplotlib, seaborn, plotly express (`px`) |
| Memoire conversationnelle | MongoDB Community avec fallback en memoire |
| Runtime event store | Redis pour cache court terme et persistance des evenements recents du dashboard |
| Tracing LLM | LangSmith pour traces LangChain/LangGraph, debug agents et metadata |
| Frontend | Next.js, React, TypeScript, Recharts, Lucide icons |
| Qualite | pytest, Ruff, GitHub Actions |
| Infra | Docker, Docker Compose |

## Modele De Donnees Metier

Le dataset local simule un contexte EnergyOps-AI plus proche du terrain:

- stations TotalEnergies en France, avec ville, departement, region et statut;
- terminaux de paiement, pompes et heartbeats;
- transactions bancaires, codes reponse et refus;
- ventes carburant en litres et montant, reliees aux pompes et transactions;
- incidents, alertes, evenements reseau et batches de settlement;
- tickets support, SLA et interventions techniciennes.

Les tables sont relationnelles et jointes par `station_id`, `terminal_id`, `pump_id`,
`transaction_id`, `incident_id` et `ticket_id`.

## Fonctionnement Local Et Modeles

Le RAG, PostgreSQL, MongoDB, le routage et les analyses tournent localement. Le SQL Agent utilise
un vrai Text-to-SQL controle par LangChain lorsque `sql.text_to_sql_enabled=true` et qu'un provider
LLM est configure dans `.env`. Le provider par defaut est Hugging Face via
`HUGGINGFACE_API_KEY`; Groq reste disponible en changeant `llm.provider` dans
`config/settings.yaml`. Toute requete generee est validee en lecture seule avant execution.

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

API: `http://localhost:8002/docs`

Frontend: `http://localhost:3002`

La configuration non sensible du projet est centralisee dans `config/settings.yaml`.
Le fichier `.env` sert seulement aux secrets locaux et aux overrides specifiques a la machine.

## LangSmith

LangSmith trace les executions LangChain/LangGraph: routage supervisor, agents appeles,
metadata conversation, provider LLM et configuration RAG. Redis ne remplace pas LangSmith:
il sert de stockage rapide et court terme pour les evenements runtime affiches dans le dashboard
interne, comme les derniers appels, les routes agents, les erreurs et la latence.

Pour l'activer:

```bash
LANGSMITH_API_KEY=...
LANGSMITH_PROJECT=EnergyOps-AI
```

Le tracing est configure dans `config/settings.yaml` sous `langsmith`. Sans cle API, la couche
LangSmith reste inactive.

## Logs Locaux

Le backend utilise Loguru pour tracer les evenements runtime. Les logs sont affiches dans la
console et ecrits dans `logs/EnergyOps-AI.log`. Le chemin, le niveau, la rotation et la retention
sont configures dans `config/settings.yaml`.

## Docker

```bash
cp .env.example .env
make build   # construit les images : la premiere fois, puis apres un changement de code ou de dependances
make run     # demarre les conteneurs avec les images existantes, sans reconstruire
```

Services:

- Backend FastAPI: `http://localhost:8002`
- Frontend Next.js: `http://localhost:3002`
- PostgreSQL: `localhost:5433`
- MongoDB: `localhost:27017`
- Redis: `localhost:6379`
- Elasticsearch: `localhost:9200`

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
Le fichier `data/evaluation/agent_eval.csv` contient les attentes de routage agentique.

Pour executer l'evaluation locale:

```bash
.venv/bin/python scripts/evaluate_rag_and_agents.py
```

Notebook pedagogique:

```bash
.venv/bin/jupyter lab notebooks/EnergyOps-AI_RAG_Agent_Evaluation.ipynb
```

Le script produit `data/evaluation/reports/latest_evaluation.json` avec:

- `rag_hit_rate_at_k`;
- `rag_mrr_at_k`;
- `context_contains_expected_rate`;
- `answer_contains_expected_rate`;
- `agent_exact_match_rate`;
- `agent_contains_expected_rate`.

Les prochaines metriques a enrichir sont groundedness, citation correctness et evaluation
Text-to-SQL sur resultats SQL attendus.

## Tests

```bash
make test
make lint
make smoke-chat
```

Pour tester une question sans ouvrir le frontend:

```bash
.venv/bin/python scripts/smoke_chat.py --message "Que signifie le code RC-51 ?"
```

Pour tester contre un backend deja lance:

```bash
.venv/bin/python scripts/smoke_chat.py --live-url http://localhost:8002 --message "Que signifie le code RC-51 ?"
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

- Persistir un index FAISS reel en plus du retriever hybride local actuel.
- Ajouter evaluation RAG automatisee.
- Ajouter graphiques Matplotlib exposes via API.
- Ajouter MLflow local pour experiences RAG.
- Ajouter authentification optionnelle pour demo partagee.
