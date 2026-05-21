"""
Kyra Network - A standalone AI agent platform with multi-LLM support.

Usage:
    from kyra import KyraClient
    
    client = KyraClient(base_url="http://localhost:8000")
    
    # Create an network
    network = client.networks.create(name="My Workspace")
    
    # Create an agent
    agent = client.agents.create(
        name="Research Assistant",
        network_id=network.id,
        model="openai/gpt-5.4"
    )
    
    # Run a task
    task = client.tasks.create(
        network_id=network.id,
        description="Research AI trends"
    )
"""

__version__ = "0.1.0"

from kyra.client import KyraClient

__all__ = ["KyraClient", "__version__"]




