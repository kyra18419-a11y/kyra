"""MCP server management commands."""

import asyncio
from typing import Optional

import typer
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich import box

app = typer.Typer(help="MCP server management commands")
console = Console()


def run_async(coro):
    """Helper to run async code in sync context."""
    try:
        loop = asyncio.get_event_loop()
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
    return loop.run_until_complete(coro)


@app.command("list")
def list_servers(
    enabled_only: bool = typer.Option(False, "--enabled", "-e", help="Show only enabled servers"),
    connected_only: bool = typer.Option(False, "--connected", "-c", help="Show only connected servers"),
):
    """List all MCP servers."""
    from kyra.server.database import SyncSessionLocal
    from kyra.server.models import MCPServer, MCPServerStatus
    from sqlalchemy import select
    
    with SyncSessionLocal() as session:
        query = select(MCPServer)
        
        if enabled_only:
            query = query.where(MCPServer.is_enabled == True)
        
        if connected_only:
            query = query.where(MCPServer.status == MCPServerStatus.CONNECTED)
        
        result = session.execute(query)
        servers = result.scalars().all()
        
        if not servers:
            console.print("[yellow]No MCP servers found.[/yellow]")
            console.print("\nAdd a server with: [cyan]kyra mcp add[/cyan]")
            return
        
        table = Table(title="MCP Servers", box=box.ROUNDED)
        table.add_column("Name", style="cyan")
        table.add_column("Type", style="blue")
        table.add_column("Status", style="magenta")
        table.add_column("Tools")
        table.add_column("URL/Command")
        table.add_column("Enabled")
        
        for server in servers:
            status_color = {
                MCPServerStatus.CONNECTED: "green",
                MCPServerStatus.DISCONNECTED: "yellow",
                MCPServerStatus.CONNECTING: "blue",
                MCPServerStatus.ERROR: "red"
            }.get(server.status, "white")
            
            tools_count = len(server.available_tools or [])
            endpoint = server.url if server.url else f"{server.command} {' '.join(server.args or [])}"
            
            table.add_row(
                server.name,
                server.server_type.value,
                f"[{status_color}]{server.status.value}[/{status_color}]",
                str(tools_count),
                endpoint[:50] + "..." if len(endpoint) > 50 else endpoint,
                "✓" if server.is_enabled else "✗"
            )
        
        console.print(table)


@app.command("add")
def add_server(
    name: str = typer.Option(..., "--name", "-n", help="Server name"),
    server_type: str = typer.Option("sse", "--type", "-t", help="Server type: stdio, sse, http, websocket"),
    url: Optional[str] = typer.Option(None, "--url", "-u", help="Server URL (for sse/http/websocket)"),
    command: Optional[str] = typer.Option(None, "--command", "-c", help="Command to run (for stdio)"),
    args: Optional[str] = typer.Option(None, "--args", "-a", help="Command arguments (comma-separated, for stdio)"),
    description: Optional[str] = typer.Option(None, "--description", "-d", help="Server description"),
    auto_connect: bool = typer.Option(True, "--auto-connect/--no-auto-connect", help="Auto-connect on startup"),
):
    """Add a new MCP server."""
    from kyra.server.database import SyncSessionLocal
    from kyra.server.models import MCPServer, MCPServerType, MCPServerStatus
    from sqlalchemy import select
    
    # Validate server type
    try:
        srv_type = MCPServerType(server_type)
    except ValueError:
        console.print(f"[red]Invalid server type: {server_type}[/red]")
        console.print("Valid types: stdio, sse, http, websocket")
        raise typer.Exit(1)
    
    # Validate configuration
    if srv_type == MCPServerType.STDIO:
        if not command:
            console.print("[red]STDIO server requires --command[/red]")
            raise typer.Exit(1)
    else:
        if not url:
            console.print(f"[red]{server_type.upper()} server requires --url[/red]")
            raise typer.Exit(1)
    
    with SyncSessionLocal() as session:
        # Check for duplicate name
        existing = session.execute(
            select(MCPServer).where(MCPServer.name == name)
        ).scalar_one_or_none()
        
        if existing:
            console.print(f"[red]Server with name '{name}' already exists[/red]")
            raise typer.Exit(1)
        
        # Create server
        server = MCPServer(
            name=name,
            description=description,
            server_type=srv_type,
            command=command,
            args=args.split(",") if args else None,
            url=url,
            auto_connect=auto_connect,
            status=MCPServerStatus.DISCONNECTED,
        )
        
        session.add(server)
        session.commit()
        session.refresh(server)
        
        console.print(f"[green]✓[/green] Created MCP server: [cyan]{name}[/cyan]")
        console.print(f"  ID: {server.id}")
        console.print(f"  Type: {server.server_type.value}")
        
        if server.url:
            console.print(f"  URL: {server.url}")
        if server.command:
            console.print(f"  Command: {server.command}")
        
        console.print(f"\nConnect with: [cyan]kyra mcp connect {name}[/cyan]")


@app.command("remove")
def remove_server(
    name: str = typer.Argument(..., help="Server name to remove"),
    force: bool = typer.Option(False, "--force", "-f", help="Force removal without confirmation"),
):
    """Remove an MCP server."""
    from kyra.server.database import SyncSessionLocal
    from kyra.server.models import MCPServer
    from sqlalchemy import select
    
    with SyncSessionLocal() as session:
        server = session.execute(
            select(MCPServer).where(MCPServer.name == name)
        ).scalar_one_or_none()
        
        if not server:
            console.print(f"[red]Server '{name}' not found[/red]")
            raise typer.Exit(1)
        
        if not force:
            confirm = typer.confirm(f"Remove MCP server '{name}'?")
            if not confirm:
                raise typer.Abort()
        
        session.delete(server)
        session.commit()
        
        console.print(f"[green]✓[/green] Removed MCP server: [cyan]{name}[/cyan]")


@app.command("connect")
def connect_server(
    name: str = typer.Argument(..., help="Server name to connect"),
):
    """Connect to an MCP server."""
    async def _connect():
        from kyra.server.database import AsyncSessionLocal
        from kyra.server.models import MCPServer
        from kyra.server.services.mcp_service import get_mcp_service
        from sqlalchemy import select
        
        async with AsyncSessionLocal() as session:
            result = await session.execute(
                select(MCPServer).where(MCPServer.name == name)
            )
            server = result.scalar_one_or_none()
            
            if not server:
                console.print(f"[red]Server '{name}' not found[/red]")
                return False
            
            console.print(f"Connecting to [cyan]{name}[/cyan]...")
            
            mcp_service = get_mcp_service()
            success, error = await mcp_service.connect_server(server.id)
            
            if success:
                # Refresh server data
                await session.refresh(server)
                
                console.print(f"[green]✓[/green] Connected to [cyan]{name}[/cyan]")
                
                tools_count = len(server.available_tools or [])
                resources_count = len(server.available_resources or [])
                prompts_count = len(server.available_prompts or [])
                
                console.print(f"  Tools: {tools_count}")
                console.print(f"  Resources: {resources_count}")
                console.print(f"  Prompts: {prompts_count}")
                
                return True
            else:
                console.print(f"[red]✗[/red] Failed to connect: {error}")
                return False
    
    run_async(_connect())


@app.command("disconnect")
def disconnect_server(
    name: str = typer.Argument(..., help="Server name to disconnect"),
):
    """Disconnect from an MCP server."""
    async def _disconnect():
        from kyra.server.database import AsyncSessionLocal
        from kyra.server.models import MCPServer
        from kyra.server.services.mcp_service import get_mcp_service
        from sqlalchemy import select
        
        async with AsyncSessionLocal() as session:
            result = await session.execute(
                select(MCPServer).where(MCPServer.name == name)
            )
            server = result.scalar_one_or_none()
            
            if not server:
                console.print(f"[red]Server '{name}' not found[/red]")
                return False
            
            mcp_service = get_mcp_service()
            await mcp_service.disconnect_server(server.id)
            
            console.print(f"[green]✓[/green] Disconnected from [cyan]{name}[/cyan]")
            return True
    
    run_async(_disconnect())


@app.command("tools")
def list_tools(
    name: Optional[str] = typer.Argument(None, help="Server name (optional, shows all if not specified)"),
):
    """List tools from MCP servers."""
    from kyra.server.database import SyncSessionLocal
    from kyra.server.models import MCPServer, MCPServerStatus
    from sqlalchemy import select
    
    with SyncSessionLocal() as session:
        if name:
            query = select(MCPServer).where(MCPServer.name == name)
        else:
            query = select(MCPServer).where(MCPServer.is_enabled == True)
        
        result = session.execute(query)
        servers = result.scalars().all()
        
        if not servers:
            if name:
                console.print(f"[red]Server '{name}' not found[/red]")
            else:
                console.print("[yellow]No MCP servers found.[/yellow]")
            return
        
        total_tools = 0
        
        for server in servers:
            tools = server.available_tools or []
            total_tools += len(tools)
            
            if not tools:
                if name:
                    console.print(f"[yellow]No tools available from '{server.name}'[/yellow]")
                    console.print("Connect first: [cyan]kyra mcp connect {name}[/cyan]")
                continue
            
            table = Table(
                title=f"Tools from {server.name}",
                box=box.ROUNDED,
                show_header=True
            )
            table.add_column("Name", style="cyan")
            table.add_column("Description")
            
            for tool in tools:
                table.add_row(
                    tool.get("name", ""),
                    (tool.get("description", "")[:60] + "...") if len(tool.get("description", "")) > 60 else tool.get("description", "")
                )
            
            console.print(table)
            console.print()
        
        console.print(f"[dim]Total: {total_tools} tools from {len(servers)} server(s)[/dim]")


@app.command("refresh")
def refresh_server(
    name: str = typer.Argument(..., help="Server name to refresh"),
):
    """Refresh capabilities from an MCP server."""
    async def _refresh():
        from kyra.server.database import AsyncSessionLocal
        from kyra.server.models import MCPServer
        from kyra.server.services.mcp_service import get_mcp_service
        from sqlalchemy import select
        
        async with AsyncSessionLocal() as session:
            result = await session.execute(
                select(MCPServer).where(MCPServer.name == name)
            )
            server = result.scalar_one_or_none()
            
            if not server:
                console.print(f"[red]Server '{name}' not found[/red]")
                return False
            
            console.print(f"Refreshing capabilities from [cyan]{name}[/cyan]...")
            
            mcp_service = get_mcp_service()
            success, error = await mcp_service.refresh_server_capabilities(server.id)
            
            if success:
                # Refresh server data
                await session.refresh(server)
                
                console.print(f"[green]✓[/green] Refreshed [cyan]{name}[/cyan]")
                
                tools_count = len(server.available_tools or [])
                resources_count = len(server.available_resources or [])
                prompts_count = len(server.available_prompts or [])
                
                console.print(f"  Tools: {tools_count}")
                console.print(f"  Resources: {resources_count}")
                console.print(f"  Prompts: {prompts_count}")
                
                return True
            else:
                console.print(f"[red]✗[/red] Failed to refresh: {error}")
                return False
    
    run_async(_refresh())


@app.command("info")
def server_info(
    name: str = typer.Argument(..., help="Server name"),
):
    """Show detailed information about an MCP server."""
    from kyra.server.database import SyncSessionLocal
    from kyra.server.models import MCPServer
    from sqlalchemy import select
    
    with SyncSessionLocal() as session:
        server = session.execute(
            select(MCPServer).where(MCPServer.name == name)
        ).scalar_one_or_none()
        
        if not server:
            console.print(f"[red]Server '{name}' not found[/red]")
            raise typer.Exit(1)
        
        status_color = {
            "connected": "green",
            "disconnected": "yellow",
            "connecting": "blue",
            "error": "red"
        }.get(server.status.value, "white")
        
        info = f"""[bold cyan]{server.name}[/bold cyan]

[bold]Configuration[/bold]
  ID: {server.id}
  Type: {server.server_type.value}
  Status: [{status_color}]{server.status.value}[/{status_color}]
  Enabled: {"Yes" if server.is_enabled else "No"}
  Auto-connect: {"Yes" if server.auto_connect else "No"}
  Timeout: {server.timeout_seconds}s

[bold]Connection[/bold]"""
        
        if server.url:
            info += f"\n  URL: {server.url}"
        if server.command:
            info += f"\n  Command: {server.command}"
            if server.args:
                info += f"\n  Args: {' '.join(server.args)}"
        
        if server.last_connected_at:
            info += f"\n  Last Connected: {server.last_connected_at}"
        
        if server.last_error:
            info += f"\n  Last Error: [red]{server.last_error}[/red]"
        
        info += f"""

[bold]Capabilities[/bold]
  Tools: {len(server.available_tools or [])}
  Resources: {len(server.available_resources or [])}
  Prompts: {len(server.available_prompts or [])}

[bold]Timestamps[/bold]
  Created: {server.created_at}
  Updated: {server.updated_at}
"""
        
        console.print(Panel(info, title="MCP Server Info", border_style="cyan"))


@app.command("enable")
def enable_server(
    name: str = typer.Argument(..., help="Server name to enable"),
):
    """Enable an MCP server."""
    from kyra.server.database import SyncSessionLocal
    from kyra.server.models import MCPServer
    from sqlalchemy import select
    
    with SyncSessionLocal() as session:
        server = session.execute(
            select(MCPServer).where(MCPServer.name == name)
        ).scalar_one_or_none()
        
        if not server:
            console.print(f"[red]Server '{name}' not found[/red]")
            raise typer.Exit(1)
        
        server.is_enabled = True
        session.commit()
        
        console.print(f"[green]✓[/green] Enabled MCP server: [cyan]{name}[/cyan]")


@app.command("disable")
def disable_server(
    name: str = typer.Argument(..., help="Server name to disable"),
):
    """Disable an MCP server."""
    from kyra.server.database import SyncSessionLocal
    from kyra.server.models import MCPServer
    from sqlalchemy import select
    
    with SyncSessionLocal() as session:
        server = session.execute(
            select(MCPServer).where(MCPServer.name == name)
        ).scalar_one_or_none()
        
        if not server:
            console.print(f"[red]Server '{name}' not found[/red]")
            raise typer.Exit(1)
        
        server.is_enabled = False
        session.commit()
        
        console.print(f"[green]✓[/green] Disabled MCP server: [cyan]{name}[/cyan]")


# ============================================
# PRESET COMMANDS
# ============================================

@app.command("catalog")
def list_catalog(
    category: Optional[str] = typer.Option(None, "--category", "-c", help="Filter by category"),
    search: Optional[str] = typer.Option(None, "--search", "-s", help="Search query"),
):
    """Browse available MCP server presets."""
    from kyra.server.services.mcp_presets import (
        get_all_presets,
        get_presets_by_category,
        search_presets,
        get_preset_categories,
        PresetCategory,
    )
    from kyra.server.database import SyncSessionLocal
    from kyra.server.models import MCPServer
    from sqlalchemy import select
    
    # Get installed servers
    with SyncSessionLocal() as session:
        result = session.execute(select(MCPServer.name))
        installed_names = {row[0] for row in result.fetchall()}
    
    # Get presets
    if search:
        presets = search_presets(search)
    elif category:
        try:
            cat = PresetCategory(category)
            presets = get_presets_by_category(cat)
        except ValueError:
            console.print(f"[red]Invalid category: {category}[/red]")
            console.print("Available categories: official, productivity, development, data, web, ai, utilities")
            raise typer.Exit(1)
    else:
        presets = get_all_presets()
    
    if not presets:
        console.print("[yellow]No presets found.[/yellow]")
        return
    
    table = Table(title="MCP Server Catalog", box=box.ROUNDED)
    table.add_column("Name", style="cyan")
    table.add_column("Category", style="magenta")
    table.add_column("Description", max_width=40)
    table.add_column("Status")
    table.add_column("Config")
    
    for preset in presets:
        status = "[green]✓ Installed[/green]" if preset["name"] in installed_names else "[dim]Available[/dim]"
        config = "[yellow]Required[/yellow]" if preset.get("requires_config") else "[dim]None[/dim]"
        cat = preset["category"].value if hasattr(preset["category"], "value") else preset["category"]
        
        table.add_row(
            preset["name"],
            cat,
            preset["description"][:40] + "..." if len(preset["description"]) > 40 else preset["description"],
            status,
            config
        )
    
    console.print(table)
    console.print(f"\n[dim]Total: {len(presets)} presets[/dim]")
    console.print("\n[dim]Install with:[/dim] [cyan]kyra mcp install <preset-id>[/cyan]")


@app.command("categories")
def list_categories():
    """List preset categories."""
    from kyra.server.services.mcp_presets import get_preset_categories
    
    categories = get_preset_categories()
    
    table = Table(title="Preset Categories", box=box.ROUNDED)
    table.add_column("Category", style="cyan")
    table.add_column("Description")
    table.add_column("Count", justify="right")
    
    for cat in categories:
        table.add_row(cat["id"], cat["description"], str(cat["count"]))
    
    console.print(table)


@app.command("install")
def install_preset(
    preset_id: str = typer.Argument(..., help="Preset ID to install"),
    no_connect: bool = typer.Option(False, "--no-connect", help="Don't auto-connect after install"),
):
    """Install an MCP server from the catalog."""
    from kyra.server.services.mcp_presets import get_preset_by_id
    from kyra.server.database import SyncSessionLocal
    from kyra.server.models import MCPServer, MCPServerType
    from sqlalchemy import select
    
    preset = get_preset_by_id(preset_id)
    
    if not preset:
        console.print(f"[red]Preset '{preset_id}' not found[/red]")
        console.print("Use [cyan]kyra mcp catalog[/cyan] to see available presets")
        raise typer.Exit(1)
    
    with SyncSessionLocal() as session:
        # Check if already installed
        existing = session.execute(
            select(MCPServer).where(MCPServer.name == preset["name"])
        ).scalar_one_or_none()
        
        if existing:
            console.print(f"[yellow]Server '{preset['name']}' is already installed[/yellow]")
            raise typer.Exit(1)
        
        # Check for required config
        if preset.get("requires_config"):
            console.print(f"[yellow]This preset requires configuration.[/yellow]")
            console.print("\n[bold]Required configuration:[/bold]")
            for field in preset.get("config_fields", []):
                req = "[red]*[/red]" if field.get("required") else ""
                console.print(f"  - {field['name']}{req}: {field['description']}")
            
            console.print("\n[dim]Set environment variables before installing, or configure in the dashboard.[/dim]")
            
            # Check if env vars are set
            import os
            missing = []
            for field in preset.get("config_fields", []):
                if field.get("required") and field["type"] == "env":
                    if not os.environ.get(field["name"]):
                        missing.append(field["name"])
            
            if missing:
                console.print(f"\n[red]Missing required environment variables:[/red] {', '.join(missing)}")
                raise typer.Exit(1)
        
        # Create server
        server = MCPServer(
            name=preset["name"],
            description=preset["description"],
            server_type=MCPServerType(preset["server_type"]),
            command=preset["command"],
            args=preset["args"],
            is_enabled=True,
            auto_connect=not no_connect,
        )
        
        session.add(server)
        session.commit()
        session.refresh(server)
        
        console.print(f"[green]✓[/green] Installed [cyan]{preset['name']}[/cyan]")
        console.print(f"  ID: {server.id}")
        console.print(f"  Type: {server.server_type.value}")
        
        if not no_connect:
            console.print(f"\n[dim]Connect with:[/dim] [cyan]kyra mcp connect {preset['name']}[/cyan]")


@app.command("uninstall")
def uninstall_preset(
    preset_id: str = typer.Argument(..., help="Preset ID to uninstall"),
    force: bool = typer.Option(False, "--force", "-f", help="Force removal without confirmation"),
):
    """Uninstall an MCP server preset."""
    from kyra.server.services.mcp_presets import get_preset_by_id
    from kyra.server.database import SyncSessionLocal
    from kyra.server.models import MCPServer
    from sqlalchemy import select
    
    preset = get_preset_by_id(preset_id)
    
    if not preset:
        console.print(f"[red]Preset '{preset_id}' not found[/red]")
        raise typer.Exit(1)
    
    with SyncSessionLocal() as session:
        server = session.execute(
            select(MCPServer).where(MCPServer.name == preset["name"])
        ).scalar_one_or_none()
        
        if not server:
            console.print(f"[yellow]Preset '{preset['name']}' is not installed[/yellow]")
            raise typer.Exit(1)
        
        if not force:
            confirm = typer.confirm(f"Uninstall '{preset['name']}'?")
            if not confirm:
                raise typer.Abort()
        
        session.delete(server)
        session.commit()
        
        console.print(f"[green]✓[/green] Uninstalled [cyan]{preset['name']}[/cyan]")


@app.command("preset-info")
def preset_info(
    preset_id: str = typer.Argument(..., help="Preset ID to show info for"),
):
    """Show detailed information about a preset."""
    from kyra.server.services.mcp_presets import get_preset_by_id
    from kyra.server.database import SyncSessionLocal
    from kyra.server.models import MCPServer
    from sqlalchemy import select
    
    preset = get_preset_by_id(preset_id)
    
    if not preset:
        console.print(f"[red]Preset '{preset_id}' not found[/red]")
        raise typer.Exit(1)
    
    # Check if installed
    with SyncSessionLocal() as session:
        server = session.execute(
            select(MCPServer).where(MCPServer.name == preset["name"])
        ).scalar_one_or_none()
        is_installed = server is not None
    
    cat = preset["category"].value if hasattr(preset["category"], "value") else preset["category"]
    
    info = f"""[bold cyan]{preset["name"]}[/bold cyan]
[dim]{preset["id"]}[/dim]

[bold]Description[/bold]
{preset["description"]}

[bold]Details[/bold]
  Category: {cat}
  Type: {preset["server_type"]}
  Status: {"[green]Installed[/green]" if is_installed else "[dim]Not installed[/dim]"}
  Popularity: {preset.get("popularity", 0)}%

[bold]Connection[/bold]
  Command: {preset["command"]}
  Args: {' '.join(preset["args"])}

[bold]Tags[/bold]
  {', '.join(preset.get("tags", []))}
"""
    
    if preset.get("requires_config"):
        info += "\n[bold]Configuration Required[/bold]"
        for field in preset.get("config_fields", []):
            req = " [red](required)[/red]" if field.get("required") else ""
            info += f"\n  - {field['name']}{req}: {field['description']}"
    
    if preset.get("homepage"):
        info += f"\n\n[bold]Homepage[/bold]\n  {preset['homepage']}"
    
    console.print(Panel(info, title="MCP Preset Info", border_style="cyan"))

