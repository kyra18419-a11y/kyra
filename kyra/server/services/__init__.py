"""Business logic services."""

from kyra.server.services.llm_service import LLMService, get_llm_service
from kyra.server.services.task_executor import TaskExecutor, get_task_executor
from kyra.server.services.agent_runner import AgentRunner
from kyra.server.services.task_decomposer import TaskDecomposer, get_decomposer, init_decomposer
from kyra.server.services.mcp_service import (
    MCPService, 
    get_mcp_service, 
    init_mcp_service, 
    shutdown_mcp_service
)

# Global service instances
_llm_service: LLMService = None
_task_executor: TaskExecutor = None


async def init_services():
    """Initialize all services."""
    global _llm_service, _task_executor
    
    _llm_service = LLMService()
    _task_executor = TaskExecutor(_llm_service)
    
    # Initialize decomposer
    init_decomposer(_llm_service)
    
    # Register executor with task API
    from kyra.server.api.tasks import set_task_executor
    set_task_executor(_task_executor)
    
    # Seed default tools
    await _seed_default_tools()
    
    # Initialize MCP service and auto-connect to enabled servers
    await init_mcp_service()


async def shutdown_services():
    """Shutdown all services."""
    global _task_executor
    if _task_executor:
        _task_executor.shutdown()
    
    # Shutdown MCP service
    await shutdown_mcp_service()


async def _seed_default_tools():
    """Seed default built-in tools."""
    from kyra.server.database import AsyncSessionLocal
    from kyra.server.models import Tool, ToolCategory
    from sqlalchemy import select
    
    default_tools = [
        {
            "name": "read_file",
            "display_name": "Read File",
            "description": "Read contents of a file from the workspace",
            "category": ToolCategory.FILE,
            "is_builtin": True,
            "parameters_schema": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "File path relative to workspace"}
                },
                "required": ["path"]
            }
        },
        {
            "name": "write_file",
            "display_name": "Write File",
            "description": "Write content to a file in the workspace",
            "category": ToolCategory.FILE,
            "is_builtin": True,
            "parameters_schema": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "File path relative to workspace"},
                    "content": {"type": "string", "description": "Content to write"},
                    "append": {"type": "boolean", "description": "Append to file instead of overwriting"}
                },
                "required": ["path", "content"]
            }
        },
        {
            "name": "list_directory",
            "display_name": "List Directory",
            "description": "List files and directories in a path",
            "category": ToolCategory.FILE,
            "is_builtin": True,
            "parameters_schema": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "Directory path (default: workspace root)"}
                },
                "required": []
            }
        },
        {
            "name": "delete_file",
            "display_name": "Delete File",
            "description": "Delete a file from the workspace",
            "category": ToolCategory.FILE,
            "is_builtin": True,
            "parameters_schema": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "Path to the file to delete"}
                },
                "required": ["path"]
            }
        },
        {
            "name": "create_directory",
            "display_name": "Create Directory",
            "description": "Create a new directory (including parent directories)",
            "category": ToolCategory.FILE,
            "is_builtin": True,
            "parameters_schema": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "Path for the new directory"}
                },
                "required": ["path"]
            }
        },
        {
            "name": "delete_directory",
            "display_name": "Delete Directory",
            "description": "Delete a directory from the workspace",
            "category": ToolCategory.FILE,
            "is_builtin": True,
            "parameters_schema": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "Path to the directory to delete"},
                    "recursive": {"type": "boolean", "description": "Delete recursively including contents"}
                },
                "required": ["path"]
            }
        },
        {
            "name": "move_file",
            "display_name": "Move/Rename File",
            "description": "Move or rename a file in the workspace",
            "category": ToolCategory.FILE,
            "is_builtin": True,
            "parameters_schema": {
                "type": "object",
                "properties": {
                    "src": {"type": "string", "description": "Source file path"},
                    "dest": {"type": "string", "description": "Destination file path"}
                },
                "required": ["src", "dest"]
            }
        },
        {
            "name": "copy_file",
            "display_name": "Copy File",
            "description": "Copy a file to a new location in the workspace",
            "category": ToolCategory.FILE,
            "is_builtin": True,
            "parameters_schema": {
                "type": "object",
                "properties": {
                    "src": {"type": "string", "description": "Source file path"},
                    "dest": {"type": "string", "description": "Destination file path"}
                },
                "required": ["src", "dest"]
            }
        },
        {
            "name": "file_exists",
            "display_name": "Check File Exists",
            "description": "Check if a file or directory exists in the workspace",
            "category": ToolCategory.FILE,
            "is_builtin": True,
            "parameters_schema": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "Path to check"}
                },
                "required": ["path"]
            }
        }
    ]
    
    async with AsyncSessionLocal() as session:
        for tool_data in default_tools:
            # Check if tool already exists
            query = select(Tool).where(Tool.name == tool_data["name"])
            result = await session.execute(query)
            existing = result.scalar_one_or_none()
            
            if not existing:
                tool = Tool(**tool_data)
                session.add(tool)
        
        await session.commit()


__all__ = [
    "LLMService",
    "get_llm_service",
    "TaskExecutor", 
    "get_task_executor",
    "AgentRunner",
    "TaskDecomposer",
    "get_decomposer",
    "init_decomposer",
    "MCPService",
    "get_mcp_service",
    "init_mcp_service",
    "shutdown_mcp_service",
    "init_services",
    "shutdown_services",
]


