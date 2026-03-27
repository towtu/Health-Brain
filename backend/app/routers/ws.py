import asyncio
import json
import logging

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import async_session
from app.models import Service, MetricSnapshot
from app.services.graph_service import build_graph

logger = logging.getLogger(__name__)
router = APIRouter(tags=["websocket"])

# Active WebSocket connections
_graph_clients: list[WebSocket] = []
_service_clients: dict[str, list[WebSocket]] = {}


async def broadcast_graph_update(data: dict):
    """Broadcast a graph update to all connected clients."""
    message = json.dumps({"type": "node_update", "data": data})
    disconnected = []
    for ws in _graph_clients:
        try:
            await ws.send_text(message)
        except Exception:
            disconnected.append(ws)
    for ws in disconnected:
        _graph_clients.remove(ws)


async def broadcast_alert(data: dict):
    """Broadcast new alert to all graph clients."""
    message = json.dumps({"type": "alert_new", "data": data})
    disconnected = []
    for ws in _graph_clients:
        try:
            await ws.send_text(message)
        except Exception:
            disconnected.append(ws)
    for ws in disconnected:
        _graph_clients.remove(ws)


@router.websocket("/ws/graph")
async def websocket_graph(websocket: WebSocket):
    await websocket.accept()
    _graph_clients.append(websocket)
    logger.info(f"Graph WebSocket connected. Total clients: {len(_graph_clients)}")

    try:
        # Send initial graph data
        async with async_session() as db:
            graph = await build_graph(db)
            await websocket.send_text(json.dumps({
                "type": "full_graph",
                "data": graph.model_dump(),
            }))

        # Keep connection alive and stream updates
        while True:
            try:
                msg = await asyncio.wait_for(websocket.receive_text(), timeout=15)
                # Handle client messages (e.g., subscribe filters)
                data = json.loads(msg)
                if data.get("type") == "ping":
                    await websocket.send_text(json.dumps({"type": "pong"}))
            except asyncio.TimeoutError:
                # Send periodic graph update
                async with async_session() as db:
                    graph = await build_graph(db)
                    await websocket.send_text(json.dumps({
                        "type": "full_graph",
                        "data": graph.model_dump(),
                    }))
    except WebSocketDisconnect:
        pass
    finally:
        if websocket in _graph_clients:
            _graph_clients.remove(websocket)
        logger.info(f"Graph WebSocket disconnected. Total clients: {len(_graph_clients)}")


@router.websocket("/ws/service/{service_id}")
async def websocket_service(websocket: WebSocket, service_id: str):
    await websocket.accept()
    if service_id not in _service_clients:
        _service_clients[service_id] = []
    _service_clients[service_id].append(websocket)

    try:
        while True:
            try:
                await asyncio.wait_for(websocket.receive_text(), timeout=15)
            except asyncio.TimeoutError:
                # Send latest metric for this service
                async with async_session() as db:
                    latest = await db.execute(
                        select(MetricSnapshot)
                        .where(MetricSnapshot.service_id == service_id)
                        .order_by(MetricSnapshot.timestamp.desc())
                        .limit(1)
                    )
                    snapshot = latest.scalar_one_or_none()
                    if snapshot:
                        await websocket.send_text(json.dumps({
                            "type": "metric_update",
                            "data": {
                                "timestamp": snapshot.timestamp.isoformat(),
                                "metrics": snapshot.metrics,
                                "anomaly_score": snapshot.anomaly_score,
                                "anomaly_details": snapshot.anomaly_details,
                            },
                        }))
    except WebSocketDisconnect:
        pass
    finally:
        if service_id in _service_clients and websocket in _service_clients[service_id]:
            _service_clients[service_id].remove(websocket)
