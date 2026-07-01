# Nexus AI Assistant

A modular AI assistant platform built with FastAPI, featuring multiple workers for different task types.

## Features

- Chat API endpoints for conversational AI
- Multiple worker types: coding, research, automation
- Redis-based task queue with RQ
- Configurable LLM integration
- Memory and personality management
- Automatic API documentation (Swagger UI)
- Static frontend for testing chat, TTS, and task status

## Installation

```bash
pip install -r requirements.txt
```

## Usage

```bash
uvicorn app.main:app --reload
```

## Testing the API and Frontend

Once the application is running, you can:

1. **Access the API documentation**: Open your browser to `http://localhost:8000/docs` to see the automatically generated Swagger UI documentation. This allows you to interact with all API endpoints directly.

2. **Use the static frontend**: Open your browser to `http://localhost:8000/static/index.html` to access a simple testing interface that allows you to:
   - Send chat messages to the Nexus API and view responses
   - Trigger text-to-speech synthesis and play the generated audio
   - See and refresh the task status list

3. **Direct API endpoints**:
   - Chat: `POST /v1/chat/` with JSON body `{ "message": "your message", "use_llm": false }`
   - Text-to-Speech: `POST /v1/tts/synthesize` with form data `text=your text`
   - Tasks: `GET /v1/tasks/` to list tasks, `POST /v1/tasks/` to create a task

## Project Structure

- `app/main.py` - Application entry point
- `app/api/` - API routes and endpoints
- `app/core/` - Core functionality (config, LLM, memory, personality)
- `app/workers/` - Task workers
- `app/utils/` - Utility functions
- `app/models/` - Data models
- `app/static/` - Static files (frontend interface)
