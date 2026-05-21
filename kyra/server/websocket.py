"""WebSocket manager for real-time updates."""

import asyncio
import json
from typing import Dict, List, Set
from dataclasses import dataclass, field

from fastapi import WebSocket, WebSocketDisconnect


@dataclass
class ConnectionManager:
    """Manages WebSocket connections for real-time updates."""
    
    # All active connections
    active_connections: Set[WebSocket] = field(default_factory=set)
    
    # Connections subscribed to specific tasks
    task_subscriptions: Dict[str, Set[WebSocket]] = field(default_factory=dict)
    
    # Connections subscribed to specific networks
    network_subscriptions: Dict[str, Set[WebSocket]] = field(default_factory=dict)
    
    async def connect(self, websocket: WebSocket):
        """Accept a new WebSocket connection."""
        await websocket.accept()
        self.active_connections.add(websocket)
    
    def disconnect(self, websocket: WebSocket):
        """Remove a WebSocket connection."""
        self.active_connections.discard(websocket)
        
        # Remove from all subscriptions
        for subs in self.task_subscriptions.values():
            subs.discard(websocket)
        for subs in self.network_subscriptions.values():
            subs.discard(websocket)
    
    def subscribe_task(self, websocket: WebSocket, task_id: str):
        """Subscribe to updates for a specific task."""
        if task_id not in self.task_subscriptions:
            self.task_subscriptions[task_id] = set()
        self.task_subscriptions[task_id].add(websocket)
    
    def subscribe_network(self, websocket: WebSocket, network_id: str):
        """Subscribe to updates for a specific network."""
        if network_id not in self.network_subscriptions:
            self.network_subscriptions[network_id] = set()
        self.network_subscriptions[network_id].add(websocket)
    
    async def broadcast(self, message: dict):
        """Broadcast message to all connected clients."""
        if not self.active_connections:
            return
        
        message_json = json.dumps(message)
        disconnected = set()
        
        for connection in self.active_connections:
            try:
                await connection.send_text(message_json)
            except Exception:
                disconnected.add(connection)
        
        # Clean up disconnected
        for conn in disconnected:
            self.disconnect(conn)
    
    async def send_task_update(self, task_id: str, data: dict):
        """Send update to clients subscribed to a task."""
        message = {
            "type": "task_update",
            "task_id": task_id,
            "data": data
        }
        
        # Send to task subscribers
        subscribers = self.task_subscriptions.get(task_id, set())
        disconnected = set()
        
        message_json = json.dumps(message)
        for connection in subscribers:
            try:
                await connection.send_text(message_json)
            except Exception:
                disconnected.add(connection)
        
        # Also broadcast to all for dashboard updates
        await self.broadcast(message)
        
        # Clean up
        for conn in disconnected:
            self.disconnect(conn)
    
    async def send_network_update(self, network_id: str, data: dict):
        """Send update to clients subscribed to an network."""
        message = {
            "type": "network_update",
            "network_id": network_id,
            "data": data
        }
        
        subscribers = self.network_subscriptions.get(network_id, set())
        disconnected = set()
        
        message_json = json.dumps(message)
        for connection in subscribers:
            try:
                await connection.send_text(message_json)
            except Exception:
                disconnected.add(connection)
        
        # Also broadcast
        await self.broadcast(message)
        
        for conn in disconnected:
            self.disconnect(conn)


# Global connection manager
manager = ConnectionManager()

# Alias for convenience
connection_manager = manager


def get_connection_manager() -> ConnectionManager:
    """Get the global connection manager."""
    return manager

