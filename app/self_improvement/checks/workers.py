"""Duplicate worker checks."""

from pathlib import Path
from typing import List

from app.self_improvement.models import (
    Finding, Severity, FindingCategory
)
from app.self_improvement.checks import _safe_read, _get_worker_fingerprint


def _check_duplicate_workers(SOURCE_DIR: Path, findings: List[Finding], stats: dict) -> List[Finding]:
    """Detect workers with similar structure using function/class fingerprinting."""
    PROJECT_ROOT = SOURCE_DIR.parent
    workers_dir = SOURCE_DIR / "workers"
    if not workers_dir.exists():
        return findings

    worker_files = list(workers_dir.glob("*_worker.py"))
    worker_fingerprints = {}

    for wf in worker_files:
        content = _safe_read(wf)
        if content is None:
            continue
        worker_fingerprints[wf.name] = _get_worker_fingerprint(content)

    checked = set()
    for wf1 in worker_files:
        for wf2 in worker_files:
            if wf1 == wf2 or (wf1.name, wf2.name) in checked:
                continue
            checked.add((wf1.name, wf2.name))
            checked.add((wf2.name, wf1.name))

            fp1 = worker_fingerprints.get(wf1.name)
            fp2 = worker_fingerprints.get(wf2.name)
            if fp1 is None or fp2 is None:
                continue

            func_overlap = len(set(fp1["functions"]) & set(fp2["functions"]))
            class_overlap = len(set(fp1["classes"]) & set(fp2["classes"]))
            max_funcs = max(len(fp1["functions"]), len(fp2["functions"]), 1)
            max_classes = max(len(fp1["classes"]), len(fp2["classes"]), 1)

            func_similarity = func_overlap / max_funcs
            class_similarity = class_overlap / max_classes

            if func_similarity > 0.7 and class_similarity > 0.7:
                rel_path = wf1.relative_to(PROJECT_ROOT)
                findings.append(Finding(
                    category=FindingCategory.DUPLICATE_WORKER,
                    severity=Severity.MEDIUM,
                    confidence=min(func_similarity, class_similarity),
                    file_path=str(rel_path),
                    description=(
                        f"Workers {wf1.name} and {wf2.name} share {func_overlap}/{max_funcs} functions "
                        f"and {class_overlap}/{max_classes} classes."
                    ),
                    recommendation="Consider consolidating into a BaseWorker class with configurable prompts."
                ))

    return findings
