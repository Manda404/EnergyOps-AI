# Alignement TECTICA -> EnergyOps AI

Ce document relie l'etude de faisabilite `TECTICA-FS-DA.docx` au projet implemente
`EnergyOps AI`.

## Reference

Le fichier source est:

```text
docs/TECTICA-FS-DA.docx
```

Il presente TECTICA, un agent conversationnel intelligent pour le support technique du fuel
payment gateway. L'objectif est de reduire le MTTR en unifiant l'acces aux manuels, donnees SQL,
dashboards et analyses operationnelles.

## Correspondance fonctionnelle

| TECTICA | EnergyOps AI |
|---|---|
| Conversational AI assistant for technical support | Interface Chat Next.js + API FastAPI `/api/v1/chat` |
| Agent A: Guidelines / Error manuals | `RAGAgent` + documentation sample + citations |
| Agent B: SQL status checks | `SQLAgent` + PostgreSQL schema + validation read-only |
| Agent C: Analysis / trends | `AnalysisAgent` + fonctions Pandas controlees |
| Dashboard for monitoring/evaluation | Pages Next.js Dashboard/System Status + `/api/v1/metrics` |
| Secure read-only database access | `sql_validator.py`, allowlist tables, SELECT only, LIMIT automatique |
| PoC with error codes and staging DB access | Sample docs RC-51/RC-91/RC-96 + tables transactions/site_health |

## Difference assumee

L'etude TECTICA recommande une option modulaire API/PaaS avec OpenAI/Azure OpenAI, Pinecone et
Unstructured.io. Le master prompt EnergyOps AI ajoute une contrainte stricte: demonstration a
cout 0 euro, sans cle LLM payante obligatoire.

EnergyOps AI garde donc la meme architecture fonctionnelle, mais remplace les services payants par
des composants locaux ou open source:

- Pinecone -> store local compatible evolution FAISS.
- OpenAI/Azure OpenAI obligatoire -> couche LLM extensible, mais fonctionnement de base sans cle.
- Code Interpreter arbitraire -> outils analytiques controles pour eviter l'execution de code non sur.
- Staging DB reelle -> PostgreSQL local avec donnees synthetiques.

## Points deja couverts

- User story US-01: RC-51 explique via documentation citee.
- User story US-02: procedure offline settlement presente dans `offline_settlement_sop.txt`.
- User story US-03: requetes transactionnelles preparees dans `SQLAgent`.
- User story US-04: heartbeat > 15 minutes couvert par `site_health`.
- User story US-05: analyse de volumes/taux de refus via `AnalysisService`.
- User story US-06: versions applicatives via table `deployments`.
- User story US-07: metrics via endpoint `/api/v1/metrics`.

## Ecarts restants

- Le dashboard est une V1; les graphiques avancés et exports images restent a enrichir.
- Le RAG actuel utilise un retriever local lexical persistant; FAISS + embeddings est prevu en roadmap.
- La base PostgreSQL doit etre lancee via Docker Compose pour activer les agents SQL/Analysis de bout
  en bout.
- Le PoC TECTICA mentionne un upload CSV pour l'analyse; la V1 analyse surtout PostgreSQL.

Conclusion: EnergyOps AI est concordant avec TECTICA sur le besoin, les user stories, les agents et
les criteres de securite. Les differences techniques sont volontaires et liees a la contrainte
portfolio/free-tier du master prompt.
