"""Assessor Agent Nodes — Sandboxed Python REPL + Evaluator-Optimizer Pattern.

Maps to Sprints Curriculum:
- Sprint 1, Module 4: Executes learner Python submissions inside the strictly
  sandboxed Python REPL tool with AST auditing and timeout enforcement.
- Sprint 2, Module 8: Implements the Evaluator-Optimizer pattern pairing the
  Assessor Worker node with a secondary LLM-as-a-Judge Evaluator node, strictly
  halting after a maximum of 3 refinement iterations to control token cost and latency.
"""

from __future__ import annotations

from typing import Any, Literal

from langchain_core.messages import AIMessage

from sprints_orchestrator.config import DEFAULT_CONFIG, OrchestratorConfig
from sprints_orchestrator.llm import call_groq_llm
from sprints_orchestrator.schemas import (
    AgentHandoffMessage,
    CodeGradingFeedback,
    JudgeEvaluation,
    SandboxExecutionResult,
)
from sprints_orchestrator.state import OrchestratorState
from sprints_orchestrator.tools.python_repl import run_sandboxed_python


def assessor_worker_node(state: OrchestratorState) -> dict[str, Any]:
    """Execute learner Python code in the sandbox and draft/refine structured grading feedback."""
    learner_id = state.get("learner_id", "UNKNOWN")
    code = state.get("submitted_code", "")
    test_code = state.get("test_code", "")
    iteration = int(state.get("refinement_iterations", 0)) + 1
    prior_judge = state.get("judge_evaluation") or {}
    handoffs = list(state.get("handoff_log", []))

    # Execute code once on iteration 1; reuse verified sandbox result on refinement loops
    if iteration == 1 or not state.get("sandbox_result"):
        sandbox = run_sandboxed_python(code=code, test_code=test_code)
    else:
        sandbox = SandboxExecutionResult(**state["sandbox_result"])

    # Quality Bar: Graceful 'Unable to verify' fallback on REPL tool exception
    if sandbox.fallback is not None and not sandbox.security_blocked:
        fb_dict = sandbox.fallback.model_dump()
        feedback = CodeGradingFeedback(
            score=0,
            verdict="Unable to verify",
            strengths=[],
            improvements=["Resubmit clean Python code or contact a Sprints technical mentor."],
            summary_feedback=f"Unable to verify submission due to sandbox runtime error: {sandbox.fallback.reason}",
            iteration=min(iteration, DEFAULT_CONFIG.max_refinement_iterations),
        )
        handoffs.append(
            AgentHandoffMessage(
                sender="assessor",
                recipient="orchestrator",
                task_type="worker_result",
                learner_id=learner_id,
                payload={"fallback": fb_dict, "iteration": iteration},
                status="unable_to_verify",
            ).model_dump()
        )
        return {
            "sandbox_result": sandbox.model_dump(),
            "grading_feedback": feedback.model_dump(),
            "refinement_iterations": iteration,
            "unable_to_verify": fb_dict,
            "handoff_log": handoffs,
            "final_response": feedback.summary_feedback,
            "messages": [AIMessage(content=feedback.summary_feedback)],
        }

    # Security violation blocked by AST / timeout sandbox
    if sandbox.security_blocked:
        feedback = CodeGradingFeedback(
            score=0,
            verdict="Security Violation",
            strengths=[],
            improvements=[
                f"Remove restricted operation: {sandbox.violation_reason or sandbox.stderr}",
                "Use only pure Python and approved standard math/collections utilities.",
            ],
            summary_feedback=(
                f"Submission blocked by the Sprints Python REPL security sandbox: "
                f"{sandbox.violation_reason or sandbox.stderr}. Score: 0/100."
            ),
            iteration=min(iteration, DEFAULT_CONFIG.max_refinement_iterations),
        )
        return {
            "sandbox_result": sandbox.model_dump(),
            "grading_feedback": feedback.model_dump(),
            "refinement_iterations": iteration,
            "handoff_log": handoffs,
        }

    # Compute deterministic rubric score grounded in live test execution
    if sandbox.total_tests > 0:
        pass_ratio = sandbox.passed_tests / sandbox.total_tests
        score = int(round(pass_ratio * 100))
    else:
        score = 100 if sandbox.success else 0

    verdict: Literal["Pass", "Needs Improvement", "Fail"] = (
        "Pass" if score >= 80 else "Needs Improvement" if score >= 50 else "Fail"
    )

    strengths = []
    if sandbox.passed_tests > 0:
        strengths.append(f"Passed {sandbox.passed_tests}/{sandbox.total_tests} automated Sprints unit tests.")
    if "def " in code:
        strengths.append("Clean modular function definition detected.")
    if '"""' in code or "'''" in code:
        strengths.append("Includes Python docstring documentation.")

    improvements = []
    if sandbox.stderr:
        improvements.append(f"Resolve runtime/assertion failure: {sandbox.stderr.strip()[:220]}")
    if '"""' not in code and "'''" not in code:
        improvements.append("Add a clear docstring explaining inputs, outputs, and edge cases.")
    if score < 100 and not improvements:
        improvements.append("Verify boundary conditions such as empty inputs and negative values.")

    # On refinement iterations, incorporate LLM-as-a-Judge directives
    refinement_note = ""
    if iteration > 1 and prior_judge.get("refinement_instructions"):
        refinement_note = f" [Refined v{iteration}: {prior_judge['refinement_instructions']}]"
        if "docstring" not in " ".join(improvements).lower() and score < 100:
            improvements.append("Add type hints and edge-case unit assertions per Sprints PEP-8 rubric.")

    # Simulate initial brief draft on iteration 1 if strict judge demo is enabled
    if iteration == 1 and state.get("simulate_strict_judge", False):
        summary = f"Score: {score}/100 ({verdict}). Tests: {sandbox.passed_tests}/{sandbox.total_tests}."
    else:
        groq_review = call_groq_llm(
            system_prompt=(
                "You are the Sprints Technical Python Assessor. Write a concise, encouraging "
                "3-4 sentence code review grounded strictly in the sandbox test results. "
                "Include the exact score, test pass count, strengths, and one actionable tip."
            ),
            user_prompt=(
                f"Score: {score}/100 ({verdict}) | Passed: {sandbox.passed_tests}/{sandbox.total_tests} "
                f"| Runtime: {sandbox.execution_time_ms:.1f} ms | Iteration: {iteration}/3\n"
                f"Judge Feedback: {prior_judge.get('refinement_instructions', 'None')}\n"
                f"Code:\n{code}\nStderr: {sandbox.stderr or 'None'}"
            ),
            temperature=0.2,
            max_tokens=260,
        )
        if groq_review:
            summary = (
                f"Sprints Technical Assessment (Iteration {iteration}/{DEFAULT_CONFIG.max_refinement_iterations} | Groq Live LLM): "
                f"Score {score}/100 — {verdict} ({sandbox.passed_tests}/{sandbox.total_tests} tests in {sandbox.execution_time_ms:.1f} ms).\n"
                f"{groq_review}"
            )
        else:
            summary = (
                f"Sprints Technical Assessment (Iteration {iteration}/{DEFAULT_CONFIG.max_refinement_iterations}): "
                f"Score {score}/100 — {verdict}. Executed securely in {sandbox.execution_time_ms:.1f} ms "
                f"({sandbox.passed_tests}/{sandbox.total_tests} tests passed). "
                f"Strengths: {'; '.join(strengths) if strengths else 'None noted'}. "
                f"Next steps: {'; '.join(improvements) if improvements else 'Ready for next Sprints module!'}"
                f"{refinement_note}"
            )

    feedback = CodeGradingFeedback(
        score=score,
        verdict=verdict,
        strengths=strengths,
        improvements=improvements,
        summary_feedback=summary,
        iteration=min(iteration, DEFAULT_CONFIG.max_refinement_iterations),
    )

    return {
        "sandbox_result": sandbox.model_dump(),
        "grading_feedback": feedback.model_dump(),
        "refinement_iterations": iteration,
        "handoff_log": handoffs,
    }


def assessor_judge_node(state: OrchestratorState) -> dict[str, Any]:
    """Secondary LLM-as-a-Judge Evaluator auditing the Assessor's draft grading."""
    learner_id = state.get("learner_id", "UNKNOWN")
    feedback = state.get("grading_feedback") or {}
    sandbox = state.get("sandbox_result") or {}
    iteration = int(state.get("refinement_iterations", 1))
    handoffs = list(state.get("handoff_log", []))

    # Skip refinement if tool failed or security violation was cleanly blocked
    if feedback.get("verdict") in ("Unable to verify", "Security Violation"):
        evaluation = JudgeEvaluation(
            approved=True,
            quality_score=9.5,
            missing_criteria=[],
            refinement_instructions="",
        )
    else:
        missing: list[str] = []
        summary = str(feedback.get("summary_feedback", ""))
        if len(summary) < 95:
            missing.append("Feedback summary is too terse for Sprints pedagogical standards.")
        if feedback.get("score", 0) < 100 and not feedback.get("improvements"):
            missing.append("Must include specific actionable improvement steps for non-perfect score.")
        if state.get("simulate_strict_judge", False) and iteration < 2:
            missing.append("Include explicit execution latency and rubric breakdown.")

        approved = len(missing) == 0 or iteration >= DEFAULT_CONFIG.max_refinement_iterations
        quality_score = 9.4 if len(missing) == 0 else max(6.0, 8.8 - 1.2 * len(missing))
        evaluation = JudgeEvaluation(
            approved=approved,
            quality_score=quality_score,
            missing_criteria=missing,
            refinement_instructions=" ".join(missing),
        )

    updates: dict[str, Any] = {"judge_evaluation": evaluation.model_dump()}

    # If approved or hard cap (3 iterations) reached, finalize worker result handoff
    if evaluation.approved or iteration >= DEFAULT_CONFIG.max_refinement_iterations:
        final_msg = str(feedback.get("summary_feedback", "Assessment completed."))
        if iteration >= DEFAULT_CONFIG.max_refinement_iterations and not evaluation.approved:
            final_msg += " (Halted at maximum 3 Evaluator-Optimizer refinement iterations.)"

        handoffs.append(
            AgentHandoffMessage(
                sender="assessor",
                recipient="orchestrator",
                task_type="worker_result",
                learner_id=learner_id,
                payload={
                    "score": feedback.get("score"),
                    "verdict": feedback.get("verdict"),
                    "iterations_used": iteration,
                    "judge_quality_score": evaluation.quality_score,
                    "security_blocked": sandbox.get("security_blocked", False),
                },
                status="completed",
            ).model_dump()
        )
        updates["handoff_log"] = handoffs
        updates["final_response"] = final_msg
        updates["messages"] = [AIMessage(content=final_msg)]

    return updates


def route_after_judge(
    state: OrchestratorState,
    config: OrchestratorConfig = DEFAULT_CONFIG,
) -> Literal["assessor_worker", "end"]:
    """Conditional edge enforcing the strict maximum of 3 refinement iterations."""
    iteration = int(state.get("refinement_iterations", 1))
    judge = state.get("judge_evaluation") or {}
    if not judge.get("approved", True) and iteration < config.max_refinement_iterations:
        return "assessor_worker"
    return "end"
