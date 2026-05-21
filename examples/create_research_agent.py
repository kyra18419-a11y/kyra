#!/usr/bin/env python3
"""
Create a specialized research agent with custom configuration.
"""

from kyra import KyraClient


def main():
    client = KyraClient(base_url="http://localhost:8000")
    
    # Get or create network
    networks = client.networks.list()
    if networks["items"]:
        network = networks["items"][0]
        print(f"Using existing network: {network['name']}")
    else:
        network = client.networks.create(name="Research Lab")
        print(f"Created network: {network['name']}")
    
    # Create a specialized research agent
    agent = client.agents.create(
        name="Deep Researcher",
        network_id=network["id"],
        role="researcher",
        model="openai/gpt-5.4",  # Use a more capable model
        description="An advanced research agent for in-depth analysis",
        specializations=["academic research", "data analysis", "trend identification"],
        enabled_tools=["web_search", "read_file", "write_file"],
        system_prompt="""You are an expert researcher with deep expertise in analyzing complex topics.
When given a research task:
1. Break down the topic into key components
2. Search for relevant information
3. Analyze and synthesize findings
4. Present conclusions with supporting evidence
Always cite your reasoning and acknowledge limitations."""
    )
    
    print(f"\nCreated agent: {agent['name']}")
    print(f"  Role: {agent['role']}")
    print(f"  Model: {agent['model']}")
    print(f"  Tools: {agent.get('enabled_tools', [])}")
    print(f"  Specializations: {agent.get('specializations', [])}")
    
    # Run a research task
    print("\n--- Running Research Task ---\n")
    
    task = client.tasks.create(
        network_id=network["id"],
        description="""Research the current state of autonomous AI agents in 2024.
Focus on:
1. Key capabilities and limitations
2. Popular frameworks and tools
3. Real-world applications
4. Future trends

Provide a structured report with clear sections.""",
        agent_id=agent["id"],  # Specifically use our research agent
    )
    
    print(f"Task created: {task['name']}")
    print(f"Status: {task['status']}")
    print("\nWaiting for completion...")
    
    # Wait for result
    result = client.tasks.wait(task["id"], timeout=300)
    
    print(f"\n--- Research Report ---\n")
    print(result.get("result", {}).get("output", "No output"))


if __name__ == "__main__":
    main()




