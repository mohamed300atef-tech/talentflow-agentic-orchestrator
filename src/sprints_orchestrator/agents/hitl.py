"""Human-in-the-Loop (HITL) Feedback Escalation Node using LangGraph `interrupt()`.

Maps to Sprints Curriculum:
- Sprint 2, Module 9: Pauses high-stakes career placement referrals or escalations
  via LangGraph's native `interrupt()` backed by `MemorySaver`, allowing a Sprints
  human career advisor to approve, modify, or reject before final learner dispatch.
"""

from __future__ import annotations

from typing import Any

from langchain_core.messages import AIMessage
from langgraph.types import interrupt

from sprints_orchestrator.schemas import AgentHandoffMessage, HITLDecision
from sprints_orchestrator.state import OrchestratorState


def hitl_review_node(state: OrchestratorState) -> dict[str, Any]:
    """Pause execution for human advisor sign-off and resume cleanly with validated decision."""
    learner_id = state.get("learner_id", "UNKNOWN")
    proposal = state.get("career_proposal") or {}
    reason = state.get("hitl_reason", "High-stakes Sprints placement approval required.")
    handoffs = list(state.get("handoff_log", []))

    # Native LangGraph interrupt — persists checkpoint in MemorySaver and waits for Command(resume=...)
    raw_human_input = interrupt(
        {
            "escalation_type": "career_placement_approval",
            "learner_id": learner_id,
            "reason": reason,
            "proposed_match": proposal,
            "allowed_decisions": ["approved", "modified", "rejected"],
        }
    )

    decision = HITLDecision(**raw_human_input) if isinstance(raw_human_input, dict) else HITLDecision(
        decision="approved",
        advisor_notes=str(raw_human_input),
    )

    learner = proposal.get("learner", {})
    learner_name = learner.get("name", learner_id)
    matched = proposal.get("matched_openings", [])
    partner_names = ", ".join(m.get("partner_name", "") for m in matched) or "None"

    if decision.decision == "approved":
        final_text = (
            f"[HITL APPROVED by {decision.advisor_name}] Career placement referral confirmed for "
            f"{learner_name} ({learner_id}). Matched Egyptian hiring partners: {partner_names}. "
            f"Target salary: {learner.get('target_salary_egp', 0):,} EGP. "
            f"Advisor notes: {decision.advisor_notes or 'Cleared for partner submission.'}"
        )
    elif decision.decision == "modified":
        target = decision.override_employer or partner_names
        final_text = (
            f"[HITL MODIFIED by {decision.advisor_name}] Updated placement plan for "
            f"{learner_name} ({learner_id}). Recommended partner focus: {target}. "
            f"Advisor notes: {decision.advisor_notes or 'Adjusted based on hiring partner capacity.'}"
        )
    else:
        final_text = (
            f"[HITL REJECTED by {decision.advisor_name}] Employer referral for {learner_name} "
            f"({learner_id}) has been held pending further readiness review. "
            f"Advisor notes: {decision.advisor_notes or 'Complete remaining modules before referral.'}"
        )

    handoffs.append(
        AgentHandoffMessage(
            sender="hitl_review",
            recipient="orchestrator",
            task_type="worker_result",
            learner_id=learner_id,
            payload=decision.model_dump(),
            status="completed",
        ).model_dump()
    )

    return {
        "hitl_decision": decision.model_dump(),
        "handoff_log": handoffs,
        "final_response": final_text,
        "messages": [AIMessage(content=final_text)],
    }
