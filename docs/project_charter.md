# Project Charter: Sprints Multi-Agent AI Career & Assessment Orchestrator

> **Read this first.** This charter is a graduation-project deliverable for the Sprints Advanced
> Agentic AI Bootcamp, written in-role as the brief asked. The sponsor named below is part of that
> scenario, not a real engagement, and the learner and hiring-partner records are synthetic data
> generated for it. The engineering, the measurements and the test suite in this repository are real.

| Field | Details |
|---|---|
| **Project Title** | Sprints Multi-Agent AI Career & Assessment Orchestrator |
| **Prepared By** | Mohamed Atef El-Sayed — Lead AI Systems Architect, Core Platforms Team (Cairo) |
| **Executive Sponsor** | Youssef El-Sherif, VP of Engineering, Sprints (sprints.ai) |
| **Program** | Sprints Advanced Agentic AI Bootcamp — Graduation Project |
| **Date** | November 2026 |

---

## 1. Problem Statement
Sprints is rapidly scaling its employer-connected tech bootcamps across Egypt and the MENA region, serving thousands of active learners targeting placements at leading hiring partners (**Fawry**, **e& Egypt**, **Swvl**, and **Vodafone Egypt**). Manual operations have become the primary growth bottleneck:
- **Student Success Advisors** are overwhelmed by repetitive curriculum and syllabus questions.
- **Technical Graders** face growing queues manually reviewing and executing Python assignments.
- **Career Placement Specialists** spend hours manually cross-referencing learner progress, scores, and EGP salary expectations against hiring partner requirements—where a single hallucinated qualification or mismatched referral risks damaging hard-earned employer trust.

## 2. Project Objective & Business KPI
Build a resilient, stateful, production-grade **Orchestrator-Worker Multi-Agent Ecosystem** on **LangGraph** that automates curriculum advising, secure Python code grading, and database-grounded career placement matching—targeting an **80% reduction in learner wait times** while maintaining **zero hallucinated placements** and **strict code-execution security**.

## 3. Scope (Sprint 1 & Sprint 2 Integration)
### In Scope
1. **Sprint 1 Foundations**:
   - **Document Ingestion & Vectorization Pipeline** loading Sprints curriculum modules into **ChromaDB** with sub-1000ms retrieval latency.
   - **Strongly Typed Prompt Templates & Pydantic v2 Output Parsers** governing all LLM inputs/outputs and structured error fallbacks.
   - **ReAct SQL Career Agent** querying `sprints_learner_db.sqlite` (populated from `sprints_learner_db.csv`) with read-only SQL guards and `"Unable to verify"` graceful fallbacks.
   - **Strictly Sandboxed Python REPL Tool** with AST validation, restricted builtins, and execution timeouts to safely grade untrusted learner code.
2. **Sprint 2 Multi-Agent Orchestration**:
   - **Unified LangGraph `StateGraph`** with a global `TypedDict` state and dynamic conditional routing (no deprecated linear chains).
   - **`MemorySaver` Checkpointer** isolating and persisting per-learner multi-turn sessions via `thread_id`.
   - **Agentic RAG (Advisor Node)** featuring self-reflection document grading and query rewriting.
   - **Evaluator-Optimizer Loop (Assessor Node)** pairing code grading with a secondary LLM-as-a-Judge strictly capped at **3 refinement iterations**.
   - **Human-in-the-Loop (HITL) Escalation** using LangGraph's native `interrupt()` to pause high-stakes employer referrals for human advisor approval before dispatch.
   - **Standardized Inter-Agent Contracts** using validated Pydantic handoff envelopes between Orchestrator and Workers.

### Out of Scope
- Direct ATS/HRIS write integrations with external employer portals (handled post-HITL approval in Phase 2).
- Live payment/billing or LMS enrollment management.

## 4. Non-Functional Requirements & Success Criteria
| Criterion | Target | Verification Method |
|---|---|---|
| Orchestration Engine | 100% LangGraph `StateGraph` | Architecture audit & unit tests |
| ChromaDB Retrieval Latency | Consistently `< 1000 ms` (p95) | Automated benchmark suite |
| Python REPL Security | 0 sandbox escapes (`os`, `sys`, `subprocess`, `open`, network blocked) | Penetration test suite |
| Graceful Fallback | Structured `"Unable to verify"` response on SQL/REPL exceptions | Fault-injection tests |
| Evaluator-Optimizer Cap | Strictly `<= 3` refinement iterations | State trace & unit tests |
| Placement Safety | 100% of high-stakes employer referrals gated by HITL `interrupt()` | End-to-end HITL tests |
