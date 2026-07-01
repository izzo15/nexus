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

## Prerequisites

- **Python 3.10+**
- **Redis** server running locally (or reachable via `REDIS_URL`) — used for the task queue and memory storage
- **Ollama** running locally with a model pulled, e.g.:
  ```bash
  ollama pull llama3.1:8b-instruct-q4_K_M
  ```
- **Node.js 18+** (only needed for the `nexus-dashboard` frontend)

## Installation

1. Clone the repo and create a virtual environment:
   ```bash
   git clone https://github.com/izzo15/nexus.git
   cd nexus
   python -m venv venv
   venv\Scripts\activate      # Windows
   # source venv/bin/activate  # macOS/Linux
   ```
2. Install Python dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Copy the environment template and adjust as needed:
   ```bash
   copy .env.example .env      # Windows
   # cp .env.example .env       # macOS/Linux
   ```
4. Make sure Redis and Ollama are running (see Prerequisites above).

## Usage

Start the API server:

```bash
uvicorn app.main:app --reload
```

Start the background task runner and self-improvement scheduler (each in its own terminal):

```bash
python -m app.workers.task_runner
python -m app.self_improvement.scheduler
```

On Windows, `start_nexus.bat` starts all three (API, task runner, scheduler) together, and `run_forever.py <task_runner|scheduler>` keeps a component auto-restarting.

### Dashboard (optional)

A React-based dashboard lives in `nexus-dashboard/`:

```bash
cd nexus-dashboard
npm install
npm run dev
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
