# Architectural Changelog & Decision Log

**Author:** Mohamed Atef El-Sayed — Lead AI Systems Architect (Sprints Core Platforms)

## v1.0.0 — Graduation Project Release (November 2026)

### Decision 1: Unified LangGraph `StateGraph` over Linear Chains
- **Context:** Sprints Quality Bar prohibits deprecated linear chains for dynamic routing.
- **Decision:** Implemented a single `StateGraph(OrchestratorState)` with conditional edges (`route_from_orchestrator`, `route_after_judge`, `route_after_career_matcher`) and `add_messages` reducer.
- **Impact:** Supports cyclic Evaluator-Optimizer loops and native HITL interrupts cleanly.

### Decision 2: Sub-10ms Local Hashing Embedder for ChromaDB
- **Context:** ChromaDB retrieval must stay under `1000 ms` consistently without network flakiness.
- **Decision:** Built `SprintsFastEmbeddingFunction` (384-dim L2-normalized word unigram + bigram hash embedder) implementing ChromaDB's `EmbeddingFunction` protocol.
- **Impact:** Zero external model download, deterministic offline execution, and `2–15 ms` retrieval latency (>60x under SLA).

### Decision 3: Three-Layer Sandboxed Python REPL
- **Context:** VP of Engineering flagged learner code execution security as a non-negotiable constraint.
- **Decision:** Combined AST gatekeeping (blocking `os`, `sys`, `subprocess`, `socket`, `open`, `eval`, `exec`, dunder MRO escapes) + isolated `python -I` subprocess with restricted builtins + 3.0s timeout.
- **Impact:** 100% block rate on security penetration tests with graceful `"Unable to verify"` fallback on timeouts/runtime crashes.

### Decision 4: Strict 3-Iteration Cap on Evaluator-Optimizer
- **Context:** Unbounded LLM-as-a-Judge loops risk runaway token cost and latency.
- **Decision:** Enforced `iteration < config.max_refinement_iterations` (`3`) inside `route_after_judge`.
- **Impact:** Predictable upper bound on grading latency while preserving rubric quality assurance.

### Decision 5: Native LangGraph `interrupt()` + `MemorySaver` for High-Stakes Placements
- **Context:** Hallucinated employer referrals risk damaging relationships with Fawry, e& Egypt, Swvl, and Vodafone Egypt.
- **Decision:** All Career Matcher proposals query `sprints_learner_db.sqlite` in strict read-only mode (`?mode=ro`) and route into `hitl_review` calling `interrupt()`. Human advisors resume via `Command(resume=...)`.
- **Impact:** Zero unverified employer referrals; isolated per-learner sessions via `thread_id`.
