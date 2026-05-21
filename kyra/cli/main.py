"""Main CLI entry point."""

import typer
from rich.console import Console
from rich.table import Table

from kyra.cli.commands import server, config, network, agent, task, workspace, mcp

app = typer.Typer(
    name="kyra",
    help="Kyra Network - AI Agent Platform CLI",
    no_args_is_help=True,
)

console = Console()

# Add command groups
app.add_typer(server.app, name="server", help="Server management")
app.add_typer(config.app, name="config", help="Configuration management")
app.add_typer(network.app, name="network", help="Network management")
app.add_typer(agent.app, name="agent", help="Agent management")
app.add_typer(task.app, name="task", help="Task management")
app.add_typer(workspace.app, name="workspace", help="Workspace file management")
app.add_typer(mcp.app, name="mcp", help="MCP server management")


@app.command()
def version():
    """Show version information."""
    from kyra import __version__
    console.print(f"[bold]Kyra Network[/bold] v{__version__}")


@app.command()
def health():
    """Check API health."""
    from kyra import KyraClient
    from kyra.client.config import ClientConfig
    
    cfg = ClientConfig.from_file()
    
    try:
        with KyraClient(config=cfg) as client:
            result = client.health()
            console.print(f"[green]✓[/green] API is healthy")
            console.print(f"  Status: {result.get('status')}")
            console.print(f"  Version: {result.get('version')}")
    except Exception as e:
        console.print(f"[red]✗[/red] API is unreachable: {e}")
        raise typer.Exit(1)


@app.command()
def models(
    provider: str = typer.Option(None, "--provider", "-p", help="Filter by provider"),
    all_models: bool = typer.Option(False, "--all", "-a", help="Show all models (including unconfigured)"),
):
    """List available LLM models."""
    from kyra import KyraClient
    from kyra.client.config import ClientConfig
    
    cfg = ClientConfig.from_file()
    
    try:
        with KyraClient(config=cfg) as client:
            if all_models:
                result = client.config.get_all_models()
            else:
                result = client.config.get_models(provider=provider)
            
            models_list = result.get("models", [])
            configured = result.get("configured_providers", result.get("providers", []))
            
            if not models_list:
                console.print("[yellow]No models available.[/yellow]")
                console.print("[dim]Configure API keys to enable models. See: kyra providers[/dim]")
                return
            
            table = Table(title="Available Models")
            table.add_column("Model ID", style="cyan")
            table.add_column("Name")
            table.add_column("Provider")
            table.add_column("Context", justify="right")
            table.add_column("Status")
            
            for model in models_list:
                available = model.get("available", True)
                status = "[green]✓[/green]" if available else "[dim]✗[/dim]"
                context = f"{model.get('context', 0):,}"
                
                table.add_row(
                    model["id"],
                    model["name"],
                    model.get("provider", model.get("key_provider", "")),
                    context,
                    status,
                )
            
            console.print(table)
            console.print(f"\n[dim]Total: {len(models_list)} models[/dim]")
            console.print(f"[dim]Configured providers: {', '.join(configured)}[/dim]")
            
    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")
        raise typer.Exit(1)


@app.command()
def providers():
    """List LLM providers and their configuration status."""
    from kyra import KyraClient
    from kyra.client.config import ClientConfig
    
    cfg = ClientConfig.from_file()
    
    try:
        with KyraClient(config=cfg) as client:
            result = client.config.get_providers()
            providers_list = result.get("providers", [])
            
            if not providers_list:
                console.print("[yellow]No providers found.[/yellow]")
                return
            
            table = Table(title="LLM Providers")
            table.add_column("Provider", style="cyan")
            table.add_column("Status")
            table.add_column("Models", justify="right")
            table.add_column("Environment Variable", style="dim")
            
            for provider in providers_list:
                status = "[green]✓ Configured[/green]" if provider["configured"] else "[dim]Not configured[/dim]"
                
                table.add_row(
                    provider["name"],
                    status,
                    str(provider["model_count"]),
                    provider["env_var"],
                )
            
            console.print(table)
            
            # Show configured count
            configured_count = sum(1 for p in providers_list if p["configured"])
            console.print(f"\n[dim]{configured_count}/{len(providers_list)} providers configured[/dim]")
            
            # Show hint
            console.print("\n[dim]Set environment variables and restart server to enable providers.[/dim]")
            console.print("[dim]Example: export KYRA_OPENROUTER_API_KEY=sk-or-v1-...[/dim]")
            
    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")
        raise typer.Exit(1)


@app.command("test-model")
def test_model(
    model_id: str = typer.Argument(..., help="Model ID to test"),
):
    """Test if a model is accessible."""
    from kyra import KyraClient
    from kyra.client.config import ClientConfig
    
    cfg = ClientConfig.from_file()
    
    try:
        with KyraClient(config=cfg) as client:
            console.print(f"[dim]Testing model: {model_id}...[/dim]")
            result = client.config.test_model(model_id)
            
            if result.get("success"):
                console.print(f"[green]✓[/green] Model [bold]{model_id}[/bold] is working!")
                console.print(f"  Response: {result.get('response', '')[:100]}")
                if result.get("usage"):
                    usage = result["usage"]
                    console.print(f"  Tokens: {usage.get('total_tokens', 0)}")
            else:
                console.print(f"[red]✗[/red] Model [bold]{model_id}[/bold] test failed")
                console.print(f"  Error: {result.get('error', 'Unknown error')}")
                
    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")
        raise typer.Exit(1)


@app.command()
def tools(
    category: str = typer.Option(None, "--category", "-c", help="Filter by category"),
):
    """List available tools for agents."""
    from kyra import KyraClient
    from kyra.client.config import ClientConfig
    
    cfg = ClientConfig.from_file()
    
    try:
        with KyraClient(config=cfg) as client:
            result = client.tools.list(category=category)
            tools_list = result.get("items", [])
            
            if not tools_list:
                console.print("[yellow]No tools found.[/yellow]")
                return
            
            table = Table(title="Available Tools")
            table.add_column("Name", style="cyan")
            table.add_column("Category", style="dim")
            table.add_column("Description", max_width=50)
            table.add_column("Status")
            
            for tool in tools_list:
                status = "[green]✓ Enabled[/green]" if tool.get("is_enabled", True) else "[dim]Disabled[/dim]"
                
                table.add_row(
                    tool["name"],
                    tool.get("category", "-"),
                    (tool.get("description", "")[:47] + "...") if len(tool.get("description", "")) > 50 else tool.get("description", ""),
                    status,
                )
            
            console.print(table)
            console.print(f"\n[dim]Total: {len(tools_list)} tools[/dim]")
            
    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")
        raise typer.Exit(1)


if __name__ == "__main__":
    app()




