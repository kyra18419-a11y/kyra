"""FastAPI application entry point."""

import asyncio
import json
from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from kyra.server.config import settings
from kyra.server.database import init_db, close_db
from kyra.server.api import api_router
from kyra.server.websocket import manager, get_connection_manager
from kyra.server.services import init_services, shutdown_services
from kyra.server.services.task_executor import get_pending_events


# Flag to control the event broadcaster
_running = True


async def event_broadcaster():
    """Background task to broadcast events from the queue."""
    global _running
    
    while _running:
        try:
            # Get pending events from the queue
            events = get_pending_events()
            for event in events:
                task_id = event.get("task_id")
                if task_id:
                    # If event has a nested "data" field, use that
                    # Otherwise, use the event itself (excluding task_id)
                    if "data" in event:
                        data = event["data"]
                    else:
                        # Send the entire event (decomposition progress events)
                        data = {k: v for k, v in event.items() if k != "task_id"}
                    
                    await manager.send_task_update(task_id, data)
            
            # Small delay to avoid busy loop (50ms for more responsive updates)
            await asyncio.sleep(0.05)
        except Exception as e:
            print(f"Event broadcaster error: {e}")
            await asyncio.sleep(1)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    global _running
    _running = True
    
    # Startup
    await init_db()
    await init_services()
    
    # Start event broadcaster
    broadcaster_task = asyncio.create_task(event_broadcaster())
    
    yield
    
    # Shutdown
    _running = False
    broadcaster_task.cancel()
    try:
        await broadcaster_task
    except asyncio.CancelledError:
        pass
    
    await shutdown_services()
    await close_db()


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    app = FastAPI(
        title="Kyra Network API",
        description="AI Agent Platform API",
        version="0.1.0",
        lifespan=lifespan,
        docs_url="/docs",
        redoc_url="/redoc",
    )
    
    # CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],  # Configure appropriately for production
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    # Include API routes
    app.include_router(api_router)
    
    # WebSocket endpoint
    @app.websocket("/ws")
    async def websocket_endpoint(websocket: WebSocket):
        """WebSocket endpoint for real-time updates."""
        await manager.connect(websocket)
        try:
            while True:
                data = await websocket.receive_text()
                try:
                    message = json.loads(data)
                    
                    # Handle subscription requests
                    if message.get("action") == "subscribe":
                        if "task_id" in message:
                            manager.subscribe_task(websocket, message["task_id"])
                        if "network_id" in message:
                            manager.subscribe_network(websocket, message["network_id"])
                        
                        await websocket.send_text(json.dumps({
                            "type": "subscribed",
                            "data": message
                        }))
                    
                except json.JSONDecodeError:
                    await websocket.send_text(json.dumps({
                        "type": "error",
                        "message": "Invalid JSON"
                    }))
                    
        except WebSocketDisconnect:
            manager.disconnect(websocket)
    
    # Health check
    @app.get("/health")
    async def health_check():
        """Health check endpoint."""
        return {"status": "healthy", "version": "0.1.0"}
    
    return app


# Default app instance
app = create_app()


