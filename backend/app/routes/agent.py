import asyncio
import json
from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.finding import Finding
from app.models.scan import Scan
from app.services.agent_service import agent_manager
from app.services.event_bus import event_bus

router = APIRouter(tags=["agent"])


@router.get("/api/agent/status")
def get_agent_status(db: Session = Depends(get_db)):
    status = agent_manager.get_status()
    status["stats"] = {
        "total_scans": db.query(Scan).count(),
        "total_findings": db.query(Finding).count(),
        "open_critical": db.query(Finding).filter(Finding.severity == "Critical", Finding.status == "open").count(),
    }
    return status


@router.get("/api/agent/stream")
async def stream_agent_events():
    queue = event_bus.subscribe_sse()

    async def event_generator():
        try:
            initial = {"type": "agent_status", "data": agent_manager.get_status()}
            yield f"data: {json.dumps(initial)}\n\n"
            while True:
                try:
                    msg = await asyncio.wait_for(queue.get(), timeout=15.0)
                    yield f"data: {json.dumps(msg, default=str)}\n\n"
                except asyncio.TimeoutError:
                    yield ": keep-alive\n\n"
        finally:
            event_bus.unsubscribe_sse(queue)

    return StreamingResponse(event_generator(), media_type="text/event-stream")


@router.websocket("/ws/events")
async def websocket_events(websocket: WebSocket):
    await event_bus.connect_ws(websocket)
    try:
        await websocket.send_text(json.dumps({"type": "agent_status", "data": agent_manager.get_status()}))
        while True:
            # Keep connection open; ignore client pings
            await websocket.receive_text()
    except WebSocketDisconnect:
        event_bus.disconnect_ws(websocket)
    except Exception:
        event_bus.disconnect_ws(websocket)
