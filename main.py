import asyncio
import json
import logging
from typing import AsyncGenerator

from fastapi import FastAPI, Request, BackgroundTasks
from sse_starlette.sse import EventSourceResponse
from pydantic import BaseModel

import db
from server import create_task, list_tasks, update_task, Priority, Status

# Configure logging to stderr (not stdout, which would corrupt JSON-RPC)
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Custom MCP SSE Server")

# Store active SSE connections
active_connections: list[asyncio.Queue] = []


class Message(BaseModel):
    type: str
    data: dict


class TaskRequest(BaseModel):
    title: str
    description: str | None = None
    priority: str


class UpdateTaskRequest(BaseModel):
    status: str


async def broadcast_sse(message: str):
    """Broadcast a message to all connected SSE clients."""
    for queue in active_connections:
        try:
            await queue.put(message)
        except Exception as e:
            logger.error(f"Error broadcasting to SSE client: {e}")


@app.on_event("startup")
async def startup():
    """Initialize database on startup."""
    logger.info("Initializing database...")
    db.init_db()
    logger.info("Database initialized")


@app.get("/sse")
async def sse_endpoint(request: Request) -> EventSourceResponse:
    """SSE endpoint for client connections."""
    queue: asyncio.Queue = asyncio.Queue()
    active_connections.append(queue)

    async def event_generator() -> AsyncGenerator[str, None]:
        try:
            # Send connection confirmation
            yield f"data: {json.dumps({'type': 'connected'})}\n\n"

            while True:
                if await request.is_disconnected():
                    break
                try:
                    message = await asyncio.wait_for(queue.get(), timeout=30)
                    yield f"data: {message}\n\n"
                except asyncio.TimeoutError:
                    # Send keepalive
                    yield ": keepalive\n\n"
        finally:
            if queue in active_connections:
                active_connections.remove(queue)
            logger.info("SSE client disconnected")

    return EventSourceResponse(event_generator())


@app.post("/messages/")
async def messages_endpoint(message: Message, background_tasks: BackgroundTasks):
    """Handle incoming messages and process them."""
    logger.info(f"Received message: {message.type}")

    try:
        if message.type == "create_task":
            data = message.data
            task = create_task(
                title=data["title"],
                priority=Priority(data.get("priority", "medium")),
                description=data.get("description"),
            )
            response = {"type": "task_created", "data": task}
            background_tasks.add_task(broadcast_sse, json.dumps(response))
            return {"status": "success", "data": task}

        elif message.type == "list_tasks":
            data = message.data
            tasks = list_tasks(
                status=Status(data["status"]).value if "status" in data else None,
                priority=Priority(data["priority"]).value if "priority" in data else None,
            )
            response = {"type": "tasks_listed", "data": tasks}
            background_tasks.add_task(broadcast_sse, json.dumps(response))
            return {"status": "success", "data": tasks}

        elif message.type == "update_task":
            data = message.data
            task = update_task(
                id=data["id"],
                status=Status(data["status"]),
            )
            if task is None:
                return {"status": "error", "message": f"Task {data['id']} not found"}
            response = {"type": "task_updated", "data": task}
            background_tasks.add_task(broadcast_sse, json.dumps(response))
            return {"status": "success", "data": task}

        else:
            return {"status": "error", "message": f"Unknown message type: {message.type}"}

    except Exception as e:
        logger.error(f"Error processing message: {e}")
        return {"status": "error", "message": str(e)}


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "ok"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
