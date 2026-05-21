"""Task decomposition service - breaks tasks into subtasks and manages collaboration."""

import json
import re
from typing import List, Dict, Any, Optional
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from kyra.server.models import (
    Task, TaskStatus, Agent, AgentRole, AgentStatus,
    Subtask, SubtaskStatus, AgentMessage, MessageType
)
from kyra.server.services.llm_service import LLMService


class TaskDecomposer:
    """Service for decomposing tasks into subtasks and coordinating agents."""
    
    DECOMPOSITION_PROMPT = """You are an expert task decomposition specialist for a professional AI agent system. Your role is to break down complex tasks into detailed, actionable subtasks with precise instructions and tool recommendations.

## Task to decompose:
{task_description}

## Available agents in the network:
{agents_info}

## Agent Role Capabilities:

**ASSISTANT**: Generalist across multiple domains
- Multi-step task coordination and planning
- General problem-solving and decision-making
- Cross-functional support and task orchestration
- Best for: General coordination, planning, multi-domain tasks

**RESEARCHER**: Information gathering and analysis
- Web research using search tools
- Data synthesis from multiple sources
- Comprehensive reports with citations
- Market/competitive analysis
- Best for: Research tasks, information gathering, data collection, analysis reports

**CODER**: Software development and engineering
- Writing code in Python, JavaScript, TypeScript, Go, Rust, Java
- Backend and API development
- Database design and queries
- Debugging and code review
- Testing and documentation
- Best for: Programming tasks, API development, backend logic, scripts, automation

**FRONTEND**: Modern web development
- Next.js 15, React, TypeScript
- TailwindCSS, shadcn/ui, MagicUI
- Landing pages and dashboards
- Component architecture
- State management (Zustand)
- Best for: UI/UX development, web applications, landing pages, dashboards, frontend components

**ANALYST**: Data analysis and insights
- Statistical analysis and modeling
- Data visualization and dashboards
- Performance metrics and KPIs
- Trend identification
- Business intelligence
- Best for: Data analysis, metrics, visualization, statistical work, reporting

**WRITER**: Content creation
- Technical documentation (API docs, user guides)
- Marketing copy and landing pages
- Blog posts and articles
- Business communications
- SEO-optimized content
- Best for: Documentation, copywriting, content creation, technical writing

**CUSTOM**: Specialized or unique tasks
- Tasks requiring specific custom instructions
- Best for: Tasks not fitting other roles

## Available tools and capabilities:
{tools_info}

## Critical Instructions:

1. **Write PROFESSIONAL, DETAILED subtask descriptions** - Each description must be comprehensive and self-contained, explaining:
   - The specific objective and expected outcome
   - Exact tools to use (reference tool names from the available tools list above)
   - Step-by-step approach or methodology
   - Key deliverables and success criteria
   - Any important considerations or constraints

2. **Be SPECIFIC about tools** - Always recommend specific tools by name when applicable:
   - For file operations: mention read_file, write_file, list_dir, etc.
   - For code: mention execute_python, execute_code
   - For research: mention relevant MCP tools
   - For UI components: mention specific MCP server tools (e.g., mcp_magic_ui_getComponents)

3. **Structure descriptions professionally** - Use clear formatting:
   - Start with the objective
   - List required tools
   - Outline the approach
   - Specify deliverables

4. **Match agent roles precisely** - Assign each subtask to the most specialized agent role

5. **Consider dependencies** - Ensure subtasks are ordered logically with proper dependencies

6. **Output ONLY valid JSON** - No additional text outside the JSON structure

## Output format (respond with ONLY this JSON, no other text):
{{
    "subtasks": [
        {{
            "name": "Clear, professional subtask name",
            "description": "**Objective:** [What needs to be accomplished]\\n\\n**Tools Required:**\\n- tool_name_1: [purpose]\\n- tool_name_2: [purpose]\\n\\n**Approach:**\\n1. [First step with specific tool usage]\\n2. [Second step]\\n3. [Third step]\\n\\n**Deliverables:**\\n- [Expected output 1]\\n- [Expected output 2]\\n\\n**Success Criteria:** [How to verify completion]",
            "suggested_role": "assistant|researcher|coder|frontend|analyst|writer|custom",
            "order": 1,
            "depends_on": []
        }}
    ],
    "review_required": true,
    "notes": "Coordination notes and dependencies between subtasks"
}}

## CRITICAL: Dependencies Format
- The "depends_on" field MUST be an array of integers representing the ORDER numbers of prerequisite subtasks
- Use 1-based indexing: first subtask is order 1, second is order 2, etc.
- Example: If "Deploy API" (order 3) depends on "Write API Code" (order 1) and "Write Tests" (order 2), then:
  "depends_on": [1, 2]
- NEVER use strings, task names, or "id:" prefix in dependencies
- An empty array [] means no dependencies

## Example of a GOOD subtask description:
"**Objective:** Design and implement a responsive landing page header component with navigation and hero section.\\n\\n**Tools Required:**\\n- mcp_magic_ui_getComponents: Get pre-built UI components for hero sections and navigation\\n- write_file: Create component files\\n- read_file: Review existing design system\\n\\n**Approach:**\\n1. Use mcp_magic_ui_getComponents to fetch suitable hero and navbar components\\n2. Create Header.tsx component with TypeScript and TailwindCSS\\n3. Implement responsive navigation with mobile menu\\n4. Add hero section with CTA buttons and gradient background\\n5. Ensure dark mode support and accessibility\\n\\n**Deliverables:**\\n- components/Header.tsx - Main header component\\n- components/MobileMenu.tsx - Mobile navigation\\n- Fully responsive design (mobile, tablet, desktop)\\n- WCAG 2.1 Level AA compliant\\n\\n**Success Criteria:** Component renders correctly on all screen sizes, all interactive elements work, passes accessibility audit"
"""

    REVIEW_PROMPT = """You are a senior reviewer. Review the following work completed by another agent.

## Original Task:
{task_description}

## Work to Review:
{work_result}

## Instructions:
1. Evaluate if the work meets the requirements
2. Check for quality, completeness, and correctness
3. Identify any issues or improvements needed

## Output format (respond with ONLY this JSON):
{{
    "approved": true|false,
    "quality_score": 1-10,
    "issues": ["list of issues found"],
    "suggestions": ["list of improvement suggestions"],
    "summary": "Brief summary of the review"
}}
"""

    def __init__(self, llm_service: LLMService):
        self.llm_service = llm_service
    
    def decompose_task(
        self, 
        task: Task, 
        agents: List[Agent],
        session: Session,
        emit_progress: bool = True
    ) -> List[Subtask]:
        """
        Decompose a task into subtasks.
        
        Args:
            task: The task to decompose
            agents: Available agents in the network
            session: Database session
            emit_progress: Whether to emit progress events (default True)
            
        Returns:
            List of created subtasks
        """
        from kyra.server.services.task_executor import _event_queue
        from datetime import datetime, timezone
        
        def emit_event(event_type: str, message: str, **extra):
            """Helper to emit progress events."""
            if emit_progress:
                event_data = {
                    "task_id": task.id,
                    "event_type": event_type,
                    "message": message,
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    **extra
                }
                _event_queue.put(event_data)
        # Build agents info string with role capabilities
        emit_event("decomposition_preparing", "Preparing task analysis...")
        
        role_descriptions = {
            AgentRole.ASSISTANT: "generalist, coordination",
            AgentRole.RESEARCHER: "research, data gathering, analysis",
            AgentRole.CODER: "programming, backend, APIs, debugging",
            AgentRole.FRONTEND: "web development, Next.js, React, UI/UX",
            AgentRole.ANALYST: "data analysis, visualization, metrics",
            AgentRole.WRITER: "documentation, content, copywriting",
            AgentRole.CUSTOM: "specialized tasks"
        }
        
        agents_info = "\n".join([
            f"- {a.name}: {a.role.value.upper()} ({role_descriptions.get(a.role, a.role.value)}) - Status: {a.status.value}"
            for a in agents
        ])
        
        # Build tools info string (including MCP tools)
        emit_event("decomposition_gathering_tools", "Gathering available tools and capabilities...")
        tools_info = self._get_tools_info(session)
        
        prompt = self.DECOMPOSITION_PROMPT.format(
            task_description=task.description,
            agents_info=agents_info,
            tools_info=tools_info
        )
        
        # Get decomposition from LLM
        emit_event("decomposition_llm_analyzing", "AI is analyzing task and creating detailed subtasks (this may take 30-60 seconds)...", 
                  model="Claude Sonnet 4.5")
        
        response = self.llm_service.complete_sync(
            prompt=prompt,
            model="openrouter/x-ai/grok-4.3",
            temperature=0.4,
            max_tokens=8192
        )
        
        emit_event("decomposition_llm_completed", "AI analysis complete, processing results...")
        
        # Parse the JSON response
        emit_event("decomposition_parsing", "Parsing AI response...")
        decomposition = self._parse_decomposition(response.content)
        
        if not decomposition or "subtasks" not in decomposition:
            emit_event("decomposition_fallback", "Could not parse decomposition, creating single subtask")
            # If decomposition fails, create a single subtask with the whole task
            subtask = Subtask(
                name=task.name or "Main task",
                description=task.description,
                parent_task_id=task.id,
                status=SubtaskStatus.PENDING,
                order=0
            )
            session.add(subtask)
            return [subtask]
        
        # Create subtasks
        num_subtasks = len(decomposition.get("subtasks", []))
        emit_event("decomposition_creating_subtasks", f"Creating {num_subtasks} subtasks...", 
                  count=num_subtasks)
        
        # First pass: create all subtasks and build name->order mapping
        subtasks = []
        name_to_order = {}
        
        for i, st_data in enumerate(decomposition.get("subtasks", [])):
            # Normalize order to be 1-based
            order = st_data.get("order", i + 1)
            if order == 0:  # Convert 0-based to 1-based
                order = i + 1
                
            name = st_data.get("name", f"Subtask {i+1}")
            name_to_order[name] = order
            
            subtask = Subtask(
                name=name,
                description=st_data.get("description", ""),
                parent_task_id=task.id,
                status=SubtaskStatus.PENDING,
                order=order,
                depends_on=[]  # Will be normalized in second pass
            )
            session.add(subtask)
            subtasks.append((subtask, st_data.get("depends_on", [])))
            
            emit_event("decomposition_subtask_created", f"Created subtask {i+1}/{num_subtasks}: {subtask.name}",
                      subtask_index=i+1, subtask_total=num_subtasks, subtask_name=subtask.name)
        
        # Second pass: normalize dependencies
        actual_subtasks = []
        for subtask, raw_depends_on in subtasks:
            normalized_deps = self._normalize_dependencies(raw_depends_on, name_to_order, subtask.order)
            subtask.depends_on = normalized_deps
            actual_subtasks.append(subtask)
        
        session.commit()
        
        # Auto-assign agents
        emit_event("decomposition_assigning_agents", "Assigning agents to subtasks...")
        
        for i, subtask in enumerate(actual_subtasks):
            st_data = decomposition["subtasks"][i] if i < len(decomposition["subtasks"]) else {}
            suggested_role = st_data.get("suggested_role", "assistant")
            
            # Find best agent for this subtask
            agent = self._find_best_agent(agents, suggested_role, subtask)
            if agent:
                subtask.assigned_agent_id = agent.id
                subtask.status = SubtaskStatus.ASSIGNED
                
                emit_event("decomposition_agent_assigned", 
                          f"Assigned {agent.name} ({agent.role.value}) to: {subtask.name}",
                          agent_name=agent.name, agent_role=agent.role.value, 
                          subtask_name=subtask.name)
                
                # Create assignment message
                self._create_message(
                    from_agent=agents[0] if agents else None,  # Use first agent as "system"
                    to_agent=agent,
                    task=task,
                    subtask=subtask,
                    message_type=MessageType.HANDOFF,
                    subject=f"New subtask assigned: {subtask.name}",
                    content=f"You have been assigned to work on: {subtask.description}",
                    session=session
                )
        
        session.commit()
        
        emit_event("decomposition_finalizing", 
                  f"Decomposition complete! Created {len(actual_subtasks)} subtasks with agent assignments",
                  total_subtasks=len(actual_subtasks))
        
        return actual_subtasks
    
    def _get_tools_info(self, session: Session) -> str:
        """
        Get information about available tools including MCP tools.
        
        Returns:
            Formatted string describing available tools and capabilities
        """
        from kyra.server.tools import get_tool_registry
        from kyra.server.models import MCPServer, MCPServerStatus
        from sqlalchemy import select
        
        tools_list = []
        
        # Get regular tools
        tool_registry = get_tool_registry()
        categories = {}
        for tool_name, tool_info in tool_registry.items():
            if not tool_info.get("is_mcp", False):  # Skip MCP tools for now, we'll add them separately
                category = tool_info.get("category", "general")
                if category not in categories:
                    categories[category] = []
                categories[category].append({
                    "name": tool_info.get("display_name", tool_name),
                    "description": tool_info.get("description", "")
                })
        
        # Add regular tools by category
        for category, tools in categories.items():
            tools_list.append(f"### {category.title()} Tools:")
            for tool in tools[:5]:  # Limit to 5 tools per category to keep prompt manageable
                tools_list.append(f"  - {tool['name']}: {tool['description'][:80]}...")
        
        # Get MCP servers and their tools
        query = select(MCPServer).where(
            MCPServer.is_enabled == True,
            MCPServer.status == MCPServerStatus.CONNECTED
        )
        result = session.execute(query)
        mcp_servers = result.scalars().all()
        
        if mcp_servers:
            tools_list.append("\n### MCP Server Tools (External Services):")
            for server in mcp_servers:
                # Normalize server name to match agent_runner naming
                normalized_server_name = server.name.lower().replace(' ', '_').replace('-', '_')
                normalized_server_name = ''.join(c if c.isalnum() or c == '_' else '_' for c in normalized_server_name)
                
                tools_list.append(f"  [{server.name}]")
                if server.available_tools:
                    for tool in server.available_tools[:3]:  # Show first 3 tools per server
                        tool_name = tool.get("name", "")
                        tool_desc = tool.get("description", "")
                        if tool_name:
                            # Show the actual tool name that will be used
                            full_tool_name = f"mcp_{normalized_server_name}_{tool_name}"
                            tools_list.append(f"    - {full_tool_name}: {tool_desc[:60]}...")
                    if len(server.available_tools) > 3:
                        tools_list.append(f"    ... and {len(server.available_tools) - 3} more tools")
        
        if not tools_list:
            return "Standard file system and code execution tools are available."
        
        return "\n".join(tools_list)
    
    def _normalize_dependencies(
        self, 
        raw_depends_on: List[Any], 
        name_to_order: Dict[str, int],
        current_order: int
    ) -> List[int]:
        """
        Normalize dependency format to list of integers (order numbers).
        
        Handles various formats:
        - Integers (already normalized)
        - Strings like "id:Task Name" (convert to order number)
        - Strings like "Task Name" (convert to order number)
        - UUIDs (keep as is for backward compatibility)
        
        Args:
            raw_depends_on: Raw dependency list from LLM
            name_to_order: Mapping of task names to order numbers
            current_order: Current subtask's order number (to prevent self-dependency)
            
        Returns:
            List of normalized integer order numbers
        """
        if not raw_depends_on:
            return []
        
        normalized = []
        for dep in raw_depends_on:
            if isinstance(dep, int):
                # Already an integer order number
                if dep != current_order and dep > 0:  # Prevent self-dependency
                    normalized.append(dep)
            elif isinstance(dep, str):
                # Try to extract task name from "id:Task Name" format
                if dep.startswith("id:"):
                    task_name = dep[3:].strip()
                else:
                    task_name = dep.strip()
                
                # Try to find matching order by task name
                if task_name in name_to_order:
                    order = name_to_order[task_name]
                    if order != current_order:  # Prevent self-dependency
                        normalized.append(order)
                # Check if it's a UUID (36 chars with dashes) - keep for backward compatibility
                elif len(dep) == 36 and dep.count('-') == 4:
                    normalized.append(dep)  # Keep UUID as string
        
        return sorted(set(normalized), key=lambda x: (isinstance(x, str), x))  # Ints first, then UUIDs
    
    def _parse_decomposition(self, content: str) -> Optional[Dict[str, Any]]:
        """Parse the decomposition JSON from LLM response."""
        # Try to find JSON in the response
        try:
            # First try direct parse
            return json.loads(content)
        except json.JSONDecodeError:
            pass
        
        # Try to extract JSON from code blocks
        json_pattern = r'```(?:json)?\s*\n?(.*?)\n?```'
        match = re.search(json_pattern, content, re.DOTALL)
        if match:
            try:
                return json.loads(match.group(1).strip())
            except json.JSONDecodeError:
                pass
        
        # Try to find JSON object directly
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
                        return json.loads(content[start:i+1])
                    except json.JSONDecodeError:
                        pass
                    start = -1
        
        return None
    
    def _find_best_agent(
        self, 
        agents: List[Agent], 
        suggested_role: str,
        subtask: Subtask
    ) -> Optional[Agent]:
        """Find the best agent for a subtask based on role and availability."""
        # Map string role to enum
        role_map = {
            "assistant": AgentRole.ASSISTANT,
            "researcher": AgentRole.RESEARCHER,
            "coder": AgentRole.CODER,
            "frontend": AgentRole.FRONTEND,
            "analyst": AgentRole.ANALYST,
            "writer": AgentRole.WRITER,
            "custom": AgentRole.CUSTOM,
        }
        
        target_role = role_map.get(suggested_role.lower(), AgentRole.ASSISTANT)
        
        # First, try to find an idle agent with the matching role
        for agent in agents:
            if agent.role == target_role and agent.status == AgentStatus.IDLE:
                return agent
        
        # If no matching role is idle, find any idle agent
        for agent in agents:
            if agent.status == AgentStatus.IDLE:
                return agent
        
        # If no idle agents, return the first agent with matching role
        for agent in agents:
            if agent.role == target_role:
                return agent
        
        # Last resort: return first available agent
        return agents[0] if agents else None
    
    def _create_message(
        self,
        from_agent: Optional[Agent],
        to_agent: Optional[Agent],
        task: Task,
        subtask: Optional[Subtask],
        message_type: MessageType,
        subject: str,
        content: str,
        session: Session,
        priority: str = "normal"
    ) -> Optional[AgentMessage]:
        """Create an agent message."""
        if not from_agent:
            return None
            
        message = AgentMessage(
            from_agent_id=from_agent.id,
            to_agent_id=to_agent.id if to_agent else None,
            task_id=task.id,
            subtask_id=subtask.id if subtask else None,
            network_id=task.network_id,
            message_type=message_type,
            subject=subject,
            content=content,
            priority=priority
        )
        session.add(message)
        return message
    
    def request_review(
        self,
        subtask: Subtask,
        reviewer_agent: Agent,
        session: Session
    ) -> AgentMessage:
        """Request a review for completed work."""
        # Get the assigned agent
        assigned_agent = session.get(Agent, subtask.assigned_agent_id)
        
        # Create review request message
        message = AgentMessage(
            from_agent_id=subtask.assigned_agent_id,
            to_agent_id=reviewer_agent.id,
            task_id=subtask.parent_task_id,
            subtask_id=subtask.id,
            network_id=assigned_agent.network_id if assigned_agent else reviewer_agent.network_id,
            message_type=MessageType.REVIEW_REQUEST,
            subject=f"Review requested: {subtask.name}",
            content=f"Please review the completed work for: {subtask.description}\n\nResult: {json.dumps(subtask.result, indent=2) if subtask.result else 'No result'}",
            priority="high"
        )
        session.add(message)
        
        # Update subtask status
        subtask.status = SubtaskStatus.NEEDS_REVIEW
        subtask.reviewed_by_agent_id = reviewer_agent.id
        
        session.commit()
        return message
    
    def perform_review(
        self,
        subtask: Subtask,
        reviewer: Agent,
        session: Session
    ) -> Dict[str, Any]:
        """Have an agent review completed work."""
        prompt = self.REVIEW_PROMPT.format(
            task_description=subtask.description,
            work_result=json.dumps(subtask.result, indent=2) if subtask.result else "No result provided"
        )
        
        response = self.llm_service.complete_sync(
            prompt=prompt,
            model=reviewer.model,
            temperature=0.3
        )
        
        review_result = self._parse_decomposition(response.content)
        
        if not review_result:
            review_result = {
                "approved": False,
                "quality_score": 5,
                "issues": ["Could not parse review"],
                "suggestions": [],
                "summary": response.content[:500]
            }
        
        # Update subtask with review
        subtask.review_notes = json.dumps(review_result)
        subtask.review_status = "approved" if review_result.get("approved") else "rejected"
        subtask.status = SubtaskStatus.APPROVED if review_result.get("approved") else SubtaskStatus.REJECTED
        
        # Create review response message
        assigned_agent = session.get(Agent, subtask.assigned_agent_id)
        if assigned_agent:
            message = AgentMessage(
                from_agent_id=reviewer.id,
                to_agent_id=subtask.assigned_agent_id,
                task_id=subtask.parent_task_id,
                subtask_id=subtask.id,
                network_id=reviewer.network_id,
                message_type=MessageType.REVIEW_RESPONSE,
                subject=f"Review {'Approved' if review_result.get('approved') else 'Rejected'}: {subtask.name}",
                content=review_result.get("summary", "Review completed"),
                extra_data=review_result,
                priority="normal" if review_result.get("approved") else "high"
            )
            session.add(message)
        
        session.commit()
        return review_result
    
    def report_issue(
        self,
        from_agent: Agent,
        task: Task,
        subtask: Optional[Subtask],
        issue_description: str,
        session: Session
    ) -> AgentMessage:
        """Report an issue or conflict."""
        message = AgentMessage(
            from_agent_id=from_agent.id,
            to_agent_id=None,  # Broadcast to network
            task_id=task.id,
            subtask_id=subtask.id if subtask else None,
            network_id=task.network_id,
            message_type=MessageType.ISSUE,
            subject=f"Issue reported: {task.name}",
            content=issue_description,
            priority="high"
        )
        session.add(message)
        
        if subtask:
            subtask.status = SubtaskStatus.BLOCKED
        
        session.commit()
        return message


# Global instance
_decomposer: Optional[TaskDecomposer] = None


def get_decomposer() -> TaskDecomposer:
    """Get the task decomposer instance."""
    global _decomposer
    if _decomposer is None:
        from kyra.server.services import get_llm_service
        _decomposer = TaskDecomposer(get_llm_service())
    return _decomposer


def init_decomposer(llm_service: LLMService):
    """Initialize the task decomposer."""
    global _decomposer
    _decomposer = TaskDecomposer(llm_service)

