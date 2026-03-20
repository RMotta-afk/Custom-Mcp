from enum import Enum
from typing import Annotated

from pydantic import Field

from mcp.server.fastmcp import FastMCP

import db

mcp = FastMCP("custom-mcp")


class Priority(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class Status(str, Enum):
    TODO = "todo"
    IN_PROGRESS = "in_progress"
    DONE = "done"


@mcp.tool()
def create_task(
    title: Annotated[str, Field(description="Title of the task")],
    priority: Annotated[Priority, Field(description="Priority level of the task")],
    description: Annotated[
        str | None, Field(description="Optional detailed description of the task")
    ] = None,
) -> dict:
    """Create a new task with a title, priority, and optional description. Use this when the user wants to add a new item to their task list."""
    return db.create_task(title, description, priority.value)


@mcp.tool()
def list_tasks(
    status: Annotated[
        Status | None, Field(description="Filter tasks by status")
    ] = None,
    priority: Annotated[
        Priority | None, Field(description="Filter tasks by priority level")
    ] = None,
) -> list[dict]:
    """List all tasks, optionally filtered by status and/or priority. Use this to view existing tasks or check what needs to be done."""
    return db.list_tasks(
        status=status.value if status else None,
        priority=priority.value if priority else None,
    )


@mcp.tool()
def update_task(
    id: Annotated[int, Field(description="ID of the task to update")],
    status: Annotated[Status, Field(description="New status to set on the task")],
) -> dict:
    """Update the status of an existing task by its ID. Use this to mark a task as in progress or done."""
    result = db.update_task(id, status.value)
    if result is None:
        return {"error": f"Task with id {id} not found"}
    return result


if __name__ == "__main__":
    db.init_db()
    mcp.run(transport="stdio")
