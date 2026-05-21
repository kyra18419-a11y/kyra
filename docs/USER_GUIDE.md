# Kyra Network User Guide

## Introduction

Kyra Network is an AI agent platform that helps you automate tasks using large language models (LLMs). This guide will walk you through everything you need to know to use Kyra effectively.

## Table of Contents

1. [Quick Start](#quick-start)
2. [Core Concepts](#core-concepts)
3. [Using the Dashboard](#using-the-dashboard)
4. [Using the CLI](#using-the-cli)
5. [Using the Python SDK](#using-the-python-sdk)
6. [Creating Agents](#creating-agents)
7. [Running Tasks](#running-tasks)
8. [Multi-Agent Collaboration](#multi-agent-collaboration)
9. [Tools and Capabilities](#tools-and-capabilities)
10. [Best Practices](#best-practices)

---

## Quick Start

### Installation

```bash
# Clone or navigate to the project
cd kyra-network

# Install the package
pip install -e .

# Set your API key (OpenRouter recommended)
export KYRA_OPENROUTER_API_KEY=sk-or-v1-your-key-here
```

### Start the Server

```bash
# Start both API server and Dashboard
kyra server start

# This opens:
# - API: http://localhost:8000
# - Dashboard: http://localhost:3000
```

### Create Your First Task

Using the CLI:
```bash
# Create an network (workspace)
kyra network create "My First Project"

# Create an agent
kyra agent create --name "Assistant" --network <network_id>

# Run a task
kyra task create "Write a Python hello world script" --network <network_id> --wait
```

---

## Core Concepts

### Network
An **Network** is like a project workspace. It contains:
- One or more **Agents**
- Related **Tasks**

Think of it as a team working on a specific project.

### Agent
An **Agent** is an AI entity that executes tasks. Each agent has:
- A **role** (coder, researcher, analyst, writer, assistant)
- A **model** (the LLM it uses)
- **Tools** it can use (file operations, web search, code execution)

### Task
A **Task** is work you want done. Tasks can be:
- **Simple**: Executed directly by one agent
- **Complex**: Broken into subtasks for multiple agents

### Subtask
A **Subtask** is part of a larger task. Subtasks can:
- Depend on other subtasks
- Be assigned to different agents
- Go through review workflows

---

## Using the Dashboard

### Accessing the Dashboard

After starting the server with `kyra server start`, open:
```
http://localhost:3000
```

### Dashboard Pages

#### Home
Overview of your networks, agents, and recent tasks.

#### Networks
- View all networks
- Create new networks
- See agent and task counts

#### Agents
- View all agents
- Create new agents
- Configure agent settings (model, tools, prompts)
- Sleep/Wake agents

#### Tasks
- View all tasks
- Create new tasks with different modes:
  - **Direct**: Executes immediately
  - **Decompose**: Breaks into subtasks for multi-agent collaboration
  - **Manual**: Creates task without auto-execution
- Monitor task progress in real-time

#### Task Detail
- View task status and results
- See execution log (LLM calls, tool usage)
- View and manage subtasks
- See agent messages
- Run all subtasks

#### Tools
- Browse available tools
- See tool descriptions and parameters

#### Workspace
- Browse files created by tasks
- View file contents
- Navigate task-specific workspaces

### Creating a Task in Dashboard

1. Go to **Tasks** page
2. Click **New Task**
3. Fill in:
   - **Name**: Short descriptive name
   - **Description**: Detailed instructions
   - **Network**: Select target network
   - **Execution Mode**: Choose Direct, Decompose, or Manual
4. Click **Create** or **Create & Decompose**

---

## Using the CLI

### Configuration

Initialize CLI configuration:
```bash
kyra config init
```

Set server URL:
```bash
kyra config set base_url http://localhost:8000
```

### Network Commands

```bash
# List networks
kyra network list

# Create network
kyra network create "Project Name" --description "Optional description"

# Delete network
kyra network delete <network_id>
```

### Agent Commands

```bash
# List agents
kyra agent list

# List agents in specific network
kyra agent list --network <network_id>

# Create agent
kyra agent create \
  --name "Code Expert" \
  --network <network_id> \
  --role coder \
  --model "openrouter/openai/gpt-5.4"

# Sleep agent (set offline)
kyra agent sleep <agent_id>

# Wake agent (set idle)
kyra agent wake <agent_id>

# Delete agent
kyra agent delete <agent_id>
```

### Task Commands

```bash
# List tasks
kyra task list

# List tasks by status
kyra task list --status running

# Create and run task (waits for completion)
kyra task create "Research quantum computing" --network <network_id> --wait

# Create task without waiting
kyra task create "Build a REST API" --network <network_id>

# Get task details
kyra task get <task_id>

# Cancel running task
kyra task cancel <task_id>
```

---

## Using the Python SDK

### Basic Usage

```python
from kyra import KyraClient

# Connect to server
client = KyraClient(base_url="http://localhost:8000")

# Create an network
network = client.networks.create(name="My Project")
print(f"Network ID: {network['id']}")

# Create an agent
agent = client.agents.create(
    name="Research Assistant",
    network_id=network["id"],
    model="openrouter/openai/gpt-5.4",
    role="researcher"
)
print(f"Agent ID: {agent['id']}")

# Run a task
task = client.tasks.run(
    network_id=network["id"],
    description="Research the benefits of TypeScript"
)
print(f"Result: {task['result']['output']}")
```

### Context Manager

```python
with KyraClient() as client:
    networks = client.networks.list()
    print(f"Found {len(networks['items'])} networks")
```

### Advanced Task Options

```python
# Create task with specific agent
task = client.tasks.create(
    network_id=network["id"],
    description="Write unit tests",
    agent_id=agent["id"],
    name="Unit Test Task"
)

# Wait for task completion
result = client.tasks.wait(task["id"], timeout=300)

# Check task status
task = client.tasks.get(task["id"])
print(f"Status: {task['status']}")

# Cancel task
client.tasks.cancel(task["id"])
```

### Error Handling

```python
from kyra.client.exceptions import APIError, ConnectionError

try:
    task = client.tasks.get("invalid-id")
except APIError as e:
    print(f"API Error: {e.message} (Status: {e.status_code})")
except ConnectionError as e:
    print(f"Connection failed: {e}")
```

---

## Creating Agents

### Agent Roles

| Role | Best For |
|------|----------|
| `assistant` | General tasks, conversation |
| `researcher` | Information gathering, analysis |
| `coder` | Writing code, debugging |
| `analyst` | Data analysis, insights |
| `writer` | Content creation, documentation |
| `custom` | Specialized tasks with custom prompts |


### Custom System Prompts

```python
agent = client.agents.create(
    name="Security Expert",
    network_id=network["id"],
    role="custom",
    system_prompt="""You are a cybersecurity expert. 
    When reviewing code, always check for:
    - SQL injection vulnerabilities
    - XSS vulnerabilities
    - Authentication issues
    - Sensitive data exposure
    """
)
```

### Configuring Tools

By default, agents have access to all tools. To restrict:

```python
# Only allow file operations
agent = client.agents.create(
    name="File Manager",
    network_id=network["id"],
    enabled_tools=["read_file", "write_file", "list_directory"]
)
```

---

## Running Tasks

### Simple Tasks

For straightforward tasks, use direct execution:

```bash
kyra task create "Create a Python script that calculates fibonacci numbers" \
  --network abc123 --wait
```

### Complex Tasks (Multi-Agent)

For complex tasks, use decomposition:

1. **Create with decompose mode:**
   ```python
   task = client.tasks.create(
       network_id=network["id"],
       description="""Build a complete REST API for a todo app:
       - User authentication
       - CRUD operations for todos
       - Input validation
       - Error handling
       """,
       run_mode="decompose"
   )
   ```

2. **View subtasks:**
   ```python
   subtasks = client.tasks.get_subtasks(task["id"])
   for st in subtasks["subtasks"]:
       print(f"{st['order']}. {st['name']} - {st['status']}")
   ```

3. **Run all subtasks:**
   ```python
   client.tasks.run_all(task["id"])
   ```

### Monitoring Progress

#### Via WebSocket

```python
import websockets
import json

async def monitor_task(task_id):
    async with websockets.connect("ws://localhost:8000/ws") as ws:
        # Subscribe to task
        await ws.send(json.dumps({
            "action": "subscribe",
            "task_id": task_id
        }))
        
        # Receive updates
        async for message in ws:
            data = json.loads(message)
            if data["type"] == "task_update":
                event = data["data"]
                print(f"[{event['event_type']}] {event.get('response_preview', '')[:100]}")
```

#### Via Dashboard

1. Go to task detail page
2. Watch "Execution Log" tab for real-time updates

---

## Multi-Agent Collaboration

### How It Works

1. **Decomposition**: Task is analyzed and broken into subtasks
2. **Assignment**: Each subtask is assigned to the best-fit agent
3. **Execution**: Subtasks run respecting dependencies
4. **Review**: Agents can review each other's work
5. **Summary**: Final summary is generated

### Setting Up a Multi-Agent Network

```python
# Create network
network = client.networks.create(name="Development Team")

# Create specialized agents
researcher = client.agents.create(
    name="Research Lead",
    network_id=network["id"],
    role="researcher",
    model="openrouter/openai/gpt-5.4"
)

coder = client.agents.create(
    name="Senior Developer",
    network_id=network["id"],
    role="coder",
    model="openrouter/anthropic/claude-sonnet-4-6"
)

analyst = client.agents.create(
    name="Code Reviewer",
    network_id=network["id"],
    role="analyst"
)
```

### Dependency Management

Subtasks can depend on other subtasks:

```json
{
  "subtasks": [
    {"name": "Research", "order": 1, "depends_on": []},
    {"name": "Design", "order": 2, "depends_on": [0]},
    {"name": "Implement", "order": 3, "depends_on": [1]},
    {"name": "Test", "order": 4, "depends_on": [2]}
  ]
}
```

When you "Run All":
1. "Research" runs immediately (no dependencies)
2. "Design" waits for "Research" to complete
3. "Implement" waits for "Design"
4. "Test" waits for "Implement"

Independent subtasks run in parallel!

---

## Tools and Capabilities

### File Operations

| Tool | Description |
|------|-------------|
| `read_file` | Read entire file |
| `read_file_lines` | Read specific lines |
| `write_file` | Create/overwrite file |
| `search_replace` | Find and replace text |
| `insert_at_line` | Insert at specific line |
| `delete_lines` | Delete specific lines |
| `list_directory` | List directory contents |
| `create_directory` | Create directory |
| `delete_file` | Delete file |
| `move_file` | Move/rename file |
| `copy_file` | Copy file |
| `file_exists` | Check if exists |
| `get_file_info` | Get file metadata |

### Web Search

```python
# Agent will automatically use web_search when needed
task = client.tasks.run(
    network_id=network["id"],
    description="Find the current Bitcoin price"
)
```

### Code Execution

Agents can execute Python code in a sandboxed environment:

```python
task = client.tasks.run(
    network_id=network["id"],
    description="Calculate the first 20 prime numbers and save to primes.txt"
)
```

The agent will:
1. Write Python code using `execute_code`
2. Save results using `write_file`

---

## Best Practices

### Writing Good Task Descriptions

**Bad:**
```
Make a website
```

**Good:**
```
Create a responsive landing page for a SaaS product with:
- Hero section with headline and CTA button
- Features section with 3 key benefits
- Testimonials section
- Footer with navigation links
Use HTML, CSS, and vanilla JavaScript. Mobile-first design.
```

### Organizing Your Work

1. **One network per project**: Keep related work together
2. **Specialized agents**: Create agents with specific roles
3. **Clear naming**: Use descriptive names for tasks

### Optimizing Performance

1. **Choose the right model**:
   - Fast models for simple tasks: `claude-haiku-4-5`, `grok-4.3`
   - Better models for complex tasks: `claude-sonnet-4-6`, `claude-opus-4-6`

2. **Use decomposition wisely**:
   - Simple tasks → Direct execution
   - Complex tasks (multiple steps, different skills) → Decompose

3. **Limit tool access**: Only enable tools the agent needs

### Handling Errors

1. **Check task status**: `completed`, `failed`, `cancelled`
2. **Read error messages**: Task `error` field contains details
3. **Check execution log**: See where things went wrong
4. **Retry with clearer instructions**: Often fixes issues

---

## On-chain Deployment (ERC-8004)

**Prerequisites**
- Add a deployer key to `.env`: `KYRA_private_key` (falls back to `PRIVATE_KEY`).
- Set RPCs: `KYRA_ETH_SEPOLIA_RPC`, `KYRA_BASE_SEPOLIA_RPC`.
- IPFS upload token: `KYRA_IPFS_API_TOKEN` (Pinata JWT); optional overrides `KYRA_IPFS_API_URL`, `KYRA_IPFS_GATEWAY_TEMPLATE`.

**Supported testnets**
- ETH Sepolia — IdentityRegistry `0x8004a6090Cd10A7288092483047B097295Fb8847`
- Base Sepolia — IdentityRegistry `0x8004AA63c570c570eBF15376c0dB199918BFe9Fb`

**CLI**
```bash
kyra agent deploy <agent_id> --chain eth-sepolia
# reuse existing metadata URI instead of uploading
kyra agent deploy <agent_id> --chain base-sepolia --metadata-uri https://w3s.link/ipfs/<cid>
```

**SDK**
```python
client.agents.deploy(agent_id="...", chain="eth-sepolia")
```

**Dashboard**
- Open Agents page → pick chain in the Deploy card → click **Deploy on-chain**. Uses the server-side key; no prompts.

**How it works**
- Builds agent metadata JSON (name, role, model, tools, IDs, timestamps).
- Uploads to IPFS via Pinata, then calls `IdentityRegistry.register(tokenUri)`.
- Returns tx hash and on-chain agent ID parsed from the ERC-721 `Transfer` event.
- **Deployment details are saved** in the database (chain, on-chain ID, tx hash, token URI).
- Re-deploying the same agent returns the cached deployment info without creating a new transaction.

**Viewing deployment status**
```bash
kyra agent get <agent_id>  # CLI shows on-chain ID, tx, chain, metadata URI
```
In the dashboard, deployed agents show a green checkmark with deployment details (no deploy button).

## Troubleshooting

### Server Won't Start

```bash
# Check if port is in use
lsof -i :8000

# Kill existing process
kill -9 <PID>

# Restart
kyra server start
```

### LLM Errors

1. **Check API key**: Ensure `KYRA_OPENROUTER_API_KEY` is set
2. **Check model name**: Verify model exists and is spelled correctly
3. **Check rate limits**: Some providers have rate limits

### Task Stuck on "Running"

1. Check WebSocket connection in dashboard
2. Look at execution log for errors
3. Try canceling and rerunning

### Files Not Created

1. Check if `create_directory` was called first
2. Verify task workspace path in results
3. Browse workspace in dashboard

---

## Getting Help

- **Documentation**: `docs/` folder
- **Architecture**: `docs/ARCHITECTURE.md`
- **Examples**: `examples/` folder

---

## Keyboard Shortcuts (Dashboard)

| Shortcut | Action |
|----------|--------|
| `n` | New task |
| `r` | Refresh |
| `Esc` | Close modal |

