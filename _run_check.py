import inspect
import os
from app.workers.chat_worker import process_task

sig = inspect.signature(process_task)
print("process_task signature:", sig)

print("OPENAI_MODEL_NAME:", os.environ.get("OPENAI_MODEL_NAME"))

src = inspect.getsource(process_task)
print("memory_manager in scope:", "memory_manager = get_memory_manager" in src)
