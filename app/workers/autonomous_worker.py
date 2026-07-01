"""Autonomous Worker — self-improvement loop that runs without human intervention.

Safety gates:
- Never patches immutable core files
- Max 5 auto-applied patches per cycle
- Verifies all patches in sandbox before applying
- Logs every action for rollback
"""

import json
import os
import time
from pathlib import Path
from datetime import datetime
from typing import List, Dict

from app.self_improvement.analyzer import CodeAnalyzer, generate_report
from app.self_improvement.patcher import generate_patches, save_patches
from app.self_improvement.verifier import verify_patches, apply_patch_manually
from app.memory.knowledge_store import knowledge

PROJECT_ROOT = Path(__file__).parent.parent.parent
AUTONOMOUS_LOG = PROJECT_ROOT / "autonomous_loop.jsonl"
MAX_AUTO_PATCHES = 5

# Files the autonomous worker must never modify
IMMUTABLE_CORE = [
    "app/workers/autonomous_worker.py",
    "app/self_improvement/scheduler.py",
    "app/self_improvement/patcher.py",
    "app/self_improvement/verifier.py",
    "app/self_improvement/analyzer.py",
    "app/workers/shadow_tracer.py",
    "nexus_core/",
    "app/workers/topology_router.py",
    "app/workers/router_config.json",
]


def log_action(action: str, details: Dict = None):
    """Append an action to the autonomous loop log."""
    entry = {
        "timestamp": datetime.now().isoformat(),
        "action": action,
        "details": details or {},
    }
    with open(AUTONOMOUS_LOG, "a") as f:
        f.write(json.dumps(entry) + "\n")


def is_safe_to_patch(file_path: str) -> bool:
    """Check if a file is in the immutable core."""
    normalized_path = file_path.replace("\\", "/")
    for core_path in IMMUTABLE_CORE:
        if normalized_path.startswith(core_path) or core_path in normalized_path:
            return False
    return True


class AutonomousWorker:
    """Director that orchestrates the self-improvement loop."""

    def __init__(self):
        self.trace_file = PROJECT_ROOT / "shadow_traces.jsonl"
        self.cycle_count = 0

    def run_cycle(self) -> Dict:
        """Execute one complete self-improvement cycle."""
        self.cycle_count += 1
        cycle_id = f"cycle_{self.cycle_count}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

        print(f"\n{'='*60}")
        print(f"  AUTONOMOUS CYCLE {self.cycle_count} — {cycle_id}")
        print(f"{'='*60}")

        results = {
            "cycle_id": cycle_id,
            "findings_count": 0,
            "patches_generated": 0,
            "patches_verified": 0,
            "patches_applied": 0,
            "quality_score_before": 0,
            "quality_score_after": 0,
            "errors": [],
        }

        try:
            # Step 1: Analyze the codebase
            print("\n[1/5] Analyzing codebase...")
            log_action("analysis_started", {"cycle_id": cycle_id})

            analyzer = CodeAnalyzer()
            findings = analyzer.analyze()
            results["findings_count"] = len(findings)

            # Get quality score before
            from app.self_improvement.analyzer import _compute_quality_score
            results["quality_score_before"] = _compute_quality_score(findings)

            print(f"  Found {len(findings)} issues (quality: {results['quality_score_before']:.0f}/100)")
            log_action("analysis_complete", {
                "cycle_id": cycle_id,
                "findings": len(findings),
                "quality_score": results["quality_score_before"],
            })

            # Step 2: Filter findings for safe auto-patching (skip already applied patches)
            print("\n[2/5] Generating safe patches...")
            safe_findings = [
                f for f in findings
                if is_safe_to_patch(f.file_path)
                and f.confidence >= 0.8
                and not knowledge.is_patch_applied(f.id)
            ]

            if not safe_findings:
                print("  No safe findings to patch. Cycle complete.")
                log_action("cycle_skipped", {"reason": "no_safe_findings"})
                return results

            patches = generate_patches(safe_findings)
            results["patches_generated"] = len(patches)
            print(f"  Generated {len(patches)} patches")
            log_action("patches_generated", {"count": len(patches)})

# Step 3: Verify patches in sandbox (with retry)
            print("\n[3/5] Verifying patches in sandbox...")
            verified_patches = []
            max_verify_retries = 3
            for patch in patches:
                patch_path = PROJECT_ROOT / "reports" / "patches" / f"auto_{patch['finding_id'][:8]}.patch"
                with open(patch_path, "w") as f:
                    f.write(patch.get("patch_content", ""))

                # Retry verification up to 3 times
                verified = False
                for retry_num in range(max_verify_retries):
                    try:
                        results_list = verify_patches([patch_path])
                        if results_list and results_list[0].status == "passed":
                            verified_patches.append((patch_path, patch))
                            results["patches_verified"] += 1
                            verified = True
                            break
                        else:
                            if retry_num < max_verify_retries - 1:
                                time.sleep(3)
                                print(f"    Retry {retry_num+1}...")
                    except Exception as e:
                        if retry_num < max_verify_retries - 1:
                            print(f"    Error (retry {retry_num+1}): {e}")
                            time.sleep(3)
                        else:
                            print(f"    Failed after {max_verify_retries} retries: {e}")
                if not verified:
                    # Clean up failed patch file
                    if patch_path.exists():
                        patch_path.unlink()

            print(f"  {results['patches_verified']}/{len(patches)} patches passed verification")
            log_action("verification_complete", {
                "verified": results["patches_verified"],
                "total": len(patches),
            })

            # Step 4: Apply verified patches (up to MAX_AUTO_PATCHES)
            print(f"\n[4/5] Applying patches (max {MAX_AUTO_PATCHES})...")
            applied = 0
            for patch_path, patch in verified_patches[:MAX_AUTO_PATCHES]:
                if apply_patch_manually(patch_path, PROJECT_ROOT):
                    applied += 1
                    # Record in knowledge store
                    knowledge.mark_patch_applied(patch["finding_id"], patch.get("file_path", ""))
                    log_action("patch_applied", {
                        "finding_id": patch["finding_id"],
                        "category": patch.get("category"),
                        "file": patch.get("file_path"),
                    })
                    print(f"  Applied: {patch.get('file_path', 'unknown')}")
                # Clean up temp patch file
                if patch_path.exists():
                    patch_path.unlink()

            results["patches_applied"] = applied
            print(f"  Applied {applied} patches")

            # Step 5: Re-analyze and measure improvement
            print("\n[5/5] Measuring improvement...")
            findings_after = analyzer.analyze()
            results["quality_score_after"] = _compute_quality_score(findings_after)

            delta = results["quality_score_after"] - results["quality_score_before"]
            print(f"  Quality: {results['quality_score_before']:.0f} → {results['quality_score_after']:.0f} ({delta:+.0f})")

            # Record in knowledge store
            knowledge.record_quality(results["quality_score_after"], results["findings_count"])
            if applied > 0:
                knowledge.store_lesson("repair", f"Fixed {applied} issues", True)

            log_action("cycle_complete", {
                "cycle_id": cycle_id,
                "quality_delta": delta,
                "patches_applied": applied,
            })

        except Exception as e:
            results["errors"].append(str(e))
            log_action("cycle_error", {"error": str(e)})
            print(f"  Error: {e}")

        return results


if __name__ == "__main__":
    worker = AutonomousWorker()
    results = worker.run_cycle()
    print(f"\nCycle results: {json.dumps(results, indent=2, default=str)}")