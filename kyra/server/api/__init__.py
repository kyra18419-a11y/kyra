"""API routes."""

from fastapi import APIRouter

from kyra.server.api.networks import router as networks_router
from kyra.server.api.agents import router as agents_router
from kyra.server.api.tasks import router as tasks_router
from kyra.server.api.tools import router as tools_router
from kyra.server.api.workspace import router as workspace_router
from kyra.server.api.config import router as config_router
from kyra.server.api.mcp import router as mcp_router
from kyra.server.api.x402 import router as x402_router

api_router = APIRouter(prefix="/api/v1")

api_router.include_router(networks_router, prefix="/networks", tags=["networks"])
api_router.include_router(agents_router, prefix="/agents", tags=["agents"])
api_router.include_router(tasks_router, prefix="/tasks", tags=["tasks"])
api_router.include_router(tools_router, prefix="/tools", tags=["tools"])
api_router.include_router(workspace_router, tags=["workspace"])
api_router.include_router(config_router, prefix="/config", tags=["config"])
api_router.include_router(mcp_router, prefix="/mcp", tags=["mcp"])
api_router.include_router(x402_router, prefix="/x402", tags=["x402"])


