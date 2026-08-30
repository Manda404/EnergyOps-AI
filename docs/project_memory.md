# Memoire Projet EnergyOps-AI

Cette note fixe le cadrage a toujours garder en tete pour ce projet.

## Perimetre Metier

EnergyOps-AI n'est pas un chatbot general sur TotalEnergies France.

Le projet est une plateforme d'assistance interne specialisee pour le support technique et les
operations autour du fuel payment gateway: stations, terminaux, paiements, codes erreur,
transactions, ventes carburant, heartbeat, versions applicatives, incidents, tickets support,
SLA, interventions terrain, volumes et tendances.

## Vision Fonctionnelle

L'utilisateur pose une question dans une interface unique. Un agent principal, base sur LangGraph,
comprend la requete et selectionne le ou les services capables de repondre.

Les services cibles sont:

- Agent documentaire / RAG: permet d'uploader des PDF, manuels, SOP et documents techniques, puis
  de chatter avec ces documents avec citations. Le RAG doit utiliser un chunking recursif pour les
  PDF/TXT, puis une recherche hybride Elasticsearch avec deux signaux: sparse/BM25 pour les
  mots-cles techniques et dense/vector search pour le sens.
- Agent SQL / donnees operationnelles: transforme une question metier en interrogation SQL sure,
  en lecture seule, pour extraire des donnees comme ventes, transactions, stations, statuts,
  incidents, tickets SLA, interventions ou versions.
- Agent analyse / visualisation: utilise Python/Pandas pour calculer des KPI, analyser des
  tendances et produire des donnees visualisables dans l'interface.
- Agent recherche Internet: futur quatrieme service pour les informations externes ou recentes,
  a brancher plus tard sur You.com ou Tavily.

## Architecture Mentale

Le flux cible est:

```text
Utilisateur
  -> Agent principal / Supervisor LangGraph
  -> RAG ou SQL ou Analysis ou Web Search
  -> Synthese finale avec le modele LLM
  -> Reponse dans l'interface
```

## Regle De Cadrage

Toujours rattacher les choix techniques au cadrage EnergyOps-AI et aux documents metier fournis
dans:

```text
docs/
```

et a son alignement projet:

```text
docs/energyops_alignment.md
```

Si une fonctionnalite sort du cadre fuel payment gateway / support technique / operations stations,
elle doit etre consideree comme une extension volontaire, pas comme le coeur du projet.

## Regle De Configuration

Les parametres non sensibles et stables du projet doivent rester dans:

```text
config/settings.yaml
```

Le fichier `.env` doit rester minimal: secrets, cles API et overrides locaux uniquement.

## Regle Evaluation Et Monitoring

EnergyOps-AI doit exposer des evaluations reproductibles pour:

- RAG: hit-rate@K, MRR@K, couverture de reponse attendue, puis groundedness et citations.
- Agents: exact match et contains expected agents pour le routage supervisor.
- Monitoring interne: requetes, erreurs, latence moyenne, routes agents et evenements recents.

Redis sert de runtime event store: cache court terme et persistance legere des derniers evenements
affiches par le dashboard interne. Il ne sert pas au tracing profond des agents, ni a l'evaluation
qualitative du RAG. Elasticsearch sert au retrieval documentaire hybride: BM25 sparse et dense
vector search dans un seul moteur.

LangSmith sert au tracing detaille LangChain/LangGraph: execution du supervisor, appels agents,
metadata de conversation, latence et debug des traces. Il complete Redis: Redis donne l'etat
operationnel recent dans l'application, LangSmith donne la vision fine des runs agentiques et des
evaluations.
