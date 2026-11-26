"""Interactive End-to-End Demo CLI for Sprints Stakeholders.

Author: Mohamed Atef El-Sayed (Lead AI Systems Architect, Sprints Core Platforms)

Demonstrates all three live multi-agent workflows requested by Youssef El-Sherif:
1. Curriculum query via Agentic RAG (ChromaDB <1000ms + self-reflection).
2. Secure Python code grading (sandboxed REPL + malicious code blocking + Evaluator-Optimizer).
3. Database-grounded career matching (SQLite ReAct) with HITL interrupt & resume.
"""

from __future__ import annotations

from sprints_orchestrator.graph import SprintsOrchestratorApp


def run_stakeholder_demo() -> None:
    """Execute the full live end-to-end Sprints multi-agent demonstration."""
    app = SprintsOrchestratorApp()

    print("=" * 78)
    print("  SPRINTS MULTI-AGENT AI CAREER & ASSESSMENT ORCHESTRATOR — LIVE DEMO")
    print("  Architect: Mohamed Atef El-Sayed | Cairo Core Platforms Team")
    print("=" * 78)

    # 1. Curriculum Query (Agentic RAG)
    print("\n[SCENARIO 1] Curriculum Query -> Advisor Agent (Agentic RAG + ChromaDB)")
    res1 = app.run_turn(
        learner_id="SPR-1001",
        user_query="How does Sprint 2 isolate learner memory and enforce the Evaluator-Optimizer cap?",
        session_suffix="demo_rag",
    )
    print(f"Route: {res1['state']['route']} | Latency: {res1['state']['rag_latency_ms']} ms | "
          f"Reflection Passes: {res1['state']['rag_reflection_attempts']}")
    print(res1["state"]["final_response"])

    # 2A. Safe Python Code Grading (Evaluator-Optimizer)
    print("\n" + "-" * 78)
    print("[SCENARIO 2A] Python Code Grading -> Assessor Agent (Evaluator-Optimizer Loop)")
    good_code = (
        'def calculate_net_salary(gross_egp: float, tax_rate: float = 0.15) -> float:\n'
        '    """Return net monthly salary in EGP after tax deduction."""\n'
        '    if gross_egp < 0:\n'
        '        raise ValueError("Salary cannot be negative")\n'
        '    return round(gross_egp * (1 - tax_rate), 2)\n'
    )
    tests = (
        "assert calculate_net_salary(30000) == 25500.0\n"
        "assert calculate_net_salary(20000, 0.10) == 18000.0\n"
    )
    res2a = app.run_turn(
        learner_id="SPR-1001",
        user_query="Please grade my Python salary calculator assignment.",
        submitted_code=good_code,
        test_code=tests,
        simulate_strict_judge=True,
        session_suffix="demo_code",
    )
    print(f"Route: {res2a['state']['route']} | Refinement Iterations: {res2a['state']['refinement_iterations']} "
          f"| Judge Score: {res2a['state']['judge_evaluation']['quality_score']}/10")
    print(res2a["state"]["final_response"])

    # 2B. Malicious Python Code Security Sandbox Test
    print("\n" + "-" * 78)
    print("[SCENARIO 2B] Sandbox Security Defense -> Blocking Malicious Code")
    malicious_code = "import os\nos.system('whoami')\n"
    res2b = app.run_turn(
        learner_id="SPR-1007",
        user_query="Grade my Python script.",
        submitted_code=malicious_code,
        session_suffix="demo_sec",
    )
    print(f"Security Blocked: {res2b['state']['sandbox_result']['security_blocked']}")
    print(res2b["state"]["final_response"])

    # 3. Career Matching (ReAct SQL) + HITL Interrupt & Resume
    print("\n" + "-" * 78)
    print("[SCENARIO 3] Career Placement -> ReAct SQL Agent + HITL Interrupt/Resume")
    res3 = app.run_turn(
        learner_id="SPR-1001",
        user_query="Am I ready for placement at Fawry or Swvl with my target salary in EGP?",
        session_suffix="demo_career",
    )
    print(f"Graph Paused for HITL: {res3['interrupted']} | Next Node: {res3['next_nodes']}")
    print(f"Escalation Reason: {res3['interrupt_payload']['reason']}")

    print("\n--> Human Advisor (Mohamed Atef El-Sayed) Approving via Command(resume=...)...")
    resumed = app.resume_hitl(
        learner_id="SPR-1001",
        decision="approved",
        advisor_name="Mohamed Atef El-Sayed",
        advisor_notes="Verified SPR-1001 portfolio and 95/100 Python score. Cleared for Fawry & Swvl.",
        session_suffix="demo_career",
    )
    print(resumed["state"]["final_response"])
    print("\n" + "=" * 78)
    print("  ALL END-TO-END WORKFLOWS COMPLETED SUCCESSFULLY")
    print("=" * 78)


if __name__ == "__main__":
    run_stakeholder_demo()
