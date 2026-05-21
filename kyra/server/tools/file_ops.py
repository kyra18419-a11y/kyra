"""File operation tools."""

import os
import shutil
from pathlib import Path
from typing import List, Dict, Any, Union, Optional
from threading import local

# Thread-local storage for current task context
_task_context = local()

# Base directory for file operations (sandboxed)
BASE_WORKSPACE_DIR = os.environ.get("KYRA_WORKSPACE_DIR", "./workspace")


def set_task_workspace(task_id: Optional[str]):
    """Set the current task ID for workspace isolation."""
    _task_context.task_id = task_id


def get_current_task_id() -> Optional[str]:
    """Get the current task ID."""
    return getattr(_task_context, 'task_id', None)


def get_workspace_dir(task_id: Optional[str] = None) -> str:
    """
    Get the workspace directory for a specific task.
    
    Args:
        task_id: Optional task ID. If None, uses current task context or base workspace.
        
    Returns:
        Absolute path to the workspace directory
    """
    # Use provided task_id, fall back to context, then base
    tid = task_id or get_current_task_id()
    
    if tid:
        workspace = Path(BASE_WORKSPACE_DIR) / "tasks" / tid
    else:
        workspace = Path(BASE_WORKSPACE_DIR) / "shared"
    
    workspace = workspace.resolve()
    workspace.mkdir(parents=True, exist_ok=True)
    return str(workspace)


def _get_safe_path(path: str, task_id: Optional[str] = None) -> Path:
    """
    Get a safe path within the task's workspace directory.
    
    Args:
        path: Relative path within the workspace
        task_id: Optional task ID for workspace isolation
        
    Returns:
        Absolute Path object within the workspace
        
    Raises:
        ValueError: If path attempts directory traversal
    """
    workspace = Path(get_workspace_dir(task_id))
    
    # Handle absolute paths by making them relative
    if path.startswith('/'):
        path = path.lstrip('/')
    
    # Resolve the requested path relative to workspace
    requested = (workspace / path).resolve()
    
    # Ensure it's within workspace (prevent directory traversal)
    if not str(requested).startswith(str(workspace)):
        raise ValueError(f"Path '{path}' is outside the workspace directory. Access denied for security.")
    
    return requested


def list_task_workspaces() -> List[Dict[str, Any]]:
    """List all task workspaces."""
    tasks_dir = Path(BASE_WORKSPACE_DIR) / "tasks"
    if not tasks_dir.exists():
        return []
    
    workspaces = []
    for task_dir in tasks_dir.iterdir():
        if task_dir.is_dir():
            # Count files and calculate size
            file_count = sum(1 for _ in task_dir.rglob('*') if _.is_file())
            total_size = sum(f.stat().st_size for f in task_dir.rglob('*') if f.is_file())
            
            workspaces.append({
                "task_id": task_dir.name,
                "path": str(task_dir),
                "file_count": file_count,
                "total_size": total_size,
                "created": task_dir.stat().st_ctime
            })
    
    return sorted(workspaces, key=lambda x: x["created"], reverse=True)


def read_file(path: str, task_id: Optional[str] = None) -> Dict[str, Any]:
    """
    Read the contents of a file.
    
    Args:
        path: Path to the file (relative to task workspace)
        task_id: Optional task ID for workspace isolation
        
    Returns:
        Dict with file contents or error
    """
    try:
        safe_path = _get_safe_path(path, task_id)
        
        if not safe_path.exists():
            return {
                "success": False,
                "error": f"File not found: {path}",
                "workspace": get_workspace_dir(task_id)
            }
        
        if not safe_path.is_file():
            return {
                "success": False,
                "error": f"Path is not a file: {path}"
            }
        
        # Check file size (limit to 1MB)
        file_size = safe_path.stat().st_size
        if file_size > 1_000_000:
            return {
                "success": False,
                "error": f"File too large ({file_size} bytes, max 1MB)"
            }
        
        content = safe_path.read_text(encoding="utf-8")
        
        return {
            "success": True,
            "path": path,
            "content": content,
            "size": len(content),
            "lines": content.count("\n") + 1,
            "full_path": str(safe_path)
        }
        
    except UnicodeDecodeError:
        return {
            "success": False,
            "error": f"Cannot read binary file: {path}. Only text files are supported."
        }
    except PermissionError:
        return {
            "success": False,
            "error": f"Permission denied: {path}"
        }
    except Exception as e:
        return {
            "success": False,
            "error": f"Failed to read file: {str(e)}"
        }


def write_file(path: str, content: str, append: bool = False, task_id: Optional[str] = None) -> Dict[str, Any]:
    """
    Write content to a file.
    
    Args:
        path: Path to the file (relative to task workspace)
        content: Content to write
        append: If True, append to file instead of overwriting
        task_id: Optional task ID for workspace isolation
        
    Returns:
        Dict with result or error
    """
    try:
        safe_path = _get_safe_path(path, task_id)
        
        # Create parent directories if needed
        safe_path.parent.mkdir(parents=True, exist_ok=True)
        
        mode = "a" if append else "w"
        with open(safe_path, mode, encoding="utf-8") as f:
            f.write(content)
        
        return {
            "success": True,
            "path": path,
            "bytes_written": len(content.encode("utf-8")),
            "mode": "append" if append else "write",
            "full_path": str(safe_path),
            "workspace": get_workspace_dir(task_id)
        }
        
    except Exception as e:
        return {"error": str(e)}


def list_directory(path: str = ".", task_id: Optional[str] = None) -> Dict[str, Any]:
    """
    List files and directories in a path.
    
    Args:
        path: Directory path (relative to task workspace)
        task_id: Optional task ID for workspace isolation
        
    Returns:
        Dict with directory listing or error
    """
    try:
        safe_path = _get_safe_path(path, task_id)
        
        if not safe_path.exists():
            # Return empty listing for non-existent directories (they might be new)
            return {
                "success": True,
                "path": path,
                "entries": [],
                "count": 0,
                "workspace": get_workspace_dir(task_id)
            }
        
        if not safe_path.is_dir():
            return {"success": False, "error": f"Path is not a directory: {path}"}
        
        entries = []
        for entry in safe_path.iterdir():
            entry_info = {
                "name": entry.name,
                "type": "directory" if entry.is_dir() else "file",
            }
            
            if entry.is_file():
                entry_info["size"] = entry.stat().st_size
            
            entries.append(entry_info)
        
        # Sort: directories first, then files, alphabetically
        entries.sort(key=lambda x: (x["type"] != "directory", x["name"].lower()))
        
        return {
            "success": True,
            "path": path,
            "entries": entries,
            "count": len(entries),
            "workspace": get_workspace_dir(task_id)
        }
        
    except Exception as e:
        return {"success": False, "error": str(e)}


def delete_file(path: str, task_id: Optional[str] = None) -> Dict[str, Any]:
    """
    Delete a file.
    
    Args:
        path: Path to the file (relative to task workspace)
        task_id: Optional task ID for workspace isolation
        
    Returns:
        Dict with result or error
    """
    try:
        safe_path = _get_safe_path(path, task_id)
        
        if not safe_path.exists():
            return {"success": False, "error": f"File not found: {path}"}
        
        if not safe_path.is_file():
            return {"success": False, "error": f"Path is not a file: {path}"}
        
        safe_path.unlink()
        
        return {
            "success": True,
            "path": path,
            "deleted": True
        }
        
    except PermissionError:
        return {"success": False, "error": f"Permission denied: {path}"}
    except Exception as e:
        return {"success": False, "error": str(e)}


def create_directory(path: str, task_id: Optional[str] = None) -> Dict[str, Any]:
    """
    Create a directory (and any parent directories).
    
    Args:
        path: Path to the directory (relative to task workspace)
        task_id: Optional task ID for workspace isolation
        
    Returns:
        Dict with result or error
    """
    try:
        safe_path = _get_safe_path(path, task_id)
        
        if safe_path.exists():
            if safe_path.is_dir():
                return {
                    "success": True,
                    "path": path,
                    "already_exists": True,
                    "full_path": str(safe_path),
                    "workspace": get_workspace_dir(task_id)
                }
            else:
                return {"success": False, "error": f"Path exists but is not a directory: {path}"}
        
        safe_path.mkdir(parents=True, exist_ok=True)
        
        return {
            "success": True,
            "path": path,
            "created": True,
            "full_path": str(safe_path),
            "workspace": get_workspace_dir(task_id)
        }
        
    except PermissionError:
        return {"success": False, "error": f"Permission denied: {path}"}
    except Exception as e:
        return {"success": False, "error": str(e)}


def delete_directory(path: str, recursive: bool = False) -> Dict[str, Any]:
    """
    Delete a directory.
    
    Args:
        path: Path to the directory (relative to workspace)
        recursive: If True, delete directory and all contents
        
    Returns:
        Dict with result or error
    """
    try:
        safe_path = _get_safe_path(path)
        
        if not safe_path.exists():
            return {"error": f"Directory not found: {path}"}
        
        if not safe_path.is_dir():
            return {"error": f"Path is not a directory: {path}"}
        
        if recursive:
            shutil.rmtree(safe_path)
        else:
            # Only delete if empty
            try:
                safe_path.rmdir()
            except OSError:
                return {"error": f"Directory not empty: {path}. Use recursive=True to delete non-empty directories."}
        
        return {
            "path": path,
            "success": True,
            "deleted": True,
            "recursive": recursive
        }
        
    except Exception as e:
        return {"error": str(e)}


def move_file(src: str, dest: str) -> Dict[str, Any]:
    """
    Move or rename a file.
    
    Args:
        src: Source path (relative to workspace)
        dest: Destination path (relative to workspace)
        
    Returns:
        Dict with result or error
    """
    try:
        src_path = _get_safe_path(src)
        dest_path = _get_safe_path(dest)
        
        if not src_path.exists():
            return {"error": f"Source not found: {src}"}
        
        # Create destination parent directories if needed
        dest_path.parent.mkdir(parents=True, exist_ok=True)
        
        shutil.move(str(src_path), str(dest_path))
        
        return {
            "src": src,
            "dest": dest,
            "success": True,
            "full_path": str(dest_path)
        }
        
    except Exception as e:
        return {"error": str(e)}


def copy_file(src: str, dest: str) -> Dict[str, Any]:
    """
    Copy a file.
    
    Args:
        src: Source path (relative to workspace)
        dest: Destination path (relative to workspace)
        
    Returns:
        Dict with result or error
    """
    try:
        src_path = _get_safe_path(src)
        dest_path = _get_safe_path(dest)
        
        if not src_path.exists():
            return {"error": f"Source not found: {src}"}
        
        if not src_path.is_file():
            return {"error": f"Source is not a file: {src}"}
        
        # Create destination parent directories if needed
        dest_path.parent.mkdir(parents=True, exist_ok=True)
        
        shutil.copy2(str(src_path), str(dest_path))
        
        return {
            "src": src,
            "dest": dest,
            "success": True,
            "full_path": str(dest_path)
        }
        
    except Exception as e:
        return {"error": str(e)}


def file_exists(path: str) -> Dict[str, Any]:
    """
    Check if a file or directory exists.
    
    Args:
        path: Path to check (relative to workspace)
        
    Returns:
        Dict with existence information
    """
    try:
        safe_path = _get_safe_path(path)
        
        exists = safe_path.exists()
        
        result = {
            "path": path,
            "exists": exists,
        }
        
        if exists:
            result["type"] = "directory" if safe_path.is_dir() else "file"
            if safe_path.is_file():
                result["size"] = safe_path.stat().st_size
        
        return result
        
    except Exception as e:
        return {"error": str(e)}


def read_file_lines(
    path: str, 
    start_line: int = 1, 
    end_line: int = None,
    context_lines: int = 0
) -> Dict[str, Any]:
    """
    Read specific lines from a file.
    
    Args:
        path: Path to the file (relative to workspace)
        start_line: Starting line number (1-indexed)
        end_line: Ending line number (inclusive, None = to end)
        context_lines: Extra lines before/after the range
        
    Returns:
        Dict with file lines or error
    """
    try:
        safe_path = _get_safe_path(path)
        
        if not safe_path.exists():
            return {"error": f"File not found: {path}"}
        
        if not safe_path.is_file():
            return {"error": f"Path is not a file: {path}"}
        
        with open(safe_path, 'r', encoding='utf-8') as f:
            all_lines = f.readlines()
        
        total_lines = len(all_lines)
        
        # Adjust for 0-indexing
        start_idx = max(0, start_line - 1 - context_lines)
        end_idx = min(total_lines, (end_line or total_lines) + context_lines)
        
        selected_lines = all_lines[start_idx:end_idx]
        
        # Build result with line numbers
        lines_with_numbers = []
        for i, line in enumerate(selected_lines):
            line_num = start_idx + i + 1
            lines_with_numbers.append({
                "number": line_num,
                "content": line.rstrip('\n')
            })
        
        return {
            "path": path,
            "start_line": start_idx + 1,
            "end_line": end_idx,
            "total_lines": total_lines,
            "lines": lines_with_numbers,
            "content": ''.join(selected_lines)
        }
        
    except UnicodeDecodeError:
        return {"error": f"Cannot read binary file: {path}"}
    except Exception as e:
        return {"error": str(e)}


def search_replace_in_file(
    path: str,
    old_string: str,
    new_string: str,
    replace_all: bool = False
) -> Dict[str, Any]:
    """
    Search and replace text in a file (partial edit).
    
    Args:
        path: Path to the file (relative to workspace)
        old_string: Text to find
        new_string: Text to replace with
        replace_all: If True, replace all occurrences; otherwise just first
        
    Returns:
        Dict with result or error
    """
    try:
        safe_path = _get_safe_path(path)
        
        if not safe_path.exists():
            return {"error": f"File not found: {path}"}
        
        if not safe_path.is_file():
            return {"error": f"Path is not a file: {path}"}
        
        with open(safe_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Check if old_string exists
        if old_string not in content:
            return {
                "error": f"String not found in file: '{old_string[:50]}...' if len > 50 else old_string",
                "found": False,
                "path": path
            }
        
        # Count occurrences
        count = content.count(old_string)
        
        # Perform replacement
        if replace_all:
            new_content = content.replace(old_string, new_string)
            replaced_count = count
        else:
            new_content = content.replace(old_string, new_string, 1)
            replaced_count = 1
        
        # Write back
        with open(safe_path, 'w', encoding='utf-8') as f:
            f.write(new_content)
        
        return {
            "path": path,
            "success": True,
            "occurrences_found": count,
            "replacements_made": replaced_count,
            "old_string_preview": old_string[:100] + ('...' if len(old_string) > 100 else ''),
            "new_string_preview": new_string[:100] + ('...' if len(new_string) > 100 else '')
        }
        
    except UnicodeDecodeError:
        return {"error": f"Cannot edit binary file: {path}"}
    except Exception as e:
        return {"error": str(e)}


def insert_at_line(
    path: str,
    line_number: int,
    content: str,
    insert_after: bool = False
) -> Dict[str, Any]:
    """
    Insert content at a specific line in a file.
    
    Args:
        path: Path to the file (relative to workspace)
        line_number: Line number to insert at (1-indexed)
        content: Content to insert
        insert_after: If True, insert after the line; otherwise before
        
    Returns:
        Dict with result or error
    """
    try:
        safe_path = _get_safe_path(path)
        
        if not safe_path.exists():
            return {"error": f"File not found: {path}"}
        
        if not safe_path.is_file():
            return {"error": f"Path is not a file: {path}"}
        
        with open(safe_path, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        
        total_lines = len(lines)
        
        # Ensure content ends with newline
        if content and not content.endswith('\n'):
            content += '\n'
        
        # Validate line number
        if line_number < 1:
            line_number = 1
        if line_number > total_lines + 1:
            line_number = total_lines + 1
        
        # Calculate insert index
        insert_idx = line_number - 1 + (1 if insert_after else 0)
        
        # Insert content
        lines.insert(insert_idx, content)
        
        # Write back
        with open(safe_path, 'w', encoding='utf-8') as f:
            f.writelines(lines)
        
        return {
            "path": path,
            "success": True,
            "inserted_at_line": insert_idx + 1,
            "content_preview": content[:100].rstrip() + ('...' if len(content) > 100 else ''),
            "new_total_lines": len(lines)
        }
        
    except UnicodeDecodeError:
        return {"error": f"Cannot edit binary file: {path}"}
    except Exception as e:
        return {"error": str(e)}


def delete_lines(
    path: str,
    start_line: int,
    end_line: int = None
) -> Dict[str, Any]:
    """
    Delete specific lines from a file.
    
    Args:
        path: Path to the file (relative to workspace)
        start_line: Starting line number (1-indexed)
        end_line: Ending line number (inclusive, None = just start_line)
        
    Returns:
        Dict with result or error
    """
    try:
        safe_path = _get_safe_path(path)
        
        if not safe_path.exists():
            return {"error": f"File not found: {path}"}
        
        if not safe_path.is_file():
            return {"error": f"Path is not a file: {path}"}
        
        with open(safe_path, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        
        total_lines = len(lines)
        
        if end_line is None:
            end_line = start_line
        
        # Validate line numbers
        if start_line < 1 or start_line > total_lines:
            return {"error": f"Invalid start_line: {start_line}. File has {total_lines} lines."}
        if end_line < start_line or end_line > total_lines:
            return {"error": f"Invalid end_line: {end_line}. File has {total_lines} lines."}
        
        # Delete lines (0-indexed)
        deleted_content = ''.join(lines[start_line-1:end_line])
        del lines[start_line-1:end_line]
        
        # Write back
        with open(safe_path, 'w', encoding='utf-8') as f:
            f.writelines(lines)
        
        return {
            "path": path,
            "success": True,
            "deleted_lines": f"{start_line}-{end_line}",
            "lines_deleted_count": end_line - start_line + 1,
            "new_total_lines": len(lines),
            "deleted_preview": deleted_content[:200] + ('...' if len(deleted_content) > 200 else '')
        }
        
    except UnicodeDecodeError:
        return {"error": f"Cannot edit binary file: {path}"}
    except Exception as e:
        return {"error": str(e)}


def get_file_info(path: str, task_id: Optional[str] = None) -> Dict[str, Any]:
    """
    Get detailed information about a file.
    
    Args:
        path: Path to the file (relative to workspace)
        task_id: Optional task ID for workspace isolation
        
    Returns:
        Dict with file information
    """
    try:
        safe_path = _get_safe_path(path, task_id)
        
        if not safe_path.exists():
            return {"error": f"Path not found: {path}"}
        
        stat = safe_path.stat()
        
        result = {
            "path": path,
            "full_path": str(safe_path),
            "name": safe_path.name,
            "type": "directory" if safe_path.is_dir() else "file",
            "size": stat.st_size,
            "modified": stat.st_mtime,
            "created": stat.st_ctime,
        }
        
        if safe_path.is_file():
            # Try to count lines
            try:
                with open(safe_path, 'r', encoding='utf-8') as f:
                    result["lines"] = sum(1 for _ in f)
                result["is_text"] = True
            except UnicodeDecodeError:
                result["is_text"] = False
        
        return result
        
    except Exception as e:
        return {"error": str(e)}


