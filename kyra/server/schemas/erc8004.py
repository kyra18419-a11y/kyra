"""Schemas for ERC-8004 deployment flows."""

from typing import Optional

from pydantic import BaseModel, Field


class AgentDeployRequest(BaseModel):
    """Request body to deploy an agent on-chain."""

    chain: str = Field(..., description="Chain key, e.g., eth-sepolia or base-sepolia")
    metadata_uri: Optional[str] = Field(
        None,
        description="Optional pre-uploaded metadata URI. If omitted, the server uploads to IPFS.",
    )


class AgentDeployResponse(BaseModel):
    """Response with on-chain identifiers."""

    agent_id: str
    chain: str
    tx_hash: str
    token_uri: str
    onchain_agent_id: Optional[int] = None
