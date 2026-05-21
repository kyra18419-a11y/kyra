"""Configuration management commands."""

import os
from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table

from kyra.client.config import ClientConfig

app = typer.Typer(help="Configuration management")
console = Console()


def get_config_path() -> Path:
    """Get the config file path."""
    return Path.home() / ".kyra" / "config.json"


def get_client():
    """Get configured client."""
    from kyra import KyraClient
    config = ClientConfig.from_file()
    return KyraClient(config=config)


@app.command("show")
def show_config():
    """Show current CLI configuration."""
    config = ClientConfig.from_file()
    config_path = get_config_path()
    
    table = Table(title="CLI Configuration")
    table.add_column("Setting", style="cyan")
    table.add_column("Value", style="green")
    
    table.add_row("Base URL", config.base_url)
    table.add_row("Timeout", f"{config.timeout}s")
    table.add_row("API Key", "***" if config.api_key else "(not set)")
    table.add_row("Config File", str(config_path))
    
    console.print(table)
    
    # Show environment variables
    env_vars = [
        ("KYRA_OPENROUTER_API_KEY", os.environ.get("KYRA_OPENROUTER_API_KEY")),
        ("KYRA_OPENAI_API_KEY", os.environ.get("KYRA_OPENAI_API_KEY")),
        ("KYRA_ANTHROPIC_API_KEY", os.environ.get("KYRA_ANTHROPIC_API_KEY")),
        ("KYRA_GROQ_API_KEY", os.environ.get("KYRA_GROQ_API_KEY")),
        ("KYRA_MISTRAL_API_KEY", os.environ.get("KYRA_MISTRAL_API_KEY")),
        ("KYRA_GOOGLE_API_KEY", os.environ.get("KYRA_GOOGLE_API_KEY")),
        ("KYRA_OLLAMA_BASE_URL", os.environ.get("KYRA_OLLAMA_BASE_URL", "http://localhost:11434")),
    ]
    
    console.print("\n[bold]LLM API Keys (Environment Variables):[/bold]")
    for name, value in env_vars:
        if value:
            display = "***" + value[-4:] if "KEY" in name and len(value) > 4 else value
            console.print(f"  {name}: [green]{display}[/green]")
        else:
            console.print(f"  {name}: [dim](not set)[/dim]")


@app.command("set")
def set_config(
    key: str = typer.Argument(..., help="Configuration key"),
    value: str = typer.Argument(..., help="Configuration value"),
):
    """Set a configuration value."""
    config = ClientConfig.from_file()
    
    key_lower = key.lower().replace("-", "_")
    
    if key_lower == "base_url":
        config.base_url = value
    elif key_lower == "timeout":
        config.timeout = float(value)
    elif key_lower == "api_key":
        config.api_key = value
    else:
        # Try to set as environment variable
        env_key = key.upper().replace("-", "_")
        
        # Add to shell profile
        shell_rc = Path.home() / ".zshrc"
        if not shell_rc.exists():
            shell_rc = Path.home() / ".bashrc"
        
        export_line = f'export {env_key}="{value}"'
        
        console.print(f"[yellow]Setting environment variable: {env_key}[/yellow]")
        console.print(f"Add to your shell profile:\n  {export_line}")
        
        # Also set for current session
        os.environ[env_key] = value
        console.print(f"[green]✓[/green] Set {env_key} for current session")
        return
    
    config.save()
    console.print(f"[green]✓[/green] Set {key} = {value}")


@app.command("init")
def init_config():
    """Initialize configuration interactively."""
    console.print("[bold]Kyra Network Configuration Setup[/bold]\n")
    
    # Base URL
    base_url = typer.prompt(
        "API Base URL",
        default="http://localhost:8000"
    )
    
    # API Key (optional)
    api_key = typer.prompt(
        "API Key (optional, press Enter to skip)",
        default="",
        show_default=False,
    )
    
    # Create config
    config = ClientConfig(
        base_url=base_url,
        api_key=api_key if api_key else None,
    )
    config.save()
    
    console.print(f"\n[green]✓[/green] Configuration saved to {get_config_path()}")
    
    # Prompt for LLM keys
    console.print("\n[bold]LLM API Keys (optional):[/bold]")
    console.print("Set these as environment variables:\n")
    console.print("  export KYRA_OPENROUTER_API_KEY=sk-or-v1-...  # Recommended")
    console.print("  export KYRA_OPENAI_API_KEY=sk-...")
    console.print("  export KYRA_ANTHROPIC_API_KEY=sk-ant-...")
    console.print("  export KYRA_GROQ_API_KEY=gsk_...")
    console.print("  export KYRA_OLLAMA_BASE_URL=http://localhost:11434")


@app.command("server")
def server_config():
    """Show server configuration and configured providers."""
    try:
        with get_client() as client:
            result = client.config.get()
            
            table = Table(title="Server Configuration")
            table.add_column("Setting", style="cyan")
            table.add_column("Value", style="green")
            
            table.add_row("Host", f"{result['host']}:{result['port']}")
            table.add_row("Debug", str(result.get('debug', False)))
            table.add_row("Default Model", result['default_model'])
            table.add_row("Max Workers", str(result['max_workers']))
            table.add_row("Task Timeout", f"{result['task_timeout']}s")
            table.add_row("Ollama URL", result.get('ollama_base_url', 'N/A'))
            
            console.print(table)
            
            # Show configured providers
            console.print("\n[bold]Configured Providers:[/bold]")
            providers = result.get('configured_providers', [])
            if providers:
                for p in providers:
                    console.print(f"  [green]✓[/green] {p}")
            else:
                console.print("  [yellow]No providers configured[/yellow]")
            
            # Show API key status
            console.print("\n[bold]API Key Status:[/bold]")
            api_keys = result.get('api_keys', {})
            for provider, configured in api_keys.items():
                status = "[green]✓[/green]" if configured else "[dim]✗[/dim]"
                console.print(f"  {status} {provider}")
                
    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")
        console.print("[dim]Make sure the server is running: kyra server start[/dim]")
        raise typer.Exit(1)


@app.command("reload")
def reload_server_config():
    """Reload server configuration from environment."""
    try:
        with get_client() as client:
            result = client.config.reload()
            
            if result.get('success'):
                console.print(f"[green]✓[/green] {result.get('message', 'Configuration reloaded')}")
                console.print(f"\n[bold]Configured providers:[/bold]")
                for p in result.get('configured_providers', []):
                    console.print(f"  [green]✓[/green] {p}")
            else:
                console.print(f"[red]✗[/red] Failed to reload configuration")
                
    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")
        raise typer.Exit(1)




