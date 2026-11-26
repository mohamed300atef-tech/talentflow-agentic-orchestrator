"""Comprehensive Test Suite for the Sprints Multi-Agent AI Orchestrator.

Author: Mohamed Atef El-Sayed

Verifies every Sprint 1 & Sprint 2 functional and non-functional requirement:
1. ChromaDB document ingestion & <1000ms retrieval latency SLA.
2. Strongly typed Pydantic Prompt Templates, Output Parsers, and Inter-Agent Handoffs.
3. ReAct SQL Career Matcher on live SQLite DB + read-only guard + 'Unable to verify' fallback.
4. Strictly sandboxed Python REPL blocking malicious imports, builtins, dunders, and infinite loops.
5. Unified LangGraph StateGraph with MemorySaver session isolation per learner thread_id.
6. Agentic RAG self-reflection & query rewriting inside the Advisor node.
7. Evaluator-Optimizer loop strictly capped at max 3 refinement iterations.
8. Human-in-the-Loop (HITL) interrupt & resume workflow via LangGraph Command(resume=...).
"""

from __future__ import annotations

from pathlib import Path

import pytest

from sprints_orchestrator.config import DEFAULT_CONFIG
from sprints_orchestrator.db_setup import initialize_sqlite_db
from sprints_orchestrator.graph import SprintsOrchestratorApp
from sprints_orchestrator.rag.vectorstore import SprintsCurriculumVectorStore
from sprints_orchestrator.schemas import (
    PROMPT_TEMPLATES,
    AgentHandoffMessage,
    RoutingDecision,
)
from sprints_orchestrator.tools.python_repl import audit_python_ast, run_sandboxed_python
from sprints_orchestrator.tools.sql_tool import execute_readonly_sql


@pytest.fixture(scope="session")
def app() -> SprintsOrchestratorApp:
    initialize_sqlite_db()
    return SprintsOrchestratorApp()


def test_prompt_templates_and_pydantic_schemas() -> None:
    """Sprint 1 Mod 2: Strongly typed Prompt Templates and Pydantic schemas validate properly."""
    expected_keys = {
        "orchestrator_router",
        "advisor_rag",
        "assessor_grader",
        "assessor_judge",
        "career_matcher",
    }
    assert expected_keys.issubset(set(PROMPT_TEMPLATES.keys()))
    decision = RoutingDecision(
        target_agent="advisor",
        confidence=0.95,
        rationale="Curriculum query about LangGraph.",
    )
    assert decision.target_agent == "advisor"


def test_chromadb_ingestion_and_latency_under_1000ms() -> None:
    """Sprint 1 Mod 1 & Quality Bar: ChromaDB retrieves context consistently < 1000 ms."""
    vs = SprintsCurriculumVectorStore(DEFAULT_CONFIG)
    count = vs.ingest_curriculum(reset=True)
    assert count >= 6

    queries = [
        "How does ChromaDB chunk Sprints curriculum documents?",
        "Explain MemorySaver session isolation in LangGraph.",
        "What is the Evaluator-Optimizer maximum iteration limit?",
        "What are the salary bands for Fawry and e& Egypt?",
        "How does the Python REPL sandbox block unsafe code?",
    ]
    for q in queries:
        chunks, latency_ms = vs.retrieve(q, top_k=4)
        assert len(chunks) > 0
        assert latency_ms < 1000.0, f"Latency {latency_ms}ms exceeded 1000ms SLA!"


def test_sql_tool_readonly_and_graceful_fallback(tmp_path: Path) -> None:
    """Sprint 1 Mod 3 & Quality Bar: Read-only SQL + 'Unable to verify' on error/attack."""
    initialize_sqlite_db()
    ok_res = execute_readonly_sql("SELECT * FROM learners WHERE learner_id = 'SPR-1001'")
    assert ok_res["ok"] is True
    assert ok_res["rows"][0]["name"] == "Ahmed Youssef"
    assert ok_res["rows"][0]["target_salary_egp"] == 30000

    # Destructive SQL blocked
    drop_res = execute_readonly_sql("DROP TABLE learners")
    assert drop_res["ok"] is False
    assert drop_res["fallback"]["status"] == "Unable to verify"

    # Missing DB triggers graceful fallback
    missing_res = execute_readonly_sql(
        "SELECT * FROM learners",
        db_path=tmp_path / "nonexistent.sqlite",
    )
    assert missing_res["ok"] is False
    assert missing_res["fallback"]["status"] == "Unable to verify"


def test_python_repl_sandbox_security_and_execution() -> None:
    """Sprint 1 Mod 4: Sandboxed Python REPL executes safe code and blocks exploits."""
    safe = run_sandboxed_python(
        code="def add(a, b):\n    return a + b\n",
        test_code="assert add(2, 3) == 5\nassert add(-1, 1) == 0\n",
    )
    assert safe.success is True
    assert safe.passed_tests == 2
    assert safe.security_blocked is False

    # Forbidden imports & builtins
    for exploit in [
        "import os\nos.listdir('.')",
        "import subprocess\nsubprocess.run(['echo', 'pwn'])",
        "open('secret.txt', 'w').write('x')",
        "eval('1+1')",
        "().__class__.__bases__[0].__subclasses__()",
    ]:
        assert audit_python_ast(exploit) is not None
        res = run_sandboxed_python(exploit)
        assert res.security_blocked is True
        assert res.success is False

    # Infinite loop timeout protection
    loop_res = run_sandboxed_python("while True:\n    pass\n", timeout_seconds=0.8)
    assert loop_res.success is False
    assert loop_res.security_blocked is True
    assert loop_res.fallback is not None
    assert loop_res.fallback.status == "Unable to verify"


def test_advisor_agentic_rag_workflow(app: SprintsOrchestratorApp) -> None:
    """Sprint 2 Mod 7: Advisor node runs Agentic RAG with self-reflection and citations."""
    out = app.run_turn(
        learner_id="SPR-1001",
        user_query="Explain Agentic RAG self-reflection in Sprint 2.",
        session_suffix="test_advisor",
    )
    st = out["state"]
    assert st["route"] == "advisor"
    assert st["rag_latency_ms"] < 1000.0
    assert st["rag_reflection_attempts"] >= 1
    assert len(st["curriculum_answer"]["citations"]) >= 1
    # Standardized handoff validation
    for msg in st["handoff_log"]:
        AgentHandoffMessage(**msg)


def test_assessor_evaluator_optimizer_cap_at_3(app: SprintsOrchestratorApp) -> None:
    """Sprint 2 Mod 8 & Quality Bar: Evaluator-Optimizer halts strictly <= 3 iterations."""
    code = "def square(x):\n    return x * x\n"
    tests = "assert square(4) == 16\nassert square(-3) == 9\n"
    out = app.run_turn(
        learner_id="SPR-1002",
        user_query="Grade my Python assignment.",
        submitted_code=code,
        test_code=tests,
        simulate_strict_judge=True,
        session_suffix="test_assessor_opt",
    )
    st = out["state"]
    assert st["route"] == "assessor"
    assert 2 <= st["refinement_iterations"] <= 3
    assert st["grading_feedback"]["score"] == 100
    assert st["judge_evaluation"]["approved"] is True


def test_career_matcher_hitl_interrupt_and_resume(app: SprintsOrchestratorApp) -> None:
    """Sprint 2 Mod 6 & 9: Career placement pauses via LangGraph interrupt() and resumes cleanly."""
    out = app.run_turn(
        learner_id="SPR-1013",
        user_query="Check my placement readiness and employer matches for Fawry and e& Egypt.",
        session_suffix="test_hitl_1013",
    )
    assert out["interrupted"] is True
    assert "hitl_review" in out["next_nodes"]
    assert out["interrupt_payload"]["learner_id"] == "SPR-1013"

    resumed = app.resume_hitl(
        learner_id="SPR-1013",
        decision="approved",
        advisor_name="Mohamed Atef El-Sayed",
        advisor_notes="Top Advanced Agentic AI graduate (98/100 Python). Approved for Fawry & e& Egypt.",
        session_suffix="test_hitl_1013",
    )
    st = resumed["state"]
    assert resumed["interrupted"] is False
    assert "[HITL APPROVED" in st["final_response"]
    assert "Ali Mostafa" in st["final_response"]
    assert st["hitl_decision"]["decision"] == "approved"


def test_memory_saver_session_isolation(app: SprintsOrchestratorApp) -> None:
    """Sprint 2 Mod 6: MemorySaver isolates state completely across learner thread_ids."""
    r1 = app.run_turn(
        learner_id="SPR-1001",
        user_query="What is the ChromaDB latency SLA in Sprint 1?",
        session_suffix="iso_a",
    )
    r2 = app.run_turn(
        learner_id="SPR-1005",
        user_query="Grade my code.",
        submitted_code="def double(n):\n    return n * 2\n",
        test_code="assert double(5) == 10\n",
        session_suffix="iso_b",
    )
    assert r1["state"]["learner_id"] == "SPR-1001"
    assert r1["state"]["route"] == "advisor"
    assert r2["state"]["learner_id"] == "SPR-1005"
    assert r2["state"]["route"] == "assessor"


def test_unknown_learner_graceful_fallback(app: SprintsOrchestratorApp) -> None:
    """Quality Bar: Unknown learner returns structured 'Unable to verify' without crashing."""
    out = app.run_turn(
        learner_id="SPR-9999",
        user_query="What is my target salary and employer match?",
        session_suffix="test_unknown",
    )
    assert out["interrupted"] is False
    assert out["state"]["unable_to_verify"]["status"] == "Unable to verify"
    assert "Unable to verify" in out["state"]["final_response"]
