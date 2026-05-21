"""Agent management commands."""

import typer
from rich.console import Console
from rich.table import Table

from kyra import KyraClient
from kyra.client.config import ClientConfig

app = typer.Typer(help="Agent management")
console = Console()


def get_client() -> KyraClient:
    """Get configured client."""
    config = ClientConfig.from_file()
    return KyraClient(config=config)


ROLES = ["assistant", "researcher", "coder", "analyst", "writer", "custom"]


def get_available_models(client: KyraClient) -> list:
    """Get list of available models from API."""
    try:
        result = client.config.get_models()
        return result.get("models", [])
    except Exception:
        return []


def get_model_ids(client: KyraClient) -> list:
    """Get list of available model IDs."""
    models = get_available_models(client)
    return [m["id"] for m in models]


@app.command("list")
def list_agents(
    network_id: str = typer.Option(None, "--network", "-o", help="Filter by network ID"),
):
    """List all agents."""
    with get_client() as client:
        result = client.agents.list(network_id=network_id)
        
        if not result["items"]:
            console.print("[dim]No agents found. Create one with: kyra agent create --name \"My Agent\" --network <id>[/dim]")
            return
        
        table = Table(title="Agents")
        table.add_column("ID", style="dim")
        table.add_column("Name", style="cyan")
        table.add_column("Role")
        table.add_column("Model", style="dim")
        table.add_column("Status")
        
        for agent in result["items"]:
            status_style = {
                "idle": "green",
                "busy": "yellow",
                "offline": "dim",
            }.get(agent["status"], "white")
            
            table.add_row(
                agent["id"][:8] + "...",
                agent["name"],
                agent["role"],
                agent["model"].split("/")[-1],
                f"[{status_style}]{agent['status']}[/{status_style}]",
            )
        
        console.print(table)
        console.print(f"\n[dim]Total: {result['total']} agents[/dim]")


@app.command("create")
def create_agent(
    name: str = typer.Option(..., "--name", "-n", help="Agent name"),
    network_id: str = typer.Option(..., "--network", "-o", help="Network ID"),
    role: str = typer.Option("assistant", "--role", "-r", help=f"Role: {', '.join(ROLES)}"),
    model: str = typer.Option(None, "--model", "-m", help="LLM model (use 'kyra models' to see available)"),
    description: str = typer.Option(None, "--description", "-d", help="Description"),
):
    """Create a new agent."""
    with get_client() as client:
        # Get default model if not specified
        if model is None:
            try:
                default_info = client.config.get_default_model()
                model = default_info.get("default_model", "openrouter/openai/gpt-5.4")
            except Exception:
                model = "openrouter/openai/gpt-5.4"
        
        agent = client.agents.create(
            name=name,
            network_id=network_id,
            role=role,
            model=model,
            description=description,
        )
        
        console.print(f"[green]✓[/green] Created agent: [bold]{agent['name']}[/bold]")
        console.print(f"  ID: {agent['id']}")
        console.print(f"  Role: {agent['role']}")
        console.print(f"  Model: {agent['model']}")


@app.command("get")
def get_agent(
    agent_id: str = typer.Argument(..., help="Agent ID"),
):
    """Get agent details."""
    with get_client() as client:
        agent = client.agents.get(agent_id)
        
        status_style = {"idle": "green", "busy": "yellow", "offline": "dim"}.get(agent["status"], "white")
        
        console.print(f"[bold]{agent['name']}[/bold] [{status_style}]{agent['status']}[/{status_style}]")
        console.print(f"  ID: {agent['id']}")
        console.print(f"  Role: {agent['role']}")
        console.print(f"  Model: {agent['model']}")
        console.print(f"  Network: {agent['network_id']}")
        if agent.get("description"):
            console.print(f"  Description: {agent['description']}")
        if agent.get("enabled_tools"):
            console.print(f"  Tools: {', '.join(agent['enabled_tools'])}")
        
        # Show ERC-8004 deployment info if available
        if agent.get("erc8004_chain"):
            console.print("\n[bold cyan]ERC-8004 Deployment:[/bold cyan]")
            console.print(f"  Chain: {agent['erc8004_chain']}")
            if agent.get("erc8004_onchain_id"):
                console.print(f"  On-chain ID: {agent['erc8004_onchain_id']}")
            if agent.get("erc8004_tx_hash"):
                console.print(f"  Tx Hash: {agent['erc8004_tx_hash']}")
            if agent.get("erc8004_token_uri"):
                console.print(f"  Metadata URI: {agent['erc8004_token_uri']}")


@app.command("update")
def update_agent(
    agent_id: str = typer.Argument(..., help="Agent ID"),
    name: str = typer.Option(None, "--name", "-n", help="New name"),
    role: str = typer.Option(None, "--role", "-r", help="New role"),
    model: str = typer.Option(None, "--model", "-m", help="New model (use 'kyra models' to see available)"),
):
    """Update an agent."""
    with get_client() as client:
        agent = client.agents.update(
            agent_id=agent_id,
            name=name,
            role=role,
            model=model,
        )
        
        console.print(f"[green]✓[/green] Updated agent: [bold]{agent['name']}[/bold]")


@app.command("delete")
def delete_agent(
    agent_id: str = typer.Argument(..., help="Agent ID"),
    force: bool = typer.Option(False, "--force", "-f", help="Skip confirmation"),
):
    """Delete an agent."""
    with get_client() as client:
        agent = client.agents.get(agent_id)
        
        if not force:
            confirm = typer.confirm(f"Delete agent '{agent['name']}'?")
            if not confirm:
                raise typer.Abort()
        
        client.agents.delete(agent_id)
        console.print(f"[green]✓[/green] Deleted agent: {agent['name']}")


@app.command("sleep")
def sleep_agent(
    agent_id: str = typer.Argument(..., help="Agent ID"),
):
    """Put an agent to sleep (offline)."""
    with get_client() as client:
        agent = client.agents.sleep(agent_id)
        console.print(f"[green]✓[/green] Agent '{agent['name']}' is now [dim]offline[/dim]")


@app.command("wake")
def wake_agent(
    agent_id: str = typer.Argument(..., help="Agent ID"),
):
    """Wake up an agent (idle)."""
    with get_client() as client:
        agent = client.agents.wake(agent_id)
        console.print(f"[green]✓[/green] Agent '{agent['name']}' is now [green]idle[/green]")


@app.command("deploy")
def deploy_agent(
    agent_id: str = typer.Argument(..., help="Agent ID to deploy on-chain"),
    chain: str = typer.Option(
        "eth-sepolia",
        "--chain",
        "-c",
        help="Target chain key (eth-sepolia or base-sepolia)",
    ),
    metadata_uri: str = typer.Option(
        None,
        "--metadata-uri",
        "-m",
        help="Optional pre-uploaded metadata URI (skip IPFS upload)",
    ),
):
    """Deploy an agent to ERC-8004 IdentityRegistry using server-side key."""
    with get_client() as client:
        result = client.agents.deploy(agent_id=agent_id, chain=chain, metadata_uri=metadata_uri)

    console.print(f"[green]✓[/green] Agent deployment submitted on [bold]{chain}[/bold]")
    if result.get("onchain_agent_id") is not None:
        console.print(f"  On-chain Agent ID: {result['onchain_agent_id']}")
    console.print(f"  Token URI: {result['token_uri']}")
    console.print(f"  Tx Hash: {result['tx_hash']}")
