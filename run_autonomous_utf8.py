import sys, os
sys.stdout.reconfigure(encoding='utf-8')
sys.stderr.reconfigure(encoding='utf-8')
os.environ['PYTHONIOENCODING'] = 'utf-8'
from app.workers.autonomous_worker import AutonomousWorker, worker = AutonomousWorker()
results = worker.run_cycle()
import json
print(chr(10) + 'Cycle results:' + chr(10) + json.dumps(results, indent=2, default=str))