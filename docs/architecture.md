# Architecture Technique

EnergyOps AI separe clairement orchestration agentique, acces donnees, retrieval, analyse et API.

Le supervisor LangGraph route la demande vers les agents pertinents. Chaque agent expose une
interface controlee et retourne des donnees structurees. La synthese finale assemble les resultats
sans masquer les erreurs partielles.

## Strategie RAG

La V1 utilise un store local base sur chunks et metadonnees persistants en JSON. Ce choix rend la
demo executable sans service externe ni telechargement obligatoire de modele. L'interface pourra
etre remplacee par FAISS + `sentence-transformers` sans changer l'agent RAG.

## Strategie SQL

Le SQL Agent genere des requetes a partir de templates controles. Chaque requete passe ensuite par
`sqlglot` pour verifier:

- statement `SELECT`;
- absence de mot-cle destructeur;
- tables autorisees uniquement;
- ajout d'un `LIMIT`.

## Strategie Analyse

L'Analysis Agent n'execute jamais de code genere. Il choisit parmi un catalogue de fonctions
controlees: volume par heure, taux de refus par scheme, detection simple de pics d'erreurs.

