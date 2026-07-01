"""Code analyzer — scans the repository for improvements without modifying anything."""

import ast
import json
import time
import hashlib
import subprocess
from pathlib import Path
from collections import Counter
from typing import List, Dict, Optional

from app.self_improvement.models import (
    Finding, Severity, FindingCategory, IGNORE_TEST_REQUIREMENTS
)
from app.self_improvement.checks.exceptions import _check_exception_handling
from app.self_improvement.checks.workers import _check_duplicate_workers
from app.self_improvement.checks.files import _check_large_files, _check_missing_tests
from app.self_improvement.checks.patterns import _check_todo_fixme, _check_dangerous_patterns, _check_complexity
from app.self_improvement.checks.routing import _check_intent_routing

# Root of the Nexus project
PROJECT_ROOT = Path(__file__).parent.parent.parent
SOURCE_DIR = PROJECT_ROOT / "app"

SEVERITY_ORDER = {
    Severity.CRITICAL: 0,
    Severity.HIGH: 1,
    Severity.MEDIUM: 2,
    Severity.LOW: 3,
}

COMPLEXITY_HIGH = 25
COMPLEXITY_MEDIUM = 15


def _get_git_commit() -> str:
    """Get the current git commit hash."""
    try:
        result = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=PROJECT_ROOT,
            capture_output=True,
            text=True,
            timeout=5
        )
        return result.stdout.strip()[:8] if result.returncode == 0 else "unknown"
    except (ValueError, ConnectionError, TimeoutError) as e:
        return "unknown"


def _get_repo_hash() -> str:
    """Get a deterministic hash of all Python source files."""
    hasher = hashlib.sha256()
    for py_file in sorted(SOURCE_DIR.rglob("*.py")):
        content = _safe_read(py_file)
        if content is not None:
            hasher.update(content.encode())
    return hasher.hexdigest()[:12]


def _safe_read(path: Path) -> Optional[str]:
    """Safely read a file, returning None on failure."""
    try:
        with open(path, "r", encoding="utf-8") as f:
            return f.read()
    except (UnicodeDecodeError, OSError, PermissionError):
        return None


class CodeAnalyzer:
    """Scans the Nexus codebase and produces structured findings."""

    def __init__(self):
        self.findings: List[Finding] = []
        self.stats = {
            "files_scanned": 0,
            "files_failed": 0,
            "syntax_errors": 0,
            "start_time": 0.0,
        }

    def analyze(self) -> List[Finding]:
        """Run all analysis checks and return findings."""
        self.findings = []
        self.stats["start_time"] = time.time()

        _check_exception_handling(SOURCE_DIR, self.findings, self.stats)
        _check_duplicate_workers(SOURCE_DIR, self.findings, self.stats)
        _check_large_files(SOURCE_DIR, self.findings, self.stats)
        _check_missing_tests(SOURCE_DIR, self.findings, self.stats)
        _check_todo_fixme(SOURCE_DIR, self.findings, self.stats)
        _check_intent_routing(SOURCE_DIR, self.findings, self.stats)
        _check_dangerous_patterns(SOURCE_DIR, self.findings, self.stats)
        _check_complexity(SOURCE_DIR, self.findings, self.stats)

        return sorted(self.findings, key=lambda f: (
            SEVERITY_ORDER[f.severity],
            -f.confidence
        ))


def _compute_quality_score(findings: List[Finding]) -> float:
    """Compute a baseline quality score from findings."""
    counts = Counter(f.severity.value for f in findings)
    score = 100.0
    score -= counts.get('critical', 0) * 15
    score -= counts.get('high', 0) * 5
    score -= counts.get('medium', 0) * 2
    score -= counts.get('low', 0) * 0.5
    return max(0, score)


def generate_report(findings: List[Finding], stats: dict, output_dir: Path = None):
    """Generate JSON and Markdown reports from findings."""
    if output_dir is None:
        output_dir = PROJECT_ROOT / "reports"
    output_dir.mkdir(exist_ok=True)

    git_commit = _get_git_commit()
    repo_hash = _get_repo_hash()
    duration = time.time() - stats.get("start_time", time.time())
    quality_score = _compute_quality_score(findings)

    # JSON report
    json_path = output_dir / "findings.json"
    with open(json_path, "w") as f:
        json.dump([
            {
                "id": finding.id,
                "category": finding.category.value,
                "severity": finding.severity.value,
                "confidence": finding.confidence,
                "file_path": finding.file_path,
                "line_number": finding.line_number,
                "description": finding.description,
                "recommendation": finding.recommendation,
            }
            for finding in findings
        ], f, indent=2)

    # Markdown report
    md_path = output_dir / "findings.md"
    with open(md_path, "w") as f:
        f.write("# Nexus Self-Improvement Findings\n\n")
        f.write(f"**Quality Score:** {quality_score:.1f}/100\n\n")
        f.write(f"**Total findings:** {len(findings)}\n")
        f.write(f"**Git commit:** `{git_commit}`\n")
        f.write(f"**Repository hash:** `{repo_hash}`\n\n")

        severity_counts = Counter(f.severity.value for f in findings)
        f.write("## Severity Summary\n\n")
        for sev in ["critical", "high", "medium", "low"]:
            count = severity_counts.get(sev, 0)
            f.write(f"- **{sev.capitalize()}:** {count}\n")
        f.write("\n---\n\n")

        current_severity = None
        for finding in findings:
            if finding.severity.value != current_severity:
                current_severity = finding.severity.value
                f.write(f"## {current_severity.upper()} SEVERITY\n\n")

            f.write(f"### [{finding.id}] {finding.category.value}\n\n")
            f.write(f"- **Severity:** {finding.severity.value}\n")
            f.write(f"- **Confidence:** {finding.confidence:.0%}\n")
            f.write(f"- **File:** `{finding.file_path}`")
            if finding.line_number:
                f.write(f" (line {finding.line_number})")
            f.write(f"\n- **Description:** {finding.description}\n")
            f.write(f"- **Recommendation:** {finding.recommendation}\n\n")
            f.write("---\n\n")

    # Repository summary
    summary_path = output_dir / "repository_summary.json"
    py_files = list(SOURCE_DIR.rglob("*.py"))
    total_lines = 0
    for pf in py_files:
        content = _safe_read(pf)
        if content is not None:
            total_lines += len(content.splitlines())

    with open(summary_path, "w") as f:
        json.dump({
            "git_commit": git_commit,
            "repository_hash": repo_hash,
            "scan_timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "analyzer_version": "2.0.0",
            "quality_score": quality_score,
            "total_python_files": len(py_files),
            "total_lines_of_code": total_lines,
            "total_findings": len(findings),
            "critical_findings": sum(1 for f in findings if f.severity == Severity.CRITICAL),
            "high_findings": sum(1 for f in findings if f.severity == Severity.HIGH),
            "medium_findings": sum(1 for f in findings if f.severity == Severity.MEDIUM),
            "low_findings": sum(1 for f in findings if f.severity == Severity.LOW),
            "files_scanned": stats.get("files_scanned", 0),
            "files_failed": stats.get("files_failed", 0),
            "syntax_errors": stats.get("syntax_errors", 0),
            "scan_duration_seconds": round(duration, 2),
        }, f, indent=2)

    return json_path, md_path, summary_path


if __name__ == "__main__":
    analyzer = CodeAnalyzer()
    findings = analyzer.analyze()
    json_path, md_path, summary_path = generate_report(findings, analyzer.stats)
    print(f"Reports generated:")
    print(f"  JSON: {json_path}")
    print(f"  Markdown: {md_path}")
    print(f"  Summary: {summary_path}")
