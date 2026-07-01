"""Intent routing checks."""

from pathlib import Path
from typing import List

from app.self_improvement.models import (
    Finding, Severity, FindingCategory
)
from app.self_improvement.checks import _safe_read


def _check_intent_routing(SOURCE_DIR: Path, findings: List[Finding], stats: dict) -> List[Finding]:
    """Check for intent routing patterns."""
    router_path = SOURCE_DIR / "core" / "router.py"
    if not router_path.exists():
        return findings

    content = _safe_read(router_path)
    if content is None:
        return findings

    route_count = content.count('"coding"') + content.count('"research"') + content.count('"automation"')

    if route_count < 3:
        findings.append(Finding(
            category=FindingCategory.INTENT_ROUTING,
            severity=Severity.MEDIUM,
            confidence=0.7,
            file_path="app/core/router.py",
            description=f"Only {route_count} route handlers found. May miss many input types.",
            recommendation="Add more intent patterns or upgrade to LLM-based classification with regex fallback."
        ))

    return findings
