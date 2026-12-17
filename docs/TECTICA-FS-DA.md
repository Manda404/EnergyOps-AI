# TECTICA — Technical Support Intelligent Conversational Agent

## Étude de faisabilité et d'architecture (FS-DA)

| Contrôle documentaire | |
|---|---|
| Référence | TECTICA-FS-DA |
| Type | Étude de faisabilité et d'architecture |
| Projet d'implémentation | EnergyOps-AI |
| Porteur du projet / concepteur EnergyOps-AI | Rostand Surel |
| Étude source | `TECTICA-FS-DA.docx`, INTM Groupe, version du 2025-12-01 (fichier local, hors dépôt) |
| Version Markdown | 1.0, du 2026-12-17 |
| Statut | Document de référence : il fige le besoin. Les évolutions se tracent dans [TECTICA-conformite.md](TECTICA-conformite.md) |
| Classification | Interne, ne pas diffuser hors équipe projet |

> Note de conversion : le texte qui suit reprend fidèlement l'étude source, en anglais, sa langue d'origine. Seules la mise en forme (Markdown, identifiants OBJ-x et SC-x) et quelques coquilles grammaticales ont été modifiées. Les schémas d'origine se trouvent dans `docs/images/tectica/`. La conformité de l'implémentation EnergyOps-AI à cette étude est analysée dans [TECTICA-conformite.md](TECTICA-conformite.md).

### Historique

| Version | Date | Auteur | Modification |
|---|---|---|---|
| 1.0 (Word) | 2025-12-01 | INTM Groupe | Étude de faisabilité initiale |
| 1.0 (MD) | 2026-12-17 | Rostand Surel | Conversion en Markdown, intégration au dépôt EnergyOps-AI |

---

## 1. Executive Summary

The support team managing the fuel payment gateway system is currently facing inefficiencies due to fragmented information. Support agents and managers must manually search through technical PDFs, rely on prebuilt dashboards to check system status, and export data to Excel for analysis. This manual workload increases the time required to resolve station issues and limits real-time visibility into network performance.

To resolve this, we propose developing the **Technical Support Intelligent Conversational Agent (TECTICA)**, a conversational AI tool designed to unify these tasks. This agent will allow staff to ask questions in plain English to retrieve cited technical guidelines, check live transaction statuses from the database, and generate visual performance trends. This solution aims to act as a Level 1 assistant, automating repetitive lookups and enabling faster decision-making.

After evaluating three delivery models, we recommend **Option 2: a modular custom build**. This approach connects a custom interface to industry-standard AI APIs. It is superior to a fully managed SaaS solution because it offers the flexibility to build custom analysis tools that our Project Managers require. It is also significantly cheaper to run monthly than renting dedicated GPU servers in-house.

We propose starting with a **2-week Proof of Concept (PoC)** to validate this approach. The PoC will focus on a critical path scope, covering only Error Code lookups and basic staging database access. This will allow us to demonstrate the system's technical feasibility and security immediately before committing to the full project.

## 2. Introduction

This report assesses the feasibility, architectural options, and resource requirements for developing TECTICA, a specialized conversational AI agent designed to support technical teams (Project Management and Technical Support).

In the current operational environment, technical problem-solving is fragmented. Support Agents must navigate static documentation for guidelines, write manual SQL queries to fetch data from system status, and export data into third-party tools for ad-hoc analysis. This fragmentation leads to increased **Mean Time to Resolution (MTTR)** and operational inefficiencies.

The proposed solution serves as a unified, natural language interface that bridges these gaps. By integrating a Large Language Model (LLM) with specific backend tools (a Knowledge Base, a SQL Database, and an Analytical Sandbox), the system aims to offload Level 1 and Level 1.5 tasks, allowing staff to interact with complex systems using simple conversation.

## 3. Project Objectives

The primary goals of this initiative are defined by the three core functional capabilities required:

- **OBJ-1 — Streamline Issue Resolution (Guideline Retrieval).** Reduce troubleshooting time by enabling instant retrieval of technical guidelines, SOPs, and error documentation. The agent must provide accurate, cited answers from internal knowledge bases, eliminating the need to manually search through PDFs or Wikis.
- **OBJ-2 — Automate Real-Time Visibility (SQL Status Checks).** Give non-technical or busy staff access to system data by letting them query live databases in natural language. This objective aims to provide instant status updates (e.g., ticket status, server health, order tracking) without manual SQL scripting.
- **OBJ-3 — Enable Advanced Data Analysis (Tooling & Calculation).** Facilitate rapid decision-making by automating data processing tasks. The agent will use code execution tools to perform complex analysis, generate visualizations, and identify trends from raw logs or operational datasets on demand.

## 4. User Stories

### Role A — Support Agents (Level 1)

*Focus: immediate station assistance and known errors.*

| ID | Title | Story |
|---|---|---|
| US-01 | Decline Reason | As a Support Agent, I want to enter a specific Response Code (e.g., RC-51) and have the bot explain exactly why the pump declined the card so I can tell the station attendant what to do. |
| US-02 | SOP Retrieval | As a Support Agent, I want to ask "What is the procedure for force-settling a batch offline?" and get the step-by-step guide from the manual. |

### Role B — Technical Support (Level 2/3)

*Focus: deep diagnostics and system health.*

| ID | Title | Story |
|---|---|---|
| US-03 | Live Transaction Query | As a Tech Support Engineer, I want to ask "Check the status of the last 5 transactions at Station ID 405" to verify if the site is successfully processing payments. |
| US-04 | Connectivity Check | As a Tech Support Engineer, I want to ask "List all sites that have missed their heartbeat keep-alive signal for more than 15 minutes" to identify connectivity outages. |

### Role C — Project Managers

*Focus: service delivery, trends, and client reporting.*

| ID | Title | Story |
|---|---|---|
| US-05 | Volume Analysis | As a Project Manager, I want to ask "Plot the transaction volume trend for the 'Fleet Card' scheme over the last 24 hours" to ensure the new update hasn't caused a drop in traffic. |
| US-06 | Deployment Status | As a Project Manager, I want to ask "What is the current version of the payment application running on the Northern Region pumps?" to verify if the rollout is complete. |
| US-07 | Monitoring and Evaluation | As a Project Manager, I want to see via a dashboard how many queries have been resolved by TECTICA. |

## 5. Capabilities Mapping

| User Stories | Primary Objective | Technical Capability Required |
|---|---|---|
| US-01 (Decline Codes), US-02 (Offline Batch SOP) | OBJ-1: Accelerate Resolution | RAG (Knowledge Base): searching Error Manuals & SOP PDFs |
| US-03 (Transaction Status), US-04 (Heartbeat/Uptime) | OBJ-2: Real-Time Visibility | SQL Agent: querying `transactions` and `site_health` tables |
| US-05 (Volume Trends), US-06 (Version Rollout) | OBJ-3: Automated Analysis | Code Interpreter: executing Python for data viz & aggregation |

## 6. Development Options

| Metric | Option 1: Fully Managed (AWS Q / Copilot Studio) | Option 2: Modular API (OpenAI / LangChain) | Option 3: Fully In-House (Llama 3 + Self-Hosted) |
|---|---|---|---|
| Dev Effort | 10–15 man-days | 30–45 man-days | 60–90+ man-days |
| Time-to-Market | 2–3 weeks | 8–10 weeks | 4–6 months |
| Monthly Cost | High (per-user licence) | Low/Medium (per usage) | High (fixed GPU rental) |
| Capability | Good (standard RAG) | Excellent (best analysis) | Good (depends on engineering) |
| Best For | Speed & zero maintenance | Cost efficiency & flexibility | Strict air-gap security |

### 6.1 Option 1 — Fully Managed Service (SaaS)

This approach uses a pre-built enterprise AI platform provided by a major cloud vendor. You do not write code to "build" the AI; instead, you configure it. You upload your Fuel Gateway PDF manuals to their portal, and use their pre-built connectors to link to your SQL database.

- **Tech Stack:** AWS Q Business or Microsoft Copilot Studio with custom configuration.
- **How it works for TECTICA:**
  - *RAG:* Excellent. You simply drag-and-drop the "Ingenico Terminal SOPs" and "Error Code Manuals". The system handles indexing automatically.
  - *SQL:* You configure a "Plugin" that allows the bot to read specific tables (transactions, terminals).
  - *Analysis:* Limited. These platforms rely on pre-set visualization widgets. It will struggle with complex requests like "Compare the decline rate of Visa vs. Mastercard for Site 502."

### 6.2 Option 2 — Modular Custom Build (PaaS/API)

This is a custom application where your team writes the "Orchestrator" code (the brain) but offloads the heavy lifting (the intelligence) to powerful APIs. This is the industry standard for internal enterprise tools.

- **Tech Stack:** Python backend (FastAPI) + OpenAI/Azure OpenAI (LLM) + LangChain + Pinecone + Unstructured.io.
- **How it works for TECTICA:**
  - *RAG:* You build a custom retrieval pipeline. This allows you to prioritize the "2024 Gateway Update" manual over the "2020 Manual" (something Option 1 struggles with).
  - *SQL:* You build a "SQL Agent" that understands the specific nuances of your database schema (e.g., understanding that `stat_code: 99` means "Offline").
  - *Analysis:* You integrate the Code Interpreter (Sandbox). When a Manager asks for a trend graph, the AI literally writes and executes a Python script to generate a precise image file.

### 6.3 Option 3 — Fully In-House (Self-Hosted IaaS)

This approach gives the most control over the different components. You rent raw GPU servers and run open-source models inside your own private network (VPC). No data ever leaves your controlled environment.

- **Tech Stack:** Llama 3 (open-source model) running on GPU servers (AWS EC2 / Azure VM).
- **How it works for TECTICA:**
  - *RAG & SQL:* Similar to Option 2, but you must host the model yourself.
  - *Analysis:* Extremely difficult. To allow the AI to "analyze data", you must build a secure sandbox (like a Docker container) where the AI can write code without accidentally deleting your server files. This is a massive security engineering challenge.

### 6.4 Selection of the Optimal Option

The selection is based on a variety of factors, including the initial setup cost and time to market. On functionality, Option 2 appears to strike the right balance between build and buy. Cost is another important factor, explained in section 8.

## 7. Work Breakdown Structure (man-days)

| Component | Option 1: Managed | Option 2: Modular (Custom) | Option 3: In-House |
|---|---:|---:|---:|
| Infrastructure / Router | 3 | 5 | 10 |
| Agent A (Guidelines) | 3 | 7 | 15 |
| Agent B (SQL Status) | 4 | 10 | 20 |
| Agent C (Analysis) | 2 | 10 | 40 |
| Frontend UI | 2 | 5 | 10 |
| Testing | 1 | 5 | 10 |
| **Total man-days** | **15** | **42** | **105** |

## 8. Costing

### 8.1 Assumptions

| Item | Value |
|---|---|
| Number of users | 10 |
| Queries per user per day | 50 |
| Average tokens per query | 1,500 |
| Pages of documentation | 2,500 |
| Developer daily rate | 400 € |
| Working days per month | 22 |

### 8.2 Development Costs (one-time)

| Phase | Opt 1 (Managed) | Opt 2 (Custom) | Opt 3 (In-House) |
|---|---:|---:|---:|
| Infrastructure / Router | 1,200.00 € | 2,000.00 € | 4,000.00 € |
| Agent A (Guidelines) | 1,200.00 € | 2,800.00 € | 6,000.00 € |
| Agent B (SQL Status) | 1,600.00 € | 4,000.00 € | 8,000.00 € |
| Agent C (Analysis) | 800.00 € | 4,000.00 € | 16,000.00 € |
| Frontend UI | 800.00 € | 2,000.00 € | 4,000.00 € |
| Testing | 400.00 € | 2,000.00 € | 4,000.00 € |
| Initial Doc Parsing (ETL) | 25.00 € | 25.00 € | 25.00 € |
| **Total one-time** | **6,025.00 €** | **16,825.00 €** | **42,025.00 €** |

### 8.3 Operational Costs (monthly)

Selected model tier: **GPT-5 mini**.

| Cost Driver | Opt 1 (Managed) | Opt 2 (Custom) | Opt 3 (In-House) |
|---|---:|---:|---:|
| Platform / Hosting Fees | 200.00 € | 15.00 € | 4,140.00 € |
| Storage (Vector + S3) | 5.00 € | 75.00 € | 50.00 € |
| AI Intelligence Cost | 17.60 € | 28.24 € | Included (fixed HW) |
| **Total monthly** | **222.60 €** | **118.24 €** | **4,190.00 €** |

Under these assumptions, Option 1 may look reasonable, but it is not: it does not provide the basic analysis functionality, and its recurring cost is about twice that of Option 2. Option 2 is therefore considered the safe choice.

## 9. High-Level Architecture

![TECTICA high-level architecture](images/tectica/architecture-globale.png)

Flow: **User → Front End App → (JSON payload) → Security Guardrail (PII filter / injection check) → Intent Router (classifier)**, which dispatches to:

- *"How to?"* → **RAG Agent** → search → Vector DB (manuals)
- *"Status of?"* → **SQL Agent** → select only → SQL replica (transactions)
- *"Analyze trends"* → **Python Sandbox** → execute code → Docker container

The selected agent's final response is returned to the front end, then to the user.

### 9.1 RAG Agent (Agent A)

![RAG agent](images/tectica/agent-rag.png)

1. An LLM generates search queries from the user query.
2. Metadata is extracted to build filters (e.g., `'Ingenico'`), and an embedding vector is created.
3. Hybrid search (vector + metadata filter) runs against the vector DB (Pinecone).
4. Confidence gate: **similarity score > 0.75**. Below it, the fallback "No Info Found" is returned and the query is regenerated.
5. Above it, the LLM generates the final, cited answer.

### 9.2 Data Management Agent (Agent B — SQL)

![SQL agent](images/tectica/agent-sql.png)

1. A **SQL Writer LLM** drafts a query from the user request and the schema definition.
2. A **guardrail (read-only check)** rejects unsafe queries and sends them back to the writer.
3. Safe queries run on a **replica DB** through a read-only connection.
4. On a **DB error**, an **auto-fix loop** sends the error context back to the SQL writer.
5. The JSON result is turned into a natural-language summary.

### 9.3 Analysis Agent (Agent C)

![Analysis agent](images/tectica/agent-analyse.png)

1. A **Reasoning Agent** receives the "analyze trends" request.
2. (a) It asks Agent B to write the query for the data, then (b) writes Python code.
3. The code runs in a **Python sandbox (Jupyter/Docker)**, which saves processed data (`.csv`) and generated images (`.png`).
4. (c) stdout/stderr go back to the reasoning agent for iteration. The files are returned to the user.

## 10. Proposed Proof of Concept (PoC)

A rapid 2-week PoC demonstrates the core capabilities of the system. The short timeframe requires a strictly defined scope.

### 10.1 Scope & Limitations

The PoC focuses on a single use case per agent to prove technical viability.

- **Timeline:** 10 working days (2 weeks).
- **User group:** 2 users (1 Technical Lead, 1 Project Manager).
- **Knowledge Base (Agent A):** restricted to one specific type of manual. The goal is to correctly answer "What does an error mean?".
- **Data Access (Agent B):** connected to the staging database, with access to the `transactions` table only. The goal is to fetch the status of a single transaction ID.
- **Analysis (Agent C):** one predefined workflow. The bot accepts a CSV of daily transaction counts and plots a simple line chart.

### 10.2 Success Criteria

The PoC is successful if:

- **SC-1:** the bot connects to the SQL staging database and runs a read-only query without errors;
- **SC-2:** the Code Interpreter generates a downloadable image file from a dataset;
- **SC-3:** the system provides accurate citations from the uploaded Error Code Manual.

## 11. Conclusion

Based on our analysis of the technical requirements and financial models, we recommend proceeding with **Option 2: the Modular Custom Build**.

This approach offers the most balanced solution for the Fuel Payment Gateway. It provides the specific capabilities we need, such as custom data visualization and secure SQL querying, which off-the-shelf SaaS products often limit. While it requires development effort, it avoids the high monthly licensing fees of managed services.

Financially, this model is more efficient for our team size. With a pay-per-use API structure rather than fixed per-seat licences, monthly operational costs drop, and we pay only for the value the team actually generates.

Technically, this architecture lets us keep strict security standards. We can isolate the code execution environment and enforce read-only database access, so operations stay safe while support staff get the speed and visibility they need to resolve client issues.
