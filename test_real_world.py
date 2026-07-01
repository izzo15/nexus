#!/usr/bin/env python3
"""Real-world test harness for Nexus.

Runs a suite of tasks against the running system, measures success/failure,
latency, and quality, and produces a report with improvement suggestions.
"""

import json
import time
import subprocess
import sys
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, List

import requests

# ----------------------------------------------------------------------
# Configuration
# ----------------------------------------------------------------------
API_BASE = "http://127.0.0.1:8000"
RESULTS_FILE = "real_world_test_report.json"
WORKSPACE = Path("workspace")

# ----------------------------------------------------------------------
# 1. Test Chat Endpoint
# ----------------------------------------------------------------------
def test_chat(messages: List[str], use_llm: bool = True) -> Dict[str, Any]:
    """Send messages to /chat endpoint, measure response."""
    results = []
    for msg in messages:
        start = time.time()
        try:
            resp = requests.post(
                f"{API_BASE}/v1/chat/",
                params={"message": msg, "use_llm": str(use_llm).lower()},
                timeout=60,
            )
            elapsed = time.time() - start
            if resp.status_code in (200, 201):
                data = resp.json()
                results.append({
                    "message": msg,
                    "intent": data.get("intent"),
                    "llm_response": data.get("llm_response"),
                    "elapsed": elapsed,
                    "success": True,
                })
            else:
                results.append({"message": msg, "error": f"HTTP {resp.status_code}", "success": False})
        except Exception as e:
            results.append({"message": msg, "error": str(e), "success": False})
    return {"test": "chat", "results": results}

# ----------------------------------------------------------------------
# 2. Test Task Queue
# ----------------------------------------------------------------------
def queue_task(title: str, description: str, worker_type: str) -> Dict[str, Any]:
    """Queue a task and wait for completion (polling)."""
    # Create task
    resp = requests.post(
        f"{API_BASE}/v1/tasks/",
        json={"title": title, "description": description, "worker_type": worker_type},
        timeout=30,
    )
    if resp.status_code != 201:
        return {"success": False, "error": f"Task creation failed: {resp.status_code}"}
    task = resp.json()
    task_id = task["id"]

    # Poll until completed or failed
    start = time.time()
    status = "pending"
    result = None
    while time.time() - start < 300:  # 5 min timeout
        time.sleep(5)  # check every 5 seconds
        try:
            status_resp = requests.get(f"{API_BASE}/v1/tasks/{task_id}", timeout=10)
            if status_resp.status_code == 200:
                task_data = status_resp.json()
                status = task_data.get("status")
                result = task_data.get("result")
                if status in ("completed", "failed"):
                    break
            elif status_resp.status_code == 404:
                # Task not found yet, continue polling
                pass
        except Exception:
            # Connection error or timeout, continue polling
            pass
    elapsed = time.time() - start
    return {
        "success": status == "completed",
        "task_id": task_id,
        "title": title,
        "worker_type": worker_type,
        "status": status,
        "result": result,
        "elapsed": elapsed,
    }

# ----------------------------------------------------------------------
# 3. Test Task Output Quality (custom validators)
# ----------------------------------------------------------------------
def validate_coding_output(task_result: Dict) -> bool:
    """Check that a coding task produced a file with expected content."""
    # For the Fibonacci task, expect result.json in workspace/coding/<task_id>/
    # that contains the Fibonacci implementation.
    if not task_result.get("success"):
        return False
    # First check crew_result from task result
    crew_result = task_result.get("crew_result") or task_result.get("result", {})
    if isinstance(crew_result, dict):
        crew_result = crew_result.get("crew_result", crew_result.get("result", ""))
    if crew_result and ("fib" in str(crew_result).lower() or "fibonacci" in str(crew_result).lower()):
        return True
    workspace_path = Path("workspace") / "coding" / task_result["task_id"]
    result_file = workspace_path / "result.json"
    if not result_file.exists():
        return False
    try:
        with open(result_file) as f:
            result_data = json.load(f)
    except (json.JSONDecodeError, IOError):
        return False
    crew_result = result_data.get("crew_result", result_data.get("result", ""))
    content = str(crew_result).lower()
    return "fib" in content or "fibonacci" in content

def validate_research_output(task_result: Dict) -> bool:
    """Check that research task returned non-empty text."""
    if not task_result.get("success"):
        return False
    crew_result = task_result.get("crew_result", task_result.get("result", ""))
    if isinstance(crew_result, dict):
        crew_result = crew_result.get("crew_result", crew_result.get("result", ""))
    return len(str(crew_result)) > 100  # at least some content

def validate_automation_output(task_result: Dict) -> bool:
    """Check that automation task produced a script or output."""
    if not task_result.get("success"):
        return False
    crew_result = task_result.get("crew_result", task_result.get("result", ""))
    if isinstance(crew_result, dict):
        crew_result = crew_result.get("crew_result", crew_result.get("result", ""))
    result_text = str(crew_result).lower()
    if "script" in result_text or "automated" in result_text or "bash" in result_text:
        return True
    workspace_path = Path("workspace") / "automation" / task_result["task_id"]
    if workspace_path.exists():
        return True
    return False

# ----------------------------------------------------------------------
# 4. Test Scheduler & Health Score
# ----------------------------------------------------------------------
def get_scheduler_status() -> Dict:
    """Fetch dashboard summary to get health score and scheduler status."""
    try:
        resp = requests.get(f"{API_BASE}/v1/dashboard/summary", timeout=10)
        if resp.status_code == 200:
            return resp.json()
    except Exception:
        pass
    return {}

def trigger_autonomous_cycle() -> bool:
    """Manually trigger a scheduler cycle (if run_autonomous_cycle is callable)."""
    # This is optional – we can observe existing cycles instead
    try:
        subprocess.run(
            [sys.executable, "-c", "from app.self_improvement.scheduler import run_autonomous_cycle; run_autonomous_cycle()"],
            cwd=Path(__file__).parent,
            timeout=180,
            capture_output=True,
        )
        return True
    except Exception:
        return False

# ----------------------------------------------------------------------
# 5. Main Test Runner
# ----------------------------------------------------------------------
def main():
    print("🔍 Nexus Real-World Test Suite")
    print("=" * 60)

    # Health check
    try:
        resp = requests.get(f"{API_BASE}/health", timeout=5)
        if resp.status_code != 200:
            print("❌ Backend not healthy. Start services first.")
            sys.exit(1)
        print("✅ Backend reachable")
    except Exception:
        print("❌ Backend not running. Start uvicorn first.")
        sys.exit(1)

    report = {
        "timestamp": datetime.now().isoformat(),
        "tests": {},
        "recommendations": [],
    }

    # ---- Chat tests ----
    print("\n📞 Testing chat endpoint...")
    chat_messages = [
        "Hello, who are you?",
        "Write a one-line Python function to add two numbers",
        "What is the capital of France?",
        "Explain the concept of recursion in two sentences",
    ]
    chat_result = test_chat(chat_messages, use_llm=True)
    report["tests"]["chat"] = chat_result

    # ---- Task tests ----
    print("\n📋 Testing task queue...")

    # Coding task (Fibonacci)
    fib_task = queue_task(
        title="Fibonacci function",
        description="Write a Python function that returns the nth Fibonacci number",
        worker_type="coding_worker",
    )
    report["tests"]["fibonacci"] = fib_task

    # Research task
    research_task = queue_task(
        title="Python basics",
        description="What are the main uses of Python in 2026?",
        worker_type="research_worker",
    )
    report["tests"]["research"] = research_task

    # Automation task
    auto_task = queue_task(
        title="Log cleanup",
        description="Write a bash script to delete log files older than 7 days",
        worker_type="automation_worker",
    )
    report["tests"]["automation"] = auto_task

    # Validate outputs
    fib_ok = validate_coding_output(fib_task)
    research_ok = validate_research_output(research_task)
    auto_ok = validate_automation_output(auto_task)
    report["validation"] = {
        "fibonacci_correct": fib_ok,
        "research_meaningful": research_ok,
        "automation_sensible": auto_ok,
    }

    # ---- Lite vs Full crew (if possible) ----
    # We'll queue a task with a title that matches lite keywords (e.g., "health check")
    lite_task = queue_task(
        title="health check endpoint",
        description="Create a simple FastAPI health check",
        worker_type="coding_worker",
    )
    report["tests"]["lite_crew_test"] = lite_task
    if lite_task.get("success") and fib_task.get("success"):
        speedup = fib_task["elapsed"] / lite_task["elapsed"] if lite_task["elapsed"] > 0 else 0
        report["lite_vs_full_speedup"] = speedup
        if speedup > 2:
            report["recommendations"].append("Lite crew is working well; add more keywords to increase usage.")
        else:
            report["recommendations"].append("Lite crew not much faster – check if full crew is still used for simple tasks.")

    # ---- Scheduler and health score ----
    print("\n🔄 Checking scheduler and health score...")
    initial_status = get_scheduler_status()
    report["initial_health_score"] = initial_status.get("health_score", None)
    scheduler_info = initial_status.get("scheduler", {})
    report["scheduler_status"] = scheduler_info.get("status", "unknown") if isinstance(scheduler_info, dict) else "unknown"

    # If possible, run an extra autonomous cycle and see if score changes
    # (we'll just wait a bit and re-fetch)
    print("Waiting 30 seconds for possible scheduler activity...")
    time.sleep(30)
    after_status = get_scheduler_status()
    report["final_health_score"] = after_status.get("health_score", None)
    if report["final_health_score"] != report["initial_health_score"]:
        report["recommendations"].append("Health score changed – scheduler is active and repairing.")
    else:
        report["recommendations"].append("Health score stable; may need more innovation cycles or manual refactors.")

    # ---- Recommendations based on test results ----
    if not fib_ok:
        report["recommendations"].append("Coding worker output not validated – check CrewAI prompts and file saving.")
    if not research_ok:
        report["recommendations"].append("Research worker produced insufficient content – consider adjusting agent prompts or model.")
    if not auto_ok:
        report["recommendations"].append("Automation worker did not create expected artifacts – review task runner and sandbox permissions.")
    if report["tests"].get("chat", {}).get("results"):
        slow_chat = any(r.get("elapsed", 0) > 5 for r in report["tests"]["chat"]["results"])
        if slow_chat:
            report["recommendations"].append("Chat endpoint latency >5s – consider switching to a smaller model or optimizing Ollama.")

    # ---- Write report ----
    with open(RESULTS_FILE, "w") as f:
        json.dump(report, f, indent=2, default=str)
    print(f"\n📄 Report written to {RESULTS_FILE}")
    print("\n💡 Recommendations:")
    for rec in report["recommendations"]:
        print(f"  - {rec}")

if __name__ == "__main__":
    main()