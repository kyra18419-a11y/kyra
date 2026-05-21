# Kyra Network Technical Architecture

## Overview

Kyra Network is a modular AI agent orchestration platform that enables the creation, management, and execution of AI-powered tasks through a hierarchical system of **Networks**, **Agents**, and **Tasks**. The platform supports multi-agent collaboration, task decomposition, and real-time execution monitoring.

## Architecture Diagram

```mermaid
flowchart TB
    subgraph CLIENT["🖥️ CLIENT LAYER"]
        Dashboard["<b>Dashboard</b><br/>Next.js • Port 3000"]
        SDK["<b>Python SDK</b><br/>httpx"]
        CLI["<b>CLI</b><br/>Typer • $ kyra ..."]
    end

    subgraph API["⚡ API LAYER — FastAPI • Port 8000"]
        Routes["/api/v1/networks • /api/v1/agents • /api/v1/tasks<br/>/api/v1/tools • /api/v1/workspace • /ws"]
    end

    subgraph SERVICES["🔧 SERVICE LAYER"]
        LLM["<b>LLM Service</b><br/>LiteLLM"]
        Runner["<b>Agent Runner</b>"]
        Executor["<b>Task Executor</b>"]
        Decomposer["<b>Task Decomposer</b>"]
        
        subgraph TOOLS["🛠️ TOOL REGISTRY"]
            FileOps["file_ops"]
            WebSearch["web_search"]
            CodeExec["code_exec"]
            Custom["custom tools..."]
        end
    end

    subgraph DATA["💾 DATA LAYER"]
        DB[("SQLite<br/>kyra.db<br/>─────────<br/>Networks • Agents<br/>Tasks • Subtasks<br/>Messages • Tools")]
        Workspace["📁 Sandboxed Workspace<br/>─────────────────<br/>workspace/tasks/{task_id}/<br/>workspace/shared/<br/>─────────────────<br/>Per-task isolation<br/>Path sanitization"]
    end

    Dashboard & SDK & CLI -->|"HTTP/REST<br/>WebSocket"| Routes
    Routes --> LLM & Runner & Executor & Decomposer
    Runner --> TOOLS
    Executor --> TOOLS
    SERVICES --> DB & Workspace

    style CLIENT fill:#e0f2fe,stroke:#0284c7
    style API fill:#fef3c7,stroke:#d97706
    style SERVICES fill:#f0fdf4,stroke:#16a34a
    style DATA fill:#fdf4ff,stroke:#a855f7
    style TOOLS fill:#f1f5f9,stroke:#64748b
```

## Core Concepts

### 1. Network
An **Network** is the top-level organizational unit that contains agents and tasks. Think of it as a workspace or project.

- Contains multiple Agents
- Groups related Tasks together
- Provides isolation between different projects

### 2. Agent
An **Agent** is an AI entity that executes tasks. Each agent has:

- **Role**: `assistant`, `researcher`, `coder`, `analyst`, `writer`, `custom`
- **Model**: The LLM backend (e.g., `openrouter/openai/gpt-5.4`)
- **Status**: `idle`, `busy`, `offline`
- **Tools**: List of enabled tools (empty = all tools enabled)
- **System Prompt**: Custom instructions for the agent

### 3. Task
A **Task** is a unit of work assigned to an agent. Tasks can be:

- **Simple**: Executed directly by an agent
- **Complex**: Decomposed into subtasks for multi-agent collaboration

Task lifecycle:

```mermaid
stateDiagram-v2
    [*] --> PENDING
    PENDING --> DECOMPOSING : Complex task
    PENDING --> RUNNING : Simple task
    DECOMPOSING --> READY
    READY --> RUNNING
    RUNNING --> COMPLETED : Success
    RUNNING --> FAILED : Error
    RUNNING --> IN_REVIEW
    IN_REVIEW --> COMPLETED : Approved
    IN_REVIEW --> RUNNING : Rejected
```

### 4. Subtask
A **Subtask** is part of a decomposed task. Subtasks can:

- Have dependencies on other subtasks
- Be assigned to different agents
- Go through a review workflow

Subtask lifecycle:

```mermaid
stateDiagram-v2
    [*] --> PENDING
    PENDING --> ASSIGNED
    ASSIGNED --> RUNNING
    RUNNING --> COMPLETED : Success
    RUNNING --> FAILED : Error
    RUNNING --> BLOCKED : Dependency issue
    COMPLETED --> NEEDS_REVIEW
    NEEDS_REVIEW --> APPROVED
    NEEDS_REVIEW --> REJECTED
    REJECTED --> RUNNING : Retry
    BLOCKED --> RUNNING : Unblocked
```

## Component Details

### API Layer (`kyra/server/api/`)

The API layer exposes RESTful endpoints and WebSocket connections:

| Endpoint | Description |
|----------|-------------|
| `POST /api/v1/networks` | Create network |
| `GET /api/v1/networks` | List networks |
| `POST /api/v1/agents` | Create agent |
| `POST /api/v1/agents/{id}/sleep` | Set agent offline |
| `POST /api/v1/agents/{id}/wake` | Set agent idle |
| `POST /api/v1/tasks` | Create task |
| `POST /api/v1/tasks/{id}/decompose` | Decompose task |
| `POST /api/v1/tasks/{id}/run-all` | Run all subtasks |
| `GET /api/v1/tools` | List tools |
| `GET /api/v1/workspace/browse` | Browse workspace |
| `WS /ws` | Real-time updates |

### Service Layer (`kyra/server/services/`)

#### LLM Service (`llm_service.py`)
Manages LLM interactions via LiteLLM:

```python
class LLMService:
    async def complete(prompt, model, system_prompt, history, temperature)
    async def complete_with_tools(prompt, tools, model, ...)
    async def stream(prompt, model, ...)
    def complete_sync(prompt, model, ...)  # For background threads
```

**Supported Providers:**
- OpenRouter (100+ models with single API key)
- OpenAI (direct)
- Anthropic (direct)
- Ollama (local)
- Groq, Together AI, Cohere

#### Agent Runner (`agent_runner.py`)
Executes tasks using agents:

```python
class AgentRunner:
    def run(task_description, agent, task_id, max_iterations=10):
        # 1. Build system prompt with role + tools
        # 2. Send to LLM
        # 3. Parse tool calls from response
        # 4. Execute tools
        # 5. Feed results back to LLM
        # 6. Repeat until done or max_iterations
```

**Tool Execution Flow:**
1. LLM responds with tool call in ````tool` block
2. AgentRunner extracts and validates tool call
3. Tool is executed with task workspace context
4. Result is fed back to LLM
5. Process continues until no more tool calls

#### Task Executor (`task_executor.py`)
Manages background task execution:

```python
class TaskExecutor:
    def submit_task(task_id, agent_id, description)
    def submit_subtask(parent_task_id, subtask_id, agent_id, description)
    def cancel_task(task_id)
```

Uses `ThreadPoolExecutor` for parallel execution.

#### Task Decomposer (`task_decomposer.py`)
Breaks complex tasks into subtasks:

```python
class TaskDecomposer:
    def decompose_task(task, agents, session) -> List[Subtask]
    def perform_review(subtask, reviewer) -> Dict
    def report_issue(from_agent, task, subtask, issue_description)
```

### Tool System (`kyra/server/tools/`)

#### Tool Registry
Tools are registered with metadata:

```python
register_tool(
    name="search_replace",
    display_name="Search & Replace",
    description="Find and replace text in a file",
    executor=search_replace_in_file,
    parameters_schema={
        "type": "object",
        "properties": {
            "path": {"type": "string"},
            "old_string": {"type": "string"},
            "new_string": {"type": "string"}
        },
        "required": ["path", "old_string", "new_string"]
    },
    category="file"
)
```

#### Built-in Tools

| Tool | Description | Category |
|------|-------------|----------|
| `read_file` | Read entire file | file |
| `read_file_lines` | Read specific lines | file |
| `write_file` | Write/create file | file |
| `search_replace` | Find and replace text | file |
| `insert_at_line` | Insert at specific line | file |
| `delete_lines` | Delete specific lines | file |
| `list_directory` | List directory contents | file |
| `create_directory` | Create directory | file |
| `delete_file` | Delete file | file |
| `move_file` | Move/rename file | file |
| `copy_file` | Copy file | file |
| `file_exists` | Check if path exists | file |
| `get_file_info` | Get file metadata | file |

#### Workspace Isolation

Each task operates in an isolated workspace:

```
workspace/
├── tasks/
│   ├── {task_id_1}/    # Task 1's files
│   │   ├── src/
│   │   └── README.md
│   └── {task_id_2}/    # Task 2's files
│       └── app.py
└── shared/             # Shared workspace (no task context)
```

Security features:
- Path sanitization prevents directory traversal
- Each task can only access its own workspace
- File size limits prevent resource exhaustion

### Data Models (`kyra/server/models/`)

#### Entity Relationship

```mermaid
erDiagram
    OFFICE ||--o{ AGENT : contains
    OFFICE ||--o{ TASK : contains
    TASK ||--o{ SUBTASK : has
    TASK ||--o{ AGENT_MESSAGE : has
    AGENT ||--o{ SUBTASK : assigned_to
    AGENT ||--o{ AGENT_MESSAGE : sends

    OFFICE {
        string id PK
        string name
        string description
        datetime created_at
        datetime updated_at
    }
    
    AGENT {
        string id PK
        string name
        string network_id FK
        enum role
        enum status
        string model
        json enabled_tools
        string system_prompt
    }
    
    TASK {
        string id PK
        string name
        string description
        string network_id FK
        string agent_id FK
        enum status
        json result
        string error
    }
    
    SUBTASK {
        string id PK
        string name
        string parent_task_id FK
        string assigned_agent_id FK
        json depends_on
        enum status
        int order
    }
```

#### Key Models

**Network:**
```python
class Network(Base):
    id: str
    name: str
    description: Optional[str]
    created_at: datetime
    updated_at: datetime
    # Relations
    agents: List[Agent]
    tasks: List[Task]
```

**Agent:**
```python
class Agent(Base):
    id: str
    name: str
    network_id: str
    role: AgentRole  # assistant, researcher, coder, analyst, writer
    status: AgentStatus  # idle, busy, offline
    model: str  # e.g., "openrouter/openai/gpt-5.4"
    enabled_tools: List[str]  # Empty = all tools
    system_prompt: Optional[str]
    specializations: List[str]
```

**Task:**
```python
class Task(Base):
    id: str
    name: str
    description: str
    network_id: str
    agent_id: Optional[str]
    status: TaskStatus
    result: Optional[Dict]
    error: Optional[str]
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
```

**Subtask:**
```python
class Subtask(Base):
    id: str
    name: str
    description: str
    parent_task_id: str
    assigned_agent_id: Optional[str]
    depends_on: List[str]  # Subtask IDs or order numbers
    status: SubtaskStatus
    order: int
    result: Optional[Dict]
    reviewed_by_agent_id: Optional[str]
    review_status: Optional[str]
```

**AgentMessage:**
```python
class AgentMessage(Base):
    id: str
    from_agent_id: str
    to_agent_id: Optional[str]  # None = broadcast
    task_id: Optional[str]
    subtask_id: Optional[str]
    message_type: MessageType  # handoff, status, question, review_request, etc.
    subject: str
    content: str
    priority: str  # low, normal, high, urgent
```

### WebSocket Communication

Real-time updates via WebSocket at `/ws`:

```javascript
// Subscribe to task updates
ws.send(JSON.stringify({
    action: "subscribe",
    task_id: "abc-123"
}));

// Receive updates
ws.onmessage = (event) => {
    const message = JSON.parse(event.data);
    // message.type: "task_update" | "network_update"
    // message.data: { event_type, ... }
};
```

Event types:
- `execution_started` - Task began
- `iteration_started` - New LLM iteration
- `llm_call_started` - Calling LLM
- `llm_response` - LLM responded
- `tool_called` - Tool invoked
- `tool_result` - Tool returned
- `execution_completed` - Task finished

### Client Layer

#### Python SDK (`kyra/client/`)

The SDK provides a clean, resource-based API for interacting with Kyra Network:

```python
from kyra import KyraClient

# Supports context manager pattern
with KyraClient(base_url="http://localhost:8000") as client:
    # Check health and configuration
    client.health()
    
    # Available resources
    client.networks      # Network management
    client.agents       # Agent management  
    client.tasks        # Task management
    client.tools        # Tool listing
    client.config       # Configuration & models
    client.workspace    # File operations
```

**SDK Resource Methods:**

| Resource | Methods |
|----------|---------|
| `networks` | `create(name, description)`, `get(id)`, `list()`, `delete(id)` |
| `agents` | `create(name, network_id, role, model)`, `get(id)`, `list(network_id)`, `update(id, ...)`, `delete(id)`, `sleep(id)`, `wake(id)` |
| `tasks` | `create(description, network_id, name, agent_id, run_mode)`, `get(id)`, `list(network_id, status, limit)`, `wait(id, timeout)`, `decompose(id)`, `get_subtasks(id)`, `execute_subtask(task_id, subtask_id)`, `run_all_subtasks(id)`, `continue_task(id, message)`, `cancel(id)`, `get_messages(id)`, `request_review(task_id, subtask_id, reviewer)` |
| `tools` | `list(category)` |
| `config` | `get()`, `get_models(provider)`, `get_all_models()`, `get_models_by_provider()`, `get_providers()`, `get_default_model()`, `test_model(model_id)`, `reload()` |
| `workspace` | `get_info(task_id)`, `list_task_workspaces()`, `browse(path, task_id)`, `read_file(path, start_line, end_line)`, `get_file_info(path)`, `write_file(path, content, append)`, `delete_file(path)`, `create_directory(path)`, `delete_directory(path, recursive)`, `get_tree(path, max_depth)` |

**Example: Multi-Agent Task Workflow**

```python
with KyraClient() as client:
    # Create network and agents
    network = client.networks.create(name="Dev Team")
    
    researcher = client.agents.create(
        name="Researcher", network_id=network["id"], role="researcher"
    )
    coder = client.agents.create(
        name="Coder", network_id=network["id"], role="coder"
    )
    
    # Create and decompose a complex task
    task = client.tasks.create(
        network_id=network["id"],
        description="Build a REST API for user management",
        run_mode="decompose"
    )
    
    # Wait for decomposition
    task = client.tasks.wait(task["id"], timeout=60)
    
    # View subtasks
    subtasks = client.tasks.get_subtasks(task["id"])
    for st in subtasks["subtasks"]:
        print(f"{st['order']}. {st['name']} - {st['status']}")
    
    # Run all subtasks with dependency resolution
    client.tasks.run_all_subtasks(task["id"])
    
    # Wait for completion
    result = client.tasks.wait(task["id"], timeout=600)
    print(result["result"]["output"])
```

#### CLI (`kyra/cli/`)

Full-featured command-line interface built with Typer and Rich:

**Global Commands:**

```bash
kyra version              # Show version
kyra health               # Check API health
kyra models               # List available LLM models
kyra models --all         # Show all models (including unconfigured)
kyra providers            # Show provider configuration status
kyra test-model <id>      # Test if a model works
kyra tools                # List available tools
kyra tools -c file        # Filter tools by category
```

**Server Management:**

```bash
kyra server start                    # Start API + Dashboard
kyra server start --no-dashboard     # API only
kyra server start --reload           # Development mode
kyra server start -p 9000            # Custom port
```

**Network Management:**

```bash
kyra network create "My Workspace"    # Create network
kyra network list                     # List all networks
kyra network get <id>                 # Get details
kyra network delete <id>              # Delete network
```

**Agent Management:**

```bash
kyra agent create -n "Coder" -o <network_id> -r coder -m openai/gpt-5.4
kyra agent list                      # List all agents
kyra agent list -o <network_id>       # Filter by network
kyra agent get <id>                  # Get details
kyra agent update <id> --model openai/gpt-5.4
kyra agent sleep <id>                # Set offline
kyra agent wake <id>                 # Set idle
kyra agent delete <id>               # Delete agent
```

**Task Management:**

```bash
# Create and run tasks
kyra task create "Research AI trends" -o <network_id>
kyra task create "Build API" -o <network_id> --mode decompose
kyra task create "Quick task" -o <network_id> --wait

# Monitor tasks
kyra task list                       # List all tasks
kyra task list -s running            # Filter by status
kyra task get <id>                   # Full details
kyra task get <id> --subtasks        # Include subtasks
kyra task get <id> --messages        # Include agent messages
kyra task status <id>                # Quick status check

# Subtask management
kyra task decompose <id>             # Break into subtasks
kyra task subtasks <id>              # List subtasks
kyra task run-subtask <task_id> <subtask_id>
kyra task run-all <id>               # Run all with dependencies
kyra task run-all <id> --no-wait     # Don't wait for completion

# Task lifecycle
kyra task continue <id> "Additional instructions"
kyra task cancel <id>
kyra task review <task_id> <subtask_id>
kyra task messages <id>              # View agent messages
```

**Workspace Management:**

```bash
kyra workspace list                  # List task workspaces
kyra workspace info                  # Workspace info
kyra workspace info -t <task_id>     # Task-specific workspace

kyra workspace browse .              # Browse root
kyra workspace browse src/           # Browse directory
kyra workspace tree                  # Directory tree
kyra workspace tree -d 5             # Max depth

kyra workspace cat README.md         # Read file
kyra workspace cat app.py -s 10 -e 50  # Read lines 10-50
kyra workspace write test.txt -c "Hello"
kyra workspace mkdir src/utils
kyra workspace rm old_file.py
kyra workspace rm old_dir/ -r        # Recursive delete
```

**Configuration:**

```bash
kyra config init                     # Interactive setup
kyra config show                     # Show CLI config
kyra config set base_url http://localhost:9000
kyra config server                   # Show server config
kyra config reload                   # Reload server config
```

#### Dashboard (`dashboard/`)

Next.js application with:
- Network/Agent/Task management
- Real-time task execution viewer
- Workspace file browser
- Subtask management
- Agent message viewer

## Execution Flow

### Simple Task Execution

```
1. User creates task via API/SDK/CLI
2. API assigns agent (or uses specified one)
3. TaskExecutor.submit_task() queues execution
4. AgentRunner.run() in background thread:
   a. Build system prompt
   b. Call LLM with task description
   c. Parse tool calls from response
   d. Execute tools
   e. Feed results back to LLM
   f. Repeat until done
5. Task result saved to database
6. WebSocket notifies clients
```

### Multi-Agent Task Execution

```
1. User creates task with run_mode="decompose"
2. TaskDecomposer breaks task into subtasks
3. Subtasks assigned to best-fit agents
4. User triggers "Run All" 
5. Dependency resolution:
   a. Identify subtasks with no dependencies
   b. Run those in parallel
   c. As subtasks complete, unblock dependents
   d. Continue until all done
6. Agent review phase (optional)
7. Summary generation
8. Task marked complete
```


## Extensibility

### Adding Custom Tools

```python
from kyra.server.tools import register_tool

def my_custom_tool(param1: str, param2: int) -> Dict:
    # Implementation
    return {"result": "..."}

register_tool(
    name="my_tool",
    display_name="My Custom Tool",
    description="Does something useful",
    executor=my_custom_tool,
    parameters_schema={
        "type": "object",
        "properties": {
            "param1": {"type": "string"},
            "param2": {"type": "integer"}
        },
        "required": ["param1"]
    },
    category="custom"
)
```

### Adding Custom Agents Roles

Extend `AgentRole` enum and add to `ROLE_PROMPTS` in `agent_runner.py`.

## Technology Stack

| Component | Technology |
|-----------|------------|
| API Server | FastAPI + Uvicorn |
| Database | SQLAlchemy + SQLite |
| LLM Integration | LiteLLM |
| Dashboard | Next.js + React |
| CLI | Typer + Rich |
| HTTP Client | httpx |
| Real-time | WebSockets |
| Package Manager | Hatch |

