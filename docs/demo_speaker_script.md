# 3–5 Minute Live Demo Walkthrough Script

**Presenter:** Mohamed Atef El-Sayed — Lead AI Systems Architect, Core Platforms Team (Cairo)  
**Audience:** Youssef El-Sherif (VP of Engineering) & Sprints Stakeholders  
**Target Duration:** ~3.5 minutes  

---

## 0:00 – 0:30 | Opening & Architecture Overview
> "Hello Youssef and the Sprints team — I'm Mohamed Atef El-Sayed. Today I'm demonstrating the **Sprints Multi-Agent AI Career & Assessment Orchestrator**, built on a unified **LangGraph StateGraph** with **MemorySaver** session isolation. Rather than fragile linear chains, a central Supervisor routes each learner request using typed Pydantic contracts to three specialized workers: our **Agentic RAG Advisor**, our **Sandboxed Evaluator-Optimizer Assessor**, and our **ReAct SQL Career Matcher** gated by **Human-in-the-Loop interrupts**."

## 0:30 – 1:15 | Scenario 1: Curriculum Query (Agentic RAG + ChromaDB)
- **Run:** `python -m sprints_orchestrator.cli`
> "First, learner `SPR-1001` (Ahmed Youssef) asks how Sprint 2 isolates learner memory and caps the Evaluator-Optimizer loop. Notice two things: ChromaDB retrieves the exact Sprints curriculum chunks in **under 15 milliseconds**—well below our 1000 ms SLA—and our Advisor runs a **self-reflection check** before answering with exact module citations."

## 1:15 – 2:10 | Scenario 2: Secure Python Grading & Sandbox Defense
> "Next, we grade a live Python salary calculator submission. Our Assessor executes the code inside a three-layer sandbox—AST auditing, an isolated `python -I` subprocess with restricted builtins, and a 3-second timeout. Then our secondary **LLM-as-a-Judge** audits the draft feedback and triggers refinement, strictly capped at **3 iterations** to protect latency and token budgets.
> Immediately after, we test a malicious submission (`import os; os.system('whoami')`). Our AST gatekeeper blocks it in under a millisecond before a subprocess even spawns—zero risk to Sprints infrastructure."

## 2:10 – 3:15 | Scenario 3: Zero-Hallucination Career Matching + HITL Interrupt & Resume
> "Finally, what keeps you up at night: preventing hallucinated placements. When `SPR-1001` asks about placement at Fawry or Swvl, our ReAct SQL agent queries `sprints_learner_db.sqlite` in read-only mode, verifying his live 12 completed modules, 95/100 Python score, and 30,000 EGP target salary against live Egyptian hiring partner bands.
> Instead of blindly emailing an employer, the graph pauses cleanly at `hitl_review` using LangGraph's native `interrupt()`. Once a human Sprints advisor approves via `Command(resume=...)`, the frozen checkpoint resumes and dispatches the verified referral."

## 3:15 – 3:30 | Closing
> "All 9 automated pytest suites and our Jupyter evaluation notebook pass 100%, cutting learner wait times by over 80% while protecting employer trust. Thank you!"
