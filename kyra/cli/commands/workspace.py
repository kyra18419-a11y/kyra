"""Workspace management commands."""

import typer
from rich.console import Console
from rich.table import Table
from rich.tree import Tree
from rich.syntax import Syntax

from kyra import KyraClient
from kyra.client.config import ClientConfig

app = typer.Typer(help="Workspace file management")
console = Console()


def get_client() -> KyraClient:
    """Get configured client."""
    config = ClientConfig.from_file()
    return KyraClient(config=config)


@app.command("list")
def list_workspaces():
    """List all task workspaces."""
    with get_client() as client:
        result = client.workspace.list_task_workspaces()
        workspaces = result.get("workspaces", [])
        
        if not workspaces:
            console.print("[dim]No task workspaces found.[/dim]")
            console.print("[dim]Workspaces are created when tasks use file tools.[/dim]")
            return
        
        table = Table(title="Task Workspaces")
        table.add_column("Task ID", style="cyan")
        table.add_column("Path", style="dim")
        table.add_column("Files", justify="right")
        table.add_column("Size", justify="right")
        
        for ws in workspaces:
            table.add_row(
                ws.get("task_id", "unknown")[:12] + "...",
                ws.get("path", ""),
                str(ws.get("file_count", 0)),
                ws.get("size", "-"),
            )
        
        console.print(table)
        console.print(f"\n[dim]Total: {len(workspaces)} workspaces[/dim]")


@app.command("info")
def workspace_info(
    task_id: str = typer.Option(None, "--task", "-t", help="Task ID for specific workspace"),
):
    """Get workspace information."""
    with get_client() as client:
        result = client.workspace.get_info(task_id=task_id)
        
        console.print(f"[bold]Workspace Info[/bold]")
        console.print(f"  Path: {result.get('path', 'N/A')}")
        if task_id:
            console.print(f"  Task ID: {result.get('task_id', 'N/A')}")
        console.print(f"  Items: {result.get('total_items', 0)}")
        
        contents = result.get("contents", [])
        if contents:
            console.print(f"\n[bold]Contents:[/bold]")
            for item in contents[:20]:
                icon = "📁" if item.get("type") == "directory" else "📄"
                size = f" ({item.get('size', 0)} bytes)" if item.get("type") == "file" else ""
                console.print(f"  {icon} {item['name']}{size}")
            
            if len(contents) > 20:
                console.print(f"  [dim]... and {len(contents) - 20} more[/dim]")


@app.command("browse")
def browse_workspace(
    path: str = typer.Argument(".", help="Directory path to browse"),
    task_id: str = typer.Option(None, "--task", "-t", help="Task ID for specific workspace"),
):
    """Browse workspace directory."""
    with get_client() as client:
        result = client.workspace.browse(path=path, task_id=task_id)
        
        if "error" in result:
            console.print(f"[red]Error:[/red] {result['error']}")
            raise typer.Exit(1)
        
        entries = result.get("entries", [])
        
        console.print(f"[bold]Browsing:[/bold] {result.get('workspace_root', '')}/{path}")
        if task_id:
            console.print(f"[dim]Task: {task_id[:12]}...[/dim]")
        console.print()
        
        if not entries:
            console.print("[dim]Empty directory[/dim]")
            return
        
        table = Table(show_header=True, header_style="dim")
        table.add_column("Name")
        table.add_column("Type", width=10)
        table.add_column("Size", justify="right", width=10)
        table.add_column("Lines", justify="right", width=8)
        
        # Sort: directories first, then files
        dirs = sorted([e for e in entries if e.get("type") == "directory"], key=lambda x: x["name"])
        files = sorted([e for e in entries if e.get("type") == "file"], key=lambda x: x["name"])
        
        for entry in dirs + files:
            name = entry["name"]
            if entry.get("type") == "directory":
                name = f"[cyan]{name}/[/cyan]"
            
            size = "-"
            if entry.get("size"):
                size = f"{entry['size']:,}"
            
            lines = str(entry.get("lines", "-")) if entry.get("lines") else "-"
            
            table.add_row(
                name,
                entry.get("type", "unknown"),
                size,
                lines,
            )
        
        console.print(table)
        console.print(f"\n[dim]{len(entries)} items[/dim]")


@app.command("cat")
def read_file(
    path: str = typer.Argument(..., help="File path to read"),
    start: int = typer.Option(None, "--start", "-s", help="Starting line (1-indexed)"),
    end: int = typer.Option(None, "--end", "-e", help="Ending line"),
    task_id: str = typer.Option(None, "--task", "-t", help="Task ID for specific workspace"),
):
    """Read a file from workspace."""
    with get_client() as client:
        # Get file info first for syntax highlighting
        result = client.workspace.read_file(path, start_line=start, end_line=end)
        
        if "error" in result:
            console.print(f"[red]Error:[/red] {result['error']}")
            raise typer.Exit(1)
        
        content = result.get("content", "")
        if not content and "lines" in result:
            content = "\n".join(result["lines"])
        
        # Try to detect file type for syntax highlighting
        ext = path.split(".")[-1] if "." in path else ""
        lexer_map = {
            "py": "python",
            "js": "javascript",
            "ts": "typescript",
            "json": "json",
            "yaml": "yaml",
            "yml": "yaml",
            "md": "markdown",
            "html": "html",
            "css": "css",
            "sh": "bash",
            "bash": "bash",
            "sql": "sql",
            "rs": "rust",
            "go": "go",
            "java": "java",
        }
        
        lexer = lexer_map.get(ext, "text")
        
        info = result.get("info", {})
        console.print(f"[dim]File: {path}[/dim]")
        if info.get("lines"):
            console.print(f"[dim]Lines: {info['lines']}[/dim]")
        console.print()
        
        syntax = Syntax(content, lexer, line_numbers=True, theme="monokai")
        console.print(syntax)


@app.command("write")
def write_file(
    path: str = typer.Argument(..., help="File path to write"),
    content: str = typer.Option(None, "--content", "-c", help="Content to write"),
    append: bool = typer.Option(False, "--append", "-a", help="Append to file instead of overwriting"),
    task_id: str = typer.Option(None, "--task", "-t", help="Task ID for specific workspace"),
):
    """Write content to a file."""
    if content is None:
        console.print("Enter content (Ctrl+D to finish):")
        import sys
        content = sys.stdin.read()
    
    with get_client() as client:
        result = client.workspace.write_file(path, content, append=append)
        
        if "error" in result:
            console.print(f"[red]Error:[/red] {result['error']}")
            raise typer.Exit(1)
        
        action = "Appended to" if append else "Wrote"
        console.print(f"[green]✓[/green] {action} file: {path}")
        console.print(f"  Bytes written: {result.get('bytes_written', len(content))}")


@app.command("mkdir")
def make_directory(
    path: str = typer.Argument(..., help="Directory path to create"),
    task_id: str = typer.Option(None, "--task", "-t", help="Task ID for specific workspace"),
):
    """Create a directory."""
    with get_client() as client:
        result = client.workspace.create_directory(path)
        
        if "error" in result:
            console.print(f"[red]Error:[/red] {result['error']}")
            raise typer.Exit(1)
        
        console.print(f"[green]✓[/green] Created directory: {path}")


@app.command("rm")
def remove_file(
    path: str = typer.Argument(..., help="Path to delete"),
    recursive: bool = typer.Option(False, "--recursive", "-r", help="Delete directories recursively"),
    force: bool = typer.Option(False, "--force", "-f", help="Skip confirmation"),
    task_id: str = typer.Option(None, "--task", "-t", help="Task ID for specific workspace"),
):
    """Delete a file or directory."""
    with get_client() as client:
        # Check if it's a file or directory
        info = client.workspace.get_file_info(path)
        
        is_dir = info.get("type") == "directory"
        
        if not force:
            item_type = "directory" if is_dir else "file"
            confirm = typer.confirm(f"Delete {item_type} '{path}'?")
            if not confirm:
                raise typer.Abort()
        
        if is_dir:
            result = client.workspace.delete_directory(path, recursive=recursive)
        else:
            result = client.workspace.delete_file(path)
        
        if "error" in result:
            console.print(f"[red]Error:[/red] {result['error']}")
            raise typer.Exit(1)
        
        console.print(f"[green]✓[/green] Deleted: {path}")


@app.command("tree")
def show_tree(
    path: str = typer.Argument(".", help="Root path"),
    depth: int = typer.Option(3, "--depth", "-d", help="Maximum depth"),
    task_id: str = typer.Option(None, "--task", "-t", help="Task ID for specific workspace"),
):
    """Show directory tree."""
    with get_client() as client:
        result = client.workspace.get_tree(path=path, max_depth=depth)
        
        if "error" in result:
            console.print(f"[red]Error:[/red] {result['error']}")
            raise typer.Exit(1)
        
        root_path = result.get("workspace_root", "workspace")
        tree = Tree(f"[bold]{root_path}[/bold]")
        
        def add_entries(parent_tree, entries):
            for entry in entries:
                name = entry["name"]
                if entry["type"] == "directory":
                    branch = parent_tree.add(f"[cyan]{name}/[/cyan]")
                    if "children" in entry:
                        add_entries(branch, entry["children"])
                else:
                    size = entry.get("size", 0)
                    parent_tree.add(f"{name} [dim]({size} bytes)[/dim]")
        
        entries = result.get("entries", [])
        add_entries(tree, entries)
        
        console.print(tree)

