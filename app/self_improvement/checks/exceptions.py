"""Exception handling checks."""

import ast
from pathlib import Path
from typing import List

from app.self_improvement.models import (
    Finding, Severity, FindingCategory
)
from app.self_improvement.checks import _safe_read


def _check_exception_handling(SOURCE_DIR: Path, findings: List[Finding], stats: dict) -> List[Finding]:
    """Detect bare except blocks and too-broad exception catches."""
    PROJECT_ROOT = SOURCE_DIR.parent
    for py_file in SOURCE_DIR.rglob("*.py"):
        content = _safe_read(py_file)
        if content is None:
            stats["files_failed"] += 1
            continue
        stats["files_scanned"] += 1

        try:
            tree = ast.parse(content)
            for node in ast.walk(tree):
                if isinstance(node, ast.Try):
                    for handler in node.handlers:
                        if handler.type is None:
                            rel_path = py_file.relative_to(PROJECT_ROOT)
                            findings.append(Finding(
                                category=FindingCategory.EXCEPTION_HANDLING,
                                severity=Severity.HIGH,
                                confidence=0.99,
                                file_path=str(rel_path),
                                line_number=handler.lineno,
                                description="Bare except block (no exception type specified).",
                                recommendation="Catch specific exception types: `except ValueError as e:` and log the traceback."
                            ))
                        elif (isinstance(handler.type, ast.Name) and
                              handler.type.id in ("Exception", "BaseException")):
                            rel_path = py_file.relative_to(PROJECT_ROOT)
                            findings.append(Finding(
                                category=FindingCategory.EXCEPTION_HANDLING,
                                severity=Severity.MEDIUM,
                                confidence=0.85,
                                file_path=str(rel_path),
                                line_number=handler.lineno,
                                description=f"Broad 'except {handler.type.id}' block. Consider catching specific types.",
                                recommendation="Use specific exception types like `ValueError`, `ConnectionError`, etc."
                            ))
        except SyntaxError:
            stats["syntax_errors"] += 1

    return findings
