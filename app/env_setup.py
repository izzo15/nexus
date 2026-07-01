import os
os.environ.setdefault("OPENAI_API_BASE", "http://localhost:11434/v1")
os.environ.setdefault("OPENAI_MODEL_NAME", "llama3.1:8b-instruct-q4_K_M")
os.environ.setdefault("OPENAI_API_KEY", "ollama")   # required, can be dummy
