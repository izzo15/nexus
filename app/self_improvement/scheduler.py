"""Scheduler — lightweight heartbeat that triggers autonomous self-improvement cycles.

Runs independently of the main task queue. Configured to run every hour.
"""

import time
import json
import redis
from pathlib import Path
from datetime import datetime
from app.workers.autonomous_worker import AutonomousWorker
from app.core.config import settings

PROJECT_ROOT = Path(__file__).parent.parent.parent
SCHEDULE_LOG = PROJECT_ROOT / "scheduler_log.jsonl"
STATE_FILE = PROJECT_ROOT / "scheduler_state.json"

# Default interval in seconds (1 hour = 3600)
DEFAULT_INTERVAL = 3600


def _load_state():
    """Load persisted scheduler state to survive restarts."""
    if STATE_FILE.exists():
        try:
            with open(STATE_FILE, "r") as f:
                return json.load(f)
        except (json.JSONDecodeError, OSError):
            pass
    return {"cycle_count": 0, "last_innovation_ts": None}


def _save_state(state: dict):
    """Persist scheduler state to disk."""
    try:
        with open(STATE_FILE, "w") as f:
            json.dump(state, f)
    except OSError:
        pass


def _update_heartbeat():
    """Write heartbeat to Redis for dashboard status check."""
    try:
        r = redis.from_url(settings.redis_url, protocol=2, socket_timeout=5, retry_on_timeout=True)
        r.set("nexus:scheduler:heartbeat", datetime.now().isoformat(), ex=120)
        print("[Heartbeat] OK")
    except Exception as e:
        print(f"[Heartbeat] ERROR: {e}")


def log_schedule(action: str, details: dict = None):
    """Log scheduler activity."""
    entry = {
        "timestamp": datetime.now().isoformat(),
        "action": action,
        "details": details or {},
    }
    with open(SCHEDULE_LOG, "a") as f:
        f.write(json.dumps(entry) + "\n")


def run_autonomous_cycle():
    """Execute one autonomous cycle with retry."""
    print(f"\n[Scheduler] Triggering autonomous cycle at {datetime.now().isoformat()}")
    log_schedule("cycle_triggered")

    retries = 0
    max_retries = 3
    while retries < max_retries:
        try:
            worker = AutonomousWorker()
            results = worker.run_cycle()
            log_schedule("cycle_complete", results)
            return results
        except Exception as e:
            retries += 1
            log_schedule("cycle_failed", {"error": str(e), "retry": retries})
            if retries < max_retries:
                print(f"[Scheduler] Cycle failed (retry {retries}/{max_retries}): {e}")
                time.sleep(30)
            else:
                print(f"[Scheduler] Cycle failed after {max_retries} retries: {e}")
                return None


def run_innovation_cycle():
    """Execute one innovation cycle (research + propose new features)."""
    print(f"\n[Scheduler] Triggering INNOVATION cycle at {datetime.now().isoformat()}")
    log_schedule("innovation_triggered")

    retries = 0
    max_retries = 2
    while retries < max_retries:
        try:
            import asyncio
            from app.workers.innovation_worker import process_task

            task = {
                "title": "Autonomous Innovation Cycle",
                "description": "Research new libraries, identify missing features, and propose improvements for Nexus",
                "worker_type": "innovation_worker",
            }

            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            try:
                result = loop.run_until_complete(process_task(task))
                log_schedule("innovation_complete", {"result": str(result)[:200]})
                return result
            finally:
                loop.close()

        except Exception as e:
            retries += 1
            log_schedule("innovation_failed", {"error": str(e), "retry": retries})
            if retries < max_retries:
                print(f"[Scheduler] Innovation failed (retry {retries}/{max_retries}): {e}")
                time.sleep(60)
            else:
                print(f"[Scheduler] Innovation failed after {max_retries} retries: {e}")
                return None


def run_forever(interval: int = DEFAULT_INTERVAL):
    """Run the scheduler indefinitely."""
    print(f"[Scheduler] Starting autonomous loop (repair: {interval}s, innovation: daily)")
    print(f"[Scheduler] Log: {SCHEDULE_LOG}")
    print(f"[Scheduler] Press Ctrl+C to stop")

    log_schedule("scheduler_started", {"interval": interval, "mode": "repair+innovation"})

    # Heartbeat immediately on start to make dashboard go Live
    _update_heartbeat()

    state = _load_state()
    cycle_count = state.get("cycle_count", 0)
    last_innovation_ts = state.get("last_innovation_ts")
    last_innovation = datetime.fromisoformat(last_innovation_ts) if last_innovation_ts else None

    while True:
        try:
            cycle_count += 1

            # Run repair cycle every hour
            run_autonomous_cycle()

            # Update heartbeat after cycle
            _update_heartbeat()

            # Run innovation cycle once per day (every 24 cycles at 1-hour interval)
            if cycle_count % 24 == 0 and (last_innovation is None or
               (datetime.now() - last_innovation).total_seconds() > 86400):
                run_innovation_cycle()
                last_innovation = datetime.now()

            # Persist state for restart resilience
            _save_state({
                "cycle_count": cycle_count,
                "last_innovation_ts": last_innovation.isoformat() if last_innovation else None,
            })

            time.sleep(interval)

        except KeyboardInterrupt:
            print("\n[Scheduler] Stopped by user")
            log_schedule("scheduler_stopped", {"reason": "keyboard_interrupt"})
            break
        except Exception as e:
            log_schedule("scheduler_error", {"error": str(e)})
            time.sleep(60)  # Wait a minute before retrying


if __name__ == "__main__":
    # Check for custom interval in environment
    import os
    interval = int(os.environ.get("NEXUS_AUTONOMOUS_INTERVAL", DEFAULT_INTERVAL))
    run_forever(interval=interval)