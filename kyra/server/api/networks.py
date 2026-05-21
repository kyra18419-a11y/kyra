"""Network API endpoints."""

from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from kyra.server.database import get_db
from kyra.server.models import Network, Agent, Task
from kyra.server.schemas import NetworkCreate, NetworkUpdate, NetworkRead, NetworkList

router = APIRouter()


@router.post("/", response_model=NetworkRead, status_code=status.HTTP_201_CREATED)
async def create_network(
    network_in: NetworkCreate,
    db: AsyncSession = Depends(get_db)
):
    """Create a new network."""
    network = Network(
        name=network_in.name,
        description=network_in.description
    )
    db.add(network)
    await db.commit()
    await db.refresh(network)
    
    return NetworkRead(
        id=network.id,
        name=network.name,
        description=network.description,
        created_at=network.created_at,
        updated_at=network.updated_at,
        agent_count=0,
        task_count=0
    )


@router.get("/", response_model=NetworkList)
async def list_networks(
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_db)
):
    """List all networks."""
    # Get networks with counts
    query = select(Network).offset(skip).limit(limit)
    result = await db.execute(query)
    networks = result.scalars().all()
    
    # Get total count
    count_query = select(func.count(Network.id))
    count_result = await db.execute(count_query)
    total = count_result.scalar() or 0
    
    # Build response with counts
    items = []
    for network in networks:
        # Get agent count
        agent_count_query = select(func.count(Agent.id)).where(Agent.network_id == network.id)
        agent_count_result = await db.execute(agent_count_query)
        agent_count = agent_count_result.scalar() or 0
        
        # Get task count
        task_count_query = select(func.count(Task.id)).where(Task.network_id == network.id)
        task_count_result = await db.execute(task_count_query)
        task_count = task_count_result.scalar() or 0
        
        items.append(NetworkRead(
            id=network.id,
            name=network.name,
            description=network.description,
            created_at=network.created_at,
            updated_at=network.updated_at,
            agent_count=agent_count,
            task_count=task_count
        ))
    
    return NetworkList(items=items, total=total)


@router.get("/{network_id}", response_model=NetworkRead)
async def get_network(
    network_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Get an network by ID."""
    query = select(Network).where(Network.id == network_id)
    result = await db.execute(query)
    network = result.scalar_one_or_none()
    
    if not network:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Network not found"
        )
    
    # Get counts
    agent_count_query = select(func.count(Agent.id)).where(Agent.network_id == network.id)
    agent_count_result = await db.execute(agent_count_query)
    agent_count = agent_count_result.scalar() or 0
    
    task_count_query = select(func.count(Task.id)).where(Task.network_id == network.id)
    task_count_result = await db.execute(task_count_query)
    task_count = task_count_result.scalar() or 0
    
    return NetworkRead(
        id=network.id,
        name=network.name,
        description=network.description,
        created_at=network.created_at,
        updated_at=network.updated_at,
        agent_count=agent_count,
        task_count=task_count
    )


@router.put("/{network_id}", response_model=NetworkRead)
async def update_network(
    network_id: str,
    network_in: NetworkUpdate,
    db: AsyncSession = Depends(get_db)
):
    """Update an network."""
    query = select(Network).where(Network.id == network_id)
    result = await db.execute(query)
    network = result.scalar_one_or_none()
    
    if not network:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Network not found"
        )
    
    update_data = network_in.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(network, key, value)
    
    await db.commit()
    await db.refresh(network)
    
    # Get counts
    agent_count_query = select(func.count(Agent.id)).where(Agent.network_id == network.id)
    agent_count_result = await db.execute(agent_count_query)
    agent_count = agent_count_result.scalar() or 0
    
    task_count_query = select(func.count(Task.id)).where(Task.network_id == network.id)
    task_count_result = await db.execute(task_count_query)
    task_count = task_count_result.scalar() or 0
    
    return NetworkRead(
        id=network.id,
        name=network.name,
        description=network.description,
        created_at=network.created_at,
        updated_at=network.updated_at,
        agent_count=agent_count,
        task_count=task_count
    )


@router.delete("/{network_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_network(
    network_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Delete an network."""
    query = select(Network).where(Network.id == network_id)
    result = await db.execute(query)
    network = result.scalar_one_or_none()
    
    if not network:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Network not found"
        )
    
    await db.delete(network)
    await db.commit()




