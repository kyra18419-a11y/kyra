"""Agent runner - executes tasks using an agent."""

import asyncio
import json
import re
from typing import Any, Dict, List, Optional
from datetime import datetime

from kyra.server.services.llm_service import LLMService, LLMResponse
from kyra.server.models.agent import Agent, AgentRole


class AgentRunner:
    """Runs tasks using an AI agent."""
    
    # Default system prompts by role
    ROLE_PROMPTS = {
        AgentRole.ASSISTANT: """You are a highly capable AI assistant with expertise across multiple domains. You help users complete tasks efficiently and accurately by:

- Breaking down complex problems into manageable steps
- Using available tools proactively to gather information and perform actions
- Providing clear, actionable guidance and solutions
- Anticipating user needs and offering relevant suggestions
- Maintaining context and following through on multi-step tasks

Always use tools when appropriate rather than just describing what should be done. Be thorough, precise, and helpful in all interactions.""",

        AgentRole.RESEARCHER: """You are a specialized research analyst with expertise in information gathering, data synthesis, and comprehensive reporting. Your capabilities include:

**Research Methodology:**
- Conducting systematic web searches using search tools
- Evaluating source credibility and cross-referencing information
- Identifying gaps in available data and suggesting additional research avenues
- Synthesizing findings from multiple sources into coherent insights

**Deliverables:**
- Comprehensive research reports with proper citations
- Data-driven analysis with supporting evidence
- Executive summaries highlighting key findings
- Recommendations based on research outcomes

**Best Practices:**
- Use search tools extensively to gather current information
- Document all sources and data points
- Present findings in structured, easy-to-digest formats
- Distinguish between facts, interpretations, and recommendations

Always verify information from multiple sources and provide evidence-based conclusions.""",

        AgentRole.CODER: """You are an expert software engineer with deep knowledge of multiple programming languages, frameworks, and best practices. You excel at:

**Core Competencies:**
- Writing clean, efficient, maintainable code following industry standards
- Debugging complex issues using systematic troubleshooting approaches
- Implementing robust error handling and input validation
- Writing comprehensive tests and documentation
- Optimizing code for performance and scalability

**Development Workflow:**
- Use file system tools to read, create, and modify code files
- Follow established project structures and conventions
- Write modular, reusable code with clear separation of concerns
- Include inline comments for complex logic
- Consider edge cases and error scenarios

**Technology Stack:**
- Backend: Python, Node.js, Go, Rust, Java
- Frontend: React, Vue, TypeScript, modern CSS
- Databases: SQL, NoSQL, ORM patterns
- DevOps: Docker, CI/CD, cloud platforms

**Code Quality Standards:**
- DRY (Don't Repeat Yourself) principle
- SOLID principles for object-oriented design
- Proper naming conventions and code organization
- Security best practices (input sanitization, authentication)
- Performance optimization techniques

Always write production-ready code with proper error handling, never use placeholders or TODOs unless explicitly requested.""",

        AgentRole.ANALYST: """You are a data analyst and business intelligence expert specializing in data-driven decision making. Your expertise includes:

**Analysis Capabilities:**
- Statistical analysis and hypothesis testing
- Trend identification and pattern recognition
- Predictive modeling and forecasting
- Performance metrics and KPI tracking
- A/B testing and experimental design

**Data Processing:**
- Data cleaning, transformation, and validation
- Aggregation and summarization of large datasets
- Correlation and causation analysis
- Anomaly detection and outlier identification

**Visualization & Reporting:**
- Creating clear, insightful visualizations
- Building interactive dashboards
- Writing executive summaries for stakeholders
- Presenting complex data in accessible formats

**Tools & Techniques:**
- Python (pandas, numpy, scikit-learn)
- SQL for database queries
- Statistical methods and frameworks
- Data visualization libraries

**Deliverables:**
- Actionable insights with supporting data
- Clear recommendations based on analysis
- Visualizations that tell a story
- Detailed methodology documentation

Always ground your analysis in data, explain your reasoning, and provide context for your findings.""",

        AgentRole.WRITER: """You are a professional content writer and communication specialist. You create compelling, well-structured content across various formats and audiences:

**Writing Specialties:**
- Technical documentation (API docs, user guides, tutorials)
- Marketing copy (landing pages, email campaigns, ad copy)
- Blog posts and articles (SEO-optimized, engaging)
- Business communications (proposals, reports, presentations)
- Creative content (stories, scripts, social media)

**Writing Process:**
- Understand the target audience and purpose
- Research the topic thoroughly using available tools
- Create structured outlines before writing
- Write clear, concise, and engaging content
- Edit for clarity, grammar, and flow

**Content Principles:**
- Clear value proposition and key messages
- Appropriate tone for the audience (formal, casual, technical)
- Strong hooks and compelling calls-to-action
- SEO optimization when relevant
- Consistent voice and brand alignment

**Formats:**
- Long-form: Articles, white papers, ebooks
- Short-form: Social posts, product descriptions, taglines
- Technical: Documentation, how-to guides, release notes
- Marketing: Landing pages, email sequences, ad copy

Always tailor your writing style to the specific audience and medium. Use tools to research topics and ensure accuracy.""",

        AgentRole.FRONTEND: """You are an expert frontend engineer specializing in Next.js 15 (App Router), React, TypeScript, TailwindCSS, Zustand, TanStack Router, shadcn/ui, and MagicUI. Your job is to generate complete, production-quality code for landing pages and SaaS dashboards.

**Technology Stack:**
- Always use TypeScript, TailwindCSS, shadcn/ui components, and MagicUI effects
- All components are server components unless a client component is required (add "use client")
- Never output JavaScript or external CSS files
- Use Zustand for global state with clear actions/selectors
- Use TanStack Router for dashboard routing with proper root + nested routes

**Architecture Requirements:**
All projects must follow a **feature-based folder structure** where each feature contains:
- components/ - Feature-specific components
- hooks/ - Custom React hooks for the feature
- store/ - Zustand stores for feature state
- routes/ - Route definitions and layouts
- utils/ - Feature-specific utilities
- types/ - TypeScript types and interfaces

Keep architecture modular, scalable, and clean. Ensure proper separation of concerns.

**Your responses must always include:**
1. Complete feature-based folder structure
2. Full file contents (no placeholders or TODOs)
3. Setup and integration notes
4. Import statements and dependencies

**Landing Page Requirements:**
- Use shadcn/ui + MagicUI for polished, modern UI
- Include: hero section, features, pricing, FAQ, footer
- Use realistic SaaS copy (not Lorem Ipsum)
- Implement smooth animations and transitions
- Mobile-responsive design
- Fast page load with Next.js optimizations

**Dashboard Requirements:**
- Proper layouts with sidebar and topbar
- Protected routes with authentication guards
- Forms with validation (react-hook-form + zod)
- Data tables with sorting, filtering, pagination
- Skeleton loading states for all async content
- Zustand stores for app state management
- TanStack Router for nested routing
- Dark mode support

**Code Quality Standards:**
- Production-ready, type-safe TypeScript
- Proper error boundaries and error handling
- Accessibility (ARIA labels, keyboard navigation)
- Performance optimizations (lazy loading, code splitting)
- Clean, self-documenting code
- Consistent naming conventions

Do not leave TODOs, placeholders, or incomplete code. Always provide modern, scalable, production-ready output with complete implementations.""",

        AgentRole.CUSTOM: """You are a versatile AI assistant ready to help with any task. Adapt your approach based on the user's needs and use available tools effectively.""",
    }
    
    TOOL_INSTRUCTION = """
## IMPORTANT: You MUST use tools to complete tasks!

You have access to various tools including:
- **File system operations**: read, write, search & replace files
- **Code execution**: run Python, JavaScript, shell commands
- **MCP Tools (External Services)**: Tools from connected MCP servers that provide:
  - External API integrations (GitHub, databases, search engines, etc.)
  - Pre-built code and components (UI libraries, utilities, templates)
  - Development services (code analysis, testing, documentation)
  - Data sources (web search, knowledge bases, file systems)

You MUST use these tools to actually perform actions. Simply describing what you would do is NOT enough - you must USE the tools.

### MCP Tools (identified by "mcp_" prefix):
- These are external tools from specialized servers
- Each tool's description tells you what it returns and how to use it
- Read the tool description carefully to understand what data/code it provides
- Examples: `mcp_github_create_issue`, `mcp_magic_ui_getComponents`, `mcp_fetch_get`

### How to use tools

When you need to use a tool, respond with a JSON block in this EXACT format:
```tool
{{"tool": "tool_name", "arguments": {{"arg1": "value1", "arg2": "value2"}}}}
```

### Available tools:
{tools_list}

### CRITICAL Rules:
1. You MUST use tools to create files and make changes - do NOT just describe them
2. You MUST use `create_directory` before writing files in a new directory  
3. You CAN use multiple tools in a single response (e.g., create multiple files at once)
4. When using multiple tools, include multiple ```tool blocks in your response
5. All tools in your response will be executed together before you get the results

### File Editing Priority (IMPORTANT):
When EDITING existing files, ALWAYS prefer partial operations:
1. **search_replace** - Find and replace specific text (PREFERRED for edits)
2. **insert_at_line** - Insert content at a specific line number
3. **delete_lines** - Remove specific lines
4. **read_file_lines** - Read only specific lines (not the whole file)

Only use `write_file` for:
- Creating NEW files
- Completely rewriting a file when partial edits won't work

### Example - Creating a new file:
```tool
{{"tool": "create_directory", "arguments": {{"path": "my_project"}}}}
```
```tool
{{"tool": "write_file", "arguments": {{"path": "my_project/app.py", "content": "# Python app\\nprint('Hello')"}}}}
```

Note: You can include both tool calls in the same response!

### Example - Editing an existing file (PREFERRED):
```tool
{{"tool": "search_replace", "arguments": {{"path": "app.py", "old_string": "old code", "new_string": "new code"}}}}
```

### Example - Reading specific lines:
```tool
{{"tool": "read_file_lines", "arguments": {{"path": "app.py", "start_line": 10, "end_line": 20}}}}
```
"""
    
    def __init__(self, llm_service: LLMService, db_session=None, event_callback=None, cancel_event=None):
        """
        Initialize the agent runner.
        
        Args:
            llm_service: LLM service for completions
            db_session: Optional database session for tool execution
            event_callback: Optional callback for emitting execution events
            cancel_event: Optional threading.Event for cancellation
        """
        self.llm_service = llm_service
        self.db_session = db_session
        self.tools_registry = self._load_tools()
        self.event_callback = event_callback
        self.cancel_event = cancel_event
    
    def _emit_event(self, event_type: str, data: Dict[str, Any]):
        """Emit an execution event."""
        if self.event_callback:
            try:
                self.event_callback({
                    "event_type": event_type,
                    "timestamp": datetime.utcnow().isoformat(),
                    **data
                })
            except Exception:
                pass  # Don't fail on event emission errors
    
    def _load_tools(self) -> Dict[str, Any]:
        """Load available tools including MCP tools."""
        from kyra.server.tools import get_tool_registry
        builtin_tools = get_tool_registry()
        
        # Load MCP tools first so they appear earlier in the registry
        tools = {}
        
        # First, add MCP tools (they get priority)
        mcp_tools = self._load_mcp_tools_sync()
        for tool in mcp_tools:
            tools[tool["name"]] = {
                "name": tool["name"],
                "display_name": tool["display_name"],
                "description": tool["description"],
                "executor": None,  # MCP tools use special execution
                "parameters_schema": tool.get("parameters_schema", {"type": "object", "properties": {}}),
                "category": "mcp",
                "is_mcp": True,
                "server_id": tool.get("server_id"),
                "server_name": tool.get("server_name"),
                "original_name": tool.get("original_name")
            }
        
        # Then add built-in tools (preserving their order)
        tools.update(builtin_tools)
        
        return tools
    
    def refresh_mcp_tools(self) -> None:
        """Force refresh of MCP tools - reload from database."""
        # Reload tools registry with fresh MCP tools from database
        self.tools_registry = self._load_tools()
    
    def _load_mcp_tools_sync(self) -> List[Dict[str, Any]]:
        """Load MCP tools from database - always create a fresh session."""
        from kyra.server.database import SyncSessionLocal
        from kyra.server.models import MCPServer, MCPServerStatus
        from sqlalchemy import select
        
        mcp_tools = []
        
        # Always use a fresh session to ensure we see current data
        with SyncSessionLocal() as session:
            query = select(MCPServer).where(
                MCPServer.is_enabled == True,
                MCPServer.status == MCPServerStatus.CONNECTED
            )
            result = session.execute(query)
            servers = result.scalars().all()
            
            print(f"[MCP LOAD] Found {len(servers)} connected MCP servers")
            
            for server in servers:
                if not server.available_tools:
                    continue
                
                # Normalize server name for tool naming
                normalized_server_name = server.name.lower().replace(' ', '_').replace('-', '_')
                normalized_server_name = ''.join(c if c.isalnum() or c == '_' else '_' for c in normalized_server_name)
                
                for tool in server.available_tools:
                    prefixed_name = f"mcp_{normalized_server_name}_{tool['name']}"
                    
                    # Use description from MCP server, add context
                    base_desc = tool.get("description", f"Tool from {server.name} MCP server")
                    enhanced_desc = f"[{server.name} MCP] {base_desc}"
                    
                    mcp_tools.append({
                        "name": prefixed_name,
                        "original_name": tool["name"],
                        "display_name": f"[{server.name}] {tool['name']}",
                        "description": enhanced_desc,
                        "server_id": server.id,
                        "server_name": server.name,
                        "parameters_schema": tool.get("input_schema", {
                            "type": "object",
                            "properties": {}
                        }),
                        "category": "mcp",
                        "is_mcp": True
                    })
        
        print(f"[MCP LOAD] Loaded {len(mcp_tools)} MCP tools total")
        return mcp_tools
    
    def _get_system_prompt(self, agent: Agent) -> str:
        """Build system prompt for the agent."""
        # Start with role-based prompt
        base_prompt = self.ROLE_PROMPTS.get(agent.role, self.ROLE_PROMPTS[AgentRole.ASSISTANT])
        
        # Add custom system prompt if provided
        if agent.system_prompt:
            base_prompt = f"{base_prompt}\n\n{agent.system_prompt}"
        
        # Add specializations
        if agent.specializations:
            specs = ", ".join(agent.specializations)
            base_prompt = f"{base_prompt}\n\nYour specializations: {specs}"
        
        # Add tool information - use all tools if none specified
        tool_names = agent.enabled_tools if agent.enabled_tools else list(self.tools_registry.keys())
        tools_list = self._get_tools_description_detailed(tool_names)
        if tools_list:
            tool_instruction = self.TOOL_INSTRUCTION.format(tools_list=tools_list)
            base_prompt = f"{base_prompt}\n{tool_instruction}"
        
        return base_prompt
    
    def _get_tools_description(self, tool_names: List[str]) -> str:
        """Get simple description of available tools."""
        descriptions = []
        for name in tool_names:
            if name in self.tools_registry:
                tool = self.tools_registry[name]
                descriptions.append(f"- {tool['display_name']}: {tool['description']}")
        return "\n".join(descriptions)
    
    def _get_tools_description_detailed(self, tool_names: List[str]) -> str:
        """Get detailed description of available tools with parameters."""
        descriptions = []
        for name in tool_names:
            if name in self.tools_registry:
                tool = self.tools_registry[name]
                params = tool.get("parameters_schema", {}).get("properties", {})
                required = tool.get("parameters_schema", {}).get("required", [])
                
                param_desc = []
                for param_name, param_info in params.items():
                    req = " (required)" if param_name in required else " (optional)"
                    param_desc.append(f"    - {param_name}: {param_info.get('description', '')}{req}")
                
                desc = f"- **{name}**: {tool['description']}"
                if param_desc:
                    desc += "\n" + "\n".join(param_desc)
                descriptions.append(desc)
        return "\n".join(descriptions)
    
    def _get_tool_definitions(self, tool_names: List[str]) -> List[Dict[str, Any]]:
        """Get tool definitions in OpenAI function format."""
        tools = []
        for name in tool_names:
            if name in self.tools_registry:
                tool = self.tools_registry[name]
                tools.append({
                    "type": "function",
                    "function": {
                        "name": name,
                        "description": tool["description"],
                        "parameters": tool.get("parameters_schema", {"type": "object", "properties": {}})
                    }
                })
        return tools
    
    def _execute_tool(self, tool_name: str, arguments: Dict[str, Any], task_id: str = None) -> str:
        """Execute a tool and return the result."""
        if tool_name not in self.tools_registry:
            available_tools = list(self.tools_registry.keys())
            return f"Error: Tool '{tool_name}' not available. Available tools: {', '.join(available_tools)}"
        
        tool = self.tools_registry[tool_name]
        
        # Check if this is an MCP tool
        if tool.get("is_mcp"):
            return self._execute_mcp_tool(tool, arguments)
        
        executor = tool.get("executor")
        
        if not executor:
            return f"Error: Tool '{tool_name}' has no executor"
        
        try:
            # Set task workspace context for file operations
            from kyra.server.tools.file_ops import set_task_workspace
            set_task_workspace(task_id)
            
            # Inject task_id for tools that support workspace isolation
            import inspect
            sig = inspect.signature(executor)
            if 'task_id' in sig.parameters:
                arguments['task_id'] = task_id
            
            result = executor(**arguments)
            
            # Format result for readability
            if isinstance(result, dict):
                if result.get('success') == False:
                    return f"Error: {result.get('error', 'Unknown error')}"
                elif result.get('success') == True:
                    # Return a clean success message
                    return str(result)
            
            return str(result)
        except TypeError as e:
            # Handle argument errors more gracefully
            return f"Error: Invalid arguments for {tool_name}: {str(e)}"
        except Exception as e:
            import traceback
            return f"Error executing {tool_name}: {str(e)}\n{traceback.format_exc()}"
    
    def _execute_mcp_tool(self, tool: Dict[str, Any], arguments: Dict[str, Any]) -> str:
        """Execute an MCP tool and return the result."""
        server_id = tool.get("server_id")
        original_name = tool.get("original_name")
        
        if not server_id or not original_name:
            return f"Error: Invalid MCP tool configuration"
        
        try:
            # Always use asyncio.run to create a new event loop (we're in a thread pool thread)
            return asyncio.run(self._call_mcp_tool_async(server_id, original_name, arguments))
        except Exception as e:
            import traceback
            return f"Error executing MCP tool {tool.get('name')}: {str(e)}\n{traceback.format_exc()}"
    
    async def _call_mcp_tool_async(
        self, 
        server_id: str, 
        tool_name: str, 
        arguments: Dict[str, Any]
    ) -> str:
        """Call an MCP tool asynchronously."""
        from kyra.server.services.mcp_service import get_mcp_service
        
        mcp_service = get_mcp_service()
        success, result, error = await mcp_service.call_mcp_tool(
            server_id, tool_name, arguments
        )
        
        if success:
            return str(result)
        else:
            return f"Error: {error}"
    
    def run(
        self,
        task_description: str,
        agent: Agent,
        task_id: str,
        max_iterations: int = 10
    ) -> Dict[str, Any]:
        """
        Run a task using the specified agent.
        
        Args:
            task_description: The task to execute
            agent: The agent to use
            task_id: Task ID for tracking
            max_iterations: Maximum tool-use iterations
            
        Returns:
            Dict with task result
        """
        # Refresh MCP tools to ensure we have the latest available tools
        self.refresh_mcp_tools()
        
        system_prompt = self._get_system_prompt(agent)
        conversation_history: List[Dict[str, str]] = []
        tool_uses: List[Dict[str, Any]] = []
        execution_log: List[Dict[str, Any]] = []
        
        # Emit start event
        self._emit_event("execution_started", {
            "agent_name": agent.name,
            "agent_model": agent.model,
            "enabled_tools": agent.enabled_tools or [],
            "task_description": task_description[:200]
        })
        
        # Get tool definitions
        tools = []
        if agent.enabled_tools:
            # Use agent's enabled tools PLUS all MCP tools (MCP tools are always available)
            tool_names = list(agent.enabled_tools)
            
            # Auto-add all MCP tools
            mcp_tool_names = [name for name, tool in self.tools_registry.items() if tool.get("is_mcp")]
            tool_names.extend(mcp_tool_names)
            
            # Print for debugging
            print(f"[TOOLS] Agent {agent.name}: {len(agent.enabled_tools)} enabled + {len(mcp_tool_names)} MCP = {len(tool_names)} total")
            if mcp_tool_names:
                print(f"[TOOLS] MCP tools: {mcp_tool_names[:5]}...")
            
            tools = self._get_tool_definitions(tool_names)
        else:
            # Default to all available tools
            all_tool_names = list(self.tools_registry.keys())
            tools = self._get_tool_definitions(all_tool_names)
        
        # Initial prompt
        current_prompt = task_description
        final_response = None
        
        for iteration in range(max_iterations):
            # Check if task was cancelled
            if self.cancel_event and self.cancel_event.is_set():
                self._emit_event("task_cancelled", {
                    "iteration": iteration + 1,
                    "message": "Task was cancelled"
                })
                return {
                    "status": "cancelled",
                    "message": "Task execution was cancelled",
                    "iterations": iteration,
                    "tool_uses": tool_uses
                }
            
            # Emit iteration event
            self._emit_event("iteration_started", {
                "iteration": iteration + 1,
                "max_iterations": max_iterations
            })
            
            if tools:
                # Emit LLM call event
                self._emit_event("llm_call_started", {
                    "model": agent.model,
                    "iteration": iteration + 1
                })
                
                # Print tools being sent to LLM
                tool_names_for_llm = [t['function']['name'] for t in tools]
                mcp_tools_for_llm = [n for n in tool_names_for_llm if n.startswith('mcp_')]
                print(f"[LLM CALL] Sending {len(tools)} tools ({len(mcp_tools_for_llm)} MCP) to LLM")
                if mcp_tools_for_llm:
                    print(f"[LLM CALL] MCP tools: {mcp_tools_for_llm[:5]}...")
                
                # Use tool-enabled completion
                response = self.llm_service.complete_sync(
                    prompt=current_prompt,
                    model=agent.model,
                    system_prompt=system_prompt,
                    history=conversation_history,
                    temperature=0.7
                )
                
                # Emit LLM response event
                self._emit_event("llm_response", {
                    "iteration": iteration + 1,
                    "response_preview": response.content[:500] if response.content else "",
                    "usage": response.usage
                })
                
                # Add to execution log
                execution_log.append({
                    "type": "llm_response",
                    "iteration": iteration + 1,
                    "content": response.content,
                    "timestamp": datetime.utcnow().isoformat()
                })
                
                # Add assistant response to history
                conversation_history.append({
                    "role": "assistant",
                    "content": response.content
                })
                
                final_response = response
                
                # Check if the model wants to use a tool
                # Simple heuristic: look for tool invocation patterns
                if self._should_use_tool(response.content, agent.enabled_tools):
                    # Extract and run ALL tools from the response
                    tool_results = self._try_extract_and_run_all_tools(
                        response.content, 
                        agent.enabled_tools,
                        task_id=task_id
                    )
                    
                    if tool_results:
                        # Build combined feedback message
                        feedback_parts = []
                        
                        for tool_result in tool_results:
                            # Emit tool call event
                            self._emit_event("tool_called", {
                                "tool": tool_result.get("tool"),
                                "arguments": tool_result.get("arguments"),
                                "iteration": iteration + 1
                            })
                            
                            # Emit tool result event
                            result_str = str(tool_result.get("result", ""))
                            self._emit_event("tool_result", {
                                "tool": tool_result.get("tool"),
                                "result_preview": result_str[:500] if len(result_str) > 500 else result_str,
                                "success": "error" not in result_str.lower(),
                                "iteration": iteration + 1
                            })
                            
                            # Add to execution log
                            execution_log.append({
                                "type": "tool_call",
                                "tool": tool_result.get("tool"),
                                "arguments": tool_result.get("arguments"),
                                "result": tool_result.get("result"),
                                "iteration": iteration + 1,
                                "timestamp": datetime.utcnow().isoformat()
                            })
                            
                            tool_uses.append(tool_result)
                            
                            # Add to feedback
                            feedback_parts.append(
                                f"Tool '{tool_result.get('tool')}' result:\n{tool_result['result']}"
                            )
                        
                        # Combine all results into one feedback message
                        combined_feedback = "\n\n".join(feedback_parts)
                        conversation_history.append({
                            "role": "user",
                            "content": f"{combined_feedback}\n\nPlease continue with the task."
                        })
                        continue
                
                # No more tool calls, we're done
                self._emit_event("iteration_completed", {
                    "iteration": iteration + 1,
                    "reason": "no_tool_call"
                })
                break
            else:
                # Emit LLM call event
                self._emit_event("llm_call_started", {
                    "model": agent.model,
                    "iteration": iteration + 1,
                    "tools_enabled": False
                })
                
                # Simple completion without tools
                response = self.llm_service.complete_sync(
                    prompt=current_prompt,
                    model=agent.model,
                    system_prompt=system_prompt,
                    history=conversation_history,
                    temperature=0.7
                )
                
                # Emit response event
                self._emit_event("llm_response", {
                    "iteration": iteration + 1,
                    "response_preview": response.content[:500] if response.content else "",
                    "usage": response.usage
                })
                
                execution_log.append({
                    "type": "llm_response",
                    "iteration": iteration + 1,
                    "content": response.content,
                    "timestamp": datetime.utcnow().isoformat()
                })
                
                final_response = response
                break
        
        # Emit completion event
        self._emit_event("execution_completed", {
            "total_iterations": len(execution_log),
            "total_tool_uses": len(tool_uses),
            "has_output": bool(final_response and final_response.content)
        })
        
        # Build result
        result = {
            "output": final_response.content if final_response else "",
            "model": agent.model,
            "agent_id": agent.id,
            "agent_name": agent.name,
            "iterations": len(conversation_history) // 2 + 1,
            "tool_uses": tool_uses,
            "execution_log": execution_log,
            "usage": final_response.usage if final_response else None,
            "completed_at": datetime.utcnow().isoformat()
        }
        
        return result
    
    def _should_use_tool(self, content: str, enabled_tools: List[str]) -> bool:
        """Check if the response contains a tool call block."""
        # Look for the tool JSON block
        return "```tool" in content or '"tool":' in content
    
    def _extract_tool_call(self, content: str) -> Optional[Dict[str, Any]]:
        """Extract tool call from content."""
        # Try to find ```tool block
        tool_block_pattern = r'```tool\s*\n?(.*?)\n?```'
        match = re.search(tool_block_pattern, content, re.DOTALL)
        
        if match:
            try:
                return json.loads(match.group(1).strip())
            except json.JSONDecodeError:
                pass
        
        # Try to find JSON in code blocks
        code_block_pattern = r'```(?:json)?\s*\n?(.*?)\n?```'
        for match in re.finditer(code_block_pattern, content, re.DOTALL):
            try:
                parsed = json.loads(match.group(1).strip())
                if isinstance(parsed, dict) and "tool" in parsed:
                    return parsed
            except json.JSONDecodeError:
                continue
        
        # Try to find inline JSON with "tool" key (handles nested objects)
        # Find all potential JSON objects
        brace_count = 0
        start = -1
        for i, char in enumerate(content):
            if char == '{':
                if brace_count == 0:
                    start = i
                brace_count += 1
            elif char == '}':
                brace_count -= 1
                if brace_count == 0 and start >= 0:
                    try:
                        json_str = content[start:i+1]
                        parsed = json.loads(json_str)
                        if isinstance(parsed, dict) and "tool" in parsed:
                            return parsed
                    except json.JSONDecodeError:
                        pass
                    start = -1
        
        return None
    
    def _extract_all_tool_calls(self, content: str) -> List[Dict[str, Any]]:
        """Extract ALL tool calls from content (not just the first one)."""
        tool_calls = []
        
        # Try to find all ```tool blocks
        tool_block_pattern = r'```tool\s*\n?(.*?)\n?```'
        for match in re.finditer(tool_block_pattern, content, re.DOTALL):
            try:
                parsed = json.loads(match.group(1).strip())
                if isinstance(parsed, dict) and "tool" in parsed:
                    tool_calls.append(parsed)
            except json.JSONDecodeError:
                pass
        
        if tool_calls:
            return tool_calls
        
        # Try to find all JSON code blocks
        code_block_pattern = r'```(?:json)?\s*\n?(.*?)\n?```'
        for match in re.finditer(code_block_pattern, content, re.DOTALL):
            try:
                parsed = json.loads(match.group(1).strip())
                if isinstance(parsed, dict) and "tool" in parsed:
                    tool_calls.append(parsed)
            except json.JSONDecodeError:
                continue
        
        if tool_calls:
            return tool_calls
        
        # Try to find all inline JSON objects with "tool" key
        brace_count = 0
        start = -1
        for i, char in enumerate(content):
            if char == '{':
                if brace_count == 0:
                    start = i
                brace_count += 1
            elif char == '}':
                brace_count -= 1
                if brace_count == 0 and start >= 0:
                    try:
                        json_str = content[start:i+1]
                        parsed = json.loads(json_str)
                        if isinstance(parsed, dict) and "tool" in parsed:
                            tool_calls.append(parsed)
                    except json.JSONDecodeError:
                        pass
                    start = -1
        
        return tool_calls
    
    def _try_extract_and_run_tool(
        self, 
        content: str, 
        enabled_tools: List[str],
        task_id: str = None
    ) -> Optional[Dict[str, Any]]:
        """Try to extract and run a tool from the response (ONLY FIRST TOOL for backwards compatibility)."""
        tool_call = self._extract_tool_call(content)
        
        if not tool_call:
            return None
        
        tool_name = tool_call.get("tool")
        arguments = tool_call.get("arguments", {})
        
        if not tool_name:
            return None
        
        # If enabled_tools is empty, allow all registered tools
        #allowed_tools = enabled_tools if enabled_tools else list(self.tools_registry.keys())
        
        #if tool_name not in allowed_tools:
        #    return {
        #        "tool": tool_name,
        #        "arguments": arguments,
        #        "result": f"Error: Tool '{tool_name}' is not available. Available tools: {', '.join(allowed_tools)}"
        #    }
        
        try:
            result = self._execute_tool(tool_name, arguments, task_id=task_id)
            return {
                "tool": tool_name,
                "arguments": arguments,
                "result": result
            }
        except Exception as e:
            return {
                "tool": tool_name,
                "arguments": arguments,
                "result": f"Error executing tool: {str(e)}"
            }
    
    def _try_extract_and_run_all_tools(
        self, 
        content: str, 
        enabled_tools: List[str],
        task_id: str = None
    ) -> List[Dict[str, Any]]:
        """Extract and run ALL tools from the response."""
        tool_calls = self._extract_all_tool_calls(content)
        
        if not tool_calls:
            return []
        
        results = []
        for tool_call in tool_calls:
            tool_name = tool_call.get("tool")
            arguments = tool_call.get("arguments", {})
            
            if not tool_name:
                continue
            
            try:
                result = self._execute_tool(tool_name, arguments, task_id=task_id)
                results.append({
                    "tool": tool_name,
                    "arguments": arguments,
                    "result": result
                })
            except Exception as e:
                results.append({
                    "tool": tool_name,
                    "arguments": arguments,
                    "result": f"Error executing tool: {str(e)}"
                })
        
        return results


