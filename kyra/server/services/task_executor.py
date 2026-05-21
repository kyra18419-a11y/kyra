"""Task executor using background threads."""

import asyncio
import json
import traceback
from concurrent.futures import ThreadPoolExecutor, Future
from datetime import datetime
from typing import Dict, Optional, Any, List
from threading import Lock, Event
from queue import Queue

from kyra.server.config import settings
from kyra.server.services.llm_service import LLMService
from kyra.server.services.agent_runner import AgentRunner


# Global event queue for thread-safe WebSocket broadcasting
_event_queue: Queue = Queue()


def get_pending_events() -> List[Dict[str, Any]]:
    """Get all pending events from the queue (call from async context)."""
    events = []
    while not _event_queue.empty():
        try:
            events.append(_event_queue.get_nowait())
        except:
            break
    return events


class TaskExecutor:
    """Executes tasks in background threads."""
    
    def __init__(self, llm_service: LLMService, max_workers: int = None):
        """
        Initialize the task executor.
        
        Args:
            llm_service: LLM service instance
            max_workers: Maximum number of concurrent workers
        """
        self.llm_service = llm_service
        self.max_workers = max_workers or settings.max_workers
        self.executor = ThreadPoolExecutor(max_workers=self.max_workers)
        self.running_tasks: Dict[str, Future] = {}
        self.task_events: Dict[str, List[Dict[str, Any]]] = {}  # Store events per task
        self.cancellation_events: Dict[str, Event] = {}  # Cancellation flags for tasks
        self.lock = Lock()
    
    def submit_task(self, task_id: str, agent_id: str, description: str) -> Future:
        """
        Submit a task for execution.
        
        Args:
            task_id: Database task ID
            agent_id: Agent ID to execute the task
            description: Task description
            
        Returns:
            Future for the task execution
        """
        with self.lock:
            # Cancel existing task if running
            if task_id in self.running_tasks:
                self.running_tasks[task_id].cancel()
            
            # Create cancellation event
            cancel_event = Event()
            self.cancellation_events[task_id] = cancel_event
            
            future = self.executor.submit(
                self._execute_task,
                task_id,
                agent_id,
                description,
                cancel_event
            )
            self.running_tasks[task_id] = future
            
            # Add callback for cleanup
            future.add_done_callback(lambda f: self._task_completed(task_id))
            
            return future
    
    def submit_subtask(self, subtask_id: str, agent_id: str, description: str) -> Future:
        """
        Submit a subtask for execution.
        
        Args:
            subtask_id: Database subtask ID
            agent_id: Agent ID to execute the subtask
            description: Subtask description
            
        Returns:
            Future for the subtask execution
        """
        with self.lock:
            # Cancel existing if running
            if subtask_id in self.running_tasks:
                self.running_tasks[subtask_id].cancel()
            
            # Create cancellation event
            cancel_event = Event()
            self.cancellation_events[subtask_id] = cancel_event
            
            future = self.executor.submit(
                self._execute_subtask,
                subtask_id,
                agent_id,
                description,
                cancel_event
            )
            self.running_tasks[subtask_id] = future
            
            # Add callback for cleanup
            future.add_done_callback(lambda f: self._task_completed(subtask_id))
            
            return future
    
    def cancel_task(self, task_id: str) -> bool:
        """
        Cancel a running task and all its subtasks.
        
        Args:
            task_id: Task ID to cancel
            
        Returns:
            True if task was cancelled, False otherwise
        """
        from kyra.server.database import SyncSessionLocal
        from kyra.server.models import Subtask
        from sqlalchemy import select
        
        cancelled_any = False
        
        with self.lock:
            # Set cancellation event for main task
            if task_id in self.cancellation_events:
                self.cancellation_events[task_id].set()
                cancelled_any = True
            
            # Cancel the main task future (works if not started yet)
            if task_id in self.running_tasks:
                future = self.running_tasks[task_id]
                future.cancel()
            
            # Find and cancel all subtasks for this task
            with SyncSessionLocal() as session:
                subtasks_query = select(Subtask).where(Subtask.parent_task_id == task_id)
                result = session.execute(subtasks_query)
                subtasks = result.scalars().all()
                
                for subtask in subtasks:
                    # Set cancellation event for subtask
                    if subtask.id in self.cancellation_events:
                        self.cancellation_events[subtask.id].set()
                        cancelled_any = True
                    
                    # Cancel subtask future (works if not started yet)
                    if subtask.id in self.running_tasks:
                        self.running_tasks[subtask.id].cancel()
        
        return cancelled_any
    
    def cancel_subtask(self, subtask_id: str) -> bool:
        """
        Cancel a running subtask.
        
        Args:
            subtask_id: Subtask ID to cancel
            
        Returns:
            True if subtask was cancelled, False otherwise
        """
        with self.lock:
            if subtask_id in self.running_tasks:
                future = self.running_tasks[subtask_id]
                cancelled = future.cancel()
                if cancelled:
                    del self.running_tasks[subtask_id]
                return cancelled
        return False
    
    def _task_completed(self, task_id: str):
        """Callback when task completes."""
        with self.lock:
            self.running_tasks.pop(task_id, None)
            self.cancellation_events.pop(task_id, None)
    
    def _execute_task(self, task_id: str, agent_id: str, description: str, cancel_event: Event):
        """
        Execute a task in a background thread.
        
        This is the main execution function that runs in a thread.
        """
        # Import here to avoid circular imports
        from kyra.server.database import SyncSessionLocal
        from kyra.server.models import Task, Agent, TaskStatus, AgentStatus
        from sqlalchemy import select
        
        session = SyncSessionLocal()
        
        try:
            # Get task and agent
            task = session.execute(
                select(Task).where(Task.id == task_id)
            ).scalar_one_or_none()
            
            agent = session.execute(
                select(Agent).where(Agent.id == agent_id)
            ).scalar_one_or_none()
            
            if not task or not agent:
                raise ValueError(f"Task or agent not found")
            
            # Update task status to running
            task.status = TaskStatus.RUNNING
            task.started_at = datetime.utcnow()
            agent.status = AgentStatus.BUSY
            session.commit()
            
            # Broadcast status update
            self._broadcast_update(task_id, {
                "status": "running",
                "started_at": task.started_at.isoformat()
            })
            
            # Create agent runner and execute with event callback
            runner = AgentRunner(
                self.llm_service, 
                session,
                event_callback=lambda event: self._broadcast_update(task_id, event),
                cancel_event=cancel_event
            )
            result = runner.run(
                task_description=description,
                agent=agent,
                task_id=task_id
            )
            
            # Update task with result
            task.status = TaskStatus.COMPLETED
            task.completed_at = datetime.utcnow()
            task.result = result
            agent.status = AgentStatus.IDLE
            session.commit()
            
            # Broadcast completion
            self._broadcast_update(task_id, {
                "status": "completed",
                "completed_at": task.completed_at.isoformat(),
                "result": result
            })
            
        except Exception as e:
            # Handle error
            error_msg = str(e)
            error_trace = traceback.format_exc()
            
            try:
                task = session.execute(
                    select(Task).where(Task.id == task_id)
                ).scalar_one_or_none()
                
                agent = session.execute(
                    select(Agent).where(Agent.id == agent_id)
                ).scalar_one_or_none()
                
                if task:
                    task.status = TaskStatus.FAILED
                    task.completed_at = datetime.utcnow()
                    task.error = error_msg
                    task.result = {"error": error_msg, "traceback": error_trace}
                
                if agent:
                    agent.status = AgentStatus.IDLE
                
                session.commit()
                
                # Broadcast failure
                self._broadcast_update(task_id, {
                    "status": "failed",
                    "error": error_msg
                })
                
            except Exception:
                pass  # Ignore cleanup errors
            
        finally:
            session.close()
    
    def _execute_subtask(self, subtask_id: str, agent_id: str, description: str, cancel_event: Event):
        """
        Execute a subtask in a background thread.
        """
        # Import here to avoid circular imports
        from kyra.server.database import SyncSessionLocal
        from kyra.server.models import Agent, AgentStatus, Task
        from kyra.server.models.subtask import Subtask, SubtaskStatus
        from kyra.server.models.agent_message import AgentMessage, MessageType
        from sqlalchemy import select
        
        session = SyncSessionLocal()
        
        try:
            # Get subtask and agent
            subtask = session.execute(
                select(Subtask).where(Subtask.id == subtask_id)
            ).scalar_one_or_none()
            
            agent = session.execute(
                select(Agent).where(Agent.id == agent_id)
            ).scalar_one_or_none()
            
            if not subtask or not agent:
                raise ValueError(f"Subtask or agent not found: subtask_id={subtask_id}, agent_id={agent_id}")
            
            # Get parent task for network_id
            parent_task = session.execute(
                select(Task).where(Task.id == subtask.parent_task_id)
            ).scalar_one_or_none()
            
            # Update subtask status to running
            subtask.status = SubtaskStatus.RUNNING
            subtask.started_at = datetime.utcnow()
            agent.status = AgentStatus.BUSY
            session.commit()
            
            # Send "starting" message
            start_msg = AgentMessage(
                from_agent_id=agent_id,
                task_id=subtask.parent_task_id,
                subtask_id=subtask_id,
                network_id=parent_task.network_id if parent_task else agent.network_id,
                message_type=MessageType.NOTIFICATION,
                subject=f"Starting: {subtask.name}",
                content=f"I'm starting work on subtask: {subtask.name}\n\nDescription: {description}",
                priority="normal"
            )
            session.add(start_msg)
            session.commit()
            
            # Broadcast status update
            self._broadcast_update(subtask.parent_task_id, {
                "event_type": "subtask_started",
                "subtask_id": subtask_id,
                "subtask_name": subtask.name,
                "agent_name": agent.name,
                "status": "running"
            })
            
            # Create agent runner and execute with event callback
            # IMPORTANT: Use parent_task_id for workspace isolation so all subtasks share the same workspace
            runner = AgentRunner(
                self.llm_service, 
                session,
                event_callback=lambda event: self._broadcast_update(subtask.parent_task_id, {
                    **event,
                    "subtask_id": subtask_id,
                    "subtask_name": subtask.name
                }),
                cancel_event=cancel_event
            )
            result = runner.run(
                task_description=description,
                agent=agent,
                task_id=subtask.parent_task_id  # Use parent task ID for shared workspace
            )
            
            # Update subtask with result
            subtask.status = SubtaskStatus.COMPLETED
            subtask.completed_at = datetime.utcnow()
            subtask.result = result
            agent.status = AgentStatus.IDLE
            session.commit()
            
            # Send completion message
            result_output = result.get("output", "Task completed") if isinstance(result, dict) else str(result)
            completion_msg = AgentMessage(
                from_agent_id=agent_id,
                task_id=subtask.parent_task_id,
                subtask_id=subtask_id,
                network_id=parent_task.network_id if parent_task else agent.network_id,
                message_type=MessageType.TASK_RESULT,
                subject=f"Completed: {subtask.name}",
                content=f"I've completed the subtask: {subtask.name}\n\nResult:\n{result_output[:1000]}",
                priority="normal"
            )
            session.add(completion_msg)
            session.commit()
            
            # Broadcast completion
            self._broadcast_update(subtask.parent_task_id, {
                "event_type": "subtask_completed",
                "subtask_id": subtask_id,
                "subtask_name": subtask.name,
                "status": "completed",
                "result": result
            })
            
        except Exception as e:
            # Handle error
            error_msg = str(e)
            error_trace = traceback.format_exc()
            
            try:
                subtask = session.execute(
                    select(Subtask).where(Subtask.id == subtask_id)
                ).scalar_one_or_none()
                
                agent = session.execute(
                    select(Agent).where(Agent.id == agent_id)
                ).scalar_one_or_none()
                
                parent_task_id = subtask.parent_task_id if subtask else None
                
                if subtask:
                    subtask.status = SubtaskStatus.FAILED
                    subtask.completed_at = datetime.utcnow()
                    subtask.error = error_msg
                    subtask.result = {"error": error_msg, "traceback": error_trace}
                
                if agent:
                    agent.status = AgentStatus.IDLE
                    
                    # Send failure message
                    if subtask:
                        parent_task = session.execute(
                            select(Task).where(Task.id == subtask.parent_task_id)
                        ).scalar_one_or_none()
                        
                        fail_msg = AgentMessage(
                            from_agent_id=agent_id,
                            task_id=parent_task_id,
                            subtask_id=subtask_id,
                            network_id=parent_task.network_id if parent_task else agent.network_id,
                            message_type=MessageType.ISSUE,
                            subject=f"Failed: {subtask.name}",
                            content=f"I encountered an error on subtask: {subtask.name}\n\nError: {error_msg}",
                            priority="high"
                        )
                        session.add(fail_msg)
                
                session.commit()
                
                # Broadcast failure
                if parent_task_id:
                    self._broadcast_update(parent_task_id, {
                        "event_type": "subtask_failed",
                        "subtask_id": subtask_id,
                        "status": "failed",
                        "error": error_msg
                    })
                
            except Exception:
                pass  # Ignore cleanup errors
            
        finally:
            session.close()

    def _broadcast_update(self, task_id: str, data: dict):
        """Queue task update for WebSocket broadcast."""
        try:
            # Store event for this task
            with self.lock:
                if task_id not in self.task_events:
                    self.task_events[task_id] = []
                self.task_events[task_id].append({
                    "task_id": task_id,
                    "timestamp": datetime.utcnow().isoformat(),
                    **data
                })
            
            # Also add to global queue for WebSocket broadcast
            _event_queue.put({
                "task_id": task_id,
                "data": data
            })
        except Exception:
            pass  # Don't fail task execution on broadcast error
    
    def get_task_events(self, task_id: str) -> List[Dict[str, Any]]:
        """Get all events for a task."""
        with self.lock:
            return self.task_events.get(task_id, []).copy()
    
    def clear_task_events(self, task_id: str):
        """Clear events for a task."""
        with self.lock:
            self.task_events.pop(task_id, None)
    
    def shutdown(self, wait: bool = True):
        """Shutdown the executor."""
        self.executor.shutdown(wait=wait)
    
    def get_running_tasks(self) -> Dict[str, bool]:
        """Get dict of running task IDs and their completion status."""
        with self.lock:
            return {
                task_id: future.done()
                for task_id, future in self.running_tasks.items()
            }


# Global executor instance
_task_executor: Optional[TaskExecutor] = None


def get_task_executor() -> Optional[TaskExecutor]:
    """Get the global task executor instance."""
    return _task_executor


def set_task_executor(executor: TaskExecutor):
    """Set the global task executor instance."""
    global _task_executor
    _task_executor = executor


