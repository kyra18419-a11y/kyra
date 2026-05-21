#!/usr/bin/env python3
"""
Example with multiple agents in an network.

This demonstrates creating different specialized agents
and running tasks that can be handled by different agents.
"""

from kyra import KyraClient


def main():
    client = KyraClient(base_url="http://localhost:8000")
    
    # Create an network
    network = client.networks.create(
        name="Development Team",
        description="A team of specialized AI agents"
    )
    print(f"Created network: {network['name']}\n")
    
    # Create multiple specialized agents
    agents = []
    
    # Researcher agent
    researcher = client.agents.create(
        name="Alex (Researcher)",
        network_id=network["id"],
        role="researcher",
        model="openrouter/openai/gpt-5.4",
        description="Researches topics and gathers information",
        specializations=["research", "analysis", "information gathering"]
    )
    agents.append(researcher)
    print(f"Created: {researcher['name']} - {researcher['role']}")
    
    # Coder agent
    coder = client.agents.create(
        name="Sam (Coder)",
        network_id=network["id"],
        role="coder",
        model="openrouter/openai/gpt-5.4",
        description="Writes and reviews code",
        specializations=["python", "javascript", "code review"],
        enabled_tools=["write_file", "read_file", "execute_code"]
    )
    agents.append(coder)
    print(f"Created: {coder['name']} - {coder['role']}")
    
    # Writer agent
    writer = client.agents.create(
        name="Jordan (Writer)",
        network_id=network["id"],
        role="writer",
        model="openrouter/openai/gpt-5.4",
        description="Creates documentation and content",
        specializations=["technical writing", "documentation", "content creation"]
    )
    agents.append(writer)
    print(f"Created: {writer['name']} - {writer['role']}")
    
    print(f"\nCreated {len(agents)} agents in '{network['name']}'\n")
    
    # Run different tasks - agents will be auto-assigned based on task
    tasks_to_run = [
        "Research the best practices for building REST APIs",
        "Write a Python function to calculate fibonacci numbers with memoization",
        "Write a brief README introduction for a new Python library",
    ]
    
    print("--- Running Tasks ---\n")
    
    for description in tasks_to_run:
        print(f"Task: {description[:60]}...")
        task = client.tasks.create(
            network_id=network["id"],
            description=description
        )
        print(f"  Assigned to: Agent {task.get('agent_id', 'auto')[:8]}...")
        print(f"  Status: {task['status']}\n")
    
    # List all tasks
    print("--- All Tasks ---\n")
    result = client.tasks.list(network_id=network["id"])
    
    for task in result["items"]:
        print(f"  [{task['status']}] {task['name'][:50]}")
    
    print(f"\nTotal: {result['total']} tasks")
    
    # Cleanup
    print("\n--- Cleanup ---")
    cleanup = input("Delete the network and all agents/tasks? (y/N): ")
    if cleanup.lower() == 'y':
        client.networks.delete(network["id"])
        print("Deleted!")


if __name__ == "__main__":
    main()




