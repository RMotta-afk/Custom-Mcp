# Custom MCP - Task Management Server

A custom Model Context Protocol (MCP) server built with Python that provides task management capabilities. Supports both stdio-based MCP transport (for Claude Code integration) and SSE-based HTTP transport (for web deployment).

## Features

- **Task Management**: Create, list, and update tasks with priority levels and status tracking
- **Dual Deployment Modes**:
  - **MCP Mode**: Integration with Claude Code via stdio transport
  - **SSE Mode**: HTTP server with Server-Sent Events for real-time updates and web clients
- **SQLite Database**: Persistent task storage with proper schema validation
- **Real-time Updates**: SSE broadcasting for connected clients when tasks change
- **Health Checks**: Built-in health endpoint for monitoring

## Project Structure

```
├── server.py          # MCP server definition (tools for task management)
├── main.py            # SSE web server (FastAPI + Starlette)
├── db.py              # SQLite database operations and schema
├── pyproject.toml     # Project configuration and dependencies
├── .mcp.json          # MCP server configuration for Claude Code
├── Procfile           # Deployment configuration for Railway/Fly.io
└── tasks.db           # SQLite database (created on first run)
```

## Installation

### Prerequisites
- Python 3.10+
- [uv](https://github.com/astral-sh/uv) (recommended) or pip

### Setup

1. Clone the repository:
```bash
git clone <repo-url>
cd Custom-Mcp
```

2. Install dependencies:
```bash
uv sync
```

## Running the Server

### Option 1: MCP Mode (for Claude Code)

Run the MCP server with stdio transport:

```bash
uv run server.py
```

This starts the server in MCP mode, suitable for integration with Claude Code via `.mcp.json`.

**Available Tools:**
- `create_task(title, priority, description)` - Create a new task
- `list_tasks(status, priority)` - List tasks with optional filtering
- `update_task(id, status)` - Update a task's status

### Option 2: SSE Web Server Mode (for HTTP clients)

Run the web server:

```bash
uv run main.py
```

The server starts on `http://localhost:8000`

**Available Endpoints:**

#### Health Check
```bash
GET /health
```
Returns: `{"status": "ok"}`

#### SSE Stream
```bash
GET /sse
```
Establishes a Server-Sent Events connection. Clients can receive real-time updates when tasks are modified.

#### Create Task
```bash
POST /messages/
Content-Type: application/json

{
  "type": "create_task",
  "data": {
    "title": "My Task",
    "priority": "high",
    "description": "Task description (optional)"
  }
}
```

#### List Tasks
```bash
POST /messages/
Content-Type: application/json

{
  "type": "list_tasks",
  "data": {
    "status": "todo",        # optional: "todo", "in_progress", "done"
    "priority": "high"       # optional: "low", "medium", "high", "critical"
  }
}
```

#### Update Task
```bash
POST /messages/
Content-Type: application/json

{
  "type": "update_task",
  "data": {
    "id": 1,
    "status": "in_progress"  # "todo", "in_progress", or "done"
  }
}
```

## Database

### Schema

Tasks are stored in SQLite with the following structure:

| Column | Type | Details |
|--------|------|---------|
| id | INTEGER | Primary key, auto-increment |
| title | TEXT | Task title (required) |
| description | TEXT | Optional detailed description |
| priority | TEXT | One of: `low`, `medium`, `high`, `critical` |
| status | TEXT | One of: `todo`, `in_progress`, `done` |
| created_at | TEXT | ISO timestamp (UTC) |
| updated_at | TEXT | ISO timestamp (UTC) |

### Database Location

- Default: `./tasks.db` (in project root)
- Automatically created on first run via `init_db()`

## Architecture

### MCP Mode (`server.py`)
- Uses `FastMCP` framework from the `mcp` SDK
- Exposes tools callable by Claude Code
- Runs on stdio transport for Claude Code integration

### SSE Mode (`main.py`)
- Built with FastAPI and Starlette
- Provides HTTP REST-like interface
- Supports Server-Sent Events for real-time broadcasting
- Integrates with the same database and task functions from `server.py`
- Maintains connection pool for SSE clients

## Deployment

### Fly.io
```bash
flyctl launch
flyctl deploy
```

### Railway
1. Connect your GitHub repo to Railway
2. Railway auto-detects `Procfile` and deploys

### Local Development
```bash
uv run main.py
# Server runs on http://localhost:8000
```

## Development Notes

- **Never use `print()` in server code** — it corrupts the JSON-RPC stdio transport. Use `logging` instead.
- Tool input schemas are auto-generated from Python type hints and Pydantic Field metadata.
- SSE connections are broadcast asynchronously to avoid blocking task operations.

## Adding New Tools/Features

1. Add tool function in `server.py` with `@mcp.tool()` decorator
2. Add corresponding message handler in `main.py` for SSE support
3. Update database functions in `db.py` if needed
4. Test with both modes (MCP and SSE)