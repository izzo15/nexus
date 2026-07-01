"""Data models for the self-improvement system."""

from enum import Enum
from dataclasses import dataclass, field
from typing import Optional
import uuid


class Severity(str, Enum):
    """Severity level for a finding."""
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class FindingCategory(str, Enum):
    """Category of improvement finding."""
    EXCEPTION_HANDLING = "exception_handling"
    DUPLICATE_WORKER = "duplicate_worker"
    LARGE_FILE = "large_file"
    MISSING_TESTS = "missing_tests"
    TODO_FIXME = "todo_fixme"
    INTENT_ROUTING = "intent_routing"
    ARCHITECTURE = "architecture"


@dataclass
class Finding:
    """A single improvement finding."""
    category: FindingCategory
    severity: Severity
    confidence: float
    file_path: str
    
    id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    line_number: Optional[int] = None
    description: str = ""
    recommendation: str = ""


# File names that don't need corresponding test files
IGNORE_TEST_REQUIREMENTS = {
    "__init__.py",
    "__pycache__",
    ".pyc",
    "models.py",
    "config.py",
    "schemas.py",
}
