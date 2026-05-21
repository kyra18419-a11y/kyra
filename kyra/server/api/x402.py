"""X402 API endpoints for managing X402-enabled AI agents and payments."""

from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from kyra.server.database import get_db
from kyra.server.models import X402Agent
from kyra.server.schemas.x402 import (
    WalletInfo,
    WalletBalance,
    X402AgentCreate,
    X402AgentUpdate,
    X402AgentRead,
    X402AgentList,
    X402Preset,
    X402PresetList,
    X402PresetCategory,
    X402PresetCategoryList,
    X402PresetInstallRequest,
    X402PresetInstallResponse,
    X402ChatRequest,
    X402ChatResponse,
    X402DiscoverRequest,
    X402DiscoverResponse,
    ChainSupportSchema,
    InputFieldSchema,
)
from kyra.server.services.x402_service import get_x402_service
from kyra.server.services.x402_presets import get_x402_preset_service

router = APIRouter()


# ============== Wallet Endpoints ==============

@router.get("/wallet", response_model=WalletInfo)
async def get_wallet_info(include_balances: bool = True):
    """Get X402 wallet configuration status with optional balance fetching."""
    service = get_x402_service()
    
    if include_balances:
        info = await service.get_wallet_info_with_balances()
    else:
        info = service.get_wallet_info()
    
    # Convert balances to schema
    balances = []
    for b in info.balances:
        balances.append(WalletBalance(
            chain=b.chain,
            chain_name=b.chain_name,
            balance=b.balance,
            balance_raw=b.balance_raw,
            token=b.token,
            chain_id=b.chain_id,
            error=b.error
        ))
    
    return WalletInfo(
        configured=info.configured,
        enabled=info.enabled,
        address=info.address,
        facilitator_url=info.facilitator_url,
        balances=balances
    )


# ============== Agent CRUD Endpoints ==============

@router.get("/agents", response_model=X402AgentList)
async def list_agents(
    category: Optional[str] = Query(None, description="Filter by category"),
    enabled_only: bool = Query(False, description="Only return enabled agents"),
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_db)
):
    """List all X402 agents."""
    query = select(X402Agent)
    count_query = select(func.count(X402Agent.id))
    
    if category:
        query = query.where(X402Agent.category == category)
        count_query = count_query.where(X402Agent.category == category)
    
    if enabled_only:
        query = query.where(X402Agent.is_enabled == True)
        count_query = count_query.where(X402Agent.is_enabled == True)
    
    query = query.order_by(X402Agent.created_at.desc()).offset(skip).limit(limit)
    
    result = await db.execute(query)
    agents = result.scalars().all()
    
    count_result = await db.execute(count_query)
    total = count_result.scalar() or 0
    
    return X402AgentList(
        items=[X402AgentRead.model_validate(agent) for agent in agents],
        total=total
    )


@router.post("/agents", response_model=X402AgentRead, status_code=status.HTTP_201_CREATED)
async def create_agent(
    agent_in: X402AgentCreate,
    db: AsyncSession = Depends(get_db)
):
    """Create a new X402 agent."""
    agent = X402Agent(
        name=agent_in.name,
        description=agent_in.description,
        endpoint_url=agent_in.endpoint_url,
        pay_to_address=agent_in.pay_to_address,
        price=agent_in.price,
        icon=agent_in.icon,
        category=agent_in.category,
        tags=agent_in.tags,
        is_preset=False,
    )
    db.add(agent)
    await db.commit()
    await db.refresh(agent)
    
    return X402AgentRead.model_validate(agent)


@router.get("/agents/{agent_id}", response_model=X402AgentRead)
async def get_agent(
    agent_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Get an X402 agent by ID."""
    query = select(X402Agent).where(X402Agent.id == agent_id)
    result = await db.execute(query)
    agent = result.scalar_one_or_none()
    
    if not agent:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="X402 agent not found"
        )
    
    return X402AgentRead.model_validate(agent)


@router.put("/agents/{agent_id}", response_model=X402AgentRead)
async def update_agent(
    agent_id: str,
    agent_in: X402AgentUpdate,
    db: AsyncSession = Depends(get_db)
):
    """Update an X402 agent."""
    query = select(X402Agent).where(X402Agent.id == agent_id)
    result = await db.execute(query)
    agent = result.scalar_one_or_none()
    
    if not agent:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="X402 agent not found"
        )
    
    update_data = agent_in.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(agent, key, value)
    
    await db.commit()
    await db.refresh(agent)
    
    return X402AgentRead.model_validate(agent)


@router.delete("/agents/{agent_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_agent(
    agent_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Delete an X402 agent."""
    query = select(X402Agent).where(X402Agent.id == agent_id)
    result = await db.execute(query)
    agent = result.scalar_one_or_none()
    
    if not agent:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="X402 agent not found"
        )
    
    await db.delete(agent)
    await db.commit()


# ============== Chat Endpoint ==============

@router.post("/agents/{agent_id}/chat", response_model=X402ChatResponse)
async def chat_with_agent(
    agent_id: str,
    chat_request: X402ChatRequest,
    db: AsyncSession = Depends(get_db)
):
    """Send a message to an X402 agent (with payment)."""
    # Get agent
    query = select(X402Agent).where(X402Agent.id == agent_id)
    result = await db.execute(query)
    agent = result.scalar_one_or_none()
    
    if not agent:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="X402 agent not found"
        )
    
    if not agent.is_enabled:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="X402 agent is disabled"
        )

    # Enforce non-empty message for non-GET agents
    if agent.method != "GET" and (chat_request.message is None or chat_request.message.strip() == ""):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Message cannot be empty for this agent"
        )
    
    # Get X402 service
    service = get_x402_service()
    
    if not service.is_configured():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="X402 wallet not configured. Set KYRA_PRIVATE_KEY environment variable."
        )
    
    # Parse query params from input if it's a GET request (map message -> name when provided)
    query_params = None
    if agent.method == "GET":
        query_params = {"name": chat_request.message} if chat_request.message else {}
    
    # Send chat request
    chat_result = await service.chat(
        endpoint_url=agent.endpoint_url,
        message=chat_request.message,
        conversation_id=chat_request.conversation_id,
        method=agent.method,
        query_params=query_params
    )
    
    # Update agent statistics
    if chat_result.success:
        agent.last_used_at = datetime.utcnow()
        agent.total_requests += 1
        
        # Track spending if payment was made
        if chat_result.payment_made and chat_result.amount_paid:
            try:
                # Parse amount (assuming USD format like "$0.01")
                amount_str = chat_result.amount_paid.replace("$", "").strip()
                amount = float(amount_str)
                agent.total_spent_usd += amount
            except (ValueError, AttributeError):
                pass
        
        await db.commit()
        await db.refresh(agent)
    
    return X402ChatResponse(
        success=chat_result.success,
        agent_id=agent_id,
        message=chat_request.message,
        response=chat_result.response,
        error=chat_result.error,
        payment_made=chat_result.payment_made,
        amount_paid=chat_result.amount_paid,
        transaction_hash=chat_result.transaction_hash
    )


# ============== Preset Endpoints ==============

@router.get("/presets", response_model=X402PresetList)
async def list_presets(
    category: Optional[str] = Query(None, description="Filter by category"),
    search: Optional[str] = Query(None, description="Search term"),
    db: AsyncSession = Depends(get_db)
):
    """List available X402 agent presets."""
    preset_service = get_x402_preset_service()
    presets = preset_service.list_presets(category=category, search=search)
    
    # Check which presets are already installed
    installed_preset_ids = set()
    query = select(X402Agent.preset_id).where(X402Agent.is_preset == True)
    result = await db.execute(query)
    for row in result:
        if row[0]:
            installed_preset_ids.add(row[0])
    
    # Convert to schema
    preset_items = []
    for p in presets:
        # Convert chain support
        chains = []
        if hasattr(p, 'supported_chains') and p.supported_chains:
            for c in p.supported_chains:
                chains.append(ChainSupportSchema(
                    chain=c.chain,
                    network=c.network.value if hasattr(c.network, 'value') else str(c.network),
                    token=c.token,
                    chain_id=c.chain_id
                ))
        
        # Convert input schema
        input_fields = []
        if hasattr(p, 'input_schema') and p.input_schema:
            for field in p.input_schema:
                input_fields.append(InputFieldSchema(
                    name=field.name,
                    type=field.type,
                    description=field.description,
                    required=field.required,
                    default=field.default,
                    enum=field.enum
                ))
        
        preset_items.append(X402Preset(
            id=p.id,
            name=p.name,
            description=p.description,
            category=p.category,
            endpoint_url=p.endpoint_url,
            price=p.price,
            method=p.method.value if hasattr(p.method, 'value') else str(p.method),
            icon=p.icon,
            tags=p.tags,
            homepage=p.homepage,
            docs_url=getattr(p, 'docs_url', None),
            is_installed=p.id in installed_preset_ids,
            requires_config=p.requires_config,
            config_fields=[{
                "name": f.name,
                "type": f.type,
                "description": f.description,
                "required": f.required,
                "default": f.default
            } for f in p.config_fields] if p.config_fields else None,
            is_demo=getattr(p, 'is_demo', False),
            supported_chains=chains,
            facilitator=getattr(p, 'facilitator', None),
            input_schema=input_fields
        ))
    
    return X402PresetList(items=preset_items, total=len(preset_items))


@router.get("/presets/categories", response_model=X402PresetCategoryList)
async def list_preset_categories():
    """List preset categories with counts."""
    preset_service = get_x402_preset_service()
    categories = preset_service.list_categories()
    
    return X402PresetCategoryList(
        categories=[X402PresetCategory(**cat) for cat in categories],
        total=len(categories)
    )


@router.get("/presets/{preset_id}", response_model=X402Preset)
async def get_preset(
    preset_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Get a specific preset by ID."""
    preset_service = get_x402_preset_service()
    preset = preset_service.get_preset(preset_id)
    
    if not preset:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Preset not found"
        )
    
    # Check if installed
    query = select(X402Agent).where(
        X402Agent.is_preset == True,
        X402Agent.preset_id == preset_id
    )
    result = await db.execute(query)
    is_installed = result.scalar_one_or_none() is not None
    
    # Convert chain support
    chains = []
    if hasattr(preset, 'supported_chains') and preset.supported_chains:
        for c in preset.supported_chains:
            chains.append(ChainSupportSchema(
                chain=c.chain,
                network=c.network.value if hasattr(c.network, 'value') else str(c.network),
                token=c.token,
                chain_id=c.chain_id
            ))
    
    # Convert input schema
    input_fields = []
    if hasattr(preset, 'input_schema') and preset.input_schema:
        for field in preset.input_schema:
            input_fields.append(InputFieldSchema(
                name=field.name,
                type=field.type,
                description=field.description,
                required=field.required,
                default=field.default,
                enum=field.enum
            ))
    
    return X402Preset(
        id=preset.id,
        name=preset.name,
        description=preset.description,
        category=preset.category,
        endpoint_url=preset.endpoint_url,
        price=preset.price,
        method=preset.method.value if hasattr(preset.method, 'value') else str(preset.method),
        icon=preset.icon,
        tags=preset.tags,
        homepage=preset.homepage,
        docs_url=getattr(preset, 'docs_url', None),
        is_installed=is_installed,
        requires_config=preset.requires_config,
        config_fields=[{
            "name": f.name,
            "type": f.type,
            "description": f.description,
            "required": f.required,
            "default": f.default
        } for f in preset.config_fields] if preset.config_fields else None,
        is_demo=getattr(preset, 'is_demo', False),
        supported_chains=chains,
        facilitator=getattr(preset, 'facilitator', None),
        input_schema=input_fields
    )


@router.post("/presets/install", response_model=X402PresetInstallResponse)
async def install_preset(
    request: X402PresetInstallRequest,
    db: AsyncSession = Depends(get_db)
):
    """Install an X402 agent from a preset."""
    preset_service = get_x402_preset_service()
    preset = preset_service.get_preset(request.preset_id)
    
    if not preset:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Preset not found"
        )
    
    # Check if already installed
    query = select(X402Agent).where(
        X402Agent.is_preset == True,
        X402Agent.preset_id == request.preset_id
    )
    result = await db.execute(query)
    existing = result.scalar_one_or_none()
    
    if existing:
        return X402PresetInstallResponse(
            success=False,
            agent=X402AgentRead.model_validate(existing),
            message="Preset already installed"
        )
    
    # Check for required config
    if preset.requires_config and preset.config_fields:
        missing_config = []
        for field in preset.config_fields:
            if field.required and (not request.config or field.name not in request.config):
                missing_config.append(field.name)
        
        if missing_config:
            return X402PresetInstallResponse(
                success=False,
                message=f"Missing required configuration: {', '.join(missing_config)}",
                requires_config=True,
                missing_config=missing_config
            )
    
    # Convert input schema to JSON string
    import json
    input_schema_json = None
    if hasattr(preset, 'input_schema') and preset.input_schema:
        input_schema_json = json.dumps([{
            "name": f.name,
            "type": f.type,
            "description": f.description,
            "required": f.required,
            "default": f.default,
            "enum": f.enum
        } for f in preset.input_schema])
    
    # Create agent from preset
    agent = X402Agent(
        name=preset.name,
        description=preset.description,
        endpoint_url=preset.endpoint_url,
        method=preset.method.value if hasattr(preset.method, 'value') else str(preset.method),
        price=preset.price,
        icon=preset.icon,
        category=preset.category,
        tags=",".join(preset.tags) if preset.tags else None,
        is_preset=True,
        preset_id=preset.id,
        is_enabled=True,
        input_schema=input_schema_json,
    )
    
    db.add(agent)
    await db.commit()
    await db.refresh(agent)
    
    return X402PresetInstallResponse(
        success=True,
        agent=X402AgentRead.model_validate(agent),
        message=f"Successfully installed {preset.name}"
    )


@router.post("/presets/{preset_id}/uninstall")
async def uninstall_preset(
    preset_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Uninstall an X402 agent that was installed from a preset."""
    query = select(X402Agent).where(
        X402Agent.is_preset == True,
        X402Agent.preset_id == preset_id
    )
    result = await db.execute(query)
    agent = result.scalar_one_or_none()
    
    if not agent:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Preset not installed"
        )
    
    await db.delete(agent)
    await db.commit()
    
    return {"success": True, "message": "Preset uninstalled successfully"}


# ============== Discovery Endpoint ==============

@router.post("/discover", response_model=X402DiscoverResponse)
async def discover_endpoint(
    request: X402DiscoverRequest
):
    """Probe a URL to discover X402 payment requirements."""
    service = get_x402_service()
    result = await service.discover_endpoint(request.url)
    
    return X402DiscoverResponse(
        success=result.success,
        url=request.url,
        is_x402=result.is_x402,
        pay_to_address=result.pay_to_address,
        price=result.price,
        accepts=result.accepts,
        error=result.error
    )


# ============== Test Endpoint ==============

@router.post("/agents/{agent_id}/test")
async def test_agent_connection(
    agent_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Test connection to an X402 agent without making a payment."""
    query = select(X402Agent).where(X402Agent.id == agent_id)
    result = await db.execute(query)
    agent = result.scalar_one_or_none()
    
    if not agent:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="X402 agent not found"
        )
    
    service = get_x402_service()
    test_result = await service.test_connection(agent.endpoint_url)
    
    return {
        "success": test_result.success,
        "agent_id": agent_id,
        "endpoint_url": agent.endpoint_url,
        "message": test_result.response,
        "error": test_result.error
    }

