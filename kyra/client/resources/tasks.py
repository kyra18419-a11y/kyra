"""Tasks resource."""

import time
from typing import TYPE_CHECKING, Optional, List

if TYPE_CHECKING:
    from kyra.client.client import KyraClient


class TasksResource:
    """API resource for managing tasks."""
    
    def __init__(self, client: "KyraClient"):
        self._client = client
        self._base_path = "/api/v1/tasks"
    
    def list(
        self,
        network_id: str = None,
        agent_id: str = None,
        status: str = None,
        skip: int = 0,
        limit: int = 100
    ) -> dict:
        """
        List tasks.
        
        Args:
            network_id: Filter by network ID (optional)
            agent_id: Filter by agent ID (optional)
            status: Filter by status (optional)
            skip: Number of records to skip
            limit: Maximum number of records to return
            
        Returns:
            Dict with 'items' list and 'total' count
        """
        params = {"skip": skip, "limit": limit}
        if network_id:
            params["network_id"] = network_id
        if agent_id:
            params["agent_id"] = agent_id
        if status:
            params["status"] = status
        return self._client.get(self._base_path, params=params)
    
    def get(self, task_id: str) -> dict:
        """
        Get a task by ID.
        
        Args:
            task_id: Task ID
            
        Returns:
            Task data
        """
        return self._client.get(f"{self._base_path}/{task_id}")
    
    def create(
        self,
        description: str,
        network_id: str,
        name: str = None,
        agent_id: str = None,
        run_mode: str = "direct",
    ) -> dict:
        """
        Create and run a new task.
        
        Args:
            description: Task description/prompt
            network_id: Network ID to run task in
            name: Optional task name (auto-generated if not provided)
            agent_id: Optional specific agent ID (auto-assigned if not provided)
            run_mode: Execution mode - 'direct' (immediate), 'decompose' (break into subtasks), 'manual' (no auto-run)
            
        Returns:
            Created task data
        """
        data = {
            "description": description,
            "network_id": network_id,
            "run_mode": run_mode,
        }
        if name:
            data["name"] = name
        if agent_id:
            data["agent_id"] = agent_id
        
        return self._client.post(self._base_path, json=data)
    
    def continue_task(self, task_id: str, message: str) -> dict:
        """
        Continue a completed or failed task with new instructions.
        
        Args:
            task_id: Task ID
            message: Continuation message/instructions
            
        Returns:
            Updated task data
        """
        return self._client.post(
            f"{self._base_path}/{task_id}/continue",
            json={"message": message}
        )
    
    def cancel(self, task_id: str) -> dict:
        """
        Cancel a running or pending task.
        
        Args:
            task_id: Task ID
            
        Returns:
            Updated task data
        """
        return self._client.post(f"{self._base_path}/{task_id}/cancel")
    
    def decompose(self, task_id: str) -> dict:
        """
        Decompose a task into subtasks.
        
        Args:
            task_id: Task ID
            
        Returns:
            Dict with 'task_id', 'subtasks' list, and 'total_subtasks'
        """
        return self._client.post(f"{self._base_path}/{task_id}/decompose")
    
    def get_subtasks(self, task_id: str) -> dict:
        """
        Get subtasks for a task.
        
        Args:
            task_id: Task ID
            
        Returns:
            Dict with 'task_id', 'subtasks' list, and 'total'
        """
        return self._client.get(f"{self._base_path}/{task_id}/subtasks")
    
    def execute_subtask(self, task_id: str, subtask_id: str) -> dict:
        """
        Execute a specific subtask.
        
        Args:
            task_id: Parent task ID
            subtask_id: Subtask ID
            
        Returns:
            Updated subtask data
        """
        return self._client.post(f"{self._base_path}/{task_id}/subtasks/{subtask_id}/execute")
    
    def run_all_subtasks(self, task_id: str) -> dict:
        """
        Run all subtasks respecting dependencies.
        
        Args:
            task_id: Task ID
            
        Returns:
            Dict with execution status
        """
        return self._client.post(f"{self._base_path}/{task_id}/run-all")
    
    def request_review(self, task_id: str, subtask_id: str, reviewer_agent_id: str = None) -> dict:
        """
        Request a review for a completed subtask.
        
        Args:
            task_id: Parent task ID
            subtask_id: Subtask ID
            reviewer_agent_id: Optional specific reviewer agent ID
            
        Returns:
            Review request response
        """
        params = {}
        if reviewer_agent_id:
            params["reviewer_agent_id"] = reviewer_agent_id
        return self._client.post(
            f"{self._base_path}/{task_id}/subtasks/{subtask_id}/review",
            params=params if params else None
        )
    
    def get_messages(self, task_id: str) -> dict:
        """
        Get agent messages for a task.
        
        Args:
            task_id: Task ID
            
        Returns:
            Dict with 'task_id', 'messages' list, and 'total'
        """
        return self._client.get(f"{self._base_path}/{task_id}/messages")
    
    def get_events(self, task_id: str) -> dict:
        """
        Get execution events for a task.
        
        Args:
            task_id: Task ID
            
        Returns:
            Dict with 'events' list and 'count'
        """
        return self._client.get(f"{self._base_path}/{task_id}/events")
    
    def wait(
        self,
        task_id: str,
        timeout: float = 300,
        poll_interval: float = 2.0
    ) -> dict:
        """
        Wait for a task to complete.
        
        Args:
            task_id: Task ID
            timeout: Maximum time to wait in seconds
            poll_interval: Polling interval in seconds
            
        Returns:
            Completed task data
            
        Raises:
            TimeoutError: If task doesn't complete within timeout
        """
        start_time = time.time()
        
        while True:
            task = self.get(task_id)
            status = task.get("status")
            
            # Include new status states
            if status in ["completed", "failed", "cancelled", "ready"]:
                return task
            
            elapsed = time.time() - start_time
            if elapsed >= timeout:
                raise TimeoutError(f"Task {task_id} did not complete within {timeout}s")
            
            time.sleep(poll_interval)
    
    def wait_all_subtasks(
        self,
        task_id: str,
        timeout: float = 600,
        poll_interval: float = 3.0
    ) -> dict:
        """
        Wait for all subtasks to complete.
        
        Args:
            task_id: Task ID
            timeout: Maximum time to wait in seconds
            poll_interval: Polling interval in seconds
            
        Returns:
            Task data with all subtasks completed
            
        Raises:
            TimeoutError: If subtasks don't complete within timeout
        """
        start_time = time.time()
        
        while True:
            task = self.get(task_id)
            status = task.get("status")
            
            # Task completed (all subtasks done)
            if status in ["completed", "failed", "cancelled"]:
                return task
            
            # Check subtask statuses
            subtasks_result = self.get_subtasks(task_id)
            subtasks = subtasks_result.get("subtasks", [])
            
            if subtasks:
                all_done = all(
                    st.get("status") in ["completed", "failed", "approved", "rejected"]
                    for st in subtasks
                )
                if all_done:
                    return self.get(task_id)
            
            elapsed = time.time() - start_time
            if elapsed >= timeout:
                raise TimeoutError(f"Task {task_id} subtasks did not complete within {timeout}s")
            
            time.sleep(poll_interval)
    
    def run(
        self,
        description: str,
        network_id: str,
        name: str = None,
        agent_id: str = None,
        timeout: float = 300,
    ) -> dict:
        """
        Create a task and wait for it to complete.
        
        This is a convenience method that combines create() and wait().
        
        Args:
            description: Task description/prompt
            network_id: Network ID to run task in
            name: Optional task name
            agent_id: Optional specific agent ID
            timeout: Maximum time to wait for completion
            
        Returns:
            Completed task data
        """
        task = self.create(
            description=description,
            network_id=network_id,
            name=name,
            agent_id=agent_id,
            run_mode="direct",
        )
        return self.wait(task["id"], timeout=timeout)
    
    def run_decomposed(
        self,
        description: str,
        network_id: str,
        name: str = None,
        timeout: float = 600,
    ) -> dict:
        """
        Create a task, decompose it, run all subtasks, and wait for completion.
        
        Args:
            description: Task description/prompt
            network_id: Network ID to run task in
            name: Optional task name
            timeout: Maximum time to wait for completion
            
        Returns:
            Completed task data with subtask results
        """
        # Create and decompose
        task = self.create(
            description=description,
            network_id=network_id,
            name=name,
            run_mode="decompose",
        )
        
        # Wait for decomposition
        task = self.wait(task["id"], timeout=60)
        
        if task["status"] != "ready":
            return task
        
        # Run all subtasks
        self.run_all_subtasks(task["id"])
        
        # Wait for all subtasks to complete
        return self.wait_all_subtasks(task["id"], timeout=timeout)
