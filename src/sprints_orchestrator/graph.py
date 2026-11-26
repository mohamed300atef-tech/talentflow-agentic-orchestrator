"""Unified LangGraph StateGraph Orchestrator with MemorySaver Checkpointing.

Maps to Sprints Curriculum:
- Sprint 2, Module 5: Unified LangGraph `StateGraph` defining global `TypedDict` state
  and dynamic conditional routing (avoiding deprecated linear chains).
- Sprint 2, Module 6: Integrates `MemorySaver` checkpointer to isolate and persist
  each learner's session state via `thread_id`.
- Sprint 2, Module 9: Enforces standardized Pydantic `AgentHandoffMessage` contracts
  between the Orchestrator Supervisor and Worker nodes.
"""

from __future__ import annotations

from typing import Any, Literal

from langchain_core.messages import HumanMessage
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command

from sprints_orchestrator.agents.advisor import build_advisor_node
from sprints_orchestrator.agents.assessor import (
    assessor_judge_node,
    assessor_worker_node,
    route_after_judge,
)
from sprints_orchestrator.agents.career_matcher import build_career_matcher_node
from sprints_orchestrator.agents.hitl import hitl_review_node
from sprints_orchestrator.config import DEFAULT_CONFIG, OrchestratorConfig
from sprints_orchestrator.db_setup import initialize_sqlite_db
from sprints_orchestrator.rag.vectorstore import SprintsCurriculumVectorStore
from sprints_orchestrator.schemas import AgentHandoffMessage, RoutingDecision
from sprints_orchestrator.state import OrchestratorState


CAREER_KEYWORDS = (
    "salary",
    "egp",
    "placement",
    "employer",
    "fawry",
    "swvl",
    "vodafone",
    "e&",
    "etisalat",
    "job",
    "hire",
    "hiring",
    "ready",
    "readiness",
    "career",
    "match",
    "referral",
)

ASSESSOR_KEYWORDS = (
    "grade",
    "assess",
    "python",
    "code",
    "submission",
    "assignment",
    "repl",
    "def ",
    "evaluate my code",
)


def classify_intent(user_query: str, submitted_code: str = "") -> RoutingDecision:
    """Classify learner intent into a strongly typed `RoutingDecision`."""
    q = user_query.lower()
    if submitted_code.strip() or any(k in q for k in ("grade my", "grade this", "evaluate my code", "submit python")):
        return RoutingDecision(
            target_agent="assessor",
            confidence=0.96,
            rationale="Learner submitted Python code or requested automated assignment grading.",
            requires_hitl=False,
        )
    if any(k in q for k in CAREER_KEYWORDS):
        return RoutingDecision(
            target_agent="career_matcher",
            confidence=0.94,
            rationale="Request involves learner placement readiness, EGP salary, or Egyptian hiring partners.",
            requires_hitl=True,
        )
    return RoutingDecision(
        target_agent="advisor",
        confidence=0.92,
        rationale="Request pertains to Sprints bootcamp curriculum, modules, or architecture concepts.",
        requires_hitl=False,
    )


def orchestrator_router_node(state: OrchestratorState) -> dict[str, Any]:
    """Supervisor node that classifies intent and dispatches a typed Pydantic handoff."""
    learner_id = state.get("learner_id", "SPR-1001")
    user_query = state.get("user_query", "")
    submitted_code = state.get("submitted_code", "")
    handoffs = list(state.get("handoff_log", []))

    decision = classify_intent(user_query=user_query, submitted_code=submitted_code)
    task_map: dict[str, Literal["curriculum_query", "code_assessment", "career_matching"]] = {
        "advisor": "curriculum_query",
        "assessor": "code_assessment",
        "career_matcher": "career_matching",
    }

    handoff = AgentHandoffMessage(
        sender="orchestrator",
        recipient=decision.target_agent,
        task_type=task_map[decision.target_agent],
        learner_id=learner_id,
        payload={
            "query": user_query,
            "has_code": bool(submitted_code.strip()),
            "confidence": decision.confidence,
        },
        status="dispatched",
    )
    handoffs.append(handoff.model_dump())

    return {
        "route": decision.target_agent,
        "routing_decision": decision.model_dump(),
        "handoff_log": handoffs,
        "refinement_iterations": 0,
        "unable_to_verify": None,
        "hitl_required": decision.requires_hitl,
    }


def route_from_orchestrator(state: OrchestratorState) -> Literal["advisor", "assessor_worker", "career_matcher"]:
    """Dynamic conditional edge routing from Orchestrator to the chosen Worker node."""
    target = state.get("route", "advisor")
    if target == "assessor":
        return "assessor_worker"
    if target == "career_matcher":
        return "career_matcher"
    return "advisor"


def route_after_career_matcher(state: OrchestratorState) -> Literal["hitl_review", "end"]:
    """Route verified career proposals through HITL interrupt; end immediately on DB fallback."""
    if state.get("hitl_required") and not state.get("unable_to_verify"):
        return "hitl_review"
    return "end"


def build_orchestrator_graph(
    config: OrchestratorConfig = DEFAULT_CONFIG,
    checkpointer: MemorySaver | None = None,
    vectorstore: SprintsCurriculumVectorStore | None = None,
):
    """Build and compile the unified Sprints LangGraph StateGraph with MemorySaver.

    Args:
        config: Runtime configuration (DB path, ChromaDB dir, iteration caps).
        checkpointer: Optional `MemorySaver` instance (created automatically if None).
        vectorstore: Optional pre-initialized `SprintsCurriculumVectorStore`.

    Returns:
        Compiled LangGraph `CompiledStateGraph` ready for multi-turn invocation.
    """
    if not config.learner_db_path.exists() and config.learner_csv_path.exists():
        initialize_sqlite_db(config.learner_csv_path, config.learner_db_path)

    vs = vectorstore or SprintsCurriculumVectorStore(config=config)
    vs.ensure_indexed()

    memory = checkpointer or MemorySaver()

    graph = StateGraph(OrchestratorState)
    graph.add_node("orchestrator_router", orchestrator_router_node)
    graph.add_node("advisor", build_advisor_node(vs, config=config))
    graph.add_node("assessor_worker", assessor_worker_node)
    graph.add_node("assessor_judge", assessor_judge_node)
    graph.add_node("career_matcher", build_career_matcher_node(db_path=config.learner_db_path))
    graph.add_node("hitl_review", hitl_review_node)

    graph.add_edge(START, "orchestrator_router")
    graph.add_conditional_edges(
        "orchestrator_router",
        route_from_orchestrator,
        {
            "advisor": "advisor",
            "assessor_worker": "assessor_worker",
            "career_matcher": "career_matcher",
        },
    )
    graph.add_edge("advisor", END)

    # Evaluator-Optimizer cycle capped at 3 iterations
    graph.add_edge("assessor_worker", "assessor_judge")
    graph.add_conditional_edges(
        "assessor_judge",
        lambda s: route_after_judge(s, config=config),
        {
            "assessor_worker": "assessor_worker",
            "end": END,
        },
    )

    # Career Matcher -> HITL interrupt gate -> END
    graph.add_conditional_edges(
        "career_matcher",
        route_after_career_matcher,
        {
            "hitl_review": "hitl_review",
            "end": END,
        },
    )
    graph.add_edge("hitl_review", END)

    return graph.compile(checkpointer=memory)


class SprintsOrchestratorApp:
    """High-level application wrapper managing per-learner MemorySaver threads."""

    def __init__(self, config: OrchestratorConfig = DEFAULT_CONFIG) -> None:
        self.config = config
        self.checkpointer = MemorySaver()
        self.vectorstore = SprintsCurriculumVectorStore(config=config)
        self.vectorstore.ensure_indexed()
        self.graph = build_orchestrator_graph(
            config=config,
            checkpointer=self.checkpointer,
            vectorstore=self.vectorstore,
        )

    def _thread_config(self, learner_id: str, session_suffix: str = "default") -> dict[str, Any]:
        return {"configurable": {"thread_id": f"{learner_id}::{session_suffix}"}}

    def run_turn(
        self,
        learner_id: str,
        user_query: str,
        submitted_code: str = "",
        test_code: str = "",
        simulate_strict_judge: bool = False,
        session_suffix: str = "default",
    ) -> dict[str, Any]:
        """Execute a single learner turn inside an isolated MemorySaver thread."""
        cfg = self._thread_config(learner_id, session_suffix)
        payload: OrchestratorState = {
            "messages": [HumanMessage(content=user_query)],
            "learner_id": learner_id,
            "user_query": user_query,
            "submitted_code": submitted_code,
            "test_code": test_code,
            "simulate_strict_judge": simulate_strict_judge,
        }
        result = self.graph.invoke(payload, config=cfg)
        state_snapshot = self.graph.get_state(cfg)
        interrupted = bool(state_snapshot.next)
        return {
            "interrupted": interrupted,
            "next_nodes": list(state_snapshot.next),
            "interrupt_payload": (
                state_snapshot.tasks[0].interrupts[0].value
                if interrupted and state_snapshot.tasks and state_snapshot.tasks[0].interrupts
                else None
            ),
            "state": result,
        }

    def resume_hitl(
        self,
        learner_id: str,
        decision: Literal["approved", "rejected", "modified"],
        advisor_name: str = "Mohamed Atef El-Sayed",
        advisor_notes: str = "",
        override_employer: str | None = None,
        session_suffix: str = "default",
    ) -> dict[str, Any]:
        """Resume a paused HITL interrupt thread with a human advisor's decision."""
        cfg = self._thread_config(learner_id, session_suffix)
        resume_cmd = Command(
            resume={
                "decision": decision,
                "advisor_name": advisor_name,
                "advisor_notes": advisor_notes,
                "override_employer": override_employer,
            }
        )
        result = self.graph.invoke(resume_cmd, config=cfg)
        return {"interrupted": False, "state": result}
