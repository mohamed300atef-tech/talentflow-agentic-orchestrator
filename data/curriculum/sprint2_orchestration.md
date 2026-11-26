# Sprints Advanced Agentic AI Bootcamp — Sprint 2: Multi-Agent Orchestration with LangGraph

## Module 5: Unified StateGraph Architecture & TypedDict Global State
In Sprint 2, Sprints transitions from linear chains to **LangGraph `StateGraph`** for stateful, cyclic, and dynamically routed multi-agent orchestration:
- A single global `TypedDict` state (`OrchestratorState`) flows across all nodes, recording conversation history (`messages`), `learner_id`, active `route`, structured inter-agent handoff payloads, RAG retrieval artifacts, code grading iterations, SQL query results, and HITL escalation flags.
- Conditional edges route dynamically between the Supervisor/Orchestrator and specialized Worker nodes (`advisor`, `assessor`, `career_matcher`, `hitl_review`).

## Module 6: Session Isolation & Persistence with MemorySaver
Sprints serves thousands of concurrent learners across Egypt, Saudi Arabia, and the UAE. Context bleed between learners is a critical privacy defect.
- The LangGraph orchestrator compiles with `MemorySaver()` as its checkpointer.
- Every invocation passes `config={"configurable": {"thread_id": learner_id}}` (or session-scoped thread ID), guaranteeing isolated multi-turn memory per learner and enabling pause/resume for Human-in-the-Loop interrupts.

## Module 7: Agentic RAG with Self-Reflection (Advisor Agent)
Rather than naive retrieve-and-generate, the Sprints Advisor Agent implements an **Agentic RAG** loop:
1. **Retrieve**: Query ChromaDB for top-k curriculum chunks.
2. **Self-Reflect / Grade**: Evaluate whether retrieved chunks actually answer the learner's question (relevance score >= threshold) and check for hallucination/faithfulness.
3. **Query Rewrite**: If context is insufficient, rewrite the query using Sprints terminology and re-retrieve (capped at 2 retries).
4. **Grounded Generation**: Synthesize a clear answer citing the exact Sprints module and sprint number.

## Module 8: Evaluator-Optimizer Pattern (Assessor Agent)
To guarantee fair, pedagogical Python grading:
- **Worker (Assessor)**: Executes the learner's code in the sandboxed Python REPL against unit tests, computes a numeric score (0–100), and drafts actionable feedback.
- **Evaluator (LLM-as-a-Judge)**: Audits the Assessor's score and feedback against Sprints grading criteria (correctness, edge-case coverage, code clarity, no hallucinated errors, constructive tone).
- **Hard Iteration Cap**: If the Judge requests improvements, the Assessor refines its feedback and re-submits. The loop **strictly halts after a maximum of 3 refinement iterations** to bound token consumption and latency.

## Module 9: Human-in-the-Loop (HITL) Escalation & Standardized Handoffs
Because career placements with **Fawry**, **e& Egypt**, **Swvl**, and **Vodafone Egypt** carry high reputational stakes:
- Whenever a learner is recommended for an employer referral, has a `Needs Review` / `Dropped` status, requests a target salary above market band, or disputes an assessment grade, the graph invokes LangGraph's `interrupt()` inside the `hitl_review` node.
- Execution pauses cleanly at the checkpoint until a Sprints human advisor resumes the thread with `Command(resume={"decision": "approved" | "rejected" | "modified", "advisor_notes": ...})`.
- All Orchestrator <-> Worker messages are validated via Pydantic `AgentHandoffMessage` envelopes containing `sender`, `recipient`, `task_type`, `payload`, `timestamp`, and `correlation_id`.
