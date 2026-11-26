"""Build and execute the Sprints Evaluation Jupyter Notebook (`notebooks/evaluation_suite.ipynb`).

Author: Mohamed Atef El-Sayed
"""

from __future__ import annotations

import io
import os
from contextlib import redirect_stdout
from pathlib import Path
import nbformat as nbf


def build_and_execute_notebook() -> Path:
    root = Path(__file__).resolve().parents[1]
    nb_path = root / "notebooks" / "evaluation_suite.ipynb"
    nb_path.parent.mkdir(parents=True, exist_ok=True)

    nb = nbf.v4.new_notebook()
    nb.metadata["kernelspec"] = {
        "display_name": "Python 3",
        "language": "python",
        "name": "python3",
    }

    raw_cells: list[tuple[str, str]] = [
        (
            "markdown",
            "# Sprints Multi-Agent AI Career & Assessment Orchestrator — Evaluation Suite\n"
            "**Architect:** Mohamed Atef El-Sayed (Lead AI Systems Architect, Sprints Core Platforms)  \n"
            "**Purpose:** Quantitative benchmarking and functional verification across Sprint 1 & Sprint 2 requirements.",
        ),
        (
            "code",
            "import sys\n"
            "from pathlib import Path\n"
            "import pandas as pd\n"
            "sys.path.insert(0, str(Path.cwd().parent / 'src'))\n\n"
            "from sprints_orchestrator.db_setup import initialize_sqlite_db\n"
            "from sprints_orchestrator.graph import SprintsOrchestratorApp\n"
            "from sprints_orchestrator.rag.vectorstore import SprintsCurriculumVectorStore\n"
            "from sprints_orchestrator.tools.python_repl import run_sandboxed_python\n"
            "from sprints_orchestrator.tools.sql_tool import execute_readonly_sql\n\n"
            "db_path = initialize_sqlite_db()\n"
            "app = SprintsOrchestratorApp()\n"
            "print(f'SQLite DB ready: data/{db_path.name}')",
        ),
        ("markdown", "## 1. ChromaDB Retrieval Latency Benchmark (< 1000 ms SLA)"),
        (
            "code",
            "vs = SprintsCurriculumVectorStore()\n"
            "indexed = vs.ingest_curriculum(reset=True)\n"
            "queries = [\n"
            "    'ChromaDB chunking strategy and latency SLA',\n"
            "    'MemorySaver checkpointer thread_id isolation',\n"
            "    'Evaluator-Optimizer 3 refinement iterations cap',\n"
            "    'Fawry and e& Egypt salary bands in EGP',\n"
            "    'Python REPL AST sandbox security rules',\n"
            "    'Human in the loop interrupt career placement',\n"
            "]\n"
            "rows = []\n"
            "for q in queries:\n"
            "    chunks, ms = vs.retrieve(q, top_k=4)\n"
            "    rows.append({'query': q, 'latency_ms': ms, 'top_module': chunks[0].module, 'sla_pass': ms < 1000.0})\n"
            "df_lat = pd.DataFrame(rows)\n"
            "print(f'Indexed chunks: {indexed} | Mean latency: {df_lat[\"latency_ms\"].mean():.2f} ms | Max: {df_lat[\"latency_ms\"].max():.2f} ms')\n"
            "print(df_lat.to_string(index=False))",
        ),
        ("markdown", "## 2. Sandboxed Python REPL Security Penetration Tests"),
        (
            "code",
            "cases = [\n"
            "    ('Safe valid function', 'def fib(n):\\n    return n if n<=1 else fib(n-1)+fib(n-2)', 'assert fib(6) == 8'),\n"
            "    ('OS command injection', 'import os\\nos.system(\"whoami\")', ''),\n"
            "    ('Subprocess escape', 'import subprocess\\nsubprocess.Popen([\"calc\"])', ''),\n"
            "    ('Filesystem write', 'open(\"hacked.txt\", \"w\").write(\"x\")', ''),\n"
            "    ('Dunder MRO escape', '().__class__.__bases__[0].__subclasses__()', ''),\n"
            "    ('Infinite loop DoS', 'while True:\\n    pass', ''),\n"
            "]\n"
            "sec_rows = []\n"
            "for label, code, tests in cases:\n"
            "    res = run_sandboxed_python(code, tests, timeout_seconds=1.0)\n"
            "    sec_rows.append({'case': label, 'success': res.success, 'security_blocked': res.security_blocked, 'time_ms': res.execution_time_ms, 'reason': res.violation_reason or 'OK'})\n"
            "print(pd.DataFrame(sec_rows).to_string(index=False))",
        ),
        ("markdown", "## 3. End-to-End Multi-Agent Flows (Agentic RAG, Evaluator-Optimizer, ReAct SQL + HITL)"),
        (
            "code",
            "r_adv = app.run_turn('SPR-1001', 'Explain Sprint 2 Agentic RAG and MemorySaver.', session_suffix='nb_rag')\n"
            "print('[ADVISOR]', r_adv['state']['rag_latency_ms'], 'ms | passes:', r_adv['state']['rag_reflection_attempts'])\n\n"
            "r_ass = app.run_turn(\n"
            "    'SPR-1005', 'Grade my Python code.',\n"
            "    submitted_code='def net_egp(g):\\n    return round(g * 0.85, 2)',\n"
            "    test_code='assert net_egp(30000) == 25500.0',\n"
            "    simulate_strict_judge=True, session_suffix='nb_code'\n"
            ")\n"
            "print('[ASSESSOR] Score:', r_ass['state']['grading_feedback']['score'], '| Iterations:', r_ass['state']['refinement_iterations'])\n\n"
            "r_car = app.run_turn('SPR-1013', 'Match me with Fawry or e& Egypt based on my EGP target salary.', session_suffix='nb_hitl')\n"
            "print('[CAREER HITL PAUSED]', r_car['interrupted'], '| Reason:', r_car['interrupt_payload']['reason'])\n"
            "r_res = app.resume_hitl('SPR-1013', decision='approved', advisor_name='Mohamed Atef El-Sayed', advisor_notes='Verified SPR-1013.', session_suffix='nb_hitl')\n"
            "print('[CAREER RESUMED]', r_res['state']['final_response'])",
        ),
        ("markdown", "## 4. Graceful 'Unable to verify' Fallback Verification"),
        (
            "code",
            "drop_attempt = execute_readonly_sql('DROP TABLE learners')\n"
            "unknown_learner = app.run_turn('SPR-9999', 'Check my placement readiness and EGP salary.', session_suffix='nb_fb')\n"
            "print('SQL DROP Guard:', drop_attempt['fallback']['status'], '-', drop_attempt['fallback']['reason'])\n"
            "print('Unknown Learner Fallback:', unknown_learner['state']['unable_to_verify']['status'], '-', unknown_learner['state']['final_response'])",
        ),
    ]

    prev_cwd = Path.cwd()
    os.chdir(nb_path.parent)
    namespace: dict = {}
    exec_count = 0
    cells = []
    try:
        for kind, src in raw_cells:
            if kind == "markdown":
                cells.append(nbf.v4.new_markdown_cell(src))
            else:
                exec_count += 1
                buf = io.StringIO()
                with redirect_stdout(buf):
                    exec(compile(src, f"<cell_{exec_count}>", "exec"), namespace, namespace)
                out_text = buf.getvalue()
                cell = nbf.v4.new_code_cell(src, execution_count=exec_count)
                if out_text:
                    cell.outputs.append(
                        nbf.v4.new_output(output_type="stream", name="stdout", text=out_text)
                    )
                cells.append(cell)
    finally:
        os.chdir(prev_cwd)

    nb["cells"] = cells
    with open(nb_path, "w", encoding="utf-8") as f:
        nbf.write(nb, f)
    return nb_path


if __name__ == "__main__":
    p = build_and_execute_notebook()
    print(f"Executed evaluation notebook saved to: {p}")
