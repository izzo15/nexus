"""Self-improvement reporter — formats findings for human review."""

from pathlib import Path
from typing import List
from app.self_improvement.models import Finding, Severity, FindingCategory


def print_findings_summary(findings: List[Finding]):
    """Print a color-coded summary of findings to the console."""
    from collections import Counter
    counts = Counter(f.severity.value for f in findings)

    # Compute quality score
    score = 100.0
    score -= counts.get('critical', 0) * 15
    score -= counts.get('high', 0) * 5
    score -= counts.get('medium', 0) * 2
    score -= counts.get('low', 0) * 0.5
    score = max(0, score)

    print("\n" + "=" * 60)
    print("  NEXUS SELF-IMPROVEMENT FINDINGS")
    print("=" * 60)
    print(f"  Quality Score: {score:.1f}/100")
    print(f"  Total: {len(findings)}")
    print(f"  Critical: {counts.get('critical', 0)}")
    print(f"  High:     {counts.get('high', 0)}")
    print(f"  Medium:   {counts.get('medium', 0)}")
    print(f"  Low:      {counts.get('low', 0)}")
    print("=" * 60 + "\n")


def print_top_findings(findings: List[Finding], n: int = 10):
    """Print the top N findings by severity and confidence."""
    for i, f in enumerate(findings[:n], 1):
        icon = {"critical": "🔴", "high": "🟠", "medium": "🟡", "low": "🟢"}[f.severity.value]
        print(f"{icon} [{f.id}] {f.severity.value.upper()} ({f.confidence:.0%})")
        print(f"   File: {f.file_path}", end="")
        if f.line_number:
            print(f":{f.line_number}", end="")
        print()
        print(f"   {f.description}")
        print(f"   → {f.recommendation}")
        print()


def load_findings_from_report(findings_path: Path = None) -> List[Finding]:
    """Load findings from the JSON report, converting strings to enums."""
    if findings_path is None:
        findings_path = Path(__file__).parent.parent.parent / "reports" / "findings.json"

    if not findings_path.exists():
        raise FileNotFoundError(f"No findings report at {findings_path}. Run the analyzer first.")

    import json
    with open(findings_path) as f:
        data = json.load(f)

    findings = []
    for f in data:
        findings.append(Finding(
            category=FindingCategory(f["category"]),
            severity=Severity(f["severity"]),
            confidence=f["confidence"],
            file_path=f["file_path"],
            id=f.get("id", ""),
            line_number=f.get("line_number"),
            description=f.get("description", ""),
            recommendation=f.get("recommendation", ""),
        ))
    return findings


if __name__ == "__main__":
    findings = load_findings_from_report()
    print_findings_summary(findings)
    print_top_findings(findings)
