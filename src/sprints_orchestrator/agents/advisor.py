"""Advisor Agent Node — Agentic RAG with Self-Reflection.

Maps to Sprints Curriculum:
- Sprint 1, Module 1: Retrieves grounded Sprints curriculum chunks from ChromaDB
  within the <1000ms latency SLA.
- Sprint 2, Module 7: Implements an Agentic RAG loop inside the Advisor node with
  self-reflection document grading and automatic query rewriting when initial
  retrieval relevance is below threshold.
"""

from __future__ import annotations

import re
from typing import Any

from langchain_core.messages import AIMessage

from sprints_orchestrator.config import DEFAULT_CONFIG, OrchestratorConfig
from sprints_orchestrator.llm import call_groq_llm
from sprints_orchestrator.rag.vectorstore import RetrievedChunk, SprintsCurriculumVectorStore
from sprints_orchestrator.schemas import (
    AgentHandoffMessage,
    CurriculumAnswer,
    CurriculumCitation,
    RetrievalReflection,
    UnableToVerifyResponse,
)
from sprints_orchestrator.state import OrchestratorState


QUERY_EXPANSION_HINTS: dict[str, str] = {
    "rag": "ChromaDB vector store chunking self-reflection Agentic RAG",
    "memory": "MemorySaver checkpointer thread_id session isolation LangGraph",
    "grade": "Evaluator-Optimizer LLM-as-a-Judge Python REPL sandbox 3 iterations",
    "sandbox": "Python REPL AST forbidden imports timeout security sandbox",
    "salary": "EGP salary band Fawry e& Egypt Swvl Vodafone Egypt readiness",
    "hitl": "Human-in-the-Loop interrupt MemorySaver career placement escalation",
    "sql": "ReAct SQLite sprints_learner_db SELECT read-only Unable to verify",
    "langgraph": "StateGraph TypedDict conditional routing MemorySaver LangGraph",
}


def reflect_on_retrieval(query: str, chunks: list[RetrievedChunk]) -> RetrievalReflection:
    """Self-reflection grader assessing retrieved chunk relevance and faithfulness."""
    if not chunks:
        return RetrievalReflection(
            is_relevant=False,
            relevance_score=0.0,
            faithfulness_check="insufficient",
            rewritten_query=f"Sprints Advanced Agentic AI curriculum {query}",
            critique="No chunks returned from ChromaDB; expanding query with Sprints terms.",
        )

    query_terms = {t for t in re.findall(r"[a-z0-9_]{3,}", query.lower())}
    top_sim = max(c.similarity for c in chunks)
    combined_text = " ".join(c.content.lower() for c in chunks[:2])
    overlap = (
        sum(1 for t in query_terms if t in combined_text) / max(1, len(query_terms))
    )
    blended_score = round(min(1.0, 0.55 * top_sim + 0.45 * overlap), 3)

    if blended_score >= 0.25 or overlap >= 0.35:
        return RetrievalReflection(
            is_relevant=True,
            relevance_score=blended_score,
            faithfulness_check="grounded",
            critique="Retrieved Sprints curriculum chunks directly cover the learner's query.",
        )

    # Build targeted query rewrite using domain expansion hints
    expansions = [hint for kw, hint in QUERY_EXPANSION_HINTS.items() if kw in query.lower()]
    rewritten = f"{query} {' '.join(expansions) if expansions else 'Sprints Sprint 1 Sprint 2 LangGraph ChromaDB'}"
    return RetrievalReflection(
        is_relevant=False,
        relevance_score=blended_score,
        faithfulness_check="needs_rewrite",
        rewritten_query=rewritten.strip(),
        critique="Initial retrieval relevance below threshold; rewriting query for second pass.",
    )


def build_advisor_node(
    vectorstore: SprintsCurriculumVectorStore,
    config: OrchestratorConfig = DEFAULT_CONFIG,
):
    """Factory returning the LangGraph Advisor Agent node bound to ChromaDB."""

    def advisor_node(state: OrchestratorState) -> dict[str, Any]:
        """Execute Agentic RAG with self-reflection and emit grounded curriculum answers."""
        learner_id = state.get("learner_id", "UNKNOWN")
        original_query = state.get("user_query", "")
        handoffs = list(state.get("handoff_log", []))

        current_query = original_query
        attempts = 0
        total_latency_ms = 0.0
        chunks: list[RetrievedChunk] = []
        reflection = RetrievalReflection(
            is_relevant=False,
            relevance_score=0.0,
            faithfulness_check="insufficient",
            critique="Not yet retrieved.",
        )

        try:
            for attempt in range(1, config.rag_max_rewrites + 2):
                attempts = attempt
                chunks, latency_ms = vectorstore.retrieve(current_query, top_k=config.rag_top_k)
                total_latency_ms = latency_ms
                reflection = reflect_on_retrieval(current_query, chunks)
                if reflection.is_relevant or not reflection.rewritten_query:
                    break
                current_query = reflection.rewritten_query
        except Exception as exc:
            fb = UnableToVerifyResponse(
                component="chromadb_rag",
                reason=f"Curriculum vector retrieval failed: {exc}",
                error_type=type(exc).__name__,
            )
            handoffs.append(
                AgentHandoffMessage(
                    sender="advisor",
                    recipient="orchestrator",
                    task_type="worker_result",
                    learner_id=learner_id,
                    payload=fb.model_dump(),
                    status="unable_to_verify",
                ).model_dump()
            )
            return {
                "unable_to_verify": fb.model_dump(),
                "handoff_log": handoffs,
                "final_response": f"Unable to verify: {fb.reason}",
                "messages": [AIMessage(content=f"Unable to verify: {fb.reason}")],
            }

        citations = [
            CurriculumCitation(
                source=c.source,
                sprint=c.sprint,
                module=c.module,
                relevance_score=c.similarity,
            )
            for c in chunks[:3]
        ]

        # Synthesize grounded response strictly from retrieved Sprints chunks (Groq LLM when online)
        context_block = "\n\n".join(
            f"[{c.sprint} | {c.module} | source={c.source}]\n{c.content}" for c in chunks[:3]
        )
        llm_answer = call_groq_llm(
            system_prompt=(
                "You are the Sprints Curriculum Advisor Agent in Cairo. Answer the learner's "
                "question concisely and accurately using ONLY the provided Sprints curriculum "
                "context. Cite the Sprint and Module names. Do not invent facts."
            ),
            user_prompt=f"Learner Question: {original_query}\n\nRetrieved Curriculum Context:\n{context_block}",
            temperature=0.15,
            max_tokens=360,
        )

        if llm_answer:
            answer_text = (
                f"{llm_answer}\n\n"
                f"*(Groq Live LLM | Retrieved in {total_latency_ms:.1f} ms | "
                f"Self-Reflection: {reflection.faithfulness_check.upper()}, "
                f"passes={attempts}, relevance={reflection.relevance_score:.2f})*"
            )
        else:
            bullet_lines: list[str] = []
            for c in chunks[:2]:
                snippet = " ".join(c.content.splitlines()[1:4]).strip() or c.content[:260]
                bullet_lines.append(f"- **[{c.sprint} | {c.module}]**: {snippet}")

            answer_text = (
                f"Based on the official Sprints curriculum (retrieved in {total_latency_ms:.1f} ms "
                f"with {attempts} self-reflection pass{'es' if attempts > 1 else ''}):\n\n"
                + "\n".join(bullet_lines)
                + f"\n\n*Self-Reflection Audit*: {reflection.faithfulness_check.upper()} "
                f"(relevance={reflection.relevance_score:.2f})."
            )

        structured_answer = CurriculumAnswer(
            answer=answer_text,
            citations=citations,
            retrieval_latency_ms=total_latency_ms,
            reflection_attempts=attempts,
            grounded=reflection.is_relevant,
        )

        handoffs.append(
            AgentHandoffMessage(
                sender="advisor",
                recipient="orchestrator",
                task_type="worker_result",
                learner_id=learner_id,
                payload={
                    "retrieval_latency_ms": total_latency_ms,
                    "reflection_attempts": attempts,
                    "citations": [c.model_dump() for c in citations],
                },
                status="completed",
            ).model_dump()
        )

        return {
            "rag_chunks": [
                {
                    "source": c.source,
                    "sprint": c.sprint,
                    "module": c.module,
                    "similarity": c.similarity,
                    "content": c.content,
                }
                for c in chunks
            ],
            "rag_latency_ms": total_latency_ms,
            "rag_reflection_attempts": attempts,
            "curriculum_answer": structured_answer.model_dump(),
            "handoff_log": handoffs,
            "final_response": structured_answer.answer,
            "messages": [AIMessage(content=structured_answer.answer)],
        }

    return advisor_node
