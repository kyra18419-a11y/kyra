#!/usr/bin/env python3
"""
Kyra Network Quickstart Example

This example demonstrates the basic workflow:
1. Create an network (workspace)
2. Create an agent
3. Run a task
4. Get the result
"""

from kyra import KyraClient


def main():
    # Connect to local server
    client = KyraClient(base_url="http://localhost:8000")
    
    print("=== Kyra Network Quickstart ===\n")
    
    # 1. Create an network
    print("1. Creating network...")
    network = client.networks.create(
        name="My Workspace",
        description="A workspace for my AI agents"
    )
    print(f"   Created: {network['name']} (ID: {network['id'][:8]}...)")
    
    # 2. Create an agent
    print("\n2. Creating agent...")
    agent = client.agents.create(
        name="Research Assistant",
        network_id=network["id"],
        role="researcher",
        model="openrouter/x-ai/grok-4.3",  # or "anthropic/claude-sonnet-4-6", "ollama/llama3"
        description="A helpful research assistant"
    )
    print(f"   Created: {agent['name']} ({agent['role']})")
    print(f"   Model: {agent['model']}")
    
    # 3. Run a task
    print("\n3. Running task...")
    print("   Description: What are the key benefits of AI agents?")
    
    task = client.tasks.run(
        network_id=network["id"],
        description="What are the key benefits of AI agents? Provide a concise summary.",
        timeout=120  # Wait up to 2 minutes
    )
    
    # 4. Show result
    print(f"\n4. Task completed! (Status: {task['status']})")
    print("\n--- Result ---")
    
    if task.get("result", {}).get("output"):
        print(task["result"]["output"])
    elif task.get("error"):
        print(f"Error: {task['error']}")
    else:
        print("No output available")
    
    print("\n--- Done ---")
    
    # Cleanup (optional)
    # client.networks.delete(network["id"])


if __name__ == "__main__":
    main()




