"""Code pattern checks: TODOs, dangerous patterns, complexity."""

import ast
from pathlib import Path
from typing import List

from app.self_improvement.models import (
    Finding, Severity, FindingCategory
)
from app.self_improvement.checks import _safe_read, _compute_complexity
from app.self_improvement.checks import COMPLEXITY_HIGH, COMPLEXITY_MEDIUM


def _check_todo_fixme(SOURCE_DIR: Path, findings: List[Finding], stats: dict) -> List[Finding]:
    """Flag TODO and FIXME comments."""
    for py_file in SOURCE_DIR.rglob("*.py"):
        content = _safe_read(py_file)
        if content is None:
            continue
        lines = content.splitlines()

        for i, line in enumerate(lines, 1):
            stripped = line.strip()
            if stripped.startswith("#") and ("TODO" in stripped or "FIXME" in stripped):
                rel_path = py_file.relative_to(SOURCE_DIR.parent)
                findings.append(Finding(
                    category=FindingCategory.TODO_FIXME,
                    severity=Severity.LOW,
                    confidence=0.99,
                    file_path=str(rel_path),
                    line_number=i,
                    description=f"TODO/FIXME found: {stripped[:100]}",
                    recommendation="Address this TODO/FIXME or create a task to track it."
                ))

    return findings


def _check_dangerous_patterns(SOURCE_DIR: Path, findings: List[Finding], stats: dict) -> List[Finding]:
    """Detect dangerous patterns using AST inspection, not string matching."""
    for py_file in SOURCE_DIR.rglob("*.py"):
        content = _safe_read(py_file)
        if content is None:
            continue

        try:
            tree = ast.parse(content)
            for node in ast.walk(tree):
                if isinstance(node, ast.Call):
                    if isinstance(node.func, ast.Name):
                        if node.func.id in ("eval", "exec", "__import__"):
                            rel_path = py_file.relative_to(SOURCE_DIR.parent)
                            severity = Severity.CRITICAL if "self_improvement" in str(py_file) else Severity.HIGH
                            findings.append(Finding(
                                category=FindingCategory.ARCHITECTURE,
                                severity=severity,
                                confidence=0.95,
                                file_path=str(rel_path),
                                line_number=node.lineno,
                                description=f"Dangerous built-in '{node.func.id}()' called.",
                                recommendation=f"Replace '{node.func.id}()' with a safer alternative or add strict input validation."
                            ))
        except SyntaxError:
            continue

    return findings


def _check_complexity(SOURCE_DIR: Path, findings: List[Finding], stats: dict) -> List[Finding]:
    """Check cyclomatic complexity of functions."""
    for py_file in SOURCE_DIR.rglob("*.py"):
        content = _safe_read(py_file)
        if content is None:
            continue

        try:
            tree = ast.parse(content)
            for node in ast.walk(tree):
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    complexity = _compute_complexity(node)
                    if complexity > COMPLEXITY_HIGH:
                        rel_path = py_file.relative_to(SOURCE_DIR.parent)
                        findings.append(Finding(
                            category=FindingCategory.ARCHITECTURE,
                            severity=Severity.HIGH,
                            confidence=0.85,
                            file_path=str(rel_path),
                            line_number=node.lineno,
                            description=f"Function '{node.name}' has cyclomatic complexity {complexity} (threshold: {COMPLEXITY_HIGH}).",
                            recommendation=f"Refactor '{node.name}' into smaller functions with single responsibilities."
                        ))
                    elif complexity > COMPLEXITY_MEDIUM:
                        rel_path = py_file.relative_to(SOURCE_DIR.parent)
                        findings.append(Finding(
                            category=FindingCategory.ARCHITECTURE,
                            severity=Severity.MEDIUM,
                            confidence=0.75,
                            file_path=str(rel_path),
                            line_number=node.lineno,
                            description=f"Function '{node.name}' has cyclomatic complexity {complexity} (threshold: {COMPLEXITY_MEDIUM}).",
                            recommendation=f"Consider simplifying '{node.name}' or extracting helper functions."
                        ))
        except SyntaxError:
            continue

    return findings
