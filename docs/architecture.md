# Architecture Technique

EnergyOps-AI separe clairement orchestration agentique, acces donnees, retrieval, analyse et API.

Le supervisor LangGraph route la demande vers les agents pertinents. Chaque agent expose une
interface controlee et retourne des donnees structurees. La synthese finale assemble les resultats
sans masquer les erreurs partielles.

## Strategie RAG

La V1 conserve les chunks et metadonnees en JSON local comme miroir reproductible. Le moteur cible
de retrieval est Elasticsearch: BM25 sparse natif sur le champ texte et dense vector search sur les
embeddings. Si Elasticsearch n'est pas disponible, `HybridRAGRetriever` reste utilisable en fallback
local pour les tests et le developpement offline.

## Strategie SQL

Le SQL Agent utilise une chaine Text-to-SQL LangChain controlee par un contexte de schema metier.
Chaque requete generee passe ensuite par `sqlglot` pour verifier:

- statement `SELECT`;
- absence de mot-cle destructeur;
- tables autorisees uniquement;
- ajout d'un `LIMIT`.

## Strategie Analyse

L'Analysis Agent n'execute jamais de code genere. Il choisit parmi un catalogue de fonctions
controlees: volume par heure, taux de refus par scheme, ventes carburant, incidents, settlement,
SLA et interventions terrain. La stack cible est Pandas, NumPy, Matplotlib, seaborn et plotly
express (`px`).

## Strategie Monitoring

`MetricsService` collecte requetes, erreurs, routage agentique et latence moyenne. Redis joue le
role de runtime event store: il garde les evenements recents du dashboard interne avec une duree de
vie courte. Il ne remplace pas LangSmith; LangSmith porte le tracing detaille LangChain/LangGraph,
les prompts, les appels modeles, les etapes agents et le debug qualitatif.

## Strategie Evaluation

`RAGRetrievalEvaluator` mesure hit-rate@K, MRR@K, presence d'un attendu simple dans le contexte
recupere et presence de cet attendu dans la reponse. `AgentRoutingEvaluator` mesure si le
supervisor selectionne les agents attendus. Le script `scripts/evaluate_rag_and_agents.py` genere
un rapport JSON reproductible.
