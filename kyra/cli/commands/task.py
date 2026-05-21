"""Task management commands."""

import typer
from rich.console import Console
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.panel import Panel

from kyra import KyraClient
from kyra.client.config import ClientConfig

app = typer.Typer(help="Task management")
console = Console()

RUN_MODES = ["direct", "decompose", "manual"]


def get_client() -> KyraClient:
    """Get configured client."""
    config = ClientConfig.from_file()
    return KyraClient(config=config)


def get_status_style(status: str) -> str:
    """Get style for status."""
    return {
        "pending": "blue",
        "decomposing": "cyan",
        "ready": "magenta",
        "running": "yellow",
        "completed": "green",
        "failed": "red",
        "cancelled": "dim",
        "in_review": "cyan",
        "approved": "green",
        "rejected": "red",
    }.get(status, "white")


@app.command("list")
def list_tasks(
    network_id: str = typer.Option(None, "--network", "-o", help="Filter by network ID"),
    status: str = typer.Option(None, "--status", "-s", help="Filter by status"),
    limit: int = typer.Option(20, "--limit", "-l", help="Number of tasks to show"),
):
    """List tasks."""
    with get_client() as client:
        result = client.tasks.list(network_id=network_id, status=status, limit=limit)
        
        if not result["items"]:
            console.print("[dim]No tasks found.[/dim]")
            return
        
        table = Table(title="Tasks")
        table.add_column("ID", style="dim")
        table.add_column("Name", style="cyan", max_width=40)
        table.add_column("Status")
        table.add_column("Duration", justify="right")
        
        for task in result["items"]:
            status_style = get_status_style(task["status"])
            
            duration = "-"
            if task.get("duration_seconds"):
                secs = task["duration_seconds"]
                if secs < 60:
                    duration = f"{secs:.1f}s"
                else:
                    duration = f"{secs/60:.1f}m"
            
            table.add_row(
                task["id"][:8] + "...",
                task["name"][:40],
                f"[{status_style}]{task['status']}[/{status_style}]",
                duration,
            )
        
        console.print(table)
        console.print(f"\n[dim]Showing {len(result['items'])} of {result['total']} tasks[/dim]")


@app.command("create")
def create_task(
    description: str = typer.Argument(..., help="Task description"),
    network_id: str = typer.Option(..., "--network", "-o", help="Network ID"),
    name: str = typer.Option(None, "--name", "-n", help="Task name (optional)"),
    mode: str = typer.Option("direct", "--mode", "-m", help=f"Run mode: {', '.join(RUN_MODES)}"),
    agent_id: str = typer.Option(None, "--agent", "-a", help="Specific agent ID (for direct mode)"),
    wait: bool = typer.Option(False, "--wait", "-w", help="Wait for completion"),
    timeout: int = typer.Option(300, "--timeout", "-t", help="Wait timeout in seconds"),
):
    """Create and run a new task."""
    if mode not in RUN_MODES:
        console.print(f"[red]Invalid mode:[/red] {mode}. Use one of: {', '.join(RUN_MODES)}")
        raise typer.Exit(1)
    
    with get_client() as client:
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console,
            transient=True,
        ) as progress:
            if mode == "decompose":
                progress.add_task("Creating and decomposing task...", total=None)
            else:
                progress.add_task("Creating task...", total=None)
            
            task = client.tasks.create(
                description=description,
                network_id=network_id,
                name=name,
                agent_id=agent_id,
                run_mode=mode,
            )
        
        console.print(f"[green]✓[/green] Created task: [bold]{task['name']}[/bold]")
        console.print(f"  ID: {task['id']}")
        console.print(f"  Status: [{get_status_style(task['status'])}]{task['status']}[/{get_status_style(task['status'])}]")
        console.print(f"  Mode: {mode}")
        
        # For decompose mode, show subtasks
        if mode == "decompose":
            # Wait for decomposition to complete
            with Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                console=console,
            ) as progress:
                progress.add_task("Waiting for decomposition...", total=None)
                task = client.tasks.wait(task["id"], timeout=60)
            
            if task["status"] == "ready":
                subtasks_result = client.tasks.get_subtasks(task["id"])
                subtasks = subtasks_result.get("subtasks", [])
                
                console.print(f"\n[bold]Subtasks ({len(subtasks)}):[/bold]")
                for i, st in enumerate(subtasks, 1):
                    deps = st.get("depends_on") or []
                    dep_str = f" [dim](depends on: {', '.join(deps)})[/dim]" if deps else ""
                    console.print(f"  {i}. {st['name']}{dep_str}")
                
                console.print(f"\n[dim]Run subtasks with: kyra task run-all {task['id'][:8]}[/dim]")
        
        elif wait and mode == "direct":
            console.print()
            with Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                console=console,
            ) as progress:
                progress.add_task("Waiting for task to complete...", total=None)
                
                try:
                    result = client.tasks.wait(task["id"], timeout=timeout)
                except TimeoutError:
                    console.print("[red]Task timed out[/red]")
                    return
            
            console.print()
            if result["status"] == "completed":
                console.print("[green]✓ Task completed[/green]")
                if result.get("result", {}).get("output"):
                    console.print("\n[bold]Output:[/bold]")
                    console.print(result["result"]["output"])
            elif result["status"] == "failed":
                console.print(f"[red]✗ Task failed[/red]")
                if result.get("error"):
                    console.print(f"Error: {result['error']}")


@app.command("get")
def get_task(
    task_id: str = typer.Argument(..., help="Task ID"),
    show_subtasks: bool = typer.Option(False, "--subtasks", "-s", help="Show subtasks"),
    show_messages: bool = typer.Option(False, "--messages", "-m", help="Show agent messages"),
):
    """Get task details."""
    with get_client() as client:
        task = client.tasks.get(task_id)
        
        status_style = get_status_style(task["status"])
        
        console.print(f"[bold]{task['name']}[/bold] [{status_style}]{task['status']}[/{status_style}]")
        console.print(f"  ID: {task['id']}")
        console.print(f"  Description: {task['description'][:100]}...")
        console.print(f"  Network: {task['network_id']}")
        if task.get("agent_id"):
            console.print(f"  Agent: {task['agent_id']}")
        console.print(f"  Created: {task['created_at']}")
        
        if task.get("duration_seconds"):
            console.print(f"  Duration: {task['duration_seconds']:.1f}s")
        
        if task.get("result", {}).get("output"):
            console.print("\n[bold]Output:[/bold]")
            output = task["result"]["output"]
            if len(output) > 500:
                console.print(output[:500] + "...")
                console.print(f"[dim]({len(output) - 500} more characters)[/dim]")
            else:
                console.print(output)
        
        if task.get("error"):
            console.print(f"\n[red]Error:[/red] {task['error']}")
        
        # Show subtasks if requested
        if show_subtasks:
            subtasks_result = client.tasks.get_subtasks(task_id)
            subtasks = subtasks_result.get("subtasks", [])
            
            if subtasks:
                console.print(f"\n[bold]Subtasks ({len(subtasks)}):[/bold]")
                for st in subtasks:
                    st_style = get_status_style(st["status"])
                    deps = st.get("depends_on") or []
                    dep_str = f" [dim]depends: {', '.join(deps)}[/dim]" if deps else ""
                    console.print(f"  [{st_style}]●[/{st_style}] {st['name']}{dep_str}")
        
        # Show messages if requested
        if show_messages:
            messages_result = client.tasks.get_messages(task_id)
            messages = messages_result.get("messages", [])
            
            if messages:
                console.print(f"\n[bold]Agent Messages ({len(messages)}):[/bold]")
                for msg in messages[-10:]:  # Show last 10
                    msg_type = msg.get("message_type", "info")
                    console.print(f"  [{msg_type}] {msg.get('content', '')[:80]}")


@app.command("status")
def task_status(
    task_id: str = typer.Argument(..., help="Task ID"),
):
    """Get task status."""
    with get_client() as client:
        task = client.tasks.get(task_id)
        
        status_style = get_status_style(task["status"])
        console.print(f"Task {task_id[:8]}... is [{status_style}]{task['status']}[/{status_style}]")
        
        # Show subtask summary if decomposed
        try:
            subtasks_result = client.tasks.get_subtasks(task_id)
            subtasks = subtasks_result.get("subtasks", [])
            
            if subtasks:
                completed = sum(1 for st in subtasks if st["status"] in ["completed", "approved"])
                running = sum(1 for st in subtasks if st["status"] == "running")
                pending = sum(1 for st in subtasks if st["status"] == "pending")
                failed = sum(1 for st in subtasks if st["status"] in ["failed", "rejected"])
                
                console.print(f"  Subtasks: {len(subtasks)} total")
                console.print(f"    [green]✓ {completed}[/green] completed, "
                            f"[yellow]⟳ {running}[/yellow] running, "
                            f"[blue]○ {pending}[/blue] pending, "
                            f"[red]✗ {failed}[/red] failed")
        except Exception:
            pass


@app.command("decompose")
def decompose_task(
    task_id: str = typer.Argument(..., help="Task ID"),
):
    """Decompose a task into subtasks."""
    with get_client() as client:
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console,
        ) as progress:
            progress.add_task("Decomposing task...", total=None)
            result = client.tasks.decompose(task_id)
        
        subtasks = result.get("subtasks", [])
        console.print(f"[green]✓[/green] Task decomposed into {len(subtasks)} subtasks:")
        
        for i, st in enumerate(subtasks, 1):
            deps = st.get("depends_on") or []
            dep_str = f" [dim](depends on: {', '.join(deps)})[/dim]" if deps else ""
            console.print(f"  {i}. {st['name']}{dep_str}")
        
        console.print(f"\n[dim]Run all subtasks with: kyra task run-all {task_id[:8]}[/dim]")


@app.command("subtasks")
def list_subtasks(
    task_id: str = typer.Argument(..., help="Task ID"),
):
    """List subtasks for a task."""
    with get_client() as client:
        result = client.tasks.get_subtasks(task_id)
        subtasks = result.get("subtasks", [])
        
        if not subtasks:
            console.print("[dim]No subtasks found. Task may not be decomposed.[/dim]")
            return
        
        table = Table(title=f"Subtasks for Task {task_id[:8]}...")
        table.add_column("#", style="dim", width=3)
        table.add_column("Name", style="cyan", max_width=35)
        table.add_column("Status")
        table.add_column("Agent", style="dim")
        table.add_column("Dependencies", style="dim")
        
        for st in subtasks:
            status_style = get_status_style(st["status"])
            deps = st.get("depends_on") or []
            dep_str = ", ".join(deps) if deps else "-"
            agent = st.get("assigned_agent_id", "-")
            if agent and len(agent) > 8:
                agent = agent[:8] + "..."
            
            table.add_row(
                str(st.get("order", 0)),
                st["name"][:35],
                f"[{status_style}]{st['status']}[/{status_style}]",
                agent,
                dep_str[:20],
            )
        
        console.print(table)
        
        # Show summary
        completed = sum(1 for st in subtasks if st["status"] in ["completed", "approved"])
        console.print(f"\n[dim]{completed}/{len(subtasks)} completed[/dim]")


@app.command("run-subtask")
def run_subtask(
    task_id: str = typer.Argument(..., help="Task ID"),
    subtask_id: str = typer.Argument(..., help="Subtask ID"),
    wait: bool = typer.Option(False, "--wait", "-w", help="Wait for completion"),
):
    """Execute a specific subtask."""
    with get_client() as client:
        result = client.tasks.execute_subtask(task_id, subtask_id)
        
        console.print(f"[green]✓[/green] Subtask execution started")
        console.print(f"  Subtask: {result.get('name', subtask_id[:8])}")
        console.print(f"  Status: [{get_status_style(result['status'])}]{result['status']}[/{get_status_style(result['status'])}]")


@app.command("run-all")
def run_all_subtasks(
    task_id: str = typer.Argument(..., help="Task ID"),
    wait: bool = typer.Option(True, "--wait/--no-wait", help="Wait for all subtasks to complete"),
    timeout: int = typer.Option(600, "--timeout", "-t", help="Wait timeout in seconds"),
):
    """Run all subtasks respecting dependencies."""
    with get_client() as client:
        # Start execution
        console.print(f"[cyan]Starting subtask execution...[/cyan]")
        result = client.tasks.run_all_subtasks(task_id)
        
        console.print(f"[green]✓[/green] {result.get('message', 'Subtask execution started')}")
        
        if wait:
            console.print()
            with Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                console=console,
            ) as progress:
                p_task = progress.add_task("Running subtasks...", total=None)
                
                try:
                    # Poll for completion
                    import time
                    start = time.time()
                    
                    while time.time() - start < timeout:
                        task = client.tasks.get(task_id)
                        subtasks_result = client.tasks.get_subtasks(task_id)
                        subtasks = subtasks_result.get("subtasks", [])
                        
                        completed = sum(1 for st in subtasks if st["status"] in ["completed", "approved"])
                        running = sum(1 for st in subtasks if st["status"] == "running")
                        total = len(subtasks)
                        
                        progress.update(
                            p_task, 
                            description=f"Running subtasks... ({completed}/{total} done, {running} running)"
                        )
                        
                        # Check if task is done
                        if task["status"] in ["completed", "failed", "cancelled"]:
                            break
                        
                        # Check if all subtasks are done
                        if subtasks:
                            all_done = all(
                                st["status"] in ["completed", "failed", "approved", "rejected"]
                                for st in subtasks
                            )
                            if all_done:
                                break
                        
                        time.sleep(3)
                    
                except TimeoutError:
                    console.print("[red]Timeout waiting for subtasks[/red]")
                    return
            
            # Show final status
            console.print()
            task = client.tasks.get(task_id)
            status_style = get_status_style(task["status"])
            console.print(f"Task status: [{status_style}]{task['status']}[/{status_style}]")
            
            # Show subtask results
            subtasks_result = client.tasks.get_subtasks(task_id)
            subtasks = subtasks_result.get("subtasks", [])
            
            console.print(f"\n[bold]Subtask Results:[/bold]")
            for st in subtasks:
                st_style = get_status_style(st["status"])
                symbol = "✓" if st["status"] in ["completed", "approved"] else "✗" if st["status"] in ["failed", "rejected"] else "○"
                console.print(f"  [{st_style}]{symbol}[/{st_style}] {st['name']}: [{st_style}]{st['status']}[/{st_style}]")
            
            # Show final output if available
            if task.get("result", {}).get("output"):
                console.print("\n[bold]Final Output:[/bold]")
                output = task["result"]["output"]
                if len(output) > 1000:
                    console.print(output[:1000] + "...")
                else:
                    console.print(output)


@app.command("messages")
def list_messages(
    task_id: str = typer.Argument(..., help="Task ID"),
    limit: int = typer.Option(20, "--limit", "-l", help="Number of messages to show"),
):
    """List agent messages for a task."""
    with get_client() as client:
        result = client.tasks.get_messages(task_id)
        messages = result.get("messages", [])
        
        if not messages:
            console.print("[dim]No messages found.[/dim]")
            return
        
        console.print(f"[bold]Agent Messages ({len(messages)} total):[/bold]\n")
        
        for msg in messages[-limit:]:
            msg_type = msg.get("message_type", "info")
            from_agent = msg.get("from_agent_id", "system")[:8] if msg.get("from_agent_id") else "system"
            
            type_style = {
                "task_start": "cyan",
                "task_complete": "green",
                "task_failed": "red",
                "review_request": "yellow",
                "review_complete": "green",
                "approval": "green",
                "rejection": "red",
                "notification": "blue",
            }.get(msg_type, "white")
            
            console.print(f"[{type_style}]●[/{type_style}] [{type_style}]{msg_type}[/{type_style}] [dim]from {from_agent}[/dim]")
            console.print(f"  {msg.get('content', '')[:100]}")
            console.print()


@app.command("continue")
def continue_task(
    task_id: str = typer.Argument(..., help="Task ID"),
    message: str = typer.Argument(..., help="Continuation message"),
    wait: bool = typer.Option(False, "--wait", "-w", help="Wait for completion"),
):
    """Continue a completed or failed task."""
    with get_client() as client:
        task = client.tasks.continue_task(task_id, message)
        
        console.print(f"[green]✓[/green] Continued task: {task['name']}")
        console.print(f"  Status: {task['status']}")
        
        if wait:
            with Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                console=console,
            ) as progress:
                progress.add_task("Waiting for task...", total=None)
                result = client.tasks.wait(task["id"])
            
            if result["status"] == "completed":
                console.print("[green]✓ Task completed[/green]")
                if result.get("result", {}).get("output"):
                    console.print(result["result"]["output"])


@app.command("cancel")
def cancel_task(
    task_id: str = typer.Argument(..., help="Task ID"),
):
    """Cancel a running or pending task."""
    with get_client() as client:
        task = client.tasks.cancel(task_id)
        console.print(f"[green]✓[/green] Cancelled task: {task['name']}")


@app.command("review")
def request_review(
    task_id: str = typer.Argument(..., help="Task ID"),
    subtask_id: str = typer.Argument(..., help="Subtask ID"),
    reviewer: str = typer.Option(None, "--reviewer", "-r", help="Specific reviewer agent ID"),
):
    """Request a review for a completed subtask."""
    with get_client() as client:
        result = client.tasks.request_review(task_id, subtask_id, reviewer)
        
        console.print(f"[green]✓[/green] Review requested")
        console.print(f"  Reviewer: {result.get('reviewer_id', 'auto-assigned')[:8]}...")
        console.print(f"  Status: {result.get('status', 'in_review')}")
