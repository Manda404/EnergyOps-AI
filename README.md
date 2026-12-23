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
- **Web Search Agent**: recherche internet You.com ou Tavily pour l'information externe ou recente.
- **Response Synthesis**: produit une reponse finale structuree.

## Architecture

```mermaid
flowchart LR
  U[Utilisateur] --> F[Next.js console]
  F -- "POST /api/v1/chat/stream (SSE)<br/>repli : POST /api/v1/chat" --> API[FastAPI]

  API --> S{{Supervisor<br/>routage d'intention}}
  S --> R[RAG Agent]
  R --> Q[SQL Agent]
  Q --> A[Analysis Agent]
  A --> W[Web Search Agent]
  W --> SYN[Response Synthesis]
  S -. "agents non choisis sautes" .-> SYN

  R --> H[HybridRAGRetriever<br/>BM25 + embeddings fastembed MiniLM]
  H --> ES[(Elasticsearch)]
  Q -- "Text-to-SQL valide read-only" --> P[(PostgreSQL)]
  A --> P
  W --> WEB[You.com / Tavily]

  S & Q & SYN --> LLM[LLM<br/>Claude / Groq / Hugging Face]

  SYN -- "evenements SSE : node_start, route,<br/>token, artifact, done" --> F
  API --> M[(MongoDB<br/>conversations)]
  API --> RD[(Redis<br/>metriques runtime)]
  API -. "traces LangGraph + appels LLM<br/>(modele, tokens, thread = conversation)" .-> LS[(LangSmith)]
```

Le graphe LangGraph execute les agents choisis par le supervisor dans un ordre fixe
(RAG, SQL, Analysis, Web) et saute ceux qui ne sont pas selectionnes. Chaque etape est poussee
au frontend en direct par SSE, qui anime le workflow et affiche graphiques, SQL et sources sous
la reponse.

## Apercu Frontend

La console montre le workflow LangGraph en direct (START, ROUTER, agents choisis, SYNTHESE,
END), le journal d'activite, l'etat de chaque agent et des services, et les statistiques de la
session.

![Console EnergyOps-AI : accueil et workflow multi-agent](docs/images/console-accueil.png)

Apres une question, le chemin suivi s'allume avec la duree de chaque etape. La reponse affiche
ses sources documentaires avec leur score, les agents ignores sont grises, et l'operateur peut
indiquer si le probleme est resolu.

![Console EnergyOps-AI : reponse RAG avec sources et routage](docs/images/console-reponse.png)

## Alignement EnergyOps-AI

Le projet implemente une plateforme d'assistance EnergyOps-AI pour support technique combinant
documentation, SQL, analyse operationnelle et recherche web. Le mapping detaille est
disponible dans `docs/energyops_alignment.md`.

## Stack Technique

| Couche | Technologies |
|---|---|
| Backend | Python 3.12, FastAPI, Pydantic, Uvicorn |
| Agents | LangGraph, LangChain Core, LangChain Groq, API Anthropic (Claude) |
| RAG | PyMuPDF, chunking recursif, recherche hybride Elasticsearch BM25 + dense vectors (fastembed, all-MiniLM-L6-v2), citations |
| SQL | PostgreSQL, SQLAlchemy, sqlglot validator |
| Analyse | Pandas, NumPy (graphiques rendus cote frontend) |
| Memoire conversationnelle | MongoDB Community avec fallback en memoire |
| Runtime event store | Redis pour cache court terme et persistance des evenements recents du dashboard |
| Tracing LLM | LangSmith : runs LangGraph, appels LLM avec tokens, threads par conversation |
| Frontend | Next.js 16, React 19, TypeScript, Tailwind v4, React Flow, Zustand, Recharts, Streamdown |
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
LLM est configure. Le provider se choisit avec `llm.provider` dans `config/settings.yaml` (Hugging
Face par defaut) ou `LLM_PROVIDER` dans `.env` : `anthropic` (Claude, `ANTHROPIC_API_KEY`),
`groq` (`GROQ_API_KEY`) ou `huggingface` (`HUGGINGFACE_API_KEY`). Toute requete generee est
validee en lecture seule avant execution.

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

LangSmith trace chaque requete chat : le run racine LangGraph, chaque agent, et chaque appel LLM
comme run `llm` avec provider, modele et tokens (donc le cout). Le `conversation_id` regroupe les
tours d'une conversation dans un meme thread. Les metadata stables (version, environnement,
provider et modele LLM, mode RAG) servent aux filtres et alertes ; la question n'y est pas copiee.

Redis ne remplace pas LangSmith : il garde a court terme les evenements runtime affiches dans la
page Systeme (derniers appels, routes, erreurs, latence).

Pour l'activer, dans `.env` :

```bash
LANGSMITH_API_KEY=...
LANGSMITH_PROJECT=EnergyOps-AI
# Organisation EU : LANGSMITH_ENDPOINT=https://eu.api.smith.langchain.com
```

Sans cle, le tracing reste coupe : le backend logge `LangSmith tracing is OFF` au demarrage et
`/health` renvoie `"langsmith": "no_api_key"`. Pour la production, `.env.example` documente
l'echantillonnage (`LANGSMITH_TRACING_SAMPLING_RATE`) et le masquage des contenus
(`LANGSMITH_HIDE_INPUTS`, `LANGSMITH_HIDE_OUTPUTS`).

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
- `POST /api/v1/chat/stream` (SSE : etapes du workflow, tokens, artefacts)
- `POST /api/v1/audio/transcriptions` (dictee vocale, Whisper via Groq)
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

- RAG (ranking a k) : `hit_rate`, `mrr`, `precision`, `recall`, `map`, `ndcg`, compares entre
  les modes `sparse`, `dense` et `hybrid` ;
- routage agents : `exact_match_rate`, precision / rappel / F1 micro et par agent.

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
- retrieval documentaire local et metriques de ranking;
- endpoint `/health` et flux SSE `/api/v1/chat/stream`;
- configuration LangSmith et tracing des appels LLM.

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

- Evaluateurs en ligne LangSmith (groundedness, qualite de reponse) sur les traces de production.
- Ajouter MLflow local pour experiences RAG.
- Ajouter authentification optionnelle pour demo partagee.
