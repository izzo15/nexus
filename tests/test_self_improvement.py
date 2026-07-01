import sys, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

def test_finding_creation():
    from app.self_improvement.models import Finding, Severity, FindingCategory
    f = Finding(category=FindingCategory.EXCEPTION_HANDLING, severity=Severity.HIGH, confidence=0.99, file_path='test.py')
    assert len(f.id) == 8
    assert f.severity == Severity.HIGH

def test_severity_values():
    from app.self_improvement.models import Severity
    assert Severity.CRITICAL.value == 'critical'

def test_analyzer_import():
    from app.self_improvement.analyzer import CodeAnalyzer
    a = CodeAnalyzer()
    assert hasattr(a, 'analyze')

def test_analyzer_produces_findings():
    from app.self_improvement.analyzer import CodeAnalyzer
    findings = CodeAnalyzer().analyze()
    assert isinstance(findings, list)
    assert len(findings) > 0
