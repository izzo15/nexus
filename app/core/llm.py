"""LLM integration module with Ollama support."""

import logging
from typing import Optional, List, Dict, Any

from app.models.task import IntentType
from app.core.config import settings

logger = logging.getLogger(__name__)

# Safe import for memory manager
try:
    from app.core.memory import get_memory_manager
except ImportError:
    get_memory_manager = None


class LLMClient:
    """LLM client for intent classification and response generation using Ollama."""

    def __init__(
        self,
        base_url: Optional[str] = None,
        model: Optional[str] = None,
        timeout: Optional[float] = None,
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
    ):
        self.base_url = base_url or settings.ollama_base_url
        self.model = model or settings.ollama_model
        self.timeout = timeout or settings.ollama_timeout
        self.max_tokens = max_tokens or settings.ollama_max_tokens
        self.temperature = temperature or settings.ollama_temperature
        self._client = None

    def _get_client(self):
        """Get or create the Ollama client."""
        if self._client is None:
            try:
                import ollama
                self._client = ollama.Client(
                    host=self.base_url,
                    timeout=self.timeout,
                )
                logger.info(f"Ollama client initialized with base_url={self.base_url}")
            except ImportError:
                logger.error("Ollama package not installed. Install with: pip install ollama")
                raise
            except (ValueError, ConnectionError, TimeoutError) as e:
                logger.error(f"Failed to initialize Ollama client: {e}")
                raise
        return self._client

    def classify_intent(self, user_input: str) -> IntentType:
        """Classify intent using LLM with fallback to rule-based routing."""
        try:
            client = self._get_client()
            system_prompt = """You are an intent classifier for a multi-agent AI assistant.
Analyze the user input and classify it into one of these categories:
- chat: General conversation, questions, greetings
- web_search: Searching for current information or news
- coding_agent: Code generation, debugging, or programming tasks
- automation_agent: Task automation, file operations, system control
- memory_system: Storing or retrieving memories
- voice_response: Voice-related requests

Respond with only the intent type string."""

            response = client.chat(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_input},
                ],
                options={"temperature": 0.1, "max_tokens": 50},
            )
            intent_str = response["message"]["content"].strip().lower()
            intent_map = {
                "chat": IntentType.CHAT,
                "web_search": IntentType.WEB_SEARCH,
                "coding_agent": IntentType.CODING_AGENT,
                "automation_agent": IntentType.AUTOMATION_AGENT,
                "memory_system": IntentType.MEMORY_SYSTEM,
                "voice_response": IntentType.VOICE_RESPONSE,
            }
            return intent_map.get(intent_str, IntentType.CHAT)
        except (ValueError, ConnectionError, TimeoutError) as e:
            logger.warning(f"LLM intent classification failed, falling back to rule-based: {e}")
            from app.core.router import parse_intents
            intents = parse_intents(user_input)
            if intents:
                intent_name = intents[0][0]
                intent_map = {
                    "coding": IntentType.CODING_AGENT,
                    "research": IntentType.WEB_SEARCH,
                    "automation": IntentType.AUTOMATION_AGENT,
                    "chat": IntentType.CHAT,
                }
                return intent_map.get(intent_name, IntentType.CHAT)
            return IntentType.CHAT

    def generate_response(
        self,
        prompt: str,
        intent: Optional[IntentType] = None,
        history: Optional[List[Dict[str, str]]] = None,
        conversation_id: Optional[str] = None,
        user_id: str = "default",
    ) -> str:
        """Generate a response using Ollama LLM with optional conversation history from memory."""
        try:
            client = self._get_client()

            # If conversation_id is provided, get conversation history from memory
            if conversation_id and history is None and get_memory_manager:
                try:
                    memory_manager = get_memory_manager()
                    if memory_manager:
                        history = memory_manager.get_history(conversation_id)
                except (ValueError, ConnectionError, TimeoutError) as e:
                    logger.warning(f"Failed to get memory history: {e}")
                    history = []

            messages = history or []
            if not any(m.get("role") == "user" and m.get("content") == prompt for m in messages):
                messages.append({"role": "user", "content": prompt})

            if intent == IntentType.CODING_AGENT:
                system_prompt = "You are a helpful coding assistant. Provide clear, well-commented code solutions."
            elif intent == IntentType.AUTOMATION_AGENT:
                system_prompt = "You are an automation agent. Help users automate tasks efficiently."
            else:
                system_prompt = "You are a helpful AI assistant. Provide concise, accurate responses."

            response = client.chat(
                model=self.model,
                messages=[{"role": "system", "content": system_prompt}] + messages,
                options={"temperature": self.temperature, "max_tokens": self.max_tokens},
            )
            return response["message"]["content"]
        except (ValueError, ConnectionError, TimeoutError) as e:
            logger.error(f"Failed to generate response: {e}")
            raise

    async def generate_response_async(
        self,
        prompt: str,
        intent: Optional[IntentType] = None,
        history: Optional[List[Dict[str, str]]] = None,
        conversation_id: Optional[str] = None,
        user_id: str = "default",
    ) -> str:
        """Generate a response asynchronously."""
        return self.generate_response(prompt, intent, history, conversation_id, user_id)

    def list_models(self) -> List[str]:
        """List available Ollama models."""
        try:
            client = self._get_client()
            models = client.list()
            return [m["model"] for m in models.get("models", [])]
        except (ValueError, ConnectionError, TimeoutError) as e:
            logger.error(f"Failed to list models: {e}")
            return []


def get_llm_client() -> LLMClient:
    """Get a configured LLM client instance."""
    return LLMClient()


async def ask_llm(prompt: str) -> str:
    """Simple async LLM call."""
    client = get_llm_client()
    return await client.generate_response_async(prompt)
