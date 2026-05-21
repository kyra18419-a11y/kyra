"""Network management commands."""

import typer
from rich.console import Console
from rich.table import Table

from kyra import KyraClient
from kyra.client.config import ClientConfig

app = typer.Typer(help="Network management")
console = Console()


def get_client() -> KyraClient:
    """Get configured client."""
    config = ClientConfig.from_file()
    return KyraClient(config=config)


@app.command("list")
def list_networks():
    """List all networks."""
    with get_client() as client:
        result = client.networks.list()
        
        if not result["items"]:
            console.print("[dim]No networks found. Create one with: kyra network create \"My Network\"[/dim]")
            return
        
        table = Table(title="Networks")
        table.add_column("ID", style="dim")
        table.add_column("Name", style="cyan")
        table.add_column("Agents", justify="right")
        table.add_column("Tasks", justify="right")
        
        for network in result["items"]:
            table.add_row(
                network["id"][:8] + "...",
                network["name"],
                str(network.get("agent_count", 0)),
                str(network.get("task_count", 0)),
            )
        
        console.print(table)
        console.print(f"\n[dim]Total: {result['total']} networks[/dim]")


@app.command("create")
def create_network(
    name: str = typer.Argument(..., help="Network name"),
    description: str = typer.Option(None, "--description", "-d", help="Network description"),
):
    """Create a new network."""
    with get_client() as client:
        network = client.networks.create(name=name, description=description)
        
        console.print(f"[green]✓[/green] Created network: [bold]{network['name']}[/bold]")
        console.print(f"  ID: {network['id']}")


@app.command("get")
def get_network(
    network_id: str = typer.Argument(..., help="Network ID"),
):
    """Get network details."""
    with get_client() as client:
        network = client.networks.get(network_id)
        
        console.print(f"[bold]{network['name']}[/bold]")
        console.print(f"  ID: {network['id']}")
        if network.get("description"):
            console.print(f"  Description: {network['description']}")
        console.print(f"  Agents: {network.get('agent_count', 0)}")
        console.print(f"  Tasks: {network.get('task_count', 0)}")
        console.print(f"  Created: {network['created_at']}")


@app.command("delete")
def delete_network(
    network_id: str = typer.Argument(..., help="Network ID"),
    force: bool = typer.Option(False, "--force", "-f", help="Skip confirmation"),
):
    """Delete an network."""
    with get_client() as client:
        network = client.networks.get(network_id)
        
        if not force:
            confirm = typer.confirm(f"Delete network '{network['name']}'?")
            if not confirm:
                raise typer.Abort()
        
        client.networks.delete(network_id)
        console.print(f"[green]✓[/green] Deleted network: {network['name']}")




