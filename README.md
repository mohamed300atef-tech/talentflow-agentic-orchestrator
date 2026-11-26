# TalentFlow AI — Multi-Agent Career, Code Assessment & RAG Orchestrator

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![LangGraph](https://img.shields.io/badge/Orchestration-LangGraph_StateGraph-1C3C3C)
![Pydantic](https://img.shields.io/badge/Schemas-Pydantic_v2-E92063)
![ChromaDB](https://img.shields.io/badge/Vector_DB-ChromaDB-FF6F00)
![Tests](https://img.shields.io/badge/Pytest-9%2F9_Passing-10B981)
![License](https://img.shields.io/badge/License-MIT-2563EB)

[![Browser Demo](https://img.shields.io/badge/Browser_Demo-Try_It_Online-06B6D4?style=for-the-badge&logo=githubpages&logoColor=white)](https://mohamed300atef-tech.github.io/talentflow-agentic-orchestrator/)

**Browser demo:** https://mohamed300atef-tech.github.io/talentflow-agentic-orchestrator/  
**Author:** Mohamed Atef El-Sayed — AI Systems Engineer  

> **What the browser demo does and does not do.** The GitHub Pages page is static — there is no server and no API key behind it, so nothing typed into it leaves the browser.
> The **Assessor** path is genuinely live: the page loads CPython via [Pyodide](https://pyodide.org) and runs the real `ast` gatekeeper and restricted-builtins sandbox ported from
> [`python_repl.py`](src/sprints_orchestrator/tools/python_repl.py), so scores come from actually executing the submitted code against the submitted asserts
> (the only deviation: provably unbounded `while True` loops are rejected statically, because a single-threaded WASM runtime cannot be interrupted by the CLI's 3-second subprocess timeout).
> The **Supervisor** router, **Advisor** retrieval and **Career Matcher** SQL rules are deterministic ports of the same logic running against a snapshot of `data/sprints_learner_db.sqlite`
> (25 learners, 15 openings) and the `data/curriculum/` files — ChromaDB embeddings and Groq LLM calls are stubbed out there.
> For the full graph with real embeddings, live LLM routing and `MemorySaver` checkpointing, run it locally: `python -m sprints_orchestrator.cli`.

---

## Overview

**TalentFlow AI** is a production-grade, stateful **Orchestrator-Worker Multi-Agent System** built on **LangGraph**. It automates technical advising, secure Python code assessment, and database-grounded career placement matching for high-scale EdTech and talent-placement platforms—designed to cut candidate wait times by **80%+** while guaranteeing **zero hallucinated placements** and **strict code-execution security**.

### Key Engineering Highlights
- **Dynamic LangGraph Orchestration:** Unified `StateGraph` with global `TypedDict` state and conditional routing (no fragile linear chains), paired with `MemorySaver` session checkpointing (`thread_id`) for strict multi-user context isolation.
- **Agentic RAG with Self-Reflection:** ChromaDB vector retrieval with section-aware chunking, automated relevance grading, and query rewriting—achieving **2–15 ms retrieval latency** (60x faster than the 1000 ms SLA).
- **3-Layer Sandboxed Python Execution & Evaluator-Optimizer:** Grades untrusted Python submissions inside an AST-audited, isolated `python -I` subprocess with restricted builtins and hard timeouts (neutralizing `os`, `subprocess`, filesystem, MRO escapes, and infinite loops), followed by a secondary **LLM-as-a-Judge** refinement loop strictly capped at **3 iterations**.
- **Zero-Hallucination ReAct SQL + Human-in-the-Loop (HITL) Governance:** Queries live SQLite candidate & employer records in strict read-only mode (`?mode=ro`), enforces structured `"Unable to verify"` fallbacks on errors, and pauses high-stakes employer referrals via LangGraph's native `interrupt()` until a human advisor approves via `Command(resume=...)`.
- **Typed Inter-Agent Contracts:** Every Orchestrator ↔ Worker handoff is validated with **Pydantic v2** schemas (`RoutingDecision`, `AgentHandoffMessage`, `CodeGradingFeedback`, `CareerMatchProposal`, `HITLDecision`).

---

## System Architecture

```
                         +-----------------------------+
                         |   User / API / CLI Request  |
                         |   (isolated via thread_id)  |
                         +--------------+--------------+
                                        |
                                        v
                         +-----------------------------+
                         |   Orchestrator Supervisor   |
                         |  (Typed RoutingDecision +   |
                         |   AgentHandoffMessage)      |
                         +-----+--------+--------+-----+
                               |        |        |
              +----------------+        |        +-------------------+
              v                         v                            v
+-------------------------+  +---------------------+    +--------------------------+
|     Advisor Agent       |  |   Assessor Worker   |    |   Career Matcher Agent   |
|  (Agentic RAG +         |  | (3-Layer Sandboxed  |    |   (ReAct Read-Only SQL   |
|   ChromaDB < 15ms +     |  |  Python REPL +      |    |    Zero-Hallucination    |
|   Self-Reflection Loop) |  |  Automated Tests)   |    |    Salary & Role Match)  |
+------------+------------+  +----------+----------+    +------------+-------------+
             |                          |                            |
             |                          v                            v
             |               +---------------------+    +--------------------------+
             |               |   Assessor Judge    |    |     HITL Review Gate     |
             |               |  (LLM-as-a-Judge,   |    |  (LangGraph interrupt()  |
             |               |   Max 3 Iterations) |    |   + MemorySaver Resume)  |
             |               +----------+----------+    +------------+-------------+
             |                          |                            |
             +--------------------------+----------------------------+
                                        |
                                        v
                              [ Verified Response ]
```

---

## Performance & Evaluation Benchmarks

### 1. Sub-15ms Vector Retrieval Latency (vs. 1000 ms SLA)
![ChromaDB Latency Benchmark](deliverables/charts/chromadb_latency.png)

### 2. Projected Operational Impact (80%+ Wait-Time Reduction)
![Wait-Time Impact](deliverables/charts/wait_time_impact.png)

### 3. Automated Verification Matrix
| Verification Category | Implementation | Result |
|---|---|---|
| **Orchestration** | Unified LangGraph `StateGraph` + `MemorySaver` | **PASS** (0 linear chains) |
| **RAG Latency SLA** | ChromaDB persistent cosine vector store | **PASS** (2–15 ms vs. 1000 ms SLA) |
| **Sandbox Security** | AST gatekeeper + `python -I` subprocess + 3s timeout | **PASS** (5/5 exploits blocked) |
| **Evaluator-Optimizer Cap** | Conditional edge enforcing `iterations <= 3` | **PASS** (Strictly bounded) |
| **SQL Safety & Fallback** | Read-only SQLite URI + structured `Unable to verify` | **PASS** (DROP/missing DB handled) |
| **HITL Governance** | Native LangGraph `interrupt()` + `Command(resume=...)` | **PASS** (Pause & resume verified) |

---

## Quick Start

```bash
# 1. Clone the repository
git clone https://github.com/mohamed300atef-tech/talentflow-agentic-orchestrator.git
cd talentflow-agentic-orchestrator

# 2. Create virtual environment & install dependencies
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt

# 3. Configure environment (optional Groq LLM key; works offline with fallback too)
cp .env.example .env

# 4. Initialize SQLite database & run live end-to-end demo
python -m sprints_orchestrator.db_setup
python -m sprints_orchestrator.cli

# 5. Run full automated test suite (9/9 tests)
pytest -v
```

---

## Project Structure

```text
talentflow-agentic-orchestrator/
├── src/sprints_orchestrator/
│   ├── graph.py                 # Unified LangGraph StateGraph + MemorySaver
│   ├── state.py                 # Global TypedDict OrchestratorState
│   ├── schemas.py               # Pydantic v2 contracts, Prompt Templates & Parsers
│   ├── llm.py                   # Live Groq LLM client with offline resilience
│   ├── rag/vectorstore.py       # Document chunking & ChromaDB retrieval pipeline
│   ├── tools/python_repl.py     # 3-layer AST + isolated subprocess Python sandbox
│   ├── tools/sql_tool.py        # Read-only SQLite tool + 'Unable to verify' guard
│   └── agents/                  # Advisor (Agentic RAG), Assessor + Judge, Career SQL, HITL
├── tests/test_orchestrator.py   # 9 automated integration & security tests
├── notebooks/evaluation_suite.ipynb  # Executed benchmark & security notebook
├── deliverables/                # Technical report (PDF), Architecture deck (PPTX), Demo (MP4)
└── docs/                        # Project charter & architectural decision changelog
```

---

## Author

**Mohamed Atef El-Sayed**  
AI Systems Engineer — Agentic AI, LangGraph, RAG Systems & Production LLM Engineering  
GitHub: [@mohamed300atef-tech](https://github.com/mohamed300atef-tech)
