"""Agent API endpoints."""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from kyra.server.database import get_db
from kyra.server.models import Agent, AgentStatus, Network
from kyra.server.schemas import AgentCreate, AgentUpdate, AgentRead, AgentList
from kyra.server.schemas.erc8004 import AgentDeployRequest, AgentDeployResponse
from kyra.server.services.erc8004 import (
    ERC8004ConfigError,
    deploy_agent_onchain,
    get_tx_status_async,
)

router = APIRouter()


@router.post("/", response_model=AgentRead, status_code=status.HTTP_201_CREATED)
async def create_agent(
    agent_in: AgentCreate,
    db: AsyncSession = Depends(get_db)
):
    """Create a new agent."""
    # Verify network exists
    network_query = select(Network).where(Network.id == agent_in.network_id)
    network_result = await db.execute(network_query)
    network = network_result.scalar_one_or_none()
    
    if not network:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Network not found"
        )
    
    agent = Agent(
        name=agent_in.name,
        description=agent_in.description,
        network_id=agent_in.network_id,
        role=agent_in.role,
        model=agent_in.model,
        enabled_tools=agent_in.enabled_tools or [],
        specializations=agent_in.specializations or [],
        system_prompt=agent_in.system_prompt
    )
    db.add(agent)
    await db.commit()
    await db.refresh(agent)
    
    return AgentRead.model_validate(agent)


@router.get("/", response_model=AgentList)
async def list_agents(
    network_id: Optional[str] = Query(None, description="Filter by network ID"),
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_db)
):
    """List all agents, optionally filtered by network."""
    query = select(Agent)
    count_query = select(func.count(Agent.id))
    
    if network_id:
        query = query.where(Agent.network_id == network_id)
        count_query = count_query.where(Agent.network_id == network_id)
    
    query = query.offset(skip).limit(limit)
    
    result = await db.execute(query)
    agents = result.scalars().all()
    
    count_result = await db.execute(count_query)
    total = count_result.scalar() or 0
    
    return AgentList(
        items=[AgentRead.model_validate(agent) for agent in agents],
        total=total
    )


@router.get("/{agent_id}", response_model=AgentRead)
async def get_agent(
    agent_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Get an agent by ID."""
    query = select(Agent).where(Agent.id == agent_id)
    result = await db.execute(query)
    agent = result.scalar_one_or_none()
    
    if not agent:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Agent not found"
        )
    
    return AgentRead.model_validate(agent)


@router.put("/{agent_id}", response_model=AgentRead)
async def update_agent(
    agent_id: str,
    agent_in: AgentUpdate,
    db: AsyncSession = Depends(get_db)
):
    """Update an agent."""
    query = select(Agent).where(Agent.id == agent_id)
    result = await db.execute(query)
    agent = result.scalar_one_or_none()
    
    if not agent:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Agent not found"
        )
    
    update_data = agent_in.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(agent, key, value)
    
    await db.commit()
    await db.refresh(agent)
    
    return AgentRead.model_validate(agent)


@router.delete("/{agent_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_agent(
    agent_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Delete an agent."""
    query = select(Agent).where(Agent.id == agent_id)
    result = await db.execute(query)
    agent = result.scalar_one_or_none()
    
    if not agent:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Agent not found"
        )
    
    await db.delete(agent)
    await db.commit()


@router.post("/{agent_id}/sleep", response_model=AgentRead)
async def sleep_agent(
    agent_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Put an agent to sleep (offline status)."""
    query = select(Agent).where(Agent.id == agent_id)
    result = await db.execute(query)
    agent = result.scalar_one_or_none()
    
    if not agent:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Agent not found"
        )
    
    agent.status = AgentStatus.OFFLINE
    await db.commit()
    await db.refresh(agent)
    
    return AgentRead.model_validate(agent)


@router.post("/{agent_id}/wake", response_model=AgentRead)
async def wake_agent(
    agent_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Wake up an agent (idle status)."""
    query = select(Agent).where(Agent.id == agent_id)
    result = await db.execute(query)
    agent = result.scalar_one_or_none()
    
    if not agent:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Agent not found"
        )
    
    agent.status = AgentStatus.IDLE
    await db.commit()
    await db.refresh(agent)
    
    return AgentRead.model_validate(agent)


@router.post("/{agent_id}/deploy", response_model=AgentDeployResponse)
async def deploy_agent(
    agent_id: str,
    payload: AgentDeployRequest,
    db: AsyncSession = Depends(get_db),
):
    """Deploy an agent to the ERC-8004 IdentityRegistry."""
    query = select(Agent).where(Agent.id == agent_id)
    result = await db.execute(query)
    agent = result.scalar_one_or_none()

    if not agent:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Agent not found",
        )

    # Check if agent is already deployed
    if agent.erc8004_chain and agent.erc8004_tx_hash:
        return AgentDeployResponse(
            agent_id=agent_id,
            chain=agent.erc8004_chain,
            tx_hash=agent.erc8004_tx_hash,
            token_uri=agent.erc8004_token_uri or "",
            onchain_agent_id=agent.erc8004_onchain_id,
        )

    try:
        deploy_result = await deploy_agent_onchain(
            agent=agent, chain=payload.chain, metadata_uri=payload.metadata_uri
        )
    except ERC8004ConfigError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to deploy agent: {exc}",
        ) from exc

    # Save deployment details to database
    agent.erc8004_chain = payload.chain
    agent.erc8004_tx_hash = deploy_result["tx_hash"]
    agent.erc8004_token_uri = deploy_result["token_uri"]
    agent.erc8004_onchain_id = deploy_result.get("agent_id")
    await db.commit()
    await db.refresh(agent)

    return AgentDeployResponse(
        agent_id=agent_id,
        chain=payload.chain,
        tx_hash=deploy_result["tx_hash"],
        token_uri=deploy_result["token_uri"],
        onchain_agent_id=deploy_result.get("agent_id"),
    )


@router.get("/{agent_id}/deploy/status")
async def deploy_agent_status(
    agent_id: str,
    tx_hash: str,
    chain: str,
):
    """Check on-chain transaction status for a deployment."""
    try:
        status = await get_tx_status_async(chain=chain, tx_hash=tx_hash)
    except ERC8004ConfigError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch tx status: {exc}",
        ) from exc

    return {
        "agent_id": agent_id,
        "tx_hash": tx_hash,
        "chain": chain,
        **status,
    }




