import sys
sys.stdout.reconfigure(encoding='utf-8')

from rq.job import Job
from redis import Redis
from rq import Queue
from rq.registry import FinishedJobRegistry, FailedJobRegistry, StartedJobRegistry
from app.core.config import settings

redis_conn = Redis.from_url(settings.redis_url)

# Check all Redis job keys
import redis
r = redis.from_url(settings.redis_url)

# Get all job keys
for k in r.scan_iter('rq:job:*', count=100):
    job_id_bytes = k.replace(b'rq:job:', b'')
    job_id = job_id_bytes.decode('utf-8', errors='replace')
    print(f'Found job ID: {job_id}')