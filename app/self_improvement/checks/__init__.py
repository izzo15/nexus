"""Checks subpackage for the code analyzer."""

from pathlib import Path
from typing import Optional
import ast

COMPLEXITY_HIGH = 25
COMPLEXITY_MEDIUM = 15


def _safe_read(path: Path) -> Optional[str]:
    """Safely read a file, returning None on failure."""
    try:
        with open(path, "r", encoding="utf-8") as f:
            return f.read()
    except (UnicodeDecodeError, OSError, PermissionError):
        return None


def _get_worker_fingerprint(content: str) -> dict:
    """Get a structural fingerprint of a worker file."""
    try:
        tree = ast.parse(content)
        functions = sorted(
            n.name for n in ast.walk(tree)
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
            and not n.name.startswith("_")
        )
        classes = sorted(
            n.name for n in ast.walk(tree)
            if isinstance(n, ast.ClassDef)
        )
        node_count = sum(1 for _ in ast.walk(tree))
        return {
            "functions": functions,
            "classes": classes,
            "node_count": node_count,
        }
    except SyntaxError:
        return {"functions": [], "classes": [], "node_count": 0}


def _compute_complexity(tree: ast.AST) -> int:
    """Compute cyclomatic complexity from an AST."""
    complexity = 1
    for node in ast.walk(tree):
        if isinstance(node, (ast.If, ast.While, ast.For, ast.ExceptHandler,
                            ast.AsyncFor, ast.AsyncWith, ast.With)):
            complexity += 1
        elif isinstance(node, ast.BoolOp):
            complexity += len(node.values) - 1
        elif isinstance(node, (ast.And, ast.Or)):
            complexity += 1
    return complexity
