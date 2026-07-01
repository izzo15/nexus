"""Example usage of the LLM client with Ollama."""

import sys
sys.path.insert(0, ".")

from app.core.llm import LLMClient, get_llm_client
from app.models.task import IntentType


def main():
    client = get_llm_client()

    print("Available Ollama models:")
    models = client.list_models()
    for m in models:
        print(f"  - {m}")
    print()

    user_input = "Write a Python function to calculate the Fibonacci sequence"
    print(f"Classifying intent for: '{user_input}'")
    intent = client.classify_intent(user_input)
    print(f"Detected intent: {intent.value}\n")

    prompt = "What is the capital of France?"
    print(f"Generating response for: '{prompt}'")
    response = client.generate_response(prompt)
    print(f"Response: {response}\n")

    chat_history = [
        {"role": "user", "content": "Hello, who are you?"},
        {"role": "assistant", "content": "I'm Nexus, an AI assistant built with Ollama."},
        {"role": "user", "content": "Tell me about Python programming."},
    ]
    print("Chat with history:")
    chat_response = client.generate_chat(chat_history)
    print(f"Response: {chat_response}")


if __name__ == "__main__":
    main()