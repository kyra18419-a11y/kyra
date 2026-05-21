"""Tool API endpoints."""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from kyra.server.database import get_db
from kyra.server.models import Tool, ToolCategory
from kyra.server.schemas import ToolRead, ToolList

router = APIRouter()


@router.get("/", response_model=ToolList)
async def list_tools(
    category: Optional[ToolCategory] = Query(None, description="Filter by category"),
    is_enabled: Optional[bool] = Query(None, description="Filter by enabled status"),
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_db)
):
    """List all available tools."""
    query = select(Tool)
    count_query = select(func.count(Tool.id))
    
    if category:
        query = query.where(Tool.category == category)
        count_query = count_query.where(Tool.category == category)
    
    if is_enabled is not None:
        query = query.where(Tool.is_enabled == is_enabled)
        count_query = count_query.where(Tool.is_enabled == is_enabled)
    
    query = query.offset(skip).limit(limit)
    
    result = await db.execute(query)
    tools = result.scalars().all()
    
    count_result = await db.execute(count_query)
    total = count_result.scalar() or 0
    
    return ToolList(
        items=[ToolRead.model_validate(tool) for tool in tools],
        total=total
    )


@router.get("/{tool_id}", response_model=ToolRead)
async def get_tool(
    tool_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Get a tool by ID."""
    query = select(Tool).where(Tool.id == tool_id)
    result = await db.execute(query)
    tool = result.scalar_one_or_none()
    
    if not tool:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tool not found"
        )
    
    return ToolRead.model_validate(tool)




