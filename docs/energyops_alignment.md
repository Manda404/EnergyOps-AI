# Alignement EnergyOps-AI

Ce document relie l'etude de faisabilite source au projet implemente `EnergyOps-AI`.

## Reference

La note de cadrage projet a conserver est:

```text
docs/project_memory.md
```

Le projet presente un agent conversationnel intelligent pour le support technique du fuel payment
gateway. L'objectif est de reduire le MTTR en unifiant l'acces aux manuels, donnees SQL,
dashboards et analyses operationnelles.

## Correspondance Fonctionnelle

| Besoin metier | Implementation EnergyOps-AI |
|---|---|
| Assistant conversationnel pour support technique | Interface Chat Next.js + API FastAPI `/api/v1/chat` |
| Agent documentation / guides / erreurs | `RAGAgent` + documentation sample + citations |
| Agent SQL pour controles operationnels | `SQLAgent` Text-to-SQL + PostgreSQL + validation read-only |
| Agent analyse / tendances | `AnalysisAgent` + fonctions Pandas controlees |
| Recherche externe optionnelle | `Web Search Agent` prepare, a brancher sur You.com ou Tavily |
| Dashboard monitoring / evaluation | Pages Next.js Dashboard/System Status + `/api/v1/metrics` |
| Acces securise aux donnees | `sql_validator.py`, allowlist tables, SELECT only, LIMIT automatique |

## Choix Techniques

EnergyOps-AI garde une architecture modulaire et testable:

- RAG local avec chunking recursif et recherche hybride sparse/BM25 + dense/embeddings.
- LangGraph pour orchestrer le superviseur et les agents.
- LangChain pour les appels modele et le Text-to-SQL controle.
- PostgreSQL local avec schema metier relationnel.
- SQL read-only avec validation stricte avant execution.
- FastAPI + Next.js pour une interface demonstrable localement.

## Couverture Actuelle

- Explication documentaire des codes erreur et procedures.
- Requetes SQL sur stations, terminaux, transactions, incidents, heartbeats et deployments.
- Donnees carburant: litres, montants, types carburant, pompes et transactions.
- Donnees support: incidents, tickets, SLA, alertes et interventions terrain.
- Analyses visualisables dans l'interface: incidents par station, ventes par region, refus,
  settlement, SLA et interventions.

## Ecarts Restants

Analyse detaillee et plan d'action: [TECTICA-conformite.md](TECTICA-conformite.md)
(etude source convertie: [TECTICA-FS-DA.md](TECTICA-FS-DA.md)).

- Brancher et evaluer le provider de recherche web choisi.
- Ajouter des graphiques Python exportables en image si necessaire.
- Enrichir les documents indexes avec les PDFs metier finaux.
- Ajouter une evaluation automatisee du Text-to-SQL sur un jeu de questions reference.
