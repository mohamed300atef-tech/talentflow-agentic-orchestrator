"""Custom Read-Only SQLite Tool for the Sprints ReAct Career Agent.

Maps to Sprints Curriculum:
- Sprint 1, Module 3: Equips the ReAct Career Matcher Agent with a custom SQL tool
  to query `sprints_learner_db.sqlite` (progress, Python score, target salary in EGP,
  preferred employers, readiness status, and Egyptian hiring partner openings).
- Quality Bar: Falls back gracefully, returning a structured 'Unable to verify'
  payload if SQLite throws any exception or if an unsafe query is attempted.
"""

from __future__ import annotations

import re
import sqlite3
from pathlib import Path
from typing import Any

from langchain_core.tools import tool

from sprints_orchestrator.config import DEFAULT_CONFIG
from sprints_orchestrator.schemas import UnableToVerifyResponse


FORBIDDEN_SQL_PATTERN = re.compile(
    r"\b(DROP|DELETE|UPDATE|INSERT|ALTER|CREATE|REPLACE|ATTACH|DETACH|PRAGMA|VACUUM)\b",
    re.IGNORECASE,
)


def execute_readonly_sql(
    query: str,
    params: tuple[Any, ...] = (),
    db_path: Path = DEFAULT_CONFIG.learner_db_path,
) -> dict[str, Any]:
    """Execute a validated read-only SELECT query against `sprints_learner_db.sqlite`.

    Args:
        query: SQL SELECT statement.
        params: Optional tuple of bound SQL parameters.
        db_path: Path to the SQLite database file.

    Returns:
        Dictionary with `ok=True` and `rows` on success, or `ok=False` with a
        structured `UnableToVerifyResponse` dict on error.
    """
    cleaned = query.strip().rstrip(";")
    if not cleaned.lower().startswith("select"):
        fb = UnableToVerifyResponse(
            component="sqlite_db",
            reason="Only read-only SELECT queries are permitted on sprints_learner_db.",
            error_type="SecurityPolicyViolation",
        )
        return {"ok": False, "rows": [], "fallback": fb.model_dump()}

    if FORBIDDEN_SQL_PATTERN.search(cleaned):
        fb = UnableToVerifyResponse(
            component="sqlite_db",
            reason="Destructive or schema-modifying SQL keyword detected and blocked.",
            error_type="SecurityPolicyViolation",
        )
        return {"ok": False, "rows": [], "fallback": fb.model_dump()}

    if not Path(db_path).exists():
        fb = UnableToVerifyResponse(
            component="sqlite_db",
            reason=f"SQLite database not found at {db_path}.",
            error_type="FileNotFoundError",
        )
        return {"ok": False, "rows": [], "fallback": fb.model_dump()}

    try:
        uri = f"file:{Path(db_path).resolve().as_posix()}?mode=ro"
        with sqlite3.connect(uri, uri=True, timeout=3.0) as conn:
            conn.row_factory = sqlite3.Row
            cur = conn.execute(cleaned, params)
            rows = [dict(row) for row in cur.fetchall()]
        return {"ok": True, "rows": rows, "fallback": None}
    except Exception as exc:
        fb = UnableToVerifyResponse(
            component="sqlite_db",
            reason=f"SQLite query failed while verifying learner records: {exc}",
            error_type=type(exc).__name__,
        )
        return {"ok": False, "rows": [], "fallback": fb.model_dump()}


@tool("query_sprints_learner_db")
def query_sprints_learner_db(sql_query: str) -> dict[str, Any]:
    """Query the Sprints learner and hiring partner SQLite database (read-only SELECT).

    Maps to Sprint 1, Module 3: Allows the ReAct Career Agent to inspect learner
    progress, Python assignment scores, target salary in EGP, preferred employers,
    and Egyptian hiring partner openings with graceful 'Unable to verify' fallback.
    """
    return execute_readonly_sql(sql_query)
