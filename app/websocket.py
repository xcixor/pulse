"""WebSocket support for real-time alarm notifications."""
from __future__ import annotations

from typing import Set
from fastapi import WebSocket, WebSocketDisconnect
import json
import logging

logger = logging.getLogger(__name__)


class ConnectionManager:
    """Manages WebSocket connections for real-time alerts."""

    def __init__(self):
        self.active_connections: Set[WebSocket] = set()

    async def connect(self, websocket: WebSocket):
        """Accept and store a new WebSocket connection."""
        await websocket.accept()
        self.active_connections.add(websocket)
        logger.info(f"WebSocket client connected. Total connections: {len(self.active_connections)}")

    def disconnect(self, websocket: WebSocket):
        """Remove a WebSocket connection."""
        self.active_connections.discard(websocket)
        logger.info(f"WebSocket client disconnected. Total connections: {len(self.active_connections)}")

    async def send_personal_message(self, message: dict, websocket: WebSocket):
        """Send a message to a specific WebSocket."""
        try:
            await websocket.send_text(json.dumps(message))
        except Exception as e:
            logger.error(f"Error sending personal message: {e}")
            self.disconnect(websocket)

    async def broadcast(self, message: dict):
        """Broadcast a message to all connected WebSockets."""
        disconnected = set()
        for connection in self.active_connections:
            try:
                await connection.send_text(json.dumps(message))
            except Exception as e:
                logger.error(f"Error broadcasting to client: {e}")
                disconnected.add(connection)

        # Clean up disconnected clients
        for conn in disconnected:
            self.disconnect(conn)


# Global connection manager instance
manager = ConnectionManager()


async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint for real-time alerts.

    Clients connect to /ws/alerts and receive JSON messages when alarms are triggered.
    Message format:
    {
        "type": "alarm",
        "alarm_id": "...",
        "post_id": "...",
        "severity": "high",
        "message": "...",
        "triggered_at": "2025-01-01T00:00:00Z"
    }
    """
    await manager.connect(websocket)

    try:
        # Send initial connection success message
        await manager.send_personal_message({
            "type": "connection",
            "status": "connected",
            "message": "Successfully connected to Period Pulse alerts"
        }, websocket)

        # Keep connection alive and listen for any client messages
        while True:
            # Wait for any message from client (could be ping/pong)
            data = await websocket.receive_text()

            # Echo back for ping/pong or ignore
            try:
                msg = json.loads(data)
                if msg.get("type") == "ping":
                    await manager.send_personal_message({"type": "pong"}, websocket)
            except json.JSONDecodeError:
                pass

    except WebSocketDisconnect:
        manager.disconnect(websocket)
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        manager.disconnect(websocket)


async def broadcast_alarm(alarm_data: dict):
    """Broadcast an alarm to all connected WebSocket clients.

    Args:
        alarm_data: Dictionary containing alarm information
    """
    message = {
        "type": "alarm",
        **alarm_data
    }
    await manager.broadcast(message)
