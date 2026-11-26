"""Strongly typed Pydantic schemas, Prompt Templates, and Output Parsers.

Maps to Sprints Curriculum:
- Sprint 1, Module 2: Strongly typed Prompt Templates and Output Parsers using Pydantic
  schemas to strictly govern LLM outputs and structured 'Unable to verify' fallbacks.
- Sprint 2, Module 9: Standardized communication between the Orchestrator and Worker
  agents via validated Pydantic inter-agent handoff contracts.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Literal
from uuid import uuid4

from langchain_core.output_parsers import PydanticOutputParser
from langchain_core.prompts import ChatPromptTemplate
from pydantic import BaseModel, Field, field_validator


# ---------------------------------------------------------------------------
# Graceful Fallback Schema (Quality Bar Requirement)
# ---------------------------------------------------------------------------
class UnableToVerifyResponse(BaseModel):
    """Structured fallback returned whenever SQLite DB or Python REPL throws an error."""

    status: Literal["Unable to verify"] = "Unable to verify"
    component: Literal["sqlite_db", "python_repl", "chromadb_rag", "orchestrator"]
    reason: str = Field(..., min_length=5, description="Human-readable explanation of failure.")
    error_type: str = Field(..., description="Exception class or security violation category.")
    recommended_action: str = Field(
        default="Please retry or escalate to a Sprints technical advisor.",
        description="Next step for the learner or human advisor.",
    )


# ---------------------------------------------------------------------------
# Sprint 2 Module 9: Standardized Inter-Agent Handoff Envelope
# ---------------------------------------------------------------------------
AgentRole = Literal["orchestrator", "advisor", "assessor", "career_matcher", "hitl_review"]


class AgentHandoffMessage(BaseModel):
    """Standardized Pydantic contract for Orchestrator <-> Worker communication."""

    correlation_id: str = Field(default_factory=lambda: str(uuid4()))
    timestamp_utc: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    sender: AgentRole
    recipient: AgentRole
    task_type: Literal[
        "curriculum_query",
        "code_assessment",
        "career_matching",
        "hitl_escalation",
        "worker_result",
    ]
    learner_id: str = Field(..., description="Sprints learner identifier, e.g. SPR-1001.")
    payload: dict[str, Any] = Field(default_factory=dict)
    status: Literal["dispatched", "completed", "escalated", "unable_to_verify"] = "dispatched"


# ---------------------------------------------------------------------------
# Supervisor Routing Schema
# ---------------------------------------------------------------------------
class RoutingDecision(BaseModel):
    """Typed routing decision emitted by the LangGraph Orchestrator supervisor."""

    target_agent: Literal["advisor", "assessor", "career_matcher"]
    confidence: float = Field(..., ge=0.0, le=1.0)
    rationale: str = Field(..., min_length=5)
    requires_hitl: bool = Field(
        default=False,
        description="Whether this request carries high-stakes career or dispute risk.",
    )


# ---------------------------------------------------------------------------
# Sprint 1 Module 1 & Sprint 2 Module 7: Agentic RAG Schemas
# ---------------------------------------------------------------------------
class CurriculumCitation(BaseModel):
    """Reference to a specific Sprints curriculum document chunk."""

    source: str
    sprint: str
    module: str
    relevance_score: float = Field(..., ge=0.0, le=1.0)


class RetrievalReflection(BaseModel):
    """Self-reflection grade produced inside the Advisor Agentic RAG loop."""

    is_relevant: bool
    relevance_score: float = Field(..., ge=0.0, le=1.0)
    faithfulness_check: Literal["grounded", "needs_rewrite", "insufficient"]
    rewritten_query: str | None = None
    critique: str


class CurriculumAnswer(BaseModel):
    """Structured output from the Sprints Curriculum Advisor Agent."""

    answer: str = Field(..., min_length=10)
    citations: list[CurriculumCitation] = Field(default_factory=list)
    retrieval_latency_ms: float = Field(..., ge=0.0)
    reflection_attempts: int = Field(..., ge=1, le=3)
    grounded: bool = True


# ---------------------------------------------------------------------------
# Sprint 1 Module 4 & Sprint 2 Module 8: Assessor & Evaluator-Optimizer Schemas
# ---------------------------------------------------------------------------
class SandboxExecutionResult(BaseModel):
    """Structured result from the strictly sandboxed Python REPL tool."""

    success: bool
    stdout: str = ""
    stderr: str = ""
    passed_tests: int = Field(default=0, ge=0)
    total_tests: int = Field(default=0, ge=0)
    execution_time_ms: float = Field(default=0.0, ge=0.0)
    security_blocked: bool = False
    violation_reason: str | None = None
    fallback: UnableToVerifyResponse | None = None


class CodeGradingFeedback(BaseModel):
    """Structured grading output produced by the Assessor Worker."""

    score: int = Field(..., ge=0, le=100)
    verdict: Literal["Pass", "Needs Improvement", "Fail", "Security Violation", "Unable to verify"]
    strengths: list[str] = Field(default_factory=list)
    improvements: list[str] = Field(default_factory=list)
    summary_feedback: str = Field(..., min_length=10)
    iteration: int = Field(default=1, ge=1, le=3)


class JudgeEvaluation(BaseModel):
    """Secondary LLM-as-a-Judge evaluation in the Evaluator-Optimizer loop."""

    approved: bool
    quality_score: float = Field(..., ge=0.0, le=10.0)
    missing_criteria: list[str] = Field(default_factory=list)
    refinement_instructions: str = ""

    @field_validator("quality_score")
    @classmethod
    def _round_score(cls, v: float) -> float:
        return round(v, 2)


# ---------------------------------------------------------------------------
# Sprint 1 Module 3 & Sprint 2 Module 9: Career Matcher & HITL Schemas
# ---------------------------------------------------------------------------
class LearnerProfile(BaseModel):
    """Verified learner record queried live from sprints_learner_db.sqlite."""

    learner_id: str
    name: str
    bootcamp_track: str
    completed_modules: int
    python_assignment_score: int
    target_salary_egp: int
    preferred_employers: str
    readiness_status: str


class PartnerOpening(BaseModel):
    """Verified Egyptian hiring partner opening from sprints_learner_db.sqlite."""

    partner_name: str
    role_title: str
    track: str
    min_python_score: int
    min_salary_egp: int
    max_salary_egp: int
    location: str


class CareerMatchProposal(BaseModel):
    """Database-grounded career placement recommendation (zero hallucination)."""

    learner: LearnerProfile
    eligible_for_referral: bool
    matched_openings: list[PartnerOpening] = Field(default_factory=list)
    salary_alignment_note: str
    rationale: str
    requires_hitl_approval: bool = True


class HITLDecision(BaseModel):
    """Structured human advisor decision provided when resuming a LangGraph interrupt."""

    decision: Literal["approved", "rejected", "modified"]
    advisor_name: str = Field(default="Sprints Career Advisor")
    advisor_notes: str = Field(default="")
    override_employer: str | None = None


# ---------------------------------------------------------------------------
# Strongly Typed Prompt Templates & Output Parsers (Sprint 1, Module 2)
# ---------------------------------------------------------------------------
ROUTING_PARSER = PydanticOutputParser(pydantic_object=RoutingDecision)
CURRICULUM_PARSER = PydanticOutputParser(pydantic_object=CurriculumAnswer)
GRADING_PARSER = PydanticOutputParser(pydantic_object=CodeGradingFeedback)
JUDGE_PARSER = PydanticOutputParser(pydantic_object=JudgeEvaluation)
CAREER_PARSER = PydanticOutputParser(pydantic_object=CareerMatchProposal)

PROMPT_TEMPLATES: dict[str, ChatPromptTemplate] = {
    "orchestrator_router": ChatPromptTemplate.from_messages(
        [
            (
                "system",
                "You are the Sprints Multi-Agent Orchestrator Supervisor in Cairo. "
                "Route the learner's request to exactly one worker: 'advisor' (curriculum/syllabus), "
                "'assessor' (Python code grading), or 'career_matcher' (placement/salary/employers).\n"
                "{format_instructions}",
            ),
            ("human", "Learner ID: {learner_id}\nRequest: {user_query}"),
        ]
    ).partial(format_instructions=ROUTING_PARSER.get_format_instructions()),
    "advisor_rag": ChatPromptTemplate.from_messages(
        [
            (
                "system",
                "You are the Sprints Curriculum Advisor Agent. Answer strictly using the "
                "retrieved Sprints curriculum context below. Cite modules accurately and never "
                "hallucinate policies.\n{format_instructions}",
            ),
            ("human", "Question: {query}\n\nRetrieved Context:\n{context}"),
        ]
    ).partial(format_instructions=CURRICULUM_PARSER.get_format_instructions()),
    "assessor_grader": ChatPromptTemplate.from_messages(
        [
            (
                "system",
                "You are the Sprints Technical Python Assessor. Grade the submission based ONLY "
                "on the sandboxed Python REPL execution result and Sprints coding standards.\n"
                "{format_instructions}",
            ),
            (
                "human",
                "Assignment Prompt: {prompt}\nSubmitted Code:\n```python\n{code}\n```\n"
                "Sandbox Output: {sandbox_result}\nJudge Feedback (if any): {judge_feedback}",
            ),
        ]
    ).partial(format_instructions=GRADING_PARSER.get_format_instructions()),
    "assessor_judge": ChatPromptTemplate.from_messages(
        [
            (
                "system",
                "You are the Sprints LLM-as-a-Judge Evaluator. Audit the Assessor's grading "
                "for accuracy, constructive guidance, edge-case coverage, and score alignment.\n"
                "{format_instructions}",
            ),
            (
                "human",
                "Sandbox Execution: {sandbox_result}\nDraft Grading Feedback: {draft_feedback}",
            ),
        ]
    ).partial(format_instructions=JUDGE_PARSER.get_format_instructions()),
    "career_matcher": ChatPromptTemplate.from_messages(
        [
            (
                "system",
                "You are the Sprints Career Placement ReAct Agent. Use ONLY verified SQLite "
                "records from sprints_learner_db.sqlite. Never invent scores or openings.\n"
                "{format_instructions}",
            ),
            (
                "human",
                "Learner SQL Record: {learner_record}\nAvailable Openings: {openings}\n"
                "Request: {user_query}",
            ),
        ]
    ).partial(format_instructions=CAREER_PARSER.get_format_instructions()),
}
