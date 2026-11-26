"""Strictly Sandboxed Python REPL Tool for the Sprints Assessor Agent.

Maps to Sprints Curriculum:
- Sprint 1, Module 4: Allows the Assessor Agent to securely execute and grade learner
  Python submissions using AST validation, restricted builtins, and isolated subprocess
  execution with strict timeouts so learner code never breaches platform security.
- Quality Bar: Returns a structured 'Unable to verify' fallback if the REPL tool
  encounters an unexpected execution or system exception.
"""

from __future__ import annotations

import ast
import json
import subprocess
import sys
import time
from typing import Any

from langchain_core.tools import tool

from sprints_orchestrator.config import DEFAULT_CONFIG
from sprints_orchestrator.schemas import SandboxExecutionResult, UnableToVerifyResponse


FORBIDDEN_IMPORTS = frozenset(
    {
        "os",
        "sys",
        "subprocess",
        "socket",
        "shutil",
        "pathlib",
        "ctypes",
        "importlib",
        "builtins",
        "http",
        "urllib",
        "requests",
        "multiprocessing",
        "threading",
        "signal",
        "pickle",
        "marshal",
        "pty",
        "fcntl",
        "resource",
        "webbrowser",
    }
)

FORBIDDEN_CALLS = frozenset(
    {
        "eval",
        "exec",
        "compile",
        "__import__",
        "open",
        "input",
        "globals",
        "locals",
        "vars",
        "getattr",
        "setattr",
        "delattr",
        "breakpoint",
        "memoryview",
    }
)

FORBIDDEN_ATTRIBUTES = frozenset(
    {
        "__subclasses__",
        "__bases__",
        "__mro__",
        "__globals__",
        "__builtins__",
        "__class__",
        "__code__",
        "__closure__",
        "__import__",
    }
)


def audit_python_ast(code: str) -> str | None:
    """Inspect learner Python code via AST to block security escapes before execution.

    Args:
        code: Raw Python source code submitted by a learner.

    Returns:
        Violation description string if unsafe, or None if the AST is clean.
    """
    try:
        tree = ast.parse(code)
    except SyntaxError as exc:
        return f"SyntaxError: {exc.msg} (line {exc.lineno})"

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                root_mod = alias.name.split(".")[0]
                if root_mod in FORBIDDEN_IMPORTS:
                    return f"Blocked forbidden import: '{root_mod}'"
        elif isinstance(node, ast.ImportFrom):
            root_mod = (node.module or "").split(".")[0]
            if root_mod in FORBIDDEN_IMPORTS:
                return f"Blocked forbidden import from: '{root_mod}'"
        elif isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name) and node.func.id in FORBIDDEN_CALLS:
                return f"Blocked forbidden builtin call: '{node.func.id}()'"
        elif isinstance(node, ast.Attribute):
            if node.attr in FORBIDDEN_ATTRIBUTES:
                return f"Blocked forbidden dunder attribute access: '.{node.attr}'"
    return None


# Isolated runner script executed in a clean subprocess with restricted builtins.
_SANDBOX_RUNNER = r"""
import io, json, math, statistics, collections, itertools, functools, re, sys
from contextlib import redirect_stdout, redirect_stderr

SAFE_BUILTINS = {
    "abs": abs, "all": all, "any": any, "bool": bool, "dict": dict,
    "enumerate": enumerate, "filter": filter, "float": float, "int": int,
    "isinstance": isinstance, "len": len, "list": list, "map": map,
    "max": max, "min": min, "pow": pow, "print": print, "range": range,
    "reversed": reversed, "round": round, "set": set, "slice": slice,
    "sorted": sorted, "str": str, "sum": sum, "tuple": tuple, "zip": zip,
    "Exception": Exception, "ValueError": ValueError, "TypeError": TypeError,
    "KeyError": KeyError, "IndexError": IndexError, "ZeroDivisionError": ZeroDivisionError,
    "AssertionError": AssertionError,
}

SAFE_MODULES = {
    "math": math, "statistics": statistics, "collections": collections,
    "itertools": itertools, "functools": functools, "re": re,
}

def _safe_import(name, globals=None, locals=None, fromlist=(), level=0):
    if name in SAFE_MODULES:
        return SAFE_MODULES[name]
    raise ImportError(f"Module '{name}' is not allowed in the Sprints sandbox.")

SAFE_BUILTINS["__import__"] = _safe_import

payload = json.loads(sys.stdin.read())
code = payload["code"]
test_code = payload.get("test_code", "")

stdout_buf = io.StringIO()
stderr_buf = io.StringIO()
env = {"__builtins__": SAFE_BUILTINS}
passed = 0
total = 0
ok = True

try:
    with redirect_stdout(stdout_buf), redirect_stderr(stderr_buf):
        exec(compile(code, "<learner_submission>", "exec"), env, env)
        if test_code.strip():
            for line in test_code.strip().splitlines():
                stmt = line.strip()
                if not stmt or stmt.startswith("#"):
                    continue
                total += 1
                try:
                    exec(compile(stmt, "<sprints_test>", "exec"), env, env)
                    passed += 1
                except AssertionError as ae:
                    stderr_buf.write(f"Test failed: {stmt} ({ae})\n")
                    ok = False
                except Exception as te:
                    stderr_buf.write(f"Test error on '{stmt}': {type(te).__name__}: {te}\n")
                    ok = False
except Exception as exc:
    ok = False
    stderr_buf.write(f"{type(exc).__name__}: {exc}\n")

print(json.dumps({
    "success": ok and (total == 0 or passed == total),
    "stdout": stdout_buf.getvalue(),
    "stderr": stderr_buf.getvalue(),
    "passed_tests": passed,
    "total_tests": total,
}))
"""


def run_sandboxed_python(
    code: str,
    test_code: str = "",
    timeout_seconds: float = DEFAULT_CONFIG.repl_timeout_seconds,
) -> SandboxExecutionResult:
    """Execute learner Python code in a strictly sandboxed subprocess with AST auditing.

    Args:
        code: Untrusted learner Python submission.
        test_code: Optional newline-separated assert statements to grade the submission.
        timeout_seconds: Maximum wall-clock runtime before terminating the subprocess.

    Returns:
        Validated `SandboxExecutionResult` (with `UnableToVerifyResponse` on unexpected failures).
    """
    t0 = time.perf_counter()
    violation = audit_python_ast(code)
    if violation:
        is_syntax = violation.startswith("SyntaxError:")
        return SandboxExecutionResult(
            success=False,
            stderr=violation,
            execution_time_ms=round((time.perf_counter() - t0) * 1000.0, 2),
            security_blocked=not is_syntax,
            violation_reason=None if is_syntax else violation,
        )

    try:
        proc = subprocess.run(
            [sys.executable, "-I", "-c", _SANDBOX_RUNNER],
            input=json.dumps({"code": code, "test_code": test_code}),
            capture_output=True,
            text=True,
            timeout=timeout_seconds,
            check=False,
        )
        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)

        if proc.returncode != 0 or not proc.stdout.strip():
            fb = UnableToVerifyResponse(
                component="python_repl",
                reason=f"Sandboxed REPL exited abnormally (code {proc.returncode}): {proc.stderr.strip()[:200]}",
                error_type="SandboxRuntimeError",
            )
            return SandboxExecutionResult(
                success=False,
                stderr=proc.stderr.strip()[: DEFAULT_CONFIG.repl_max_output_chars],
                execution_time_ms=elapsed_ms,
                fallback=fb,
            )

        data: dict[str, Any] = json.loads(proc.stdout.strip().splitlines()[-1])
        return SandboxExecutionResult(
            success=bool(data["success"]),
            stdout=str(data["stdout"])[: DEFAULT_CONFIG.repl_max_output_chars],
            stderr=str(data["stderr"])[: DEFAULT_CONFIG.repl_max_output_chars],
            passed_tests=int(data["passed_tests"]),
            total_tests=int(data["total_tests"]),
            execution_time_ms=elapsed_ms,
        )
    except subprocess.TimeoutExpired:
        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        fb = UnableToVerifyResponse(
            component="python_repl",
            reason=f"Code execution exceeded the {timeout_seconds}s sandbox timeout (possible infinite loop).",
            error_type="TimeoutExpired",
        )
        return SandboxExecutionResult(
            success=False,
            stderr=f"Execution timed out after {timeout_seconds}s.",
            execution_time_ms=elapsed_ms,
            security_blocked=True,
            violation_reason="Execution timeout exceeded",
            fallback=fb,
        )
    except Exception as exc:
        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        fb = UnableToVerifyResponse(
            component="python_repl",
            reason=f"Unexpected Python REPL sandbox error: {exc}",
            error_type=type(exc).__name__,
        )
        return SandboxExecutionResult(
            success=False,
            stderr=str(exc),
            execution_time_ms=elapsed_ms,
            fallback=fb,
        )


@tool("execute_sandboxed_python")
def execute_sandboxed_python(code: str, test_code: str = "") -> dict[str, Any]:
    """Safely execute learner Python code against grading assertions in a strict sandbox.

    Maps to Sprint 1, Module 4: Blocks dangerous imports/builtins and enforces a strict
    timeout so learner submissions can never breach Sprints platform security.
    """
    return run_sandboxed_python(code=code, test_code=test_code).model_dump()
