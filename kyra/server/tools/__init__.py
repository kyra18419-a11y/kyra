"""Built-in tools for agents."""

from typing import Any, Callable, Dict

from kyra.server.tools.file_ops import (
    read_file,
    read_file_lines,
    write_file,
    search_replace_in_file,
    insert_at_line,
    delete_lines,
    list_directory,
    delete_file,
    create_directory,
    delete_directory,
    move_file,
    copy_file,
    file_exists,
    get_file_info,
    get_workspace_dir,
)


# Tool registry
_TOOL_REGISTRY: Dict[str, Dict[str, Any]] = {}


def register_tool(
    name: str,
    display_name: str,
    description: str,
    executor: Callable,
    parameters_schema: Dict[str, Any] = None,
    category: str = "custom"
):
    """Register a tool in the registry."""
    _TOOL_REGISTRY[name] = {
        "name": name,
        "display_name": display_name,
        "description": description,
        "executor": executor,
        "parameters_schema": parameters_schema or {"type": "object", "properties": {}},
        "category": category
    }


def get_tool_registry() -> Dict[str, Dict[str, Any]]:
    """Get the tool registry."""
    return _TOOL_REGISTRY.copy()


def get_tool(name: str) -> Dict[str, Any]:
    """Get a tool by name."""
    return _TOOL_REGISTRY.get(name)


def get_builtin_tools() -> Dict[str, Dict[str, Any]]:
    """Get all built-in tools."""
    return _TOOL_REGISTRY.copy()


# Register built-in tools
# NOTE: Tool order matters! LLMs prefer tools listed earlier.
# File operations and code execution come first as they're most commonly needed.

register_tool(
    name="read_file",
    display_name="Read File",
    description="Read the contents of a file",
    executor=read_file,
    parameters_schema={
        "type": "object",
        "properties": {
            "path": {"type": "string", "description": "Path to the file"}
        },
        "required": ["path"]
    },
    category="file"
)

register_tool(
    name="read_file_lines",
    display_name="Read File Lines",
    description="Read specific lines from a file (partial read)",
    executor=read_file_lines,
    parameters_schema={
        "type": "object",
        "properties": {
            "path": {"type": "string", "description": "Path to the file"},
            "start_line": {"type": "integer", "description": "Starting line number (1-indexed)"},
            "end_line": {"type": "integer", "description": "Ending line number (inclusive)"},
            "context_lines": {"type": "integer", "description": "Extra context lines before/after"}
        },
        "required": ["path"]
    },
    category="file"
)

register_tool(
    name="write_file",
    display_name="Write File",
    description="Write content to a file (overwrites entire file)",
    executor=write_file,
    parameters_schema={
        "type": "object",
        "properties": {
            "path": {"type": "string", "description": "Path to the file"},
            "content": {"type": "string", "description": "Content to write"},
            "append": {"type": "boolean", "description": "Append instead of overwrite"}
        },
        "required": ["path", "content"]
    },
    category="file"
)

register_tool(
    name="search_replace",
    display_name="Search & Replace",
    description="Find and replace text in a file (partial edit - preferred over write_file)",
    executor=search_replace_in_file,
    parameters_schema={
        "type": "object",
        "properties": {
            "path": {"type": "string", "description": "Path to the file"},
            "old_string": {"type": "string", "description": "Text to find"},
            "new_string": {"type": "string", "description": "Text to replace with"},
            "replace_all": {"type": "boolean", "description": "Replace all occurrences (default: false, just first)"}
        },
        "required": ["path", "old_string", "new_string"]
    },
    category="file"
)

register_tool(
    name="insert_at_line",
    display_name="Insert at Line",
    description="Insert content at a specific line in a file",
    executor=insert_at_line,
    parameters_schema={
        "type": "object",
        "properties": {
            "path": {"type": "string", "description": "Path to the file"},
            "line_number": {"type": "integer", "description": "Line number to insert at (1-indexed)"},
            "content": {"type": "string", "description": "Content to insert"},
            "insert_after": {"type": "boolean", "description": "Insert after the line (default: before)"}
        },
        "required": ["path", "line_number", "content"]
    },
    category="file"
)

register_tool(
    name="delete_lines",
    display_name="Delete Lines",
    description="Delete specific lines from a file",
    executor=delete_lines,
    parameters_schema={
        "type": "object",
        "properties": {
            "path": {"type": "string", "description": "Path to the file"},
            "start_line": {"type": "integer", "description": "Starting line number (1-indexed)"},
            "end_line": {"type": "integer", "description": "Ending line number (inclusive)"}
        },
        "required": ["path", "start_line"]
    },
    category="file"
)

register_tool(
    name="get_file_info",
    display_name="Get File Info",
    description="Get detailed information about a file (size, lines, modified time)",
    executor=get_file_info,
    parameters_schema={
        "type": "object",
        "properties": {
            "path": {"type": "string", "description": "Path to the file"}
        },
        "required": ["path"]
    },
    category="file"
)

register_tool(
    name="list_directory",
    display_name="List Directory",
    description="List files and directories in a path",
    executor=list_directory,
    parameters_schema={
        "type": "object",
        "properties": {
            "path": {"type": "string", "description": "Directory path (default: '.')"}
        },
        "required": []
    },
    category="file"
)

register_tool(
    name="delete_file",
    display_name="Delete File",
    description="Delete a file from the workspace",
    executor=delete_file,
    parameters_schema={
        "type": "object",
        "properties": {
            "path": {"type": "string", "description": "Path to the file to delete"}
        },
        "required": ["path"]
    },
    category="file"
)

register_tool(
    name="create_directory",
    display_name="Create Directory",
    description="Create a new directory (including parent directories)",
    executor=create_directory,
    parameters_schema={
        "type": "object",
        "properties": {
            "path": {"type": "string", "description": "Path for the new directory"}
        },
        "required": ["path"]
    },
    category="file"
)

register_tool(
    name="delete_directory",
    display_name="Delete Directory",
    description="Delete a directory",
    executor=delete_directory,
    parameters_schema={
        "type": "object",
        "properties": {
            "path": {"type": "string", "description": "Path to the directory to delete"},
            "recursive": {"type": "boolean", "description": "Delete recursively including contents (default: false)"}
        },
        "required": ["path"]
    },
    category="file"
)

register_tool(
    name="move_file",
    display_name="Move/Rename File",
    description="Move or rename a file",
    executor=move_file,
    parameters_schema={
        "type": "object",
        "properties": {
            "src": {"type": "string", "description": "Source file path"},
            "dest": {"type": "string", "description": "Destination file path"}
        },
        "required": ["src", "dest"]
    },
    category="file"
)

register_tool(
    name="copy_file",
    display_name="Copy File",
    description="Copy a file to a new location",
    executor=copy_file,
    parameters_schema={
        "type": "object",
        "properties": {
            "src": {"type": "string", "description": "Source file path"},
            "dest": {"type": "string", "description": "Destination file path"}
        },
        "required": ["src", "dest"]
    },
    category="file"
)

register_tool(
    name="file_exists",
    display_name="Check File Exists",
    description="Check if a file or directory exists",
    executor=file_exists,
    parameters_schema={
        "type": "object",
        "properties": {
            "path": {"type": "string", "description": "Path to check"}
        },
        "required": ["path"]
    },
    category="file"
)


__all__ = [
    "register_tool",
    "get_tool_registry",
    "get_tool",
    "get_builtin_tools",
    "read_file",
    "read_file_lines",
    "write_file",
    "search_replace_in_file",
    "insert_at_line",
    "delete_lines",
    "list_directory",
    "delete_file",
    "create_directory",
    "delete_directory",
    "move_file",
    "copy_file",
    "file_exists",
    "get_file_info",
    "get_workspace_dir",
]

