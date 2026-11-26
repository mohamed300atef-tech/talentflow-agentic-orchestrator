"""SQLite database builder for Sprints Learner & Hiring Partner records.

Maps to Sprints Curriculum:
- Sprint 1, Module 3: Loads the starter asset `sprints_learner_db.csv` into a structured
  SQLite database (`sprints_learner_db.sqlite`) alongside verified Egyptian hiring
  partner openings (Fawry, e& Egypt, Swvl, Vodafone Egypt) for live SQL querying.
"""

from __future__ import annotations

import csv
import sqlite3
from pathlib import Path

from sprints_orchestrator.config import DEFAULT_CONFIG


HIRING_PARTNERS_SEED = [
    ("Fawry", "AI Agent Systems Engineer", "Advanced Agentic AI", 85, 25000, 45000, "Smart Village, Giza"),
    ("Fawry", "Senior Python Backend Engineer", "Backend", 80, 18000, 32000, "Maadi, Cairo"),
    ("Fawry", "Applied Data Scientist", "Data Science", 82, 22000, 36000, "Smart Village, Giza"),
    ("Fawry", "Frontend React Engineer", "Frontend", 82, 14000, 24000, "Maadi, Cairo"),
    ("e& Egypt", "Agentic AI Platform Engineer", "Advanced Agentic AI", 88, 28000, 48000, "New Cairo"),
    ("e& Egypt", "Backend Microservices Engineer", "Backend", 80, 18000, 30000, "Smart Village, Giza"),
    ("e& Egypt", "ML & Data Analytics Engineer", "Data Science", 84, 24000, 38000, "New Cairo"),
    ("e& Egypt", "Frontend Platform Developer", "Frontend", 82, 15000, 25000, "New Cairo"),
    ("Swvl", "LLM & Automation Engineer", "Advanced Agentic AI", 85, 26000, 45000, "Cairo"),
    ("Swvl", "Mobility Data Scientist", "Data Science", 82, 24000, 35000, "Cairo"),
    ("Swvl", "Frontend Product Engineer", "Frontend", 80, 12000, 22000, "Cairo"),
    ("Vodafone Egypt", "AI Solutions Engineer (VOIS)", "Advanced Agentic AI", 80, 20000, 36000, "Smart Village, Giza"),
    ("Vodafone Egypt", "Backend API Engineer (VOIS)", "Backend", 78, 16000, 28000, "Smart Village, Giza"),
    ("Vodafone Egypt", "Data Science Analyst (VOIS)", "Data Science", 80, 20000, 32000, "Smart Village, Giza"),
    ("Vodafone Egypt", "Frontend Web Developer (VOIS)", "Frontend", 80, 12000, 20000, "Smart Village, Giza"),
]


def initialize_sqlite_db(
    csv_path: Path = DEFAULT_CONFIG.learner_csv_path,
    db_path: Path = DEFAULT_CONFIG.learner_db_path,
) -> Path:
    """Create and populate `sprints_learner_db.sqlite` from the starter CSV.

    Args:
        csv_path: Path to `sprints_learner_db.csv`.
        db_path: Target SQLite database file path.

    Returns:
        Path to the initialized SQLite database.
    """
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()
        cur.execute("DROP TABLE IF EXISTS learners")
        cur.execute("DROP TABLE IF EXISTS hiring_partners")

        cur.execute(
            """
            CREATE TABLE learners (
                learner_id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                bootcamp_track TEXT NOT NULL,
                completed_modules INTEGER NOT NULL,
                python_assignment_score INTEGER NOT NULL,
                target_salary_egp INTEGER NOT NULL,
                preferred_employers TEXT NOT NULL,
                readiness_status TEXT NOT NULL
            )
            """
        )

        cur.execute(
            """
            CREATE TABLE hiring_partners (
                opening_id INTEGER PRIMARY KEY AUTOINCREMENT,
                partner_name TEXT NOT NULL,
                role_title TEXT NOT NULL,
                track TEXT NOT NULL,
                min_python_score INTEGER NOT NULL,
                min_salary_egp INTEGER NOT NULL,
                max_salary_egp INTEGER NOT NULL,
                location TEXT NOT NULL
            )
            """
        )

        with open(csv_path, mode="r", encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            rows = [
                (
                    r["learner_id"].strip(),
                    r["name"].strip(),
                    r["bootcamp_track"].strip(),
                    int(r["completed_modules"]),
                    int(r["python_assignment_score"]),
                    int(r["target_salary_egp"]),
                    r["preferred_employers"].strip(),
                    r["readiness_status"].strip(),
                )
                for r in reader
            ]

        cur.executemany(
            """
            INSERT INTO learners (
                learner_id, name, bootcamp_track, completed_modules,
                python_assignment_score, target_salary_egp,
                preferred_employers, readiness_status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            rows,
        )

        cur.executemany(
            """
            INSERT INTO hiring_partners (
                partner_name, role_title, track, min_python_score,
                min_salary_egp, max_salary_egp, location
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            HIRING_PARTNERS_SEED,
        )
        conn.commit()
    return db_path


if __name__ == "__main__":
    path = initialize_sqlite_db()
    print(f"Initialized Sprints SQLite DB at: {path}")
