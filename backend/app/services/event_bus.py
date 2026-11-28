import asyncio
import json
from typing import Any, Dict, List, Set
from fastapi import WebSocket


class EventBus:
    """Broadcasts live scan, finding, and AI agent events over WebSockets and SSE."""

    def __init__(self) -> None:
        self._websockets: Set[WebSocket] = set()
        self._sse_queues: Set[asyncio.Queue] = set()
        self._loop: asyncio.AbstractEventLoop | None = None

    def bind_loop(self, loop: asyncio.AbstractEventLoop) -> None:
        self._loop = loop

    async def connect_ws(self, websocket: WebSocket) -> None:
        await websocket.accept()
        self._websockets.add(websocket)

    def disconnect_ws(self, websocket: WebSocket) -> None:
        self._websockets.discard(websocket)

    def subscribe_sse(self) -> asyncio.Queue:
        q: asyncio.Queue = asyncio.Queue(maxsize=100)
        self._sse_queues.add(q)
        return q

    def unsubscribe_sse(self, q: asyncio.Queue) -> None:
        self._sse_queues.discard(q)

    async def publish(self, event_type: str, payload: Dict[str, Any]) -> None:
        message = {"type": event_type, "data": payload}
        text = json.dumps(message, default=str)

        dead_ws: List[WebSocket] = []
        for ws in list(self._websockets):
            try:
                await ws.send_text(text)
            except Exception:
                dead_ws.append(ws)
        for ws in dead_ws:
            self._websockets.discard(ws)

        for q in list(self._sse_queues):
            try:
                if q.full():
                    q.get_nowait()
                q.put_nowait(message)
            except Exception:
                pass

    def publish_sync(self, event_type: str, payload: Dict[str, Any]) -> None:
        if self._loop and self._loop.is_running():
            asyncio.run_coroutine_threadsafe(self.publish(event_type, payload), self._loop)


event_bus = EventBus()
