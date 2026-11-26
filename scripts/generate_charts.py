"""Generate live benchmark and learner analytics charts for the Report & Presentation.

Author: Mohamed Atef El-Sayed
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

from sprints_orchestrator.config import DEFAULT_CONFIG
from sprints_orchestrator.db_setup import initialize_sqlite_db
from sprints_orchestrator.rag.vectorstore import SprintsCurriculumVectorStore


def generate_all_charts() -> dict[str, Path]:
    root = Path(__file__).resolve().parents[1]
    out_dir = root / "deliverables" / "charts"
    out_dir.mkdir(parents=True, exist_ok=True)

    initialize_sqlite_db()
    vs = SprintsCurriculumVectorStore(DEFAULT_CONFIG)
    vs.ingest_curriculum(reset=True)

    # 1. ChromaDB Latency Benchmark Chart
    queries = [
        ("ChromaDB Chunking", "ChromaDB chunking strategy and latency SLA"),
        ("MemorySaver Isolation", "MemorySaver checkpointer thread_id isolation"),
        ("Evaluator-Optimizer", "Evaluator-Optimizer 3 refinement iterations cap"),
        ("Partner Salary Bands", "Fawry and e& Egypt salary bands in EGP"),
        ("Python REPL Sandbox", "Python REPL AST sandbox security rules"),
        ("HITL Interrupt", "Human in the loop interrupt career placement"),
    ]
    labels, latencies = [], []
    for label, q in queries:
        _, ms = vs.retrieve(q, top_k=4)
        labels.append(label)
        latencies.append(ms)

    plt.style.use("seaborn-v0_8-whitegrid")
    fig, ax = plt.subplots(figsize=(8.2, 4.2), dpi=200)
    bars = ax.barh(labels, latencies, color="#2563EB", edgecolor="#1E3A8A", height=0.58)
    ax.axvline(1000.0, color="#DC2626", linestyle="--", linewidth=2, label="SLA Limit (1000 ms)")
    for bar, val in zip(bars, latencies):
        ax.text(val + 12, bar.get_y() + bar.get_height() / 2, f"{val:.1f} ms", va="center", fontsize=9, fontweight="bold", color="#0F172A")
    ax.set_xlim(0, max(1120, max(latencies) * 1.25))
    ax.set_xlabel("Retrieval Latency (milliseconds)", fontweight="bold")
    ax.set_title("ChromaDB Context Retrieval Latency vs. 1000 ms SLA", fontweight="bold", fontsize=12, color="#0F172A")
    ax.legend(loc="lower right")
    plt.tight_layout()
    lat_path = out_dir / "chromadb_latency.png"
    fig.savefig(lat_path, dpi=200)
    plt.close(fig)

    # 2. Learner Readiness & Target Salary (EGP) by Track from live SQLite DB
    with sqlite3.connect(DEFAULT_CONFIG.learner_db_path) as conn:
        df = pd.read_sql_query("SELECT * FROM learners", conn)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.0, 4.0), dpi=200)
    status_counts = df["readiness_status"].value_counts()
    colors = ["#10B981", "#2563EB", "#F59E0B", "#EF4444"]
    ax1.bar(status_counts.index, status_counts.values, color=colors[: len(status_counts)], width=0.58)
    ax1.set_title("Learner Readiness Breakdown", fontweight="bold", fontsize=11, color="#0F172A")
    ax1.set_ylabel("Learners", fontweight="bold")
    ax1.tick_params(axis="x", rotation=18, labelsize=8.5)
    for i, v in enumerate(status_counts.values):
        ax1.text(i, v + 0.25, str(v), ha="center", fontweight="bold", fontsize=9)

    track_sal = df.groupby("bootcamp_track")["target_salary_egp"].mean().sort_values()
    ax2.barh(track_sal.index, track_sal.values / 1000.0, color="#06B6D4", edgecolor="#0E7490", height=0.55)
    ax2.set_title("Avg. Target Salary by Track (k EGP)", fontweight="bold", fontsize=11, color="#0F172A")
    ax2.set_xlabel("Target Salary (Thousands EGP / Month)", fontweight="bold")
    for i, v in enumerate(track_sal.values):
        ax2.text(v / 1000.0 + 0.4, i, f"{v:,.0f}", va="center", fontweight="bold", fontsize=8.5)

    plt.tight_layout()
    learner_path = out_dir / "learner_analytics.png"
    fig.savefig(learner_path, dpi=200)
    plt.close(fig)

    # 3. Business Impact: Wait Time Reduction (80%+ Target)
    fig, ax = plt.subplots(figsize=(7.6, 3.8), dpi=200)
    workflows = ["Curriculum Query", "Python Grading", "Career Pre-Screening"]
    manual_mins = [180, 720, 1440]  # 3 hrs, 12 hrs, 24 hrs manual wait
    ai_mins = [1, 2, 45]  # <1 min, ~2 min, ~45 min (HITL approval)
    x = range(len(workflows))
    w = 0.35
    ax.bar([i - w / 2 for i in x], manual_mins, width=w, label="Manual Process (mins)", color="#94A3B8")
    ax.bar([i + w / 2 for i in x], ai_mins, width=w, label="Sprints AI Orchestrator (mins)", color="#2563EB")
    ax.set_yscale("log")
    ax.set_xticks(list(x))
    ax.set_xticklabels(workflows, fontweight="bold")
    ax.set_ylabel("Avg. Learner Wait Time (mins, log scale)", fontweight="bold")
    ax.set_title("Projected Wait-Time Reduction (>90% vs. 80% Target KPI)", fontweight="bold", fontsize=11.5, color="#0F172A")
    ax.legend()
    plt.tight_layout()
    impact_path = out_dir / "wait_time_impact.png"
    fig.savefig(impact_path, dpi=200)
    plt.close(fig)

    return {
        "latency": lat_path,
        "learners": learner_path,
        "impact": impact_path,
    }


if __name__ == "__main__":
    paths = generate_all_charts()
    for k, v in paths.items():
        print(f"Chart [{k}]: {v}")
