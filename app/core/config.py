"""Configuration settings for Nexus AI Assistant."""

import os

# Set Ollama-compatible env vars at the very top, before any imports that may read them.
os.environ.setdefault("OPENAI_API_BASE", "http://localhost:11434/v1")
os.environ.setdefault("OPENAI_MODEL_NAME", "llama3.1:8b-instruct-q4_K_M")
os.environ.setdefault("OPENAI_API_KEY", "ollama")   # required, can be dummy

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings."""

    app_name: str = "Nexus AI Assistant"
    debug: bool = False
    redis_url: str = "redis://localhost:6379"
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.1:8b-instruct-q4_K_M"
    ollama_timeout: float = 120.0
    ollama_max_tokens: int = 4096
    ollama_temperature: float = 0.7
    openai_api_key: str = os.getenv("OPENAI_API_KEY", "ollama")

    # Memory storage settings
    redis_memory_prefix: str = "nexus:memory:"
    redis_conversation_ttl: int = 86400 * 30  # 30 days in seconds
    redis_user_preferences_ttl: int = 86400 * 365  # 1 year in seconds
    enable_vector_search: bool = False
    vector_store_path: str = "./vector_store"
    # Basic vector store settings (for future expansion)
    vector_embedding_model: str = "all-MiniLM-L6-v2"
    vector_search_top_k: int = 5

    # TTS settings
    tts_model_path: str = ""
    tts_voice: str = ""
    tts_speed: float = 1.0
    tts_output_format: str = "wav"

    class Config:
        env_file = ".env"


settings = Settings()