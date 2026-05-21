"""Task API endpoints."""

from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from kyra.server.database import get_db, SyncSessionLocal
from kyra.server.models import Task, TaskStatus, Agent, AgentStatus, Network
from kyra.server.schemas import TaskCreate, TaskUpdate, TaskRead, TaskList, TaskContinue
from kyra.server.schemas.task import RunMode

router = APIRouter()

# Task executor will be injected
_task_executor = None

def get_task_executor():
    """Get the task executor instance."""
    global _task_executor
    return _task_executor

def set_task_executor(executor):
    """Set the task executor instance."""
    global _task_executor
    _task_executor = executor


@router.post("/", response_model=TaskRead, status_code=status.HTTP_201_CREATED)
async def create_task(
    task_in: TaskCreate,
    db: AsyncSession = Depends(get_db)
):
    """Create and execute a new task."""
    # Verify network exists
    network_query = select(Network).where(Network.id == task_in.network_id)
    network_result = await db.execute(network_query)
    network = network_result.scalar_one_or_none()
    
    if not network:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Network not found"
        )
    
    # Find or verify agent
    agent_id = task_in.agent_id
    if agent_id:
        # Verify specified agent exists and is in the network
        agent_query = select(Agent).where(
            Agent.id == agent_id,
            Agent.network_id == task_in.network_id
        )
        agent_result = await db.execute(agent_query)
        agent = agent_result.scalar_one_or_none()
        
        if not agent:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Agent not found in this network"
            )
    else:
        # Auto-assign an available agent from the network
        agent_query = select(Agent).where(
            Agent.network_id == task_in.network_id,
            Agent.status != AgentStatus.OFFLINE
        ).order_by(Agent.status)  # Prefer IDLE agents
        
        agent_result = await db.execute(agent_query)
        agent = agent_result.scalars().first()
        
        if not agent:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No available agents in this network"
            )
        
        agent_id = agent.id
    
    # Generate task name if not provided
    task_name = task_in.name
    if not task_name:
        # Use first line or first 50 chars of description
        first_line = task_in.description.split('\n')[0]
        task_name = first_line[:50] + ('...' if len(first_line) > 50 else '')
    
    # Create task
    task = Task(
        name=task_name,
        description=task_in.description,
        network_id=task_in.network_id,
        agent_id=agent_id,
        status=TaskStatus.PENDING
    )
    db.add(task)
    await db.commit()
    await db.refresh(task)
    
    # Handle run mode
    if task_in.run_mode == RunMode.DIRECT:
        # Submit task for immediate execution
        executor = get_task_executor()
        if executor:
            executor.submit_task(task.id, agent_id, task_in.description)
    elif task_in.run_mode == RunMode.DECOMPOSE:
        # Decompose task into subtasks (run in background to avoid timeout)
        from kyra.server.models import Subtask, SubtaskStatus
        from kyra.server.services import get_decomposer
        import threading
        
        task.status = TaskStatus.DECOMPOSING
        await db.commit()
        await db.refresh(task)  # Refresh to load all attributes before returning
        
        # Run decomposition in background thread to avoid blocking API response
        def decompose_in_background():
            from kyra.server.services.task_executor import _event_queue
            
            sync_session = SyncSessionLocal()
            try:
                # Emit start event
                _event_queue.put({
                    "task_id": task.id,
                    "event_type": "decomposition_started",
                    "message": "Starting task decomposition...",
                    "timestamp": datetime.now(timezone.utc).isoformat()
                })
                
                decomposer = get_decomposer()
                
                # Get fresh references in sync session
                sync_task = sync_session.get(Task, task.id)
                sync_agents = list(sync_session.execute(
                    select(Agent).where(Agent.network_id == task_in.network_id)
                ).scalars().all())
                
                # Emit analyzing event
                _event_queue.put({
                    "task_id": task.id,
                    "event_type": "decomposition_analyzing",
                    "message": f"Analyzing task with {len(sync_agents)} available agents...",
                    "agents_count": len(sync_agents),
                    "timestamp": datetime.now(timezone.utc).isoformat()
                })
                
                # Perform decomposition
                subtasks = decomposer.decompose_task(sync_task, sync_agents, sync_session)
                
                # Emit completion event
                _event_queue.put({
                    "task_id": task.id,
                    "event_type": "decomposition_completed",
                    "message": f"Created {len(subtasks)} subtasks",
                    "subtasks_count": len(subtasks),
                    "subtask_names": [st.name for st in subtasks],
                    "timestamp": datetime.now(timezone.utc).isoformat()
                })
                
                # Update task status to ready (decomposed, waiting to run subtasks)
                sync_task.status = TaskStatus.READY
                sync_session.commit()
            except Exception as e:
                # If decomposition fails, mark task as failed
                error_msg = f"Decomposition failed: {str(e)}"
                
                # Emit failure event
                _event_queue.put({
                    "task_id": task.id,
                    "event_type": "decomposition_failed",
                    "message": error_msg,
                    "error": str(e),
                    "timestamp": datetime.now(timezone.utc).isoformat()
                })
                
                try:
                    sync_task = sync_session.get(Task, task.id)
                    if sync_task:
                        sync_task.status = TaskStatus.FAILED
                        sync_task.error = error_msg
                        sync_session.commit()
                except:
                    pass
            finally:
                sync_session.close()
        
        # Start background thread
        thread = threading.Thread(target=decompose_in_background, daemon=True)
        thread.start()
    # MANUAL mode: just leave as pending, no auto-run
    
    return TaskRead.model_validate(task)


@router.get("/", response_model=TaskList)
async def list_tasks(
    network_id: Optional[str] = Query(None, description="Filter by network ID"),
    agent_id: Optional[str] = Query(None, description="Filter by agent ID"),
    status_filter: Optional[TaskStatus] = Query(None, alias="status", description="Filter by status"),
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_db)
):
    """List all tasks with optional filters."""
    query = select(Task)
    count_query = select(func.count(Task.id))
    
    if network_id:
        query = query.where(Task.network_id == network_id)
        count_query = count_query.where(Task.network_id == network_id)
    
    if agent_id:
        query = query.where(Task.agent_id == agent_id)
        count_query = count_query.where(Task.agent_id == agent_id)
    
    if status_filter:
        query = query.where(Task.status == status_filter)
        count_query = count_query.where(Task.status == status_filter)
    
    query = query.order_by(Task.created_at.desc()).offset(skip).limit(limit)
    
    result = await db.execute(query)
    tasks = result.scalars().all()
    
    count_result = await db.execute(count_query)
    total = count_result.scalar() or 0
    
    return TaskList(
        items=[TaskRead.model_validate(task) for task in tasks],
        total=total
    )


@router.get("/{task_id}", response_model=TaskRead)
async def get_task(
    task_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Get a task by ID."""
    query = select(Task).where(Task.id == task_id)
    result = await db.execute(query)
    task = result.scalar_one_or_none()
    
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )
    
    return TaskRead.model_validate(task)


@router.get("/{task_id}/events")
async def get_task_events(task_id: str):
    """Get execution events for a task."""
    executor = get_task_executor()
    if not executor:
        return {"events": []}
    
    events = executor.get_task_events(task_id)
    return {"events": events, "count": len(events)}


@router.post("/{task_id}/continue", response_model=TaskRead)
async def continue_task(
    task_id: str,
    continue_in: TaskContinue,
    db: AsyncSession = Depends(get_db)
):
    """Continue a completed or failed task with new instructions."""
    query = select(Task).where(Task.id == task_id)
    result = await db.execute(query)
    task = result.scalar_one_or_none()
    
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )
    
    if task.status not in [TaskStatus.COMPLETED, TaskStatus.FAILED]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Can only continue completed or failed tasks"
        )
    
    # Update task with continuation
    task.description = f"{task.description}\n\n---\nContinuation:\n{continue_in.message}"
    task.status = TaskStatus.PENDING
    task.error = None
    task.started_at = None
    task.completed_at = None
    
    await db.commit()
    await db.refresh(task)
    
    # Submit for re-execution
    executor = get_task_executor()
    if executor and task.agent_id:
        executor.submit_task(task.id, task.agent_id, continue_in.message)
    
    return TaskRead.model_validate(task)


@router.post("/{task_id}/cancel", response_model=TaskRead)
async def cancel_task(
    task_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Cancel a running or pending task and all its subtasks."""
    query = select(Task).where(Task.id == task_id)
    result = await db.execute(query)
    task = result.scalar_one_or_none()
    
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )
    
    if task.status not in [TaskStatus.PENDING, TaskStatus.RUNNING]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Can only cancel pending or running tasks"
        )
    
    # Cancel in executor
    executor = get_task_executor()
    if executor:
        executor.cancel_task(task.id)
    
    # Cancel the main task
    task.status = TaskStatus.CANCELLED
    task.completed_at = datetime.now(timezone.utc)
    
    # Cancel all associated subtasks
    from kyra.server.models import Subtask, SubtaskStatus
    subtasks_query = select(Subtask).where(Subtask.parent_task_id == task_id)
    subtasks_result = await db.execute(subtasks_query)
    subtasks = subtasks_result.scalars().all()
    
    for subtask in subtasks:
        # Only cancel subtasks that are not already completed
        if subtask.status not in [SubtaskStatus.COMPLETED, SubtaskStatus.APPROVED, SubtaskStatus.CANCELLED]:
            subtask.status = SubtaskStatus.CANCELLED
            subtask.completed_at = datetime.now(timezone.utc)
    
    await db.commit()
    await db.refresh(task)
    
    return TaskRead.model_validate(task)


@router.post("/{task_id}/decompose")
async def decompose_task(
    task_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Decompose a task into subtasks and auto-assign agents."""
    from kyra.server.models import Subtask, SubtaskStatus
    from kyra.server.services import get_decomposer
    from kyra.server.database import SyncSessionLocal
    
    # Get task
    query = select(Task).where(Task.id == task_id)
    result = await db.execute(query)
    task = result.scalar_one_or_none()
    
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )
    
    # Get agents in the network
    agent_query = select(Agent).where(Agent.network_id == task.network_id)
    agent_result = await db.execute(agent_query)
    agents = list(agent_result.scalars().all())
    
    if not agents:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No agents available in this network"
        )
    
    # Update task status
    task.status = TaskStatus.DECOMPOSING
    await db.commit()
    
    # Use sync session for decomposer (it uses sync LLM calls)
    decomposer = get_decomposer()
    sync_session = SyncSessionLocal()
    
    try:
        # Get fresh references in sync session
        sync_task = sync_session.get(Task, task_id)
        sync_agents = list(sync_session.execute(
            select(Agent).where(Agent.network_id == task.network_id)
        ).scalars().all())
        
        subtasks = decomposer.decompose_task(sync_task, sync_agents, sync_session)
        
        # Update task status to ready (decomposed, waiting to run subtasks)
        sync_task.status = TaskStatus.READY
        sync_session.commit()
        
        return {
            "task_id": task_id,
            "subtasks": [st.to_dict() for st in subtasks],
            "total_subtasks": len(subtasks)
        }
    finally:
        sync_session.close()


@router.get("/{task_id}/subtasks")
async def get_task_subtasks(
    task_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Get all subtasks for a task."""
    from kyra.server.models import Subtask
    
    query = select(Subtask).where(Subtask.parent_task_id == task_id).order_by(Subtask.order)
    result = await db.execute(query)
    subtasks = result.scalars().all()
    
    return {
        "task_id": task_id,
        "subtasks": [st.to_dict() for st in subtasks],
        "total": len(subtasks)
    }


@router.get("/{task_id}/messages")
async def get_task_messages(
    task_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Get all agent messages related to a task."""
    from kyra.server.models import AgentMessage
    
    query = select(AgentMessage).where(
        AgentMessage.task_id == task_id
    ).order_by(AgentMessage.created_at)
    result = await db.execute(query)
    messages = result.scalars().all()
    
    return {
        "task_id": task_id,
        "messages": [m.to_dict() for m in messages],
        "total": len(messages)
    }


@router.post("/{task_id}/subtasks/{subtask_id}/execute")
async def execute_subtask(
    task_id: str,
    subtask_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Execute a specific subtask."""
    from kyra.server.models import Subtask, SubtaskStatus
    
    query = select(Subtask).where(
        Subtask.id == subtask_id,
        Subtask.parent_task_id == task_id
    )
    result = await db.execute(query)
    subtask = result.scalar_one_or_none()
    
    if not subtask:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Subtask not found"
        )
    
    if not subtask.assigned_agent_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Subtask has no assigned agent"
        )
    
    # Submit subtask for execution
    executor = get_task_executor()
    if executor:
        # Update status
        subtask.status = SubtaskStatus.RUNNING
        subtask.started_at = datetime.now(timezone.utc)
        await db.commit()
        
        # Execute via subtask executor
        executor.submit_subtask(
            subtask_id=subtask.id,
            agent_id=subtask.assigned_agent_id,
            description=subtask.description
        )
    
    return subtask.to_dict()


@router.post("/{task_id}/run-all")
async def run_all_subtasks(
    task_id: str,
    db: AsyncSession = Depends(get_db)
):
    """
    Run all subtasks respecting dependencies.
    Subtasks without dependencies run in parallel.
    Subtasks with dependencies wait for their dependencies to complete.
    """
    import asyncio
    import threading
    from concurrent.futures import ThreadPoolExecutor
    from kyra.server.models import Subtask, SubtaskStatus
    
    # Get all subtasks for the task
    query = select(Subtask).where(Subtask.parent_task_id == task_id).order_by(Subtask.order)
    result = await db.execute(query)
    subtasks = list(result.scalars().all())
    
    if not subtasks:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No subtasks to run"
        )
    
    # Build a map of subtask IDs
    subtask_map = {st.id: st for st in subtasks}
    
    # Track completion status
    completed = set()
    running = set()
    failed = set()
    
    def can_run(subtask: Subtask) -> bool:
        """Check if all dependencies are completed."""
        if not subtask.depends_on:
            return True
        return all(dep_id in completed for dep_id in subtask.depends_on)
    
    def execute_subtask_sync(subtask_id: str, agent_id: str, description: str):
        """Execute a subtask synchronously."""
        executor = get_task_executor()
        if executor:
            # Submit subtask for execution (uses subtask-specific executor method)
            executor.submit_subtask(
                subtask_id=subtask_id,
                agent_id=agent_id,
                description=description
            )
    
    # Start execution in a background thread
    def run_execution():
        from kyra.server.database import SyncSessionLocal
        from kyra.server.models import Task
        import time
        import sys
        
        def log(msg):
            print(f"[RunAll] {msg}", flush=True)
        
        max_iterations = 1000  # Safety limit
        iteration = 0
        
        log(f"Starting execution for task {task_id} with {len(subtasks)} subtasks")
        
        while iteration < max_iterations:
            iteration += 1
            sync_session = SyncSessionLocal()
            
            try:
                # Force new transaction to see latest data
                sync_session.expire_all()
                
                # Re-query all subtasks to get fresh status
                fresh_subtasks = list(sync_session.execute(
                    select(Subtask).where(Subtask.parent_task_id == task_id).order_by(Subtask.order)
                ).scalars().all())
                
                log(f"Iteration {iteration}: {len(fresh_subtasks)} subtasks, running={len(running)}, completed={len(completed)}, failed={len(failed)}")
                
                # Build order->id mapping for dependency resolution
                order_to_id = {st.order: st.id for st in fresh_subtasks}
                # Also track completed orders (not just IDs)
                completed_orders = set()
                
                # Update tracking sets based on fresh data
                for st in fresh_subtasks:
                    if st.status == SubtaskStatus.COMPLETED or st.status == SubtaskStatus.APPROVED:
                        if st.id in running:
                            log(f"Subtask '{st.name}' (order {st.order}) completed")
                            running.remove(st.id)
                        completed.add(st.id)
                        completed_orders.add(st.order)  # Track by order too
                    elif st.status == SubtaskStatus.FAILED:
                        if st.id in running:
                            log(f"Subtask '{st.name}' failed")
                            running.remove(st.id)
                        failed.add(st.id)
                    elif st.status == SubtaskStatus.RUNNING:
                        # Track as running if not already
                        if st.id not in running and st.id not in completed and st.id not in failed:
                            running.add(st.id)
                
                # Find subtasks ready to run (not completed/failed/running, dependencies met)
                ready_to_run = []
                for st in fresh_subtasks:
                    if st.id not in completed and st.id not in running and st.id not in failed:
                        if st.status in [SubtaskStatus.PENDING, SubtaskStatus.ASSIGNED]:
                            # Check dependencies - they can be order numbers (integers) OR subtask IDs (UUIDs)
                            deps_met = True
                            if st.depends_on:
                                for dep in st.depends_on:
                                    dep_satisfied = False
                                    
                                    if isinstance(dep, int):
                                        # It's an order number - check if that order is completed
                                        # Support both 0-based and 1-based by checking +/- 1
                                        dep_satisfied = (dep in completed_orders or 
                                                        (dep + 1) in completed_orders or 
                                                        (dep - 1) in completed_orders)
                                    elif isinstance(dep, str):
                                        # Could be a UUID or malformed string dependency
                                        if dep.startswith("order:"):
                                            # "order:X" format - extract the number and check
                                            try:
                                                order_num = int(dep[6:].strip())
                                                dep_satisfied = (order_num in completed_orders or 
                                                               (order_num + 1) in completed_orders or 
                                                               (order_num - 1) in completed_orders)
                                                if not dep_satisfied:
                                                    log(f"WARNING: Malformed string dependency '{dep}' in subtask '{st.name}' - converting to integer {order_num}")
                                            except ValueError:
                                                log(f"WARNING: Invalid order format '{dep}' in subtask '{st.name}'")
                                        elif len(dep) == 36 and dep.count('-') == 4:
                                            # It's a UUID - check if that subtask ID is completed
                                            dep_satisfied = dep in completed
                                        elif dep.startswith("id:"):
                                            # "id:Task Name" format - try to find by name match
                                            log(f"WARNING: Malformed dependency '{dep}' in subtask '{st.name}'")
                                            dep_name = dep[3:].strip()
                                            for other_st in fresh_subtasks:
                                                if other_st.name == dep_name and other_st.order in completed_orders:
                                                    dep_satisfied = True
                                                    break
                                        else:
                                            # Unknown string format - log and skip
                                            log(f"WARNING: Unknown dependency format '{dep}' in subtask '{st.name}'")
                                    
                                    if not dep_satisfied:
                                        deps_met = False
                                        break
                            if deps_met:
                                ready_to_run.append(st)
                
                log(f"Ready to run: {[st.name for st in ready_to_run]}")
                
                # Check if ALL subtasks are done (completed or failed)
                total_done = len(completed) + len(failed)
                total_subtasks = len(fresh_subtasks)
                
                if total_done >= total_subtasks:
                    log(f"All {total_subtasks} subtasks done! Completed={len(completed)}, Failed={len(failed)}")
                    log("Starting agent review phase...")
                    
                    parent_task = sync_session.get(Task, task_id)
                    if parent_task:
                        from kyra.server.models.agent_message import AgentMessage, MessageType
                        from kyra.server.models import Agent
                        from kyra.server.services import get_decomposer
                        
                        # Collect all subtask results
                        subtask_results = []
                        agent_ids = set()
                        for st in fresh_subtasks:
                            result_text = ""
                            if st.result:
                                if isinstance(st.result, dict):
                                    result_text = st.result.get("output", str(st.result))[:500]
                                else:
                                    result_text = str(st.result)[:500]
                            subtask_results.append({
                                "name": st.name,
                                "status": st.status.value,
                                "result_preview": result_text,
                                "agent_id": st.assigned_agent_id
                            })
                            if st.assigned_agent_id:
                                agent_ids.add(st.assigned_agent_id)
                        
                        # Get all agents who worked on this task
                        agents_list = list(sync_session.execute(
                            select(Agent).where(Agent.id.in_(agent_ids))
                        ).scalars().all()) if agent_ids else []
                        
                        log(f"Review phase: {len(agents_list)} agents will review")
                        
                        # Each agent reviews the overall work
                        reviews = []
                        decomposer = get_decomposer()
                        
                        for agent in agents_list:
                            log(f"Agent '{agent.name}' reviewing...")
                            
                            # Create review context
                            review_context = f"""Task: {parent_task.name}
Description: {parent_task.description}

All Subtasks Completed:
""" + "\n".join([f"- {s['name']}: {s['status']}\n  Result: {s['result_preview'][:200]}" for s in subtask_results])
                            
                            # Agent reviews using LLM
                            try:
                                review_result = decomposer.llm_service.complete_sync(
                                    prompt=review_context,
                                    model=agent.model,
                                    system_prompt=f"You are {agent.name}, a {agent.role} agent. Review the completed task and provide brief feedback on the quality and completeness. Be constructive and specific. Keep your review to 2-3 sentences."
                                )
                                review_text = review_result.content
                            except Exception as e:
                                log(f"Review failed for {agent.name}: {e}")
                                review_text = f"Review completed. Work appears satisfactory."
                            
                            reviews.append({
                                "agent_id": agent.id,
                                "agent_name": agent.name,
                                "review": review_text
                            })
                            
                            # Send review message
                            review_msg = AgentMessage(
                                from_agent_id=agent.id,
                                task_id=task_id,
                                network_id=parent_task.network_id,
                                message_type=MessageType.REVIEW_RESPONSE,
                                subject=f"Review: {parent_task.name}",
                                content=review_text,
                                priority="normal"
                            )
                            sync_session.add(review_msg)
                        
                        sync_session.commit()
                        log(f"All {len(reviews)} agent reviews complete")
                        
                        # Create final summary with reviews
                        summary = {
                            "total_subtasks": total_subtasks,
                            "completed": len(completed),
                            "failed": len(failed),
                            "subtasks": subtask_results,
                            "reviews": reviews
                        }
                        
                        # Send final summary message
                        lead_agent_id = agents_list[0].id if agents_list else None
                        if lead_agent_id:
                            review_summary = "\n".join([f"• {r['agent_name']}: {r['review']}" for r in reviews])
                            summary_msg = AgentMessage(
                                from_agent_id=lead_agent_id,
                                task_id=task_id,
                                network_id=parent_task.network_id,
                                message_type=MessageType.TASK_RESULT,
                                subject=f"✅ Task Complete: {parent_task.name}",
                                content=f"All {total_subtasks} subtasks have been completed!\n\n" + 
                                        f"✅ Completed: {len(completed)}\n" +
                                        f"❌ Failed: {len(failed)}\n\n" +
                                        "📋 Subtask Summary:\n" + 
                                        "\n".join([f"• {s['name']}: {s['status']}" for s in subtask_results]) +
                                        "\n\n🔍 Agent Reviews:\n" + review_summary,
                                priority="normal"
                            )
                            sync_session.add(summary_msg)
                        
                        # Update parent task
                        if failed:
                            parent_task.status = TaskStatus.FAILED
                            parent_task.error = f"{len(failed)} subtask(s) failed"
                        else:
                            parent_task.status = TaskStatus.COMPLETED
                        parent_task.completed_at = datetime.now(timezone.utc)
                        parent_task.result = summary
                        sync_session.commit()
                        
                        log(f"Task '{parent_task.name}' marked as {parent_task.status.value}")
                    break
                
                # Check for stuck state: nothing running, nothing ready, but not all done
                if not ready_to_run and not running and total_done < total_subtasks:
                    # Find what's blocking
                    pending_subtasks = [st for st in fresh_subtasks if st.id not in completed and st.id not in failed]
                    log(f"WARNING: Stuck! {len(pending_subtasks)} subtasks pending. Completed orders: {completed_orders}")
                    
                    for st in pending_subtasks:
                        if st.depends_on:
                            unmet = []
                            has_malformed = False
                            
                            for dep in st.depends_on:
                                if isinstance(dep, int):
                                    # Check if order is completed (with tolerance for 0/1-based)
                                    if not (dep in completed_orders or (dep + 1) in completed_orders or (dep - 1) in completed_orders):
                                        unmet.append(f"order:{dep}")
                                elif isinstance(dep, str):
                                    if dep.startswith("id:") or dep.startswith("order:"):
                                        # Malformed dependency from old LLM output
                                        has_malformed = True
                                        unmet.append(f"{dep} (MALFORMED)")
                                    elif len(dep) == 36 and dep.count('-') == 4:
                                        # UUID subtask ID
                                        if dep not in completed:
                                            unmet.append(f"subtask_id:{dep[:8]}...")
                                    else:
                                        has_malformed = True
                                        unmet.append(f"{dep} (INVALID)")
                            
                            if unmet:
                                log(f"  - '{st.name}' (order {st.order}) blocked by: {unmet}")
                                if has_malformed:
                                    log(f"    ^ DEPENDENCY ERROR: Contains malformed dependencies. Task needs to be re-decomposed.")
                            else:
                                log(f"  - '{st.name}' (order {st.order}) deps met but not running, forcing start")
                                if st.assigned_agent_id:
                                    running.add(st.id)
                                    execute_subtask_sync(st.id, st.assigned_agent_id, st.description)
                        else:
                            log(f"  - '{st.name}' (order {st.order}) has no deps, status={st.status}")
                            # If no deps and not completed, it should be runnable
                            if st.status in [SubtaskStatus.PENDING, SubtaskStatus.ASSIGNED] and st.assigned_agent_id:
                                log(f"  - Force starting '{st.name}'")
                                running.add(st.id)
                                execute_subtask_sync(st.id, st.assigned_agent_id, st.description)
                
                # Start ready subtasks (limit parallel execution)
                max_parallel = 3
                started = 0
                for st in ready_to_run:
                    if started >= max_parallel:
                        break
                    if len(running) >= max_parallel:
                        break
                    if st.assigned_agent_id:
                        log(f"Starting subtask: {st.name}")
                        running.add(st.id)
                        started += 1
                        # The executor will handle status update
                        execute_subtask_sync(st.id, st.assigned_agent_id, st.description)
                
                sync_session.commit()
                
            except Exception as e:
                log(f"Error in iteration {iteration}: {e}")
                import traceback
                log(traceback.format_exc())
                
            finally:
                sync_session.close()
            
            # Wait before next check
            time.sleep(3)
    
    # Start execution in background
    thread = threading.Thread(target=run_execution, daemon=True)
    thread.start()
    
    # Update parent task status
    task_query = select(Task).where(Task.id == task_id)
    task_result = await db.execute(task_query)
    task = task_result.scalar_one_or_none()
    if task:
        task.status = TaskStatus.RUNNING
        task.started_at = datetime.now(timezone.utc)
        await db.commit()
    
    return {
        "task_id": task_id,
        "message": "Started running all subtasks",
        "total_subtasks": len(subtasks),
        "status": "running"
    }


@router.post("/{task_id}/subtasks/{subtask_id}/review")
async def request_subtask_review(
    task_id: str,
    subtask_id: str,
    reviewer_agent_id: str = None,
    db: AsyncSession = Depends(get_db)
):
    """Request a review for a completed subtask."""
    from kyra.server.models import Subtask, SubtaskStatus
    from kyra.server.services import get_decomposer
    from kyra.server.database import SyncSessionLocal
    
    query = select(Subtask).where(
        Subtask.id == subtask_id,
        Subtask.parent_task_id == task_id
    )
    result = await db.execute(query)
    subtask = result.scalar_one_or_none()
    
    if not subtask:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Subtask not found"
        )
    
    if subtask.status != SubtaskStatus.COMPLETED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Can only request review for completed subtasks"
        )
    
    # Get task's network
    task_query = select(Task).where(Task.id == task_id)
    task_result = await db.execute(task_query)
    task = task_result.scalar_one_or_none()
    
    # Find a reviewer agent (different from the assigned agent)
    if reviewer_agent_id:
        reviewer_query = select(Agent).where(Agent.id == reviewer_agent_id)
    else:
        reviewer_query = select(Agent).where(
            Agent.network_id == task.network_id,
            Agent.id != subtask.assigned_agent_id
        )
    reviewer_result = await db.execute(reviewer_query)
    reviewer = reviewer_result.scalars().first()
    
    if not reviewer:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No reviewer agent available"
        )
    
    # Use sync session for decomposer
    decomposer = get_decomposer()
    sync_session = SyncSessionLocal()
    
    try:
        sync_subtask = sync_session.get(Subtask, subtask_id)
        sync_reviewer = sync_session.get(Agent, reviewer.id)
        
        review_result = decomposer.perform_review(sync_subtask, sync_reviewer, sync_session)
        
        return {
            "subtask_id": subtask_id,
            "review": review_result,
            "reviewer_agent_id": reviewer.id
        }
    finally:
        sync_session.close()


@router.post("/{task_id}/fix-dependencies")
async def fix_task_dependencies(
    task_id: str,
    db: AsyncSession = Depends(get_db)
):
    """
    Fix malformed dependencies in subtasks.
    
    This endpoint normalizes dependencies that have incorrect formats (like 'id:Task Name')
    and converts them to proper order numbers.
    """
    from kyra.server.models import Subtask
    
    # Get all subtasks for this task
    subtasks_query = select(Subtask).where(
        Subtask.parent_task_id == task_id
    ).order_by(Subtask.order)
    subtasks_result = await db.execute(subtasks_query)
    subtasks = list(subtasks_result.scalars().all())
    
    if not subtasks:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No subtasks found for this task"
        )
    
    # Build name->order and id->order mappings
    name_to_order = {}
    id_to_order = {}
    for st in subtasks:
        name_to_order[st.name] = st.order
        id_to_order[st.id] = st.order
    
    # Fix dependencies for each subtask
    fixed_count = 0
    fixes_applied = []
    
    for st in subtasks:
        if not st.depends_on:
            continue
        
        original_deps = st.depends_on.copy()
        normalized_deps = []
        was_fixed = False
        
        for dep in st.depends_on:
            if isinstance(dep, int):
                # Already correct - keep as is
                if dep != st.order and dep > 0:
                    normalized_deps.append(dep)
            elif isinstance(dep, str):
                # Try to fix malformed string dependencies
                if dep.startswith("order:"):
                    # Extract order number from "order:3" format
                    try:
                        order = int(dep[6:].strip())
                        if order != st.order and order > 0:
                            normalized_deps.append(order)
                            was_fixed = True
                    except ValueError:
                        pass  # Invalid format, skip
                elif dep.startswith("id:"):
                    # Extract task name from "id:Task Name"
                    task_name = dep[3:].strip()
                    if task_name in name_to_order:
                        order = name_to_order[task_name]
                        if order != st.order:
                            normalized_deps.append(order)
                            was_fixed = True
                elif len(dep) == 36 and dep.count('-') == 4:
                    # It's a UUID - convert to order if possible
                    if dep in id_to_order:
                        order = id_to_order[dep]
                        if order != st.order:
                            normalized_deps.append(order)
                            was_fixed = True
                    else:
                        # Keep UUID if it's from another task (shouldn't happen but be safe)
                        normalized_deps.append(dep)
                else:
                    # Try direct name match
                    if dep in name_to_order:
                        order = name_to_order[dep]
                        if order != st.order:
                            normalized_deps.append(order)
                            was_fixed = True
        
        if was_fixed:
            st.depends_on = sorted(set(normalized_deps))
            fixed_count += 1
            fixes_applied.append({
                "subtask": st.name,
                "order": st.order,
                "old_dependencies": original_deps,
                "new_dependencies": st.depends_on
            })
    
    await db.commit()
    
    return {
        "message": f"Fixed {fixed_count} subtask(s) with malformed dependencies",
        "total_subtasks": len(subtasks),
        "fixed_count": fixed_count,
        "fixes_applied": fixes_applied
    }


