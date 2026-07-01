import json
with open('shadow_traces.jsonl') as f:
    traces = [json.loads(line) for line in f]
print(f'Total traces: {len(traces)}')
for t in traces:
    print(f'  {t["trace_id"]}: {t["worker_type"]} | {t["task_title"]} | {t["num_events"]} events | {t["elapsed_seconds"]}s')
