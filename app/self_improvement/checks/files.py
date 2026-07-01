"""File size and test coverage checks."""

from pathlib import Path
from typing import List

from app.self_improvement.models import (
    Finding, Severity, FindingCategory, IGNORE_TEST_REQUIREMENTS
)
from app.self_improvement.checks import _safe_read


def _check_large_files(SOURCE_DIR: Path, findings: List[Finding], stats: dict, threshold: int = 300) -> List[Finding]:
    """Flag files exceeding the line count threshold."""
    for py_file in SOURCE_DIR.rglob("*.py"):
        content = _safe_read(py_file)
        if content is None:
            continue
        line_count = len(content.splitlines())

        if line_count > threshold:
            rel_path = py_file.relative_to(SOURCE_DIR.parent)
            severity = Severity.HIGH if line_count > 500 else Severity.MEDIUM
            findings.append(Finding(
                category=FindingCategory.LARGE_FILE,
                severity=severity,
                confidence=0.9,
                file_path=str(rel_path),
                line_number=line_count,
                description=f"File has {line_count} lines (threshold: {threshold}). Consider splitting into modules.",
                recommendation=f"Split {rel_path.name} into smaller modules with single responsibilities."
            ))

    return findings


def _check_missing_tests(SOURCE_DIR: Path, findings: List[Finding], stats: dict) -> List[Finding]:
    """Detect source files without corresponding test files (recursive search)."""
    PROJECT_ROOT = SOURCE_DIR.parent
    test_dir = PROJECT_ROOT / "tests"
    if not test_dir.exists():
        findings.append(Finding(
            category=FindingCategory.MISSING_TESTS,
            severity=Severity.HIGH,
            confidence=0.99,
            file_path="tests/",
            description="No test directory found. The project has zero tests.",
            recommendation="Create a 'tests/' directory and add pytest tests for all core modules."
        ))
        return findings

    source_files = [sf for sf in SOURCE_DIR.rglob("*.py")
                   if sf.name not in IGNORE_TEST_REQUIREMENTS
                   and not sf.name.startswith("__")]

    test_stems = {tf.stem.replace("test_", "").replace("_test", "")
                  for tf in test_dir.rglob("*.py")
                  if tf.name.startswith("test_") or tf.name.endswith("_test.py")}

    for sf in source_files:
        if sf.stem not in test_stems:
            rel_path = sf.relative_to(PROJECT_ROOT)
            findings.append(Finding(
                category=FindingCategory.MISSING_TESTS,
                severity=Severity.MEDIUM,
                confidence=0.8,
                file_path=str(rel_path),
                description=f"No test file found for {sf.name}.",
                recommendation=f"Create a test file (e.g., tests/test_{sf.stem}.py) with unit tests for {sf.name}."
            ))

    return findings
