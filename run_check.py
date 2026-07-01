import inspect
from app.workers.chat_worker import process_task
sig = inspect.signature(process_task)
print(f'process_task signature: {sig}')

import os
print(f'OPENAI_MODEL_NAME: {os.environ.get("OPENAI_MODEL_NAME")}')

src = inspect.getsource(process_chat)
print(f'memory_manager in scope: {"memory_manager = get_memory_manager" in src}')
