"""MCP Server API endpoints."""

from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from kyra.server.database import get_db
from kyra.server.models import MCPServer, MCPServerStatus, MCPServerType
from kyra.server.schemas.mcp_server import (
    MCPServerCreate,
    MCPServerUpdate,
    MCPServerRead,
    MCPServerList,
    MCPServerToolsResponse,
    MCPServerResourcesResponse,
    MCPServerPromptsResponse,
    MCPToolCallRequest,
    MCPToolCallResponse,
    MCPResourceReadRequest,
    MCPResourceReadResponse,
    MCPConnectionStatus,
    MCPToolSchema,
    MCPResourceSchema,
    MCPPromptSchema,
)
from kyra.server.services.mcp_service import get_mcp_service
from kyra.server.services.mcp_presets import (
    get_all_presets,
    get_presets_by_category,
    get_preset_by_id,
    get_preset_categories,
    search_presets,
    PresetCategory,
)

router = APIRouter()


# Helper to register routes with and without trailing slash
def register_route_variants(router_obj, path: str, **kwargs):
    """Register a route with and without trailing slash."""
    def decorator(func):
        # Register without trailing slash
        route_without = router_obj.get(path, **kwargs)(func)
        # Register with trailing slash if path doesn't end with /
        if not path.endswith('/'):
            router_obj.get(path + '/', **kwargs)(func)
        return func
    return decorator


# ============================================
# PRESET SCHEMAS
# ============================================

class MCPPresetConfigField(BaseModel):
    """Configuration field for a preset."""
    name: str
    type: str  # "string", "env", "number", "boolean"
    description: str
    required: bool = False
    default: Optional[str] = None


class MCPPreset(BaseModel):
    """Schema for an MCP server preset."""
    id: str
    name: str
    description: str
    category: str
    server_type: str
    command: str
    args: List[str]
    icon: str
    tags: List[str]
    requires_config: bool
    config_fields: Optional[List[MCPPresetConfigField]] = None
    homepage: Optional[str] = None
    popularity: int = 0
    is_installed: bool = False


class MCPPresetList(BaseModel):
    """List of presets."""
    items: List[MCPPreset]
    total: int


class MCPPresetCategory(BaseModel):
    """Preset category info."""
    id: str
    name: str
    description: str
    count: int


class MCPPresetCategoryList(BaseModel):
    """List of preset categories."""
    categories: List[MCPPresetCategory]
    total: int


class MCPPresetInstallRequest(BaseModel):
    """Request to install a preset."""
    preset_id: str = Field(..., description="Preset ID to install")
    config: Optional[Dict[str, str]] = Field(None, description="Configuration values (env vars, paths, etc.)")
    auto_connect: bool = Field(True, description="Auto-connect after installation")


class MCPPresetInstallResponse(BaseModel):
    """Response from installing a preset."""
    success: bool
    server: Optional[MCPServerRead] = None
    message: str
    requires_config: bool = False
    missing_config: Optional[List[str]] = None


@router.get("/", response_model=MCPServerList)
async def list_mcp_servers(
    is_enabled: Optional[bool] = Query(None, description="Filter by enabled status"),
    status: Optional[MCPServerStatus] = Query(None, description="Filter by connection status"),
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_db)
):
    """List all MCP servers."""
    query = select(MCPServer)
    count_query = select(func.count(MCPServer.id))
    
    if is_enabled is not None:
        query = query.where(MCPServer.is_enabled == is_enabled)
        count_query = count_query.where(MCPServer.is_enabled == is_enabled)
    
    if status:
        query = query.where(MCPServer.status == status)
        count_query = count_query.where(MCPServer.status == status)
    
    query = query.order_by(MCPServer.created_at.desc()).offset(skip).limit(limit)
    
    result = await db.execute(query)
    servers = result.scalars().all()
    
    count_result = await db.execute(count_query)
    total = count_result.scalar() or 0
    
    return MCPServerList(
        items=[MCPServerRead.model_validate(server) for server in servers],
        total=total
    )


@router.post("/", response_model=MCPServerRead, status_code=status.HTTP_201_CREATED)
async def create_mcp_server(
    server: MCPServerCreate,
    db: AsyncSession = Depends(get_db)
):
    """Create a new MCP server configuration."""
    # Validate configuration
    if server.server_type == MCPServerType.STDIO:
        if not server.command:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="STDIO server requires a command"
            )
    elif server.server_type in (MCPServerType.SSE, MCPServerType.HTTP, MCPServerType.WEBSOCKET):
        if not server.url:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"{server.server_type.value} server requires a URL"
            )
    
    # Check for duplicate name
    existing_query = select(MCPServer).where(MCPServer.name == server.name)
    existing_result = await db.execute(existing_query)
    if existing_result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="MCP server with this name already exists"
        )
    
    db_server = MCPServer(**server.model_dump())
    db.add(db_server)
    await db.commit()
    await db.refresh(db_server)
    
    # Auto-connect if enabled
    if db_server.is_enabled and db_server.auto_connect:
        mcp_service = get_mcp_service()
        success, error = await mcp_service.connect_server(db_server.id)
        if not success:
            # Update with error but don't fail the creation
            db_server.status = MCPServerStatus.ERROR
            db_server.last_error = error
            await db.commit()
            await db.refresh(db_server)
    
    return MCPServerRead.model_validate(db_server)





# ============================================
# PRESET ENDPOINTS
# ============================================

@router.get("/presets", response_model=MCPPresetList)
@router.get("/presets/", response_model=MCPPresetList)
async def list_presets(
    category: Optional[str] = Query(None, description="Filter by category"),
    search: Optional[str] = Query(None, description="Search query"),
    db: AsyncSession = Depends(get_db)
):
    """List available MCP server presets."""
    # Get installed server names for checking installation status
    query = select(MCPServer.name)
    result = await db.execute(query)
    installed_names = {row[0] for row in result.fetchall()}
    
    # Get presets
    if search:
        presets = search_presets(search)
    elif category:
        try:
            cat = PresetCategory(category)
            presets = get_presets_by_category(cat)
        except ValueError:
            presets = get_all_presets()
    else:
        presets = get_all_presets()
    
    # Convert to response format and mark installed
    items = []
    for p in presets:
        preset = MCPPreset(
            id=p["id"],
            name=p["name"],
            description=p["description"],
            category=p["category"].value if hasattr(p["category"], "value") else p["category"],
            server_type=p["server_type"],
            command=p["command"],
            args=p["args"],
            icon=p.get("icon", "server"),
            tags=p.get("tags", []),
            requires_config=p.get("requires_config", False),
            config_fields=[
                MCPPresetConfigField(**f) for f in p.get("config_fields", [])
            ] if p.get("config_fields") else None,
            homepage=p.get("homepage"),
            popularity=p.get("popularity", 0),
            is_installed=p["name"] in installed_names
        )
        items.append(preset)
    
    return MCPPresetList(items=items, total=len(items))


@router.get("/presets/categories", response_model=MCPPresetCategoryList)
async def list_preset_categories():
    """List preset categories."""
    categories = get_preset_categories()
    return MCPPresetCategoryList(
        categories=[MCPPresetCategory(**c) for c in categories],
        total=len(categories)
    )


@router.get("/presets/installed")
@router.get("/presets/installed/")
async def list_installed_presets(
    db: AsyncSession = Depends(get_db)
):
    """List installed presets."""
    # Get all presets
    all_presets = get_all_presets()
    preset_names = {p["name"]: p for p in all_presets}
    
    # Get installed servers that match presets
    query = select(MCPServer)
    result = await db.execute(query)
    servers = result.scalars().all()
    
    installed = []
    for server in servers:
        if server.name in preset_names:
            preset = preset_names[server.name]
            installed.append({
                "preset_id": preset["id"],
                "preset_name": preset["name"],
                "server_id": server.id,
                "status": server.status.value,
                "tools_count": len(server.available_tools or []),
                "is_enabled": server.is_enabled
            })
    
    return {
        "installed": installed,
        "total": len(installed)
    }




@router.get("/presets/{preset_id}", response_model=MCPPreset)
async def get_preset(
    preset_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Get a specific preset by ID."""
    preset = get_preset_by_id(preset_id)
    
    if not preset:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Preset not found"
        )
    
    # Check if installed
    query = select(MCPServer).where(MCPServer.name == preset["name"])
    result = await db.execute(query)
    is_installed = result.scalar_one_or_none() is not None
    
    return MCPPreset(
        id=preset["id"],
        name=preset["name"],
        description=preset["description"],
        category=preset["category"].value if hasattr(preset["category"], "value") else preset["category"],
        server_type=preset["server_type"],
        command=preset["command"],
        args=preset["args"],
        icon=preset.get("icon", "server"),
        tags=preset.get("tags", []),
        requires_config=preset.get("requires_config", False),
        config_fields=[
            MCPPresetConfigField(**f) for f in preset.get("config_fields", [])
        ] if preset.get("config_fields") else None,
        homepage=preset.get("homepage"),
        popularity=preset.get("popularity", 0),
        is_installed=is_installed
    )


@router.post("/presets/install", response_model=MCPPresetInstallResponse)
async def install_preset(
    request: MCPPresetInstallRequest,
    db: AsyncSession = Depends(get_db)
):
    """Install (activate) an MCP server from a preset."""
    preset = get_preset_by_id(request.preset_id)
    
    if not preset:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Preset not found"
        )
    
    # Check if already installed
    existing_query = select(MCPServer).where(MCPServer.name == preset["name"])
    existing_result = await db.execute(existing_query)
    if existing_result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Server '{preset['name']}' is already installed"
        )
    
    # Check required config
    missing_config = []
    if preset.get("requires_config") and preset.get("config_fields"):
        for field in preset["config_fields"]:
            if field.get("required", False):
                field_name = field["name"]
                if not request.config or field_name not in request.config:
                    # Check if it's an env var that might be set
                    if field["type"] == "env":
                        import os
                        if not os.environ.get(field_name):
                            missing_config.append(field_name)
                    else:
                        missing_config.append(field_name)
    
    if missing_config:
        return MCPPresetInstallResponse(
            success=False,
            message=f"Missing required configuration: {', '.join(missing_config)}",
            requires_config=True,
            missing_config=missing_config
        )
    
    # Build args with config substitution
    args = list(preset["args"])
    env_vars = {}
    
    if request.config:
        for field in preset.get("config_fields", []):
            field_name = field["name"]
            if field_name in request.config:
                if field["type"] == "env":
                    env_vars[field_name] = request.config[field_name]
                else:
                    # Replace in args if needed
                    for i, arg in enumerate(args):
                        if arg == field.get("default"):
                            args[i] = request.config[field_name]
    
    # Create the MCP server
    server_type = MCPServerType(preset["server_type"])
    
    db_server = MCPServer(
        name=preset["name"],
        description=preset["description"],
        server_type=server_type,
        command=preset["command"],
        args=args,
        env=env_vars if env_vars else None,
        is_enabled=True,
        auto_connect=request.auto_connect,
    )
    
    db.add(db_server)
    await db.commit()
    await db.refresh(db_server)
    
    # Auto-connect if requested
    if request.auto_connect:
        mcp_service = get_mcp_service()
        success, error = await mcp_service.connect_server(db_server.id)
        if not success:
            db_server.status = MCPServerStatus.ERROR
            db_server.last_error = error
            await db.commit()
            await db.refresh(db_server)
    
    return MCPPresetInstallResponse(
        success=True,
        server=MCPServerRead.model_validate(db_server),
        message=f"Successfully installed {preset['name']}"
    )


@router.post("/presets/{preset_id}/uninstall")
async def uninstall_preset(
    preset_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Uninstall (deactivate) an MCP server preset."""
    preset = get_preset_by_id(preset_id)
    
    if not preset:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Preset not found"
        )
    
    # Find the installed server
    query = select(MCPServer).where(MCPServer.name == preset["name"])
    result = await db.execute(query)
    server = result.scalar_one_or_none()
    
    if not server:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Server '{preset['name']}' is not installed"
        )
    
    # Disconnect first
    mcp_service = get_mcp_service()
    await mcp_service.disconnect_server(server.id)
    
    # Delete the server
    await db.delete(server)
    await db.commit()
    
    return {
        "success": True,
        "message": f"Successfully uninstalled {preset['name']}"
    }



@router.get("/tools/all")
async def get_all_mcp_tools(
    db: AsyncSession = Depends(get_db)
):
    """Get all tools from all connected MCP servers."""
    mcp_service = get_mcp_service()
    tools = await mcp_service.get_all_mcp_tools()
    
    return {
        "tools": tools,
        "total": len(tools)
    }

@router.get("/{server_id}", response_model=MCPServerRead)
async def get_mcp_server(
    server_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Get an MCP server by ID."""
    query = select(MCPServer).where(MCPServer.id == server_id)
    result = await db.execute(query)
    server = result.scalar_one_or_none()
    
    if not server:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="MCP server not found"
        )
    
    return MCPServerRead.model_validate(server)


@router.put("/{server_id}", response_model=MCPServerRead)
async def update_mcp_server(
    server_id: str,
    server_update: MCPServerUpdate,
    db: AsyncSession = Depends(get_db)
):
    """Update an MCP server."""
    query = select(MCPServer).where(MCPServer.id == server_id)
    result = await db.execute(query)
    server = result.scalar_one_or_none()
    
    if not server:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="MCP server not found"
        )
    
    # Check for duplicate name if name is being changed
    if server_update.name and server_update.name != server.name:
        existing_query = select(MCPServer).where(MCPServer.name == server_update.name)
        existing_result = await db.execute(existing_query)
        if existing_result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="MCP server with this name already exists"
            )
    
    update_data = server_update.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(server, key, value)
    
    await db.commit()
    await db.refresh(server)
    
    return MCPServerRead.model_validate(server)


@router.delete("/{server_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_mcp_server(
    server_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Delete an MCP server."""
    query = select(MCPServer).where(MCPServer.id == server_id)
    result = await db.execute(query)
    server = result.scalar_one_or_none()
    
    if not server:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="MCP server not found"
        )
    
    # Disconnect first
    mcp_service = get_mcp_service()
    await mcp_service.disconnect_server(server_id)
    
    await db.delete(server)
    await db.commit()


@router.post("/{server_id}/connect", response_model=MCPConnectionStatus)
async def connect_mcp_server(
    server_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Connect to an MCP server."""
    query = select(MCPServer).where(MCPServer.id == server_id)
    result = await db.execute(query)
    server = result.scalar_one_or_none()
    
    if not server:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="MCP server not found"
        )
    
    mcp_service = get_mcp_service()
    success, error = await mcp_service.connect_server(server_id)
    
    # Refresh server data
    await db.refresh(server)
    
    return MCPConnectionStatus(
        server_id=server.id,
        server_name=server.name,
        status=server.status,
        connected=success,
        tools_count=len(server.available_tools or []),
        resources_count=len(server.available_resources or []),
        prompts_count=len(server.available_prompts or []),
        last_error=error
    )


@router.post("/{server_id}/disconnect", response_model=MCPConnectionStatus)
async def disconnect_mcp_server(
    server_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Disconnect from an MCP server."""
    query = select(MCPServer).where(MCPServer.id == server_id)
    result = await db.execute(query)
    server = result.scalar_one_or_none()
    
    if not server:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="MCP server not found"
        )
    
    mcp_service = get_mcp_service()
    await mcp_service.disconnect_server(server_id)
    
    # Refresh server data
    await db.refresh(server)
    
    return MCPConnectionStatus(
        server_id=server.id,
        server_name=server.name,
        status=server.status,
        connected=False,
        tools_count=len(server.available_tools or []),
        resources_count=len(server.available_resources or []),
        prompts_count=len(server.available_prompts or []),
        last_error=None
    )


@router.post("/{server_id}/refresh", response_model=MCPConnectionStatus)
async def refresh_mcp_server(
    server_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Refresh capabilities for an MCP server."""
    query = select(MCPServer).where(MCPServer.id == server_id)
    result = await db.execute(query)
    server = result.scalar_one_or_none()
    
    if not server:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="MCP server not found"
        )
    
    mcp_service = get_mcp_service()
    success, error = await mcp_service.refresh_server_capabilities(server_id)
    
    # Refresh server data
    await db.refresh(server)
    
    return MCPConnectionStatus(
        server_id=server.id,
        server_name=server.name,
        status=server.status,
        connected=success,
        tools_count=len(server.available_tools or []),
        resources_count=len(server.available_resources or []),
        prompts_count=len(server.available_prompts or []),
        last_error=error
    )


@router.get("/{server_id}/tools", response_model=MCPServerToolsResponse)
async def get_mcp_server_tools(
    server_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Get tools available from an MCP server."""
    query = select(MCPServer).where(MCPServer.id == server_id)
    result = await db.execute(query)
    server = result.scalar_one_or_none()
    
    if not server:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="MCP server not found"
        )
    
    tools = [
        MCPToolSchema(
            name=t.get("name", ""),
            description=t.get("description"),
            input_schema=t.get("input_schema")
        )
        for t in (server.available_tools or [])
    ]
    
    return MCPServerToolsResponse(
        server_id=server.id,
        server_name=server.name,
        tools=tools,
        total=len(tools)
    )


@router.post("/{server_id}/tools/call", response_model=MCPToolCallResponse)
async def call_mcp_tool(
    server_id: str,
    request: MCPToolCallRequest,
    db: AsyncSession = Depends(get_db)
):
    """Call a tool on an MCP server."""
    query = select(MCPServer).where(MCPServer.id == server_id)
    result = await db.execute(query)
    server = result.scalar_one_or_none()
    
    if not server:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="MCP server not found"
        )
    
    if not server.is_enabled:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="MCP server is disabled"
        )
    
    mcp_service = get_mcp_service()
    success, result_data, error = await mcp_service.call_mcp_tool(
        server_id, request.tool_name, request.arguments
    )
    
    return MCPToolCallResponse(
        success=success,
        server_id=server_id,
        tool_name=request.tool_name,
        result=result_data,
        error=error
    )


@router.get("/{server_id}/resources", response_model=MCPServerResourcesResponse)
async def get_mcp_server_resources(
    server_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Get resources available from an MCP server."""
    query = select(MCPServer).where(MCPServer.id == server_id)
    result = await db.execute(query)
    server = result.scalar_one_or_none()
    
    if not server:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="MCP server not found"
        )
    
    resources = [
        MCPResourceSchema(
            uri=r.get("uri", ""),
            name=r.get("name"),
            description=r.get("description"),
            mime_type=r.get("mime_type")
        )
        for r in (server.available_resources or [])
    ]
    
    return MCPServerResourcesResponse(
        server_id=server.id,
        server_name=server.name,
        resources=resources,
        total=len(resources)
    )


@router.post("/{server_id}/resources/read", response_model=MCPResourceReadResponse)
async def read_mcp_resource(
    server_id: str,
    request: MCPResourceReadRequest,
    db: AsyncSession = Depends(get_db)
):
    """Read a resource from an MCP server."""
    query = select(MCPServer).where(MCPServer.id == server_id)
    result = await db.execute(query)
    server = result.scalar_one_or_none()
    
    if not server:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="MCP server not found"
        )
    
    if not server.is_enabled:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="MCP server is disabled"
        )
    
    mcp_service = get_mcp_service()
    success, content, mime_type, error = await mcp_service.read_mcp_resource(
        server_id, request.uri
    )
    
    return MCPResourceReadResponse(
        success=success,
        server_id=server_id,
        uri=request.uri,
        content=content,
        mime_type=mime_type,
        error=error
    )


@router.get("/{server_id}/prompts", response_model=MCPServerPromptsResponse)
async def get_mcp_server_prompts(
    server_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Get prompts available from an MCP server."""
    query = select(MCPServer).where(MCPServer.id == server_id)
    result = await db.execute(query)
    server = result.scalar_one_or_none()
    
    if not server:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="MCP server not found"
        )
    
    prompts = [
        MCPPromptSchema(
            name=p.get("name", ""),
            description=p.get("description"),
            arguments=p.get("arguments")
        )
        for p in (server.available_prompts or [])
    ]
    
    return MCPServerPromptsResponse(
        server_id=server.id,
        server_name=server.name,
        prompts=prompts,
        total=len(prompts)
    )


