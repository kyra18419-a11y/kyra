"""
MCP Server Presets - Curated list of popular MCP servers.

This module provides a registry of well-known MCP servers that users can
easily enable with one click. These are community favorites and official
servers from the Model Context Protocol ecosystem.
"""

from typing import Any, Dict, List, Optional
from enum import Enum


class PresetCategory(str, Enum):
    """Categories for MCP server presets."""
    OFFICIAL = "official"  # Official MCP servers
    PRODUCTIVITY = "productivity"  # Productivity tools
    DEVELOPMENT = "development"  # Development tools
    DATA = "data"  # Data & databases
    WEB = "web"  # Web & APIs
    AI = "ai"  # AI & ML tools
    COMMUNICATION = "communication"  # Communication tools
    UTILITIES = "utilities"  # General utilities


# Curated list of popular MCP servers
MCP_SERVER_PRESETS: List[Dict[str, Any]] = [
    # ============================================
    # OFFICIAL MCP SERVERS
    # ============================================
    {
        "id": "mcp-filesystem",
        "name": "Filesystem",
        "description": "Read, write, and manage files and directories. Secure file system access with configurable permissions.",
        "category": PresetCategory.OFFICIAL,
        "server_type": "stdio",
        "command": "npx",
        "args": ["-y", "@modelcontextprotocol/server-filesystem", "/tmp/workspace"],
        "icon": "folder",
        "tags": ["files", "directories", "io"],
        "requires_config": True,
        "config_fields": [
            {"name": "allowed_directories", "type": "string", "description": "Comma-separated list of allowed directories", "default": "/tmp/workspace"}
        ],
        "homepage": "https://github.com/modelcontextprotocol/servers/tree/main/src/filesystem",
        "popularity": 95,
    },
    {
        "id": "mcp-fetch",
        "name": "Fetch",
        "description": "Make HTTP requests to fetch web content, APIs, and resources. Supports GET, POST, and other methods.",
        "category": PresetCategory.OFFICIAL,
        "server_type": "stdio",
        "command": "npx",
        "args": ["-y", "@modelcontextprotocol/server-fetch"],
        "icon": "globe",
        "tags": ["http", "api", "web", "requests"],
        "requires_config": False,
        "homepage": "https://github.com/modelcontextprotocol/servers/tree/main/src/fetch",
        "popularity": 92,
    },
    {
        "id": "mcp-memory",
        "name": "Memory",
        "description": "Persistent memory storage using a knowledge graph. Store and retrieve information across conversations.",
        "category": PresetCategory.OFFICIAL,
        "server_type": "stdio",
        "command": "npx",
        "args": ["-y", "@modelcontextprotocol/server-memory"],
        "icon": "brain",
        "tags": ["memory", "knowledge", "persistence", "graph"],
        "requires_config": False,
        "homepage": "https://github.com/modelcontextprotocol/servers/tree/main/src/memory",
        "popularity": 88,
    },
    {
        "id": "mcp-brave-search",
        "name": "Brave Search",
        "description": "Search the web using Brave Search API. Privacy-focused web search integration.",
        "category": PresetCategory.OFFICIAL,
        "server_type": "stdio",
        "command": "npx",
        "args": ["-y", "@modelcontextprotocol/server-brave-search"],
        "icon": "search",
        "tags": ["search", "web", "brave"],
        "requires_config": True,
        "config_fields": [
            {"name": "BRAVE_API_KEY", "type": "env", "description": "Brave Search API key", "required": True}
        ],
        "homepage": "https://github.com/modelcontextprotocol/servers/tree/main/src/brave-search",
        "popularity": 85,
    },
    {
        "id": "mcp-github",
        "name": "GitHub",
        "description": "Interact with GitHub repositories, issues, pull requests, and more. Full GitHub API integration.",
        "category": PresetCategory.OFFICIAL,
        "server_type": "stdio",
        "command": "npx",
        "args": ["-y", "@modelcontextprotocol/server-github"],
        "icon": "github",
        "tags": ["github", "git", "repositories", "code"],
        "requires_config": True,
        "config_fields": [
            {"name": "GITHUB_PERSONAL_ACCESS_TOKEN", "type": "env", "description": "GitHub Personal Access Token", "required": True}
        ],
        "homepage": "https://github.com/modelcontextprotocol/servers/tree/main/src/github",
        "popularity": 90,
    },
    {
        "id": "mcp-google-drive",
        "name": "Google Drive",
        "description": "Access and manage files in Google Drive. Search, read, and organize your documents.",
        "category": PresetCategory.OFFICIAL,
        "server_type": "stdio",
        "command": "npx",
        "args": ["-y", "@modelcontextprotocol/server-gdrive"],
        "icon": "hard-drive",
        "tags": ["google", "drive", "cloud", "storage"],
        "requires_config": True,
        "config_fields": [
            {"name": "credentials_path", "type": "string", "description": "Path to Google credentials JSON", "required": True}
        ],
        "homepage": "https://github.com/modelcontextprotocol/servers/tree/main/src/gdrive",
        "popularity": 82,
    },
    {
        "id": "mcp-slack",
        "name": "Slack",
        "description": "Interact with Slack workspaces. Send messages, manage channels, and access conversation history.",
        "category": PresetCategory.OFFICIAL,
        "server_type": "stdio",
        "command": "npx",
        "args": ["-y", "@modelcontextprotocol/server-slack"],
        "icon": "message-square",
        "tags": ["slack", "messaging", "chat", "teams"],
        "requires_config": True,
        "config_fields": [
            {"name": "SLACK_BOT_TOKEN", "type": "env", "description": "Slack Bot Token", "required": True},
            {"name": "SLACK_TEAM_ID", "type": "env", "description": "Slack Team ID", "required": True}
        ],
        "homepage": "https://github.com/modelcontextprotocol/servers/tree/main/src/slack",
        "popularity": 80,
    },
    {
        "id": "mcp-postgres",
        "name": "PostgreSQL",
        "description": "Connect to PostgreSQL databases. Execute queries, inspect schemas, and manage data.",
        "category": PresetCategory.OFFICIAL,
        "server_type": "stdio",
        "command": "npx",
        "args": ["-y", "@modelcontextprotocol/server-postgres"],
        "icon": "database",
        "tags": ["postgres", "database", "sql", "data"],
        "requires_config": True,
        "config_fields": [
            {"name": "POSTGRES_CONNECTION_STRING", "type": "env", "description": "PostgreSQL connection string", "required": True}
        ],
        "homepage": "https://github.com/modelcontextprotocol/servers/tree/main/src/postgres",
        "popularity": 87,
    },
    {
        "id": "mcp-sqlite",
        "name": "SQLite",
        "description": "Work with SQLite databases. Perfect for local data storage and analysis.",
        "category": PresetCategory.OFFICIAL,
        "server_type": "stdio",
        "command": "npx",
        "args": ["-y", "@modelcontextprotocol/server-sqlite"],
        "icon": "database",
        "tags": ["sqlite", "database", "sql", "local"],
        "requires_config": True,
        "config_fields": [
            {"name": "database_path", "type": "string", "description": "Path to SQLite database file", "default": "./data.db"}
        ],
        "homepage": "https://github.com/modelcontextprotocol/servers/tree/main/src/sqlite",
        "popularity": 84,
    },
    {
        "id": "mcp-puppeteer",
        "name": "Puppeteer",
        "description": "Browser automation using Puppeteer. Navigate websites, take screenshots, and extract data.",
        "category": PresetCategory.OFFICIAL,
        "server_type": "stdio",
        "command": "npx",
        "args": ["-y", "@modelcontextprotocol/server-puppeteer"],
        "icon": "monitor",
        "tags": ["browser", "automation", "scraping", "screenshots"],
        "requires_config": False,
        "homepage": "https://github.com/modelcontextprotocol/servers/tree/main/src/puppeteer",
        "popularity": 83,
    },
    {
        "id": "mcp-sequential-thinking",
        "name": "Sequential Thinking",
        "description": "Dynamic problem-solving through structured thinking steps. Helps with complex reasoning.",
        "category": PresetCategory.OFFICIAL,
        "server_type": "stdio",
        "command": "npx",
        "args": ["-y", "@modelcontextprotocol/server-sequential-thinking"],
        "icon": "lightbulb",
        "tags": ["thinking", "reasoning", "problem-solving"],
        "requires_config": False,
        "homepage": "https://github.com/modelcontextprotocol/servers/tree/main/src/sequentialthinking",
        "popularity": 78,
    },
    
    # ============================================
    # DEVELOPMENT TOOLS
    # ============================================
    {
        "id": "mcp-git",
        "name": "Git",
        "description": "Git operations including clone, commit, push, pull, branch management, and history.",
        "category": PresetCategory.DEVELOPMENT,
        "server_type": "stdio",
        "command": "uvx",
        "args": ["mcp-server-git", "--repository", "."],
        "icon": "git-branch",
        "tags": ["git", "version-control", "code"],
        "requires_config": True,
        "config_fields": [
            {"name": "repository", "type": "string", "description": "Path to git repository", "default": "."}
        ],
        "homepage": "https://github.com/modelcontextprotocol/servers/tree/main/src/git",
        "popularity": 86,
    },
    {
        "id": "mcp-gitlab",
        "name": "GitLab",
        "description": "GitLab integration for managing repositories, merge requests, issues, and CI/CD pipelines.",
        "category": PresetCategory.DEVELOPMENT,
        "server_type": "stdio",
        "command": "npx",
        "args": ["-y", "@modelcontextprotocol/server-gitlab"],
        "icon": "gitlab",
        "tags": ["gitlab", "git", "ci-cd", "devops"],
        "requires_config": True,
        "config_fields": [
            {"name": "GITLAB_PERSONAL_ACCESS_TOKEN", "type": "env", "description": "GitLab Personal Access Token", "required": True},
            {"name": "GITLAB_API_URL", "type": "env", "description": "GitLab API URL", "default": "https://gitlab.com/api/v4"}
        ],
        "homepage": "https://github.com/modelcontextprotocol/servers/tree/main/src/gitlab",
        "popularity": 75,
    },
    {
        "id": "mcp-sentry",
        "name": "Sentry",
        "description": "Access Sentry error tracking. View issues, stack traces, and error analytics.",
        "category": PresetCategory.DEVELOPMENT,
        "server_type": "stdio",
        "command": "npx",
        "args": ["-y", "@modelcontextprotocol/server-sentry"],
        "icon": "alert-triangle",
        "tags": ["sentry", "errors", "monitoring", "debugging"],
        "requires_config": True,
        "config_fields": [
            {"name": "SENTRY_AUTH_TOKEN", "type": "env", "description": "Sentry Auth Token", "required": True},
            {"name": "SENTRY_ORG", "type": "env", "description": "Sentry Organization", "required": True}
        ],
        "homepage": "https://github.com/modelcontextprotocol/servers/tree/main/src/sentry",
        "popularity": 72,
    },
    
    # ============================================
    # PRODUCTIVITY TOOLS
    # ============================================
    {
        "id": "mcp-google-calendar",
        "name": "Google Calendar",
        "description": "Manage Google Calendar events. Create, update, and query calendar entries.",
        "category": PresetCategory.PRODUCTIVITY,
        "server_type": "stdio",
        "command": "npx",
        "args": ["-y", "mcp-server-google-calendar"],
        "icon": "calendar",
        "tags": ["google", "calendar", "scheduling", "events"],
        "requires_config": True,
        "config_fields": [
            {"name": "credentials_path", "type": "string", "description": "Path to Google credentials JSON", "required": True}
        ],
        "homepage": "https://github.com/nspaeth/mcp-server-google-calendar",
        "popularity": 76,
    },
    {
        "id": "mcp-notion",
        "name": "Notion",
        "description": "Interact with Notion workspaces. Search pages, create content, and manage databases.",
        "category": PresetCategory.PRODUCTIVITY,
        "server_type": "stdio",
        "command": "npx",
        "args": ["-y", "notion-mcp-server"],
        "icon": "file-text",
        "tags": ["notion", "notes", "wiki", "databases"],
        "requires_config": True,
        "config_fields": [
            {"name": "NOTION_API_KEY", "type": "env", "description": "Notion Integration Token", "required": True}
        ],
        "homepage": "https://github.com/v-3/notion-server",
        "popularity": 79,
    },
    {
        "id": "mcp-linear",
        "name": "Linear",
        "description": "Linear project management integration. Manage issues, projects, and team workflows.",
        "category": PresetCategory.PRODUCTIVITY,
        "server_type": "stdio",
        "command": "npx",
        "args": ["-y", "mcp-linear"],
        "icon": "list",
        "tags": ["linear", "project-management", "issues", "tasks"],
        "requires_config": True,
        "config_fields": [
            {"name": "LINEAR_API_KEY", "type": "env", "description": "Linear API Key", "required": True}
        ],
        "homepage": "https://github.com/jerhadf/linear-mcp-server",
        "popularity": 74,
    },
    {
        "id": "mcp-todoist",
        "name": "Todoist",
        "description": "Manage Todoist tasks and projects. Create, update, and organize your to-dos.",
        "category": PresetCategory.PRODUCTIVITY,
        "server_type": "stdio",
        "command": "npx",
        "args": ["-y", "mcp-server-todoist"],
        "icon": "check-square",
        "tags": ["todoist", "tasks", "productivity", "todo"],
        "requires_config": True,
        "config_fields": [
            {"name": "TODOIST_API_KEY", "type": "env", "description": "Todoist API Token", "required": True}
        ],
        "homepage": "https://github.com/abhiz123/todoist-mcp-server",
        "popularity": 71,
    },
    
    # ============================================
    # DATA & DATABASES
    # ============================================
    {
        "id": "mcp-mongodb",
        "name": "MongoDB",
        "description": "Connect to MongoDB databases. Query collections, manage documents, and analyze data.",
        "category": PresetCategory.DATA,
        "server_type": "stdio",
        "command": "npx",
        "args": ["-y", "mcp-mongo-server"],
        "icon": "database",
        "tags": ["mongodb", "nosql", "database", "documents"],
        "requires_config": True,
        "config_fields": [
            {"name": "MONGODB_URI", "type": "env", "description": "MongoDB connection URI", "required": True}
        ],
        "homepage": "https://github.com/kiliczsh/mcp-mongo-server",
        "popularity": 77,
    },
    {
        "id": "mcp-redis",
        "name": "Redis",
        "description": "Redis database operations. Get, set, and manage key-value data.",
        "category": PresetCategory.DATA,
        "server_type": "stdio",
        "command": "npx",
        "args": ["-y", "redis-mcp"],
        "icon": "database",
        "tags": ["redis", "cache", "key-value", "database"],
        "requires_config": True,
        "config_fields": [
            {"name": "REDIS_URL", "type": "env", "description": "Redis connection URL", "default": "redis://localhost:6379"}
        ],
        "homepage": "https://github.com/gongrzhe/redis-mcp-server",
        "popularity": 73,
    },
    {
        "id": "mcp-bigquery",
        "name": "BigQuery",
        "description": "Query Google BigQuery datasets. Analyze large-scale data with SQL.",
        "category": PresetCategory.DATA,
        "server_type": "stdio",
        "command": "npx",
        "args": ["-y", "mcp-server-bigquery"],
        "icon": "bar-chart",
        "tags": ["bigquery", "google", "analytics", "sql"],
        "requires_config": True,
        "config_fields": [
            {"name": "GOOGLE_APPLICATION_CREDENTIALS", "type": "env", "description": "Path to Google credentials", "required": True},
            {"name": "BIGQUERY_PROJECT_ID", "type": "env", "description": "BigQuery Project ID", "required": True}
        ],
        "homepage": "https://github.com/ergut/mcp-bigquery-server",
        "popularity": 70,
    },
    
    # ============================================
    # WEB & APIS
    # ============================================
    {
        "id": "mcp-google-search",
        "name": "Google Search",
        "description": "Search the web using Google Custom Search API. Retrieve search results and snippets.",
        "category": PresetCategory.WEB,
        "server_type": "stdio",
        "command": "npx",
        "args": ["-y", "mcp-server-google-search"],
        "icon": "search",
        "tags": ["google", "search", "web"],
        "requires_config": True,
        "config_fields": [
            {"name": "GOOGLE_API_KEY", "type": "env", "description": "Google API Key", "required": True},
            {"name": "GOOGLE_CSE_ID", "type": "env", "description": "Google Custom Search Engine ID", "required": True}
        ],
        "homepage": "https://github.com/nicholmikey/mcp-server-google-search",
        "popularity": 81,
    },
    {
        "id": "mcp-tavily",
        "name": "Tavily Search",
        "description": "AI-optimized search using Tavily API. Get high-quality search results for AI applications.",
        "category": PresetCategory.WEB,
        "server_type": "stdio",
        "command": "npx",
        "args": ["-y", "tavily-mcp"],
        "icon": "search",
        "tags": ["tavily", "search", "ai", "research"],
        "requires_config": True,
        "config_fields": [
            {"name": "TAVILY_API_KEY", "type": "env", "description": "Tavily API Key", "required": True}
        ],
        "homepage": "https://github.com/tavily-ai/tavily-mcp",
        "popularity": 80,
    },
    {
        "id": "mcp-exa",
        "name": "Exa Search",
        "description": "Neural search engine integration. Semantic search for finding relevant content.",
        "category": PresetCategory.WEB,
        "server_type": "stdio",
        "command": "npx",
        "args": ["-y", "exa-mcp-server"],
        "icon": "search",
        "tags": ["exa", "search", "semantic", "ai"],
        "requires_config": True,
        "config_fields": [
            {"name": "EXA_API_KEY", "type": "env", "description": "Exa API Key", "required": True}
        ],
        "homepage": "https://github.com/exa-labs/exa-mcp-server",
        "popularity": 76,
    },
    {
        "id": "mcp-twitter",
        "name": "Twitter/X",
        "description": "Interact with Twitter/X. Search tweets, post updates, and analyze trends.",
        "category": PresetCategory.WEB,
        "server_type": "stdio",
        "command": "npx",
        "args": ["-y", "mcp-twitter"],
        "icon": "twitter",
        "tags": ["twitter", "x", "social", "media"],
        "requires_config": True,
        "config_fields": [
            {"name": "TWITTER_API_KEY", "type": "env", "description": "Twitter API Key", "required": True},
            {"name": "TWITTER_API_SECRET", "type": "env", "description": "Twitter API Secret", "required": True}
        ],
        "homepage": "https://github.com/EnesCinr/twitter-mcp",
        "popularity": 74,
    },
    
    # ============================================
    # AI & ML TOOLS
    # ============================================
    {
        "id": "mcp-openai",
        "name": "OpenAI",
        "description": "Direct OpenAI API integration. Access GPT models, embeddings, and image generation.",
        "category": PresetCategory.AI,
        "server_type": "stdio",
        "command": "npx",
        "args": ["-y", "mcp-openai"],
        "icon": "sparkles",
        "tags": ["openai", "gpt", "ai", "embeddings"],
        "requires_config": True,
        "config_fields": [
            {"name": "OPENAI_API_KEY", "type": "env", "description": "OpenAI API Key", "required": True}
        ],
        "homepage": "https://github.com/mzxrai/mcp-openai",
        "popularity": 82,
    },
    {
        "id": "mcp-anthropic",
        "name": "Anthropic Claude",
        "description": "Anthropic Claude API integration. Access Claude models for complex reasoning.",
        "category": PresetCategory.AI,
        "server_type": "stdio",
        "command": "npx",
        "args": ["-y", "mcp-server-anthropic"],
        "icon": "sparkles",
        "tags": ["anthropic", "claude", "ai"],
        "requires_config": True,
        "config_fields": [
            {"name": "ANTHROPIC_API_KEY", "type": "env", "description": "Anthropic API Key", "required": True}
        ],
        "homepage": "https://github.com/anthropics/anthropic-tools",
        "popularity": 78,
    },
    {
        "id": "mcp-rag",
        "name": "RAG (Knowledge Base)",
        "description": "Build RAG applications with vector search. Index and query your documents.",
        "category": PresetCategory.AI,
        "server_type": "stdio",
        "command": "npx",
        "args": ["-y", "mcp-rag"],
        "icon": "book-open",
        "tags": ["rag", "embeddings", "knowledge", "search"],
        "requires_config": True,
        "config_fields": [
            {"name": "OPENAI_API_KEY", "type": "env", "description": "OpenAI API Key (for embeddings)", "required": True}
        ],
        "homepage": "https://github.com/nicholaschen/mcp-rag",
        "popularity": 75,
    },
    
    # ============================================
    # UTILITIES
    # ============================================
    {
        "id": "mcp-time",
        "name": "Time",
        "description": "Time utilities including current time, timezone conversion, and date calculations.",
        "category": PresetCategory.UTILITIES,
        "server_type": "stdio",
        "command": "npx",
        "args": ["-y", "@modelcontextprotocol/server-everything"],
        "icon": "clock",
        "tags": ["time", "date", "timezone", "utilities"],
        "requires_config": False,
        "homepage": "https://github.com/modelcontextprotocol/servers/tree/main/src/everything",
        "popularity": 70,
    },
    {
        "id": "mcp-aws",
        "name": "AWS",
        "description": "AWS service integration. Manage S3, Lambda, EC2, and other AWS resources.",
        "category": PresetCategory.UTILITIES,
        "server_type": "stdio",
        "command": "npx",
        "args": ["-y", "mcp-server-aws"],
        "icon": "cloud",
        "tags": ["aws", "cloud", "s3", "lambda"],
        "requires_config": True,
        "config_fields": [
            {"name": "AWS_ACCESS_KEY_ID", "type": "env", "description": "AWS Access Key ID", "required": True},
            {"name": "AWS_SECRET_ACCESS_KEY", "type": "env", "description": "AWS Secret Access Key", "required": True},
            {"name": "AWS_REGION", "type": "env", "description": "AWS Region", "default": "us-east-1"}
        ],
        "homepage": "https://github.com/rishikavikondala/mcp-server-aws",
        "popularity": 79,
    },
    {
        "id": "mcp-docker",
        "name": "Docker",
        "description": "Docker container management. List, start, stop, and inspect containers.",
        "category": PresetCategory.UTILITIES,
        "server_type": "stdio",
        "command": "npx",
        "args": ["-y", "mcp-docker"],
        "icon": "box",
        "tags": ["docker", "containers", "devops"],
        "requires_config": False,
        "homepage": "https://github.com/ckreiling/mcp-server-docker",
        "popularity": 77,
    },
    {
        "id": "mcp-shell",
        "name": "Shell",
        "description": "Execute shell commands safely. Run scripts and system operations with guardrails.",
        "category": PresetCategory.UTILITIES,
        "server_type": "stdio",
        "command": "uvx",
        "args": ["mcp-shell-server"],
        "icon": "terminal",
        "tags": ["shell", "bash", "commands", "scripts"],
        "requires_config": False,
        "homepage": "https://github.com/andybrandt/mcp-simple-shell",
        "popularity": 76,
    },
    
    # ============================================
    # UI & DESIGN TOOLS
    # ============================================
    {
        "id": "mcp-shadcn",
        "name": "shadcn",
        "description": "Beautifully designed components built with Radix UI and Tailwind CSS. Add components to your projects.",
        "category": PresetCategory.DEVELOPMENT,
        "server_type": "stdio",
        "command": "npx",
        "args": ["shadcn@latest", "mcp"],
        "icon": "box",
        "tags": ["ui", "components", "tailwind", "react", "design"],
        "requires_config": False,
        "homepage": "https://ui.shadcn.com",
        "popularity": 85,
    },
    {
        "id": "mcp-magicui",
        "name": "Magic UI",
        "description": "Collection of animated UI components. Create beautiful, modern interfaces with magic animations.",
        "category": PresetCategory.DEVELOPMENT,
        "server_type": "stdio",
        "command": "npx",
        "args": ["-y", "@magicuidesign/mcp@latest"],
        "icon": "sparkles",
        "tags": ["ui", "components", "animations", "react", "design"],
        "requires_config": False,
        "homepage": "https://magicui.design",
        "popularity": 82,
    },
]


def get_all_presets() -> List[Dict[str, Any]]:
    """Get all available MCP server presets."""
    return sorted(MCP_SERVER_PRESETS, key=lambda x: (-x.get("popularity", 0), x["name"]))


def get_presets_by_category(category: PresetCategory) -> List[Dict[str, Any]]:
    """Get presets filtered by category."""
    return [p for p in get_all_presets() if p["category"] == category]


def get_preset_by_id(preset_id: str) -> Optional[Dict[str, Any]]:
    """Get a specific preset by ID."""
    for preset in MCP_SERVER_PRESETS:
        if preset["id"] == preset_id:
            return preset
    return None


def get_preset_categories() -> List[Dict[str, Any]]:
    """Get list of preset categories with counts."""
    categories = {}
    for preset in MCP_SERVER_PRESETS:
        cat = preset["category"]
        if cat not in categories:
            categories[cat] = {"id": cat.value, "name": cat.value.title(), "count": 0}
        categories[cat]["count"] += 1
    
    # Define nice names and order
    category_info = {
        PresetCategory.OFFICIAL: ("Official", "Officially maintained MCP servers"),
        PresetCategory.PRODUCTIVITY: ("Productivity", "Tools for productivity and organization"),
        PresetCategory.DEVELOPMENT: ("Development", "Developer tools and integrations"),
        PresetCategory.DATA: ("Data & Databases", "Database and data management"),
        PresetCategory.WEB: ("Web & APIs", "Web services and API integrations"),
        PresetCategory.AI: ("AI & ML", "AI and machine learning tools"),
        PresetCategory.COMMUNICATION: ("Communication", "Messaging and communication"),
        PresetCategory.UTILITIES: ("Utilities", "General purpose utilities"),
    }
    
    result = []
    for cat, (name, description) in category_info.items():
        if cat in categories:
            result.append({
                "id": cat.value,
                "name": name,
                "description": description,
                "count": categories[cat]["count"]
            })
    
    return result


def search_presets(query: str) -> List[Dict[str, Any]]:
    """Search presets by name, description, or tags."""
    query = query.lower()
    results = []
    
    for preset in MCP_SERVER_PRESETS:
        score = 0
        
        # Check name
        if query in preset["name"].lower():
            score += 10
        
        # Check description
        if query in preset["description"].lower():
            score += 5
        
        # Check tags
        for tag in preset.get("tags", []):
            if query in tag.lower():
                score += 3
        
        if score > 0:
            results.append((score, preset))
    
    # Sort by score descending, then popularity
    results.sort(key=lambda x: (-x[0], -x[1].get("popularity", 0)))
    return [r[1] for r in results]

