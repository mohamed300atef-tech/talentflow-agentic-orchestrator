# Sprints Multi-Agent AI Career & Assessment Orchestrator

**Author:** Mohamed Atef El-Sayed (Lead AI Systems Architect, Core Platforms Team — Cairo)  
**Client / Sponsor:** Youssef El-Sherif, VP of Engineering, Sprints (`sprints.ai`)  
**Program:** Sprints Advanced Agentic AI Bootcamp — Graduation Project  

---

## Executive Summary
The **Sprints Multi-Agent AI Career & Assessment Orchestrator** is a stateful, production-grade **Orchestrator-Worker** ecosystem built on **LangGraph** to eliminate operational bottlenecks across Sprints' rapidly scaling MENA bootcamps. It targets an **80% reduction in learner wait times** while guaranteeing **zero hallucinated employer placements** and **strict sandboxed Python grading**.

### Core Capabilities
1. **Curriculum Advisor Agent (Agentic RAG + ChromaDB):** Ingests Sprints curriculum modules into ChromaDB with **<1000 ms** retrieval latency (measured p95 ~2–10 ms), featuring self-reflection document grading and query rewriting.
2. **Technical Assessor Agent (Sandboxed Python REPL + Evaluator-Optimizer):** Executes untrusted learner Python code inside an AST-audited, timeout-enforced isolated subprocess, paired with a secondary **LLM-as-a-Judge** strictly capped at **3 refinement iterations**.
3. **Career Matcher Agent (ReAct SQLite Agent):** Queries live learner records (`sprints_learner_db.sqlite`) and Egyptian hiring partner openings (**Fawry**, **e& Egypt**, **Swvl**, **Vodafone Egypt**) with read-only SQL guards and structured `"Unable to verify"` fallbacks.
4. **Human-in-the-Loop (HITL) Escalation:** Uses LangGraph's native `interrupt()` backed by `MemorySaver` to pause high-stakes employer referrals for human advisor approval before final dispatch.

---

## Architecture Overview
```
                        +---------------------------+
                        |   Learner / CLI Request   |
                        |  (thread_id = learner_id) |
                        +-------------+-------------+
                                      |
                                      v
                        +---------------------------+
                        |   Orchestrator Supervisor |
                        |  (Typed RoutingDecision + |
                        |   AgentHandoffMessage)    |
                        +----+--------+--------+----+
                             |        |        |
            +----------------+        |        +------------------+
            v                         v                           v
+-----------------------+  +--------------------+    +-------------------------+
|    Advisor Agent      |  |  Assessor Worker   |    |  Career Matcher Agent   |
|  (Agentic RAG +       |  | (Sandboxed Python  |    |   (ReAct Read-Only SQL  |
|   ChromaDB <1000ms +  |  |  REPL + Rubric)    |    |  sprints_learner_db)    |
|   Self-Reflection)    |  +---------+----------+    +------------+------------+
+-----------+-----------+            |                            |
            |                        v                            v
            |              +--------------------+    +-------------------------+
            |              |  Assessor Judge    |    |   HITL Review Node      |
            |              | (LLM-as-a-Judge,   |    | (LangGraph interrupt()  |
            |              |  max 3 iterations) |    |  + MemorySaver Resume)  |
            |              +---------+----------+    +------------+------------+
            |                        |                            |
            +------------------------+----------------------------+
                                     |
                                     v
                           [ Final Response ]
```

---

## Quick Start

```bash
# 1. Activate virtual environment
.venv\Scripts\activate

# 2. Initialize SQLite database from starter CSV
python -m sprints_orchestrator.db_setup

# 3. Run the live end-to-end stakeholder demonstration
python -m sprints_orchestrator.cli

# 4. Run the automated verification suite
pytest -v
```

---

## Deliverables Included
- **Source Code:** [`src/sprints_orchestrator/`](src/sprints_orchestrator/)
- **Project Charter:** [`docs/project_charter.md`](docs/project_charter.md)
- **Starter Data & SQLite DB:** [`data/sprints_learner_db.csv`](data/sprints_learner_db.csv), [`data/sprints_learner_db.sqlite`](data/sprints_learner_db.sqlite)
- **Evaluation Notebook:** [`notebooks/evaluation_suite.ipynb`](notebooks/evaluation_suite.ipynb)
- **Written Technical Report (PDF):** [`deliverables/Sprints_Technical_Report_Mohamed_Atef_ElSayed.pdf`](deliverables/Sprints_Technical_Report_Mohamed_Atef_ElSayed.pdf)
- **Stakeholder Presentation (PPTX):** [`deliverables/Sprints_Final_Presentation_Mohamed_Atef_ElSayed.pptx`](deliverables/Sprints_Final_Presentation_Mohamed_Atef_ElSayed.pptx)
- **Recorded End-to-End Demo (MP4):** [`deliverables/Sprints_Live_Demo_Mohamed_Atef_ElSayed.mp4`](deliverables/Sprints_Live_Demo_Mohamed_Atef_ElSayed.mp4)
