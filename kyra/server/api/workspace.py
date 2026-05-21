"""Workspace API endpoints."""

from typing import Optional, List
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from kyra.server.tools.file_ops import (
    list_directory,
    read_file,
    read_file_lines,
    write_file,
    get_file_info,
    create_directory,
    delete_file,
    delete_directory,
    get_workspace_dir,
    list_task_workspaces,
    set_task_workspace,
)


router = APIRouter(prefix="/workspace", tags=["workspace"])


class FileContent(BaseModel):
    content: str
    append: bool = False


class SearchReplace(BaseModel):
    old_string: str
    new_string: str
    replace_all: bool = False


@router.get("/")
async def get_workspace_info(task_id: Optional[str] = None):
    """Get workspace information for a specific task or shared workspace."""
    workspace_path = get_workspace_dir(task_id)
    set_task_workspace(task_id)
    listing = list_directory(".", task_id=task_id)
    
    return {
        "path": workspace_path,
        "task_id": task_id,
        "contents": listing.get("entries", []),
        "total_items": listing.get("count", 0)
    }


@router.get("/tasks")
async def list_workspaces():
    """List all task workspaces."""
    workspaces = list_task_workspaces()
    return {
        "workspaces": workspaces,
        "total": len(workspaces)
    }


@router.get("/browse")
async def browse_directory(path: str = ".", task_id: Optional[str] = None):
    """Browse a directory in a task's workspace."""
    set_task_workspace(task_id)
    result = list_directory(path, task_id=task_id)
    
    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])
    
    # Add file info for each entry
    entries = []
    for entry in result.get("entries", []):
        entry_path = f"{path}/{entry['name']}" if path != "." else entry['name']
        info = get_file_info(entry_path, task_id=task_id)
        entry["path"] = entry_path
        if "modified" in info:
            entry["modified"] = info["modified"]
        if "lines" in info:
            entry["lines"] = info["lines"]
        entries.append(entry)
    
    return {
        "path": path,
        "task_id": task_id,
        "entries": entries,
        "count": len(entries),
        "workspace_root": get_workspace_dir(task_id)
    }


@router.get("/file")
async def get_file(
    path: str,
    start_line: Optional[int] = None,
    end_line: Optional[int] = None
):
    """Get file contents (optionally specific lines)."""
    if start_line is not None:
        result = read_file_lines(path, start_line, end_line)
    else:
        result = read_file(path)
    
    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])
    
    # Add file info
    info = get_file_info(path)
    result["info"] = info
    
    return result


@router.get("/file/info")
async def get_file_details(path: str):
    """Get detailed file information."""
    result = get_file_info(path)
    
    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])
    
    return result


@router.post("/file")
async def create_or_update_file(path: str, body: FileContent):
    """Create or update a file."""
    result = write_file(path, body.content, body.append)
    
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    
    return result


@router.delete("/file")
async def remove_file(path: str):
    """Delete a file."""
    result = delete_file(path)
    
    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])
    
    return result


@router.post("/directory")
async def create_dir(path: str):
    """Create a directory."""
    result = create_directory(path)
    
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    
    return result


@router.delete("/directory")
async def remove_directory(path: str, recursive: bool = False):
    """Delete a directory."""
    result = delete_directory(path, recursive)
    
    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])
    
    return result


@router.get("/tree")
async def get_directory_tree(path: str = ".", max_depth: int = 3):
    """Get a recursive directory tree."""
    def build_tree(current_path: str, depth: int) -> dict:
        if depth > max_depth:
            return {"truncated": True}
        
        result = list_directory(current_path)
        if "error" in result:
            return {"error": result["error"]}
        
        entries = []
        for entry in result.get("entries", []):
            entry_path = f"{current_path}/{entry['name']}" if current_path != "." else entry['name']
            node = {
                "name": entry["name"],
                "type": entry["type"],
                "path": entry_path,
            }
            
            if entry["type"] == "file":
                node["size"] = entry.get("size", 0)
            elif entry["type"] == "directory" and depth < max_depth:
                children = build_tree(entry_path, depth + 1)
                if "entries" in children:
                    node["children"] = children["entries"]
                    node["count"] = len(node["children"])
            
            entries.append(node)
        
        return {"entries": entries}
    
    tree = build_tree(path, 1)
    return {
        "path": path,
        "workspace_root": get_workspace_dir(),
        **tree
    }


