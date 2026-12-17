# Rapport de conformité : EnergyOps-AI face à l'étude TECTICA-FS-DA

| Contrôle documentaire | |
|---|---|
| Référence | TECTICA-CONF-001 |
| Exigences de référence | [TECTICA-FS-DA.md](TECTICA-FS-DA.md) |
| Système audité | EnergyOps-AI, branche `feature/claude-voice-ui-lab`, commit `dbcd872` |
| Auteur / porteur du projet | Rostand Surel |
| Date | 2026-12-17 |
| Version | 1.0 |
| Statut | Pour revue |

## 1. Synthèse

**Verdict : conforme sur le fond, non conforme sur trois exigences de sécurité et d'architecture que l'étude jugeait structurantes.**

EnergyOps-AI suit l'option retenue par l'étude (option 2, build modulaire FastAPI + LangChain + API LLM). Les trois capacités demandées existent et fonctionnent de bout en bout : RAG documentaire cité, Text-to-SQL en lecture seule, analyses visualisables. Le projet va même au-delà sur la recherche hybride, l'évaluation et l'observabilité. En revanche :

1. **Le garde-fou de sécurité en entrée (filtre PII / détection d'injection) n'existe pas.** Dans l'architecture cible, c'est le premier composant après le front.
2. **L'agent d'analyse n'est pas un « code interpreter ».** Il exécute 9 analyses SQL prédéfinies, choisies par mots-clés. Il n'y a ni génération de code Python, ni sandbox, ni image téléchargeable : le critère de succès SC-2 du PoC n'est pas atteint.
3. **La lecture seule SQL ne repose que sur l'application.** L'agent se connecte avec le compte propriétaire de la base, sans réplica ni rôle read-only, et le timeout SQL configuré n'est jamais appliqué.

| Indicateur | Résultat |
|---|---|
| User stories couvertes (7) | 4 conformes, 3 partielles, 0 absente |
| Critères de succès du PoC (3) | 2 atteints, 1 non atteint (SC-2) |
| Composants d'architecture (6) | 2 conformes, 2 partiels, 2 non conformes |
| Tests automatisés | 45 tests passants |
| Évaluation RAG hybride (34 cas, 13 documents) | nDCG@4 = 0.86, MRR@4 = 0.84, Recall@4 = 0.98, Precision@4 = 0.47 (BM25 seul : nDCG@4 = 0.67) |
| Évaluation routage (20 cas, routeur par mots-clés) | exact match = 0.65, F1 micro = 0.82 |

> Limite de l'audit : corpus et questions sont fictifs (34 et 20 cas). Ces scores comparent des réglages entre eux ; ils ne prédisent pas la qualité sur les manuels réels. L'ancienne évaluation (hit-rate 1.0 sur 5 cas) ne mesurait rien : avec 4 documents d'un seul chunk et un top-K de 4, chaque question récupérait tout le corpus.

## 2. Méthode

Chaque exigence de l'étude (objectifs, user stories, schémas d'architecture, périmètre et critères du PoC, sécurité) a été confrontée au code source, au schéma de base, aux données de démonstration et au dernier rapport d'évaluation (`data/evaluation/reports/latest_evaluation.json`).

Légende des statuts :

| Statut | Signification |
|---|---|
| ✅ Conforme | Exigence satisfaite, preuve dans le code |
| 🟡 Partiel | Satisfaite en partie, ou par un moyen différent de celui prévu |
| ❌ Non conforme | Absente ou contraire à l'étude |
| ➕ Extension | Hors périmètre de l'étude, ajoutée volontairement |

## 3. Matrice de traçabilité des user stories

| ID | Exigence | Implémentation EnergyOps-AI | Statut | Écart |
|---|---|---|---|---|
| US-01 | Expliquer un code refus (ex. RC-51) | `RAGAgent` sur `payment_gateway_error_codes.txt`, avec citations, plus la table `response_codes` (libellé, sévérité, action support). Cas « Que signifie le code RC-51 ? » réussi en évaluation | ✅ | Aucun |
| US-02 | Procédure de force-settle d'un batch offline | `offline_settlement_sop.txt` indexé, `RAGAgent` | ✅ | Les sources sont des `.txt` synthétiques, pas les manuels PDF réels |
| US-03 | 5 dernières transactions d'une station | `SQLAgent` sur `transactions` (station_id, terminal_id, response_code, status) | ✅ | Les identifiants de station de démo vont de 4001 à 4040 : la station « 405 » de l'exemple n'existe pas |
| US-04 | Sites sans heartbeat depuis plus de 15 min | Table `site_health.heartbeat_at`. La règle des 15 min est décrite au LLM dans `sql_catalog.py` | 🟡 | Logique conforme, mais les données s'arrêtent au 2026-08-30 : aujourd'hui, **toutes** les stations ressortent hors ligne (voir §6) |
| US-05 | Tendance du volume « Fleet Card » sur 24 h | `AnalysisService.transaction_volume_by_hour`, graphique ligne côté front | 🟡 | Pas de filtre par moyen de paiement (la requête agrège tous les schémas). La fenêtre `NOW() - 24h` retombe sur des données vieilles de 3,5 mois et renvoie donc un résultat vide |
| US-06 | Version applicative déployée dans une région | `SQLAgent` sur `deployments.application_version` et `terminals.software_version` | ✅ | L'étude rattache cette story à l'agent d'analyse : SQL est un choix plus juste. « Northern Region » correspond ici à Hauts-de-France |
| US-07 | Tableau de bord des requêtes résolues | `/api/v1/metrics` (requêtes, erreurs, latence, routes agents) stocké dans Redis, plus un écran Dashboard | 🟡 | La métrique « résolu » n'existe pas. `/api/v1/feedback` existe côté API mais **n'est appelé nulle part par le front** : aucune donnée de résolution n'est donc collectée |

## 4. Conformité de l'architecture

| Composant (schéma §9) | Cible TECTICA | EnergyOps-AI | Statut |
|---|---|---|---|
| Front-end | Application web | Next.js 16 / React 19, port 3002 | ✅ |
| Security Guardrail | Filtre PII et détection d'injection de prompt avant le routeur | Aucun. Le message utilisateur part tel quel vers le routeur et les LLM | ❌ |
| Intent Router | Classifieur d'intention | `route_query` : superviseur LLM (LangGraph), avec repli déterministe par mots-clés. Il peut sélectionner plusieurs agents | ✅ |
| Agent A — RAG | Requêtes générées par LLM, filtre métadonnées, recherche hybride, seuil > 0.75, repli « No info found » | Chunking récursif, recherche hybride Elasticsearch (BM25 0.45 / dense 0.55), top-k 4, citations | 🟡 |
| Agent B — SQL | SQL writer, garde-fou read-only, réplica, auto-correction sur erreur BDD, résumé en langage naturel | Validation sqlglot (SELECT seul, liste blanche de tables, LIMIT automatique), une tentative de réparation, synthèse LLM | 🟡 |
| Agent C — Analyse | Agent de raisonnement, code Python généré, sandbox Docker/Jupyter, export `.csv` et `.png` | 9 requêtes SQL/Pandas codées en dur, choisies par mots-clés, rendu Recharts côté front | ❌ |

### 4.1 Détail des écarts : agent RAG

| Exigence | Constat |
|---|---|
| Seuil de confiance > 0.75 et repli « No info found » | Absent. Les top-k documents sont toujours transmis au LLM, même s'ils sont peu pertinents : c'est un risque d'hallucination sur une question hors corpus |
| Filtre par métadonnées (constructeur, ex. `Ingenico`) | Absent |
| Priorité au manuel le plus récent (« 2024 Gateway Update » plutôt que « 2020 Manual ») | Absent : aucun champ version ou date n'est indexé. Mesuré : sur les questions de version, le manuel 2020 passe devant les release notes 2024 (nDCG@4 = 0.72 en hybride) |
| Reformulation de requête par LLM | Absente : la question brute est envoyée à la recherche |
| Vector DB Pinecone | Remplacée par Elasticsearch, ce qui est acceptable et même préférable : BM25 et dense dans un seul moteur, auto-hébergé |

### 4.2 Détail des écarts : agent SQL

| Exigence | Constat |
|---|---|
| Garde-fou read-only | ✅ `validate_readonly_sql` : SELECT seul, tables autorisées, LIMIT injecté |
| Connexion read-only / réplica | ❌ Le backend utilise le compte `energyops`, propriétaire de la base. Le validateur est donc la **seule** barrière : un contournement du parseur donnerait un accès en écriture |
| Timeout de requête | ❌ `sql.timeout_seconds: 5` est déclaré dans `config/settings.yaml` mais n'est utilisé nulle part. Une requête lourde générée par le LLM peut donc bloquer un worker |
| Auto-correction sur erreur BDD | 🟡 Une réparation existe, mais seulement en cas d'échec de **validation**. Une erreur à l'exécution (colonne inexistante, type) n'est pas renvoyée au LLM |
| Résumé en langage naturel | ✅ |

### 4.3 Écart majeur : agent d'analyse

L'étude justifie le choix de l'option 2 par sa capacité d'analyse libre (« the AI literally writes and executes a Python script »). C'est le poste le plus chiffré du WBS : 10 jours-homme sur 42. L'implémentation actuelle est un catalogue de 9 analyses prédéfinies :

- la question « Compare Visa vs Mastercard decline rate **for Site 502** », citée dans l'étude comme le cas que le SaaS ne sait pas traiter, renvoie le taux de refus global, sans filtre sur le site ;
- une question non reconnue retombe silencieusement sur « volume des dernières 24 h » ;
- aucun fichier `.png` ou `.csv` n'est produit.

Ce choix est défendable pour un PoC, car il élimine le risque d'exécution de code arbitraire, que l'étude qualifie de « massive security engineering challenge ». Mais il doit être **acté comme une dérogation** et non présenté comme conforme.

## 5. Critères de succès du PoC

| Critère | Statut | Preuve |
|---|---|---|
| SC-1 : requête read-only sur la base de staging, sans erreur | ✅ | `SQLService.execute_readonly`, tests `test_sql_agent.py` et `test_sql_validator.py` |
| SC-2 : le code interpreter produit une image téléchargeable | ❌ | Pas de sandbox ni de génération d'image. Les graphiques sont rendus côté navigateur et ne sont pas exportables |
| SC-3 : citations exactes depuis le manuel des codes erreur | ✅ | Citations retournées par `/api/v1/chat`. Hit-rate@4 = 1.0 sur le jeu d'évaluation |

Le périmètre réalisé dépasse celui du PoC : 14 tables au lieu de `transactions` seule, 4 documents au lieu d'un, upload PDF. C'est un atout pour la démonstration, mais cela élargit la surface à sécuriser (voir §4.2).

## 6. Exigences non fonctionnelles et constats transverses

| Sujet | Constat | Gravité |
|---|---|---|
| Authentification et habilitations | Aucune authentification sur l'API : tout poste du réseau peut interroger la base et uploader des documents. L'étude cible 3 rôles (L1, L2/3, PM) qui ne sont pas modélisés | Haute |
| Fraîcheur des données de démo | Les données synthétiques s'arrêtent au 2026-08-30. Les cas « 24 h » (US-05) et « heartbeat > 15 min » (US-04) donnent un résultat faux en démonstration. À corriger par une génération relative à `NOW()` avant toute démo | Haute (démo) |
| Upload de documents | Le contrôle de taille a lieu **après** l'écriture complète sur disque, et le nom de fichier écrase un document existant du même nom sans avertissement | Moyenne |
| Statut système dans l'UI | Le statut API/BDD n'est lu qu'au chargement de la page, sans nouvelle tentative : il reste « checking » si le backend démarre après le front | Faible |
| Coût d'exploitation | L'étude chiffre GPT-5 mini à 28 €/mois. EnergyOps-AI utilise Hugging Face (Qwen 2.5 7B) ou Claude : le chiffrage est à refaire avec le modèle retenu | Info |
| Évaluation | Supérieur à l'étude, qui n'en prévoyait pas : évaluation RAG et routage reproductible, tracing LangSmith, métriques Redis | ✅ |
| Industrialisation | Supérieur à l'étude : Docker Compose complet, Makefile documenté, 45 tests | ✅ |

## 7. Écarts assumés (décisions d'architecture)

Ces différences sont des choix motivés. Ils restent conformes à l'esprit de l'option 2 et sont à valider formellement :

| Étude | EnergyOps-AI | Justification |
|---|---|---|
| OpenAI / Azure OpenAI | Hugging Face (Qwen 2.5) et Anthropic Claude, provider configurable | Indépendance fournisseur, coût |
| Pinecone | Elasticsearch (hybride BM25 + dense) | Un seul moteur auto-hébergé, meilleur sur les codes techniques (RC-51) |
| Unstructured.io | PyMuPDF + chunking récursif | Suffisant pour du PDF texte, aucune dépendance SaaS |
| Routeur à 3 branches | Superviseur LangGraph multi-agents | Permet les questions mixtes (doc + données) |
| — | ➕ Agent de recherche web (You.com / Tavily) | Extension hors périmètre ; à désactiver si la politique de données interdit les appels externes |
| — | ➕ Dictée vocale | Extension d'ergonomie pour le support L1 |

## 8. Plan d'action

| Priorité | Action | Exigence | Charge estimée |
|---|---|---|---|
| P0 | Créer un rôle PostgreSQL `energyops_ro` (SELECT seul sur les tables autorisées) dédié à l'agent SQL, et appliquer `statement_timeout` à partir de `sql_timeout_seconds` | §4.2, sécurité | 0,5 j |
| P0 | Régénérer les données synthétiques relativement à la date courante (ou décaler les timestamps au chargement) | US-04, US-05 | 0,5 j |
| P0 | Ajouter un garde-fou d'entrée : masquage des PAN et données personnelles, plus une heuristique ou un classifieur anti-injection avant `route_query` | §4, sécurité | 2 j |
| P1 | Appeler `/api/v1/feedback` depuis le front (👍/👎 « résolu ») et exposer un taux de résolution dans `/api/v1/metrics` | US-07 | 1 j |
| P1 | Seuil de score RAG et réponse « information non trouvée dans la documentation » | §4.1 | 1 j |
| P1 | Réparation SQL également sur erreur d'exécution (renvoi de l'erreur au LLM, 1 tentative) | §4.2 | 0,5 j |
| P1 | Authentification (SSO ou clé par rôle) et rôles L1 / L2-3 / PM | §6 | 3 j |
| P2 | Paramétrer les analyses (filtres schéma, site, période) extraits par le LLM, ou décider formellement de la sandbox Python (conteneur isolé, sans réseau, quotas) | US-05, SC-2 | 3 à 10 j |
| P2 | Métadonnées documentaires (constructeur, version, date) avec filtre et priorité au plus récent | §4.1 | 2 j |
| P2 | Indexer les manuels PDF réels, rejouer `make evaluate` dessus, et ajouter un jeu d'évaluation Text-to-SQL (≥ 30 cas) | US-01, US-02 | 3 j |

Une fois les P0 et P1 traités (environ 9 jours), EnergyOps-AI satisferait l'ensemble des user stories et 2 critères PoC sur 3. Le troisième (SC-2) dépend de la décision « sandbox ou pas » attendue en P2.

## 9. Décisions attendues

1. **Agent d'analyse** : valider la dérogation (analyses prédéfinies, sans exécution de code), ou lancer la sandbox prévue par l'étude.
2. **Recherche web** : la conserver activée ou non, au regard de la politique de sortie des données.
3. **Modèle LLM de production** : choisir, puis mettre à jour le chiffrage opérationnel (§8.3 de l'étude).
