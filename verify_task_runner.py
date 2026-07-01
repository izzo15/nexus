import app.workers.task_runner as tr
import os
print(f'OPENAI_API_BASE: {os.environ.get("OPENAI_API_BASE")}')
print(f'OPENAI_MODEL_NAME: {os.environ.get("OPENAI_MODEL_NAME")}')

import inspect
src = inspect.getsource(tr.process_job)
print(f'Exception handling: {"Exception as e" in src}')

from app.memory.knowledge_store import knowledge
print(f'Knowledge store: {knowledge.__class__.__name__}')
