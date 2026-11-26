# Sprints Advanced Agentic AI Bootcamp — Sprint 1: Foundations of Agentic Systems

## Module 1: Document Ingestion & Vectorization Pipelines
Sprints learners build production Retrieval-Augmented Generation (RAG) pipelines using LangChain document loaders, recursive character text splitters, and ChromaDB as the persistent vector store.
- **Chunking Strategy**: Recommended chunk size of 400–600 characters with 80–100 character overlap to preserve semantic context across headings and bullet points.
- **Vector Store**: ChromaDB persistent collections with cosine similarity distance (`hnsw:space: cosine`).
- **Latency SLA**: Context retrieval must complete in under **1000 milliseconds** (1.0s) to prevent orchestrator timeouts during high-concurrency cohort hours in Cairo and across MENA.
- **Metadata Tagging**: Every chunk must store `source`, `module_id`, `sprint`, and `topic` metadata so the Advisor Agent can cite exact Sprints modules.

## Module 2: Strongly Typed Prompt Engineering & Pydantic Output Parsers
To prevent malformed responses and downstream crashes in multi-agent systems, Sprints enforces **Pydantic v2** schemas across all prompt templates and output parsers:
- Every LLM call uses a structured `PromptTemplate` / `ChatPromptTemplate` bound to a Pydantic `BaseModel`.
- Output schemas include explicit field validators, Literal enums for routing decisions, and confidence scores.
- When a tool fails or evidence is missing, agents must emit a structured `UnableToVerifyResponse` rather than fabricating facts.

## Module 3: ReAct Agents & Custom SQL Tools
Learners equip a Reasoning + Acting (ReAct) agent with a read-only SQLite query tool to inspect the Sprints Learner Database (`sprints_learner_db.sqlite`):
- **Schema Columns**: `learner_id`, `name`, `bootcamp_track`, `completed_modules`, `python_assignment_score`, `target_salary_egp`, `preferred_employers`, `readiness_status`.
- **Security Rules**: Only `SELECT` statements are permitted; destructive keywords (`DROP`, `DELETE`, `UPDATE`, `INSERT`, `ALTER`, `ATTACH`, `PRAGMA`) are strictly rejected before execution.
- **Graceful Degradation**: Any SQLite operational error or missing record returns a structured `"Unable to verify"` payload.

## Module 4: Secure Python REPL Tool for Automated Assessment
The Sprints Assessor Agent grades learner Python code submissions by executing test cases inside a **strictly sandboxed Python REPL**:
- **AST Gatekeeper**: Parses submitted code into an Abstract Syntax Tree (AST) and rejects forbidden imports (`os`, `sys`, `subprocess`, `socket`, `shutil`, `pathlib`, `ctypes`, `importlib`) and dangerous calls (`eval`, `exec`, `compile`, `__import__`, `open`, `input`).
- **Restricted Builtins**: Only safe mathematical, container, and string builtins are exposed (`len`, `range`, `sum`, `min`, `max`, `sorted`, `enumerate`, `zip`, `map`, `filter`, `int`, `float`, `str`, `list`, `dict`, `set`, `tuple`, `bool`, `abs`, `round`, `print`, `isinstance`, `Exception`, `ValueError`, `TypeError`).
- **Timeout & Resource Isolation**: Execution runs with a strict timeout (default 3 seconds) to neutralize infinite loops (`while True: pass`) and denial-of-service attempts.
