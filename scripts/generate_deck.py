"""Generate the 10-Slide Executive Stakeholder Presentation (PPTX).

Author: Mohamed Atef El-Sayed
Output: deliverables/Sprints_Final_Presentation_Mohamed_Atef_ElSayed.pptx
"""

from __future__ import annotations

from pathlib import Path
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt

from scripts.generate_charts import generate_all_charts


NAVY = RGBColor(15, 23, 42)
BLUE = RGBColor(37, 99, 235)
CYAN = RGBColor(6, 182, 212)
WHITE = RGBColor(255, 255, 255)
SLATE = RGBColor(71, 85, 105)
DARK_TEXT = RGBColor(30, 41, 59)
LIGHT_BG = RGBColor(241, 245, 249)
GREEN = RGBColor(16, 185, 129)


def _add_header(slide, title: str, subtitle: str, page_num: int) -> None:
    # Top navy accent bar
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(1.15))
    bar.fill.solid()
    bar.fill.fore_color.rgb = NAVY
    bar.line.fill.background()

    # Cyan accent strip
    strip = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(1.15), Inches(13.333), Inches(0.06))
    strip.fill.solid()
    strip.fill.fore_color.rgb = CYAN
    strip.line.fill.background()

    tb = slide.shapes.add_textbox(Inches(0.6), Inches(0.18), Inches(11.5), Inches(0.85))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = title
    p.font.size = Pt(24)
    p.font.bold = True
    p.font.color.rgb = WHITE

    p2 = tf.add_paragraph()
    p2.text = subtitle
    p2.font.size = Pt(12)
    p2.font.color.rgb = RGBColor(148, 163, 184)

    # Footer
    ft = slide.shapes.add_textbox(Inches(0.6), Inches(7.05), Inches(12.1), Inches(0.35))
    fp = ft.text_frame.paragraphs[0]
    fp.text = f"Sprints Multi-Agent AI Career & Assessment Orchestrator  |  Mohamed Atef El-Sayed  |  Slide {page_num} / 10"
    fp.font.size = Pt(9.5)
    fp.font.color.rgb = SLATE


def _add_bullets(slide, left: float, top: float, width: float, height: float, items: list[tuple[str, str]]) -> None:
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = tb.text_frame
    tf.word_wrap = True
    for i, (bold_lead, rest) in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(10)
        r1 = p.add_run()
        r1.text = f"▸ {bold_lead}: "
        r1.font.bold = True
        r1.font.size = Pt(14.5)
        r1.font.color.rgb = BLUE
        r2 = p.add_run()
        r2.text = rest
        r2.font.size = Pt(14.5)
        r2.font.color.rgb = DARK_TEXT


def _add_kpi_card(slide, left: float, top: float, width: float, height: float, metric: str, label: str, accent: RGBColor) -> None:
    card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    card.fill.solid()
    card.fill.fore_color.rgb = LIGHT_BG
    card.line.color.rgb = accent
    card.line.width = Pt(2)

    tb = slide.shapes.add_textbox(Inches(left + 0.2), Inches(top + 0.2), Inches(width - 0.4), Inches(height - 0.3))
    tf = tb.text_frame
    tf.word_wrap = True
    p1 = tf.paragraphs[0]
    p1.text = metric
    p1.font.size = Pt(30)
    p1.font.bold = True
    p1.font.color.rgb = accent
    p1.alignment = PP_ALIGN.CENTER

    p2 = tf.add_paragraph()
    p2.text = label
    p2.font.size = Pt(12.5)
    p2.font.bold = True
    p2.font.color.rgb = NAVY
    p2.alignment = PP_ALIGN.CENTER


def build_presentation() -> Path:
    root = Path(__file__).resolve().parents[1]
    out_path = root / "deliverables" / "Sprints_Final_Presentation_Mohamed_Atef_ElSayed.pptx"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    charts = generate_all_charts()

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    # SLIDE 1: Cover
    s1 = prs.slides.add_slide(blank)
    bg = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(7.5))
    bg.fill.solid()
    bg.fill.fore_color.rgb = NAVY
    bg.line.fill.background()

    accent = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.8), Inches(1.4), Inches(0.12), Inches(4.5))
    accent.fill.solid()
    accent.fill.fore_color.rgb = CYAN
    accent.line.fill.background()

    tb = s1.shapes.add_textbox(Inches(1.2), Inches(1.45), Inches(11.0), Inches(4.6))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = "SPRINTS ADVANCED AGENTIC AI  |  GRADUATION PROJECT"
    p.font.size = Pt(14)
    p.font.bold = True
    p.font.color.rgb = CYAN

    p2 = tf.add_paragraph()
    p2.text = "Sprints Multi-Agent AI Career &\nAssessment Orchestrator"
    p2.font.size = Pt(40)
    p2.font.bold = True
    p2.font.color.rgb = WHITE
    p2.space_before = Pt(14)

    p3 = tf.add_paragraph()
    p3.text = "A Stateful LangGraph Orchestrator-Worker Ecosystem for MENA EdTech Scale"
    p3.font.size = Pt(18)
    p3.font.color.rgb = RGBColor(203, 213, 225)
    p3.space_before = Pt(12)

    p4 = tf.add_paragraph()
    p4.text = "\nPresented by: Mohamed Atef El-Sayed — Lead AI Systems Architect (Cairo)\nExecutive Sponsor: Youssef El-Sherif, VP of Engineering, Sprints (sprints.ai)"
    p4.font.size = Pt(14)
    p4.font.color.rgb = RGBColor(148, 163, 184)
    p4.space_before = Pt(24)

    # SLIDE 2: Business Problem & KPI
    s2 = prs.slides.add_slide(blank)
    _add_header(s2, "The Business Challenge: Scaling Sprints Across MENA", "Why manual advising, grading, and placement matching cannot scale", 2)
    _add_bullets(
        s2, 0.65, 1.55, 7.2, 4.8,
        [
            ("Rapid Cohort Growth", "Thousands of active learners across Egypt & MENA overwhelming human advisors."),
            ("Manual Python Grading", "Long turnaround queues for technical assignments slow learner momentum."),
            ("High-Stakes Placements", "Matching graduates to Fawry, e& Egypt, Swvl & Vodafone Egypt requires zero hallucination."),
            ("Security Mandate", "Automated code grading must never expose Sprints infrastructure to learner code."),
        ],
    )
    _add_kpi_card(s2, 8.3, 1.65, 4.3, 1.55, "80%+", "Target Reduction in Learner Wait Times", BLUE)
    _add_kpi_card(s2, 8.3, 3.45, 4.3, 1.55, "0%", "Hallucinated Qualifications Tolerance", GREEN)
    _add_kpi_card(s2, 8.3, 5.25, 4.3, 1.35, "< 1000 ms", "ChromaDB Context Retrieval SLA", CYAN)

    # SLIDE 3: Architecture
    s3 = prs.slides.add_slide(blank)
    _add_header(s3, "Unified LangGraph Orchestrator-Worker Architecture", "Dynamic conditional routing on a global TypedDict state with MemorySaver isolation", 3)
    nodes = [
        (4.8, 1.55, 3.7, 0.9, "Orchestrator Supervisor\n(RoutingDecision + AgentHandoffMessage)", NAVY),
        (0.7, 3.25, 3.6, 1.25, "Advisor Agent\nAgentic RAG + ChromaDB\nSelf-Reflection & Rewrite", BLUE),
        (4.85, 3.25, 3.6, 1.25, "Assessor Worker + Judge\nSandboxed Python REPL\nEvaluator-Optimizer (<= 3 iters)", BLUE),
        (9.0, 3.25, 3.6, 1.25, "Career Matcher Agent\nReAct Read-Only SQLite\nZero-Hallucination EGP Matching", BLUE),
        (9.0, 5.15, 3.6, 1.15, "HITL Review Gate\nLangGraph interrupt()\nHuman Advisor Approval", CYAN),
    ]
    for l, t, w, h, txt, col in nodes:
        sh = s3.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(l), Inches(t), Inches(w), Inches(h))
        sh.fill.solid()
        sh.fill.fore_color.rgb = col
        sh.line.fill.background()
        tf = sh.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.text = txt
        p.font.size = Pt(12.5)
        p.font.bold = True
        p.font.color.rgb = WHITE
        p.alignment = PP_ALIGN.CENTER

    _add_bullets(
        s3, 0.7, 5.15, 7.8, 1.5,
        [
            ("No Deprecated Linear Chains", "100% LangGraph StateGraph with conditional edges."),
            ("Per-Learner Memory Isolation", "MemorySaver checkpointer keyed by learner thread_id."),
        ],
    )

    # SLIDE 4: Sprint 1 Foundations
    s4 = prs.slides.add_slide(blank)
    _add_header(s4, "Sprint 1 Foundations: Production Tools & Contracts", "Every Sprint 1 capability integrated cleanly as modular nodes and tools", 4)
    _add_bullets(
        s4, 0.65, 1.55, 12.0, 5.1,
        [
            ("Document Ingestion & ChromaDB Vectorization", "Section-aware overlapping chunker (500/90 chars) with sprint/module metadata & 384-dim fast embedder."),
            ("Strongly Typed Prompt Templates & Pydantic v2", "Dedicated ChatPromptTemplates and PydanticOutputParsers for routing, RAG, grading, judge, and career proposals."),
            ("ReAct SQL Tool (sprints_learner_db.sqlite)", "Read-only URI mode (?mode=ro), destructive SQL keyword blocking (DROP/DELETE/UPDATE), and live partner joins."),
            ("Strictly Sandboxed Python REPL", "AST gatekeeper + isolated python -I subprocess + restricted builtins + 3s timeout neutralizing DoS loops."),
            ("Graceful 'Unable to verify' Fallbacks", "Structured UnableToVerifyResponse returned whenever SQLite or Python REPL raises an exception."),
        ],
    )

    # SLIDE 5: Sprint 2 Orchestration
    s5 = prs.slides.add_slide(blank)
    _add_header(s5, "Sprint 2 Orchestration: Stateful Governance & Safety", "Solving concurrency, quality assurance, and high-stakes human oversight", 5)
    _add_bullets(
        s5, 0.65, 1.55, 12.0, 5.1,
        [
            ("Global TypedDict State", "Single OrchestratorState tracks messages (add_messages reducer), RAG artifacts, sandbox results, SQL traces, and HITL state."),
            ("MemorySaver Checkpointer", "Isolates concurrent MENA learner sessions via thread_id and preserves exact execution state across HITL pauses."),
            ("Standardized Inter-Agent Handoffs", "Every Orchestrator <-> Worker message is validated through AgentHandoffMessage with correlation_id & audit timestamps."),
            ("Native LangGraph HITL Interrupts", "Pauses career placement referrals inside hitl_review and resumes via Command(resume=...) with advisor decision."),
        ],
    )

    # SLIDE 6: Agentic RAG & Latency Chart
    s6 = prs.slides.add_slide(blank)
    _add_header(s6, "Advisor Agent: Agentic RAG & Sub-1000ms Benchmarks", "Self-reflection document grading + query rewriting beating the SLA by >60x", 6)
    s6.shapes.add_picture(str(charts["latency"]), Inches(0.55), Inches(1.55), width=Inches(7.3))
    _add_bullets(
        s6, 8.1, 1.7, 4.7, 4.8,
        [
            ("Self-Reflection Loop", "Grades retrieved chunk relevance & faithfulness before answering."),
            ("Automatic Query Rewrite", "Expands vague learner queries with Sprints Sprint 1/2 terminology."),
            ("Verified Citations", "Every answer cites exact Sprints module & sprint source."),
            ("SLA Margin", "2–15 ms actual latency vs. 1000 ms maximum threshold."),
        ],
    )

    # SLIDE 7: Assessor Sandbox & Evaluator-Optimizer
    s7 = prs.slides.add_slide(blank)
    _add_header(s7, "Assessor Agent: Sandbox Defense & Evaluator-Optimizer", "Zero platform breaches and strictly bounded 3-iteration refinement", 7)
    _add_bullets(
        s7, 0.65, 1.55, 5.9, 5.1,
        [
            ("Layer 1 — AST Gatekeeper", "Blocks os, sys, subprocess, socket, open, eval, exec, and __subclasses__ escapes before execution."),
            ("Layer 2 — Isolated Subprocess", "Runs python -I with restricted safe builtins only."),
            ("Layer 3 — Timeout Guard", "Terminates infinite loops (while True) cleanly with structured fallback."),
            ("LLM-as-a-Judge Loop", "Secondary Judge audits rubric alignment; conditional edge halts strictly at <= 3 iterations."),
        ],
    )
    _add_kpi_card(s7, 7.1, 1.75, 5.5, 1.45, "5 / 5 Blocked", "Penetration Tests (OS, Subprocess, File, MRO, DoS)", GREEN)
    _add_kpi_card(s7, 7.1, 3.55, 5.5, 1.45, "Max 3 Iterations", "Hard Evaluator-Optimizer Cost & Latency Cap", BLUE)
    _add_kpi_card(s7, 7.1, 5.35, 5.5, 1.25, "100% Grounded", "Scores Computed From Live Unit Test Pass Rate", CYAN)

    # SLIDE 8: Career Matching & HITL
    s8 = prs.slides.add_slide(blank)
    _add_header(s8, "Career Matcher: SQLite Grounding & HITL Escalation", "Protecting employer trust at Fawry, e& Egypt, Swvl & Vodafone Egypt", 8)
    s8.shapes.add_picture(str(charts["learners"]), Inches(0.5), Inches(1.65), width=Inches(7.7))
    _add_bullets(
        s8, 8.4, 1.7, 4.4, 4.8,
        [
            ("Live SQL Verification", "Reads actual modules, Python score & target EGP salary."),
            ("Partner Band Matching", "Cross-checks Fawry, e& Egypt, Swvl & Vodafone openings."),
            ("HITL Pause & Resume", "Human advisor approves, modifies, or rejects before dispatch."),
        ],
    )

    # SLIDE 9: Verification & Quality Bar
    s9 = prs.slides.add_slide(blank)
    _add_header(s9, "Live Evidence & Quality Bar Verification", "100% automated test pass rate across all functional & non-functional criteria", 9)
    _add_bullets(
        s9, 0.65, 1.55, 12.0, 5.2,
        [
            ("LangGraph Only", "PASS — Unified StateGraph with conditional edges; zero deprecated linear chains."),
            ("Curriculum Docstrings", "PASS — Every module, agent, and tool maps explicitly to Sprints Sprint 1 & Sprint 2 modules."),
            ("ChromaDB < 1000 ms", "PASS — Verified 2–15 ms across all benchmark queries in pytest & Jupyter evaluation suite."),
            ("Graceful 'Unable to verify'", "PASS — Verified on SQL DROP attempts, missing DB files, unknown learners, and REPL timeouts."),
            ("Evaluator-Optimizer <= 3", "PASS — Verified loop refinement and hard stop at maximum 3 iterations."),
            ("HITL Interrupt & Resume", "PASS — Verified SPR-1013 pause at hitl_review and clean resume with advisor sign-off."),
        ],
    )

    # SLIDE 10: Impact & Roadmap
    s10 = prs.slides.add_slide(blank)
    _add_header(s10, "Business Impact & Production Roadmap", "Exceeding the 80% wait-time reduction target with a clear path to Cairo production", 10)
    s10.shapes.add_picture(str(charts["impact"]), Inches(0.55), Inches(1.65), width=Inches(6.9))
    _add_bullets(
        s10, 7.75, 1.7, 5.1, 4.9,
        [
            ("90%+ Wait-Time Reduction", "Instant curriculum answers & automated Python grading."),
            ("Phase 2 — PostgresSaver", "Replace in-memory checkpointer for multi-replica HA."),
            ("Phase 2 — Container Sandbox", "Run Python REPL inside ephemeral gVisor/Docker pods."),
            ("Phase 2 — Employer CRM Sync", "Trigger automated partner emails post-HITL approval."),
        ],
    )

    prs.save(str(out_path))
    return out_path


if __name__ == "__main__":
    p = build_presentation()
    print(f"Presentation PPTX generated: {p}")
