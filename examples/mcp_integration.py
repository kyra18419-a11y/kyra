"""
MCP Integration Example

This example demonstrates how to:
1. Add and configure MCP servers
2. Connect to MCP servers
3. Use MCP tools with Kyra agents

Prerequisites:
- Kyra server running: `kyra server start`
- An MCP server to connect to (e.g., FastMCP server)
"""

from kyra import KyraClient


def main():
    # Connect to Kyra
    client = KyraClient(base_url="http://localhost:8000")
    
    # Example 1: Add an SSE/HTTP MCP server
    print("=" * 50)
    print("Example 1: Adding an SSE MCP Server")
    print("=" * 50)
    
    try:
        # Create an MCP server configuration
        mcp_server = client.mcp.create(
            name="weather-service",
            server_type="sse",
            url="http://localhost:8001/sse",  # URL of your MCP server
            description="Weather data MCP server",
            auto_connect=True,
        )
        print(f"Created MCP server: {mcp_server['name']} (ID: {mcp_server['id']})")
        print(f"Status: {mcp_server['status']}")
        
        # Connect to the server
        status = client.mcp.connect(mcp_server['id'])
        print(f"Connection status: {status['status']}")
        print(f"Available tools: {status['tools_count']}")
        print(f"Available resources: {status['resources_count']}")
        
    except Exception as e:
        print(f"Note: {e}")
        print("(This is expected if you don't have a weather MCP server running)")
    
    print()
    
    # Example 2: Add a STDIO MCP server (local process)
    print("=" * 50)
    print("Example 2: Adding a STDIO MCP Server")
    print("=" * 50)
    
    try:
        # Create a STDIO MCP server that runs a Python script
        stdio_server = client.mcp.create(
            name="local-tools",
            server_type="stdio",
            command="python",
            args=["-m", "my_mcp_server"],  # Your MCP server module
            description="Local MCP tools server",
            auto_connect=False,  # Manual connect
        )
        print(f"Created STDIO server: {stdio_server['name']}")
        print(f"Command: {stdio_server['command']} {' '.join(stdio_server.get('args', []))}")
        
    except Exception as e:
        print(f"Note: {e}")
    
    print()
    
    # Example 3: List all MCP servers
    print("=" * 50)
    print("Example 3: Listing MCP Servers")
    print("=" * 50)
    
    servers = client.mcp.list()
    print(f"Total MCP servers: {servers['total']}")
    
    for server in servers['items']:
        print(f"\n  - {server['name']}")
        print(f"    Type: {server['server_type']}")
        print(f"    Status: {server['status']}")
        print(f"    Tools: {len(server.get('available_tools', []))}")
        print(f"    Enabled: {server['is_enabled']}")
    
    print()
    
    # Example 4: Get all tools from connected MCP servers
    print("=" * 50)
    print("Example 4: All Available MCP Tools")
    print("=" * 50)
    
    all_tools = client.mcp.get_all_tools()
    print(f"Total MCP tools: {all_tools['total']}")
    
    for tool in all_tools['tools']:
        print(f"\n  - {tool['name']}")
        print(f"    Server: {tool['server_name']}")
        print(f"    Description: {tool.get('description', 'N/A')[:60]}...")
    
    print()
    
    # Example 5: Using MCP tools with an agent
    print("=" * 50)
    print("Example 5: Using MCP Tools with an Agent")
    print("=" * 50)
    
    try:
        # Create an network
        network = client.networks.create(
            name="MCP Demo Network",
            description="Network for demonstrating MCP integration"
        )
        print(f"Created network: {network['name']}")
        
        # Create an agent
        # When MCP servers are connected, their tools are automatically
        # available to agents. The tools are prefixed with mcp_servername_
        agent = client.agents.create(
            name="MCP-Enabled Agent",
            network_id=network['id'],
            role="assistant",
            model="openrouter/openai/gpt-5.4-mini",
            # You can specify which tools to enable, including MCP tools
            # Leave empty to enable all tools (including MCP tools)
            enabled_tools=[]  # Empty = all tools enabled
        )
        print(f"Created agent: {agent['name']}")
        
        # Create a task that can use MCP tools
        task = client.tasks.create(
            network_id=network['id'],
            description="Use any available tools to help the user.",
            agent_id=agent['id'],
        )
        print(f"Created task: {task['id']}")
        
        # Wait for task completion
        result = client.tasks.wait(task['id'], timeout=60)
        print(f"Task status: {result['status']}")
        
        if result.get('result'):
            print(f"Result: {result['result'].get('output', '')[:200]}...")
        
        # Cleanup
        client.networks.delete(network['id'])
        print("Cleaned up demo network")
        
    except Exception as e:
        print(f"Note: {e}")
    
    print()
    
    # Example 6: Direct MCP tool call
    print("=" * 50)
    print("Example 6: Direct MCP Tool Call")
    print("=" * 50)
    
    servers = client.mcp.list(status="connected")
    
    if servers['total'] > 0:
        server = servers['items'][0]
        tools = client.mcp.get_tools(server['id'])
        
        if tools['total'] > 0:
            tool = tools['tools'][0]
            print(f"Calling tool: {tool['name']} on server: {server['name']}")
            
            # Call the tool directly
            result = client.mcp.call_tool(
                server['id'],
                tool['name'],
                {}  # Arguments depend on the tool
            )
            
            if result['success']:
                print(f"Result: {result['result']}")
            else:
                print(f"Error: {result['error']}")
    else:
        print("No connected MCP servers to call tools on")
    
    print()
    print("=" * 50)
    print("MCP Integration Demo Complete!")
    print("=" * 50)


if __name__ == "__main__":
    main()

