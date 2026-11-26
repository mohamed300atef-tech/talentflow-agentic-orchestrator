"""Career Matcher ReAct Agent Node — Live SQLite Database Grounding.

Maps to Sprints Curriculum:
- Sprint 1, Module 3: Equips a ReAct agent with the custom read-only SQLite tool
  (`query_sprints_learner_db`) to query `sprints_learner_db.sqlite` for learner
  progress, Python assignment score, target salary in EGP, preferred employers,
  and Egyptian hiring partner openings (Fawry, e& Egypt, Swvl, Vodafone Egypt).
- Quality Bar: Prevents hallucination by grounding every qualification strictly in
  SQLite records and returning a structured 'Unable to verify' response on DB errors.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from langchain_core.messages import AIMessage

from sprints_orchestrator.config import DEFAULT_CONFIG
from sprints_orchestrator.schemas import (
    AgentHandoffMessage,
    CareerMatchProposal,
    LearnerProfile,
    PartnerOpening,
    UnableToVerifyResponse,
)
from sprints_orchestrator.state import OrchestratorState
from sprints_orchestrator.tools.sql_tool import execute_readonly_sql


def build_career_matcher_node(db_path: Path = DEFAULT_CONFIG.learner_db_path):
    """Factory returning the LangGraph Career Matcher ReAct node bound to SQLite."""

    def career_matcher_node(state: OrchestratorState) -> dict[str, Any]:
        """Run ReAct Thought-Action-Observation SQL lookup and propose grounded matches."""
        learner_id = state.get("learner_id", "").strip()
        handoffs = list(state.get("handoff_log", []))
        sql_trace: list[str] = []

        # ReAct Step 1: Query verified learner profile from SQLite
        learner_sql = (
            "SELECT learner_id, name, bootcamp_track, completed_modules, "
            "python_assignment_score, target_salary_egp, preferred_employers, "
            "readiness_status FROM learners WHERE learner_id = ?"
        )
        sql_trace.append(f"Thought: Verify live record for {learner_id} in sprints_learner_db.sqlite.")
        sql_trace.append(f"Action: query_sprints_learner_db(learner_id='{learner_id}')")

        res = execute_readonly_sql(learner_sql, params=(learner_id,), db_path=db_path)
        if not res["ok"]:
            fb = res["fallback"]
            handoffs.append(
                AgentHandoffMessage(
                    sender="career_matcher",
                    recipient="orchestrator",
                    task_type="worker_result",
                    learner_id=learner_id,
                    payload=fb,
                    status="unable_to_verify",
                ).model_dump()
            )
            msg = f"Unable to verify: {fb['reason']}"
            return {
                "sql_trace": sql_trace,
                "unable_to_verify": fb,
                "hitl_required": False,
                "handoff_log": handoffs,
                "final_response": msg,
                "messages": [AIMessage(content=msg)],
            }

        if not res["rows"]:
            fb = UnableToVerifyResponse(
                component="sqlite_db",
                reason=f"No learner record found in sprints_learner_db for learner_id='{learner_id}'.",
                error_type="RecordNotFound",
            ).model_dump()
            handoffs.append(
                AgentHandoffMessage(
                    sender="career_matcher",
                    recipient="orchestrator",
                    task_type="worker_result",
                    learner_id=learner_id,
                    payload=fb,
                    status="unable_to_verify",
                ).model_dump()
            )
            msg = f"Unable to verify: {fb['reason']}"
            return {
                "sql_trace": sql_trace,
                "unable_to_verify": fb,
                "hitl_required": False,
                "handoff_log": handoffs,
                "final_response": msg,
                "messages": [AIMessage(content=msg)],
            }

        learner = LearnerProfile(**res["rows"][0])
        sql_trace.append(
            f"Observation: Found {learner.name} | Track={learner.bootcamp_track} | "
            f"Modules={learner.completed_modules} | Python={learner.python_assignment_score} | "
            f"Target={learner.target_salary_egp:,} EGP | Status={learner.readiness_status}"
        )

        # ReAct Step 2: Query matching Egyptian hiring partner openings for track
        openings_sql = (
            "SELECT partner_name, role_title, track, min_python_score, "
            "min_salary_egp, max_salary_egp, location "
            "FROM hiring_partners WHERE track = ? ORDER BY max_salary_egp DESC"
        )
        sql_trace.append(f"Action: query_sprints_learner_db(hiring_partners for track='{learner.bootcamp_track}')")
        openings_res = execute_readonly_sql(openings_sql, params=(learner.bootcamp_track,), db_path=db_path)

        if not openings_res["ok"]:
            fb = openings_res["fallback"]
            msg = f"Unable to verify: {fb['reason']}"
            return {
                "sql_trace": sql_trace,
                "unable_to_verify": fb,
                "hitl_required": False,
                "handoff_log": handoffs,
                "final_response": msg,
                "messages": [AIMessage(content=msg)],
            }

        preferred_set = {p.strip().lower() for p in learner.preferred_employers.split(",") if p.strip()}
        all_openings = [PartnerOpening(**r) for r in openings_res["rows"]]

        matched: list[PartnerOpening] = [
            op
            for op in all_openings
            if learner.python_assignment_score >= op.min_python_score
            and op.partner_name.lower() in preferred_set
            and learner.target_salary_egp <= op.max_salary_egp
        ]

        eligible = learner.readiness_status == "Ready for Placement" and len(matched) > 0

        if learner.readiness_status == "Dropped":
            salary_note = "Learner status is 'Dropped'; employer referrals are suspended."
            rationale = (
                f"{learner.name} ({learner.learner_id}) is marked 'Dropped' in sprints_learner_db "
                f"(completed {learner.completed_modules} modules, Python score {learner.python_assignment_score}). "
                "Human advisor review is required before any reactivation or placement action."
            )
            hitl_reason = f"Dropped learner ({learner.learner_id}) requested career placement review."
        elif eligible:
            top_partners = ", ".join(f"{m.partner_name} ({m.role_title})" for m in matched)
            salary_note = (
                f"Target salary {learner.target_salary_egp:,} EGP fits within partner bands "
                f"({min(m.min_salary_egp for m in matched):,}–{max(m.max_salary_egp for m in matched):,} EGP)."
            )
            rationale = (
                f"Verified DB record confirms {learner.name} ({learner.learner_id}) is 'Ready for Placement' "
                f"in {learner.bootcamp_track} ({learner.completed_modules} modules, Python score "
                f"{learner.python_assignment_score}/100). Grounded matches: {top_partners}."
            )
            hitl_reason = (
                f"High-stakes employer referral for {learner.name} ({learner.learner_id}) to "
                f"{', '.join(m.partner_name for m in matched)} requires Sprints human advisor approval."
            )
        else:
            salary_note = (
                f"Target salary {learner.target_salary_egp:,} EGP vs available {learner.bootcamp_track} "
                f"preferred partner openings; current readiness is '{learner.readiness_status}'."
            )
            rationale = (
                f"{learner.name} ({learner.learner_id}) is currently '{learner.readiness_status}' "
                f"(modules: {learner.completed_modules}, Python score: {learner.python_assignment_score}/100). "
                "Escalating to a Sprints career advisor for personalized coaching or exception review."
            )
            hitl_reason = (
                f"Non-ready/borderline career placement inquiry for {learner.name} ({learner.learner_id}, "
                f"status={learner.readiness_status}) requires human advisor guidance."
            )

        proposal = CareerMatchProposal(
            learner=learner,
            eligible_for_referral=eligible,
            matched_openings=matched,
            salary_alignment_note=salary_note,
            rationale=rationale,
            requires_hitl_approval=True,
        )

        handoffs.append(
            AgentHandoffMessage(
                sender="career_matcher",
                recipient="hitl_review",
                task_type="hitl_escalation",
                learner_id=learner.learner_id,
                payload={
                    "eligible_for_referral": eligible,
                    "matched_partners": [m.partner_name for m in matched],
                    "target_salary_egp": learner.target_salary_egp,
                    "readiness_status": learner.readiness_status,
                },
                status="escalated",
            ).model_dump()
        )

        return {
            "sql_trace": sql_trace,
            "career_proposal": proposal.model_dump(),
            "hitl_required": True,
            "hitl_reason": hitl_reason,
            "handoff_log": handoffs,
        }

    return career_matcher_node
