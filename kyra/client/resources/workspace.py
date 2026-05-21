"""Workspace resource for file system operations."""

from typing import TYPE_CHECKING, Optional

if TYPE_CHECKING:
    from kyra.client.client import KyraClient


class WorkspaceResource:
    """API resource for workspace file operations."""
    
    def __init__(self, client: "KyraClient"):
        self._client = client
        self._base_path = "/api/v1/workspace"
    
    def get_info(self, task_id: str = None) -> dict:
        """
        Get workspace information.
        
        Args:
            task_id: Optional task ID for task-specific workspace
            
        Returns:
            Dict with 'path', 'task_id', 'contents', 'total_items'
        """
        params = {}
        if task_id:
            params["task_id"] = task_id
        return self._client.get(f"{self._base_path}/", params=params if params else None)
    
    def list_task_workspaces(self) -> dict:
        """
        List all task workspaces.
        
        Returns:
            Dict with 'workspaces' list and 'total' count
        """
        return self._client.get(f"{self._base_path}/tasks")
    
    def browse(self, path: str = ".", task_id: str = None) -> dict:
        """
        Browse a directory in a task's workspace.
        
        Args:
            path: Directory path to browse (default: ".")
            task_id: Optional task ID for task-specific workspace
            
        Returns:
            Dict with 'path', 'task_id', 'entries', 'count', 'workspace_root'
        """
        params = {"path": path}
        if task_id:
            params["task_id"] = task_id
        return self._client.get(f"{self._base_path}/browse", params=params)
    
    def read_file(
        self,
        path: str,
        start_line: int = None,
        end_line: int = None
    ) -> dict:
        """
        Get file contents.
        
        Args:
            path: File path
            start_line: Optional starting line (1-indexed)
            end_line: Optional ending line
            
        Returns:
            Dict with 'content' (or 'lines') and 'info'
        """
        params = {"path": path}
        if start_line is not None:
            params["start_line"] = start_line
        if end_line is not None:
            params["end_line"] = end_line
        return self._client.get(f"{self._base_path}/file", params=params)
    
    def get_file_info(self, path: str) -> dict:
        """
        Get detailed file information.
        
        Args:
            path: File path
            
        Returns:
            Dict with file metadata
        """
        return self._client.get(f"{self._base_path}/file/info", params={"path": path})
    
    def write_file(self, path: str, content: str, append: bool = False) -> dict:
        """
        Create or update a file.
        
        Args:
            path: File path
            content: File content
            append: Whether to append instead of overwrite
            
        Returns:
            Dict with result status
        """
        return self._client.post(
            f"{self._base_path}/file",
            params={"path": path},
            json={"content": content, "append": append}
        )
    
    def delete_file(self, path: str) -> dict:
        """
        Delete a file.
        
        Args:
            path: File path
            
        Returns:
            Dict with result status
        """
        return self._client.delete(f"{self._base_path}/file", params={"path": path})
    
    def create_directory(self, path: str) -> dict:
        """
        Create a directory.
        
        Args:
            path: Directory path
            
        Returns:
            Dict with result status
        """
        return self._client.post(f"{self._base_path}/directory", params={"path": path})
    
    def delete_directory(self, path: str, recursive: bool = False) -> dict:
        """
        Delete a directory.
        
        Args:
            path: Directory path
            recursive: Whether to delete recursively
            
        Returns:
            Dict with result status
        """
        return self._client.delete(
            f"{self._base_path}/directory",
            params={"path": path, "recursive": recursive}
        )
    
    def get_tree(self, path: str = ".", max_depth: int = 3) -> dict:
        """
        Get a recursive directory tree.
        
        Args:
            path: Root path (default: ".")
            max_depth: Maximum depth to traverse
            
        Returns:
            Dict with 'path', 'workspace_root', and 'entries' tree
        """
        return self._client.get(
            f"{self._base_path}/tree",
            params={"path": path, "max_depth": max_depth}
        )

