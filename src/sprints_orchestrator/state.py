"""Global TypedDict State Definition for the Sprints LangGraph StateGraph.

Maps to Sprints Curriculum:
- Sprint 2, Module 5: Defines the unified `OrchestratorState` TypedDict shared across
  all LangGraph nodes (Orchestrator Supervisor, Advisor, Assessor Worker/Judge,
  Career Matcher, and HITL Review).
- Sprint 2, Module 6: Compatible with LangGraph `MemorySaver` checkpointing so every
  learner's conversation and escalation state is isolated per `thread_id`.
"""

from __future__ import annotations

from typing import Annotated, Any, TypedDict

from langchain_core.messages import AnyMessage
from langgraph.graph.message import add_messages


class OrchestratorState(TypedDict, total=False):
    """Unified global state flowing through the Sprints LangGraph StateGraph."""

    # Multi-turn conversation history managed by LangGraph's add_messages reducer
    messages: Annotated[list[AnyMessage], add_messages]

    # Request context
    learner_id: str
    user_query: str
    submitted_code: str
    test_code: str
    assignment_prompt: str

    # Supervisor routing & standardized inter-agent handoffs (Sprint 2, Module 9)
    route: str
    routing_decision: dict[str, Any]
    handoff_log: list[dict[str, Any]]

    # Advisor Agentic RAG state (Sprint 1 Mod 1 + Sprint 2 Mod 7)
    rag_chunks: list[dict[str, Any]]
    rag_latency_ms: float
    rag_reflection_attempts: int
    curriculum_answer: dict[str, Any]

    # Assessor Evaluator-Optimizer state (Sprint 1 Mod 4 + Sprint 2 Mod 8)
    sandbox_result: dict[str, Any]
    grading_feedback: dict[str, Any]
    judge_evaluation: dict[str, Any]
    refinement_iterations: int
    simulate_strict_judge: bool

    # Career Matcher ReAct SQL state (Sprint 1 Mod 3)
    sql_trace: list[str]
    career_proposal: dict[str, Any]

    # Human-in-the-Loop (HITL) escalation state (Sprint 2 Mod 9)
    hitl_required: bool
    hitl_reason: str
    hitl_decision: dict[str, Any]

    # Graceful fallback & final user-facing output
    unable_to_verify: dict[str, Any] | None
    final_response: str
