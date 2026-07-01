# Nexus Dashboard

A real-time observability dashboard for the Nexus AI Assistant.

## Features

- **Chat Panel**: Send messages to Nexus and see responses
- **Task List**: Monitor the status of all tasks (coding, research, automation, etc.)
- **Event Feed**: See the real-time event stream from the Nexus event bus
- **Router Inspection**: Test what the router would do with a given input without executing it

## Architecture

The dashboard connects to the Nexus backend via:
- WebSocket (`ws://localhost:8000/api/v1/ws/stream`) for real-time events
- REST API (`http://localhost:8000/api/v1/inspect`) for router inspection
- REST API (`http://localhost:8000/api/v1/chat`) for chat messages (via WebSocket)

## Setup

1. Make sure the Nexus backend is running:
   ```bash
   cd /path/to/nexus/backend
   uvicorn app.main:app --reload
   ```

2. Install dashboard dependencies:
   ```bash
   cd nexus-dashboard
   npm install
   ```

3. Start the dashboard:
   ```bash
   npm run dev
   ```

4. Open your browser to `http://localhost:3000`

## Event Types

The dashboard displays these event types from the Nexus event bus:

- `request_received` - When a user sends a message
- `route_matched` - When the router identifies an intent
- `fallback_to_llm` - When no intent matches and it falls back to LLM
- `task_queued` - When a task is added to the queue
- `task_started` - When a worker begins processing a task
- `task_progress` - When a task reports progress (planning, generating, writing, etc.)
- `task_completed` - When a task finishes successfully
- `task_failed` - When a task fails with an error

## Components

### ChatPanel
Send messages to Nexus and see the conversation history. Messages are sent via WebSocket to the backend.

### TaskList
Shows all tasks with their current status and progress. Tasks are identified by:
- `task_queued` - Task added to queue
- `task_started` - Worker begins processing
- `task_progress` - Progress updates (0-100%)
- `task_completed` or `task_failed` - Task finished

### EventFeed
Raw event stream from the Nexus event bus. Can be filtered by event type.

### RouterInspection
Test what the router would do with a given input without actually executing it. Calls the `/api/v1/inspect` endpoint.

## Development

Built with:
- React 18
- Vite
- JavaScript ES6+

## Notes

- The dashboard is designed to be a pure event renderer - it maintains no local state for tasks or events beyond what's received from the WebSocket stream.
- All state is derived from the event stream, making it a true observability tool.
- Connection status is displayed in each component to show WebSocket connectivity.