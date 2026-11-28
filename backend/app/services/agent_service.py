from collections import deque
from datetime import datetime, timezone
from threading import Lock
from typing import Any, Deque, Dict, List, Optional
from app.services.event_bus import event_bus


VALID_ROBOT_STATES = {"idle", "scanning", "analysing", "vulnerability_found", "completed"}


class AgentStateManager:
    """Maintains live AI agent state, stage timeline, and logs synchronized with active scans."""

    def __init__(self) -> None:
        self._lock = Lock()
        self._state: str = "idle"
        self._current_task: str = "Standby — Ready for authorized security analysis"
        self._current_stage: str = "Idle"
        self._progress: int = 0
        self._active_scan_id: Optional[str] = None
        self._logs: Deque[Dict[str, Any]] = deque(maxlen=150)
        self._timeline: Deque[Dict[str, Any]] = deque(maxlen=40)
        self.add_log("info", "BugHunter AI Security Agent initialized and standing by.")

    def _now(self) -> str:
        return datetime.now(timezone.utc).isoformat()

    def add_log(self, level: str, message: str, stage: Optional[str] = None) -> Dict[str, Any]:
        entry = {
            "timestamp": self._now(),
            "level": level,
            "stage": stage or self._current_stage,
            "message": message,
        }
        with self._lock:
            self._logs.append(entry)
        event_bus.publish_sync("agent_log", entry)
        return entry

    def set_state(
        self,
        state: str,
        *,
        task: Optional[str] = None,
        stage: Optional[str] = None,
        progress: Optional[int] = None,
        scan_id: Optional[str] = None,
        record_timeline: bool = True,
    ) -> Dict[str, Any]:
        safe_state = state if state in VALID_ROBOT_STATES else "idle"
        with self._lock:
            self._state = safe_state
            if task is not None:
                self._current_task = task
            if stage is not None:
                self._current_stage = stage
            if progress is not None:
                self._progress = max(0, min(100, progress))
            if scan_id is not None:
                self._active_scan_id = scan_id
            elif safe_state == "idle":
                self._active_scan_id = None

            if record_timeline and stage:
                self._timeline.append(
                    {
                        "timestamp": self._now(),
                        "state": safe_state,
                        "stage": self._current_stage,
                        "task": self._current_task,
                        "progress": self._progress,
                    }
                )
            snapshot = self._snapshot_locked()

        event_bus.publish_sync("agent_status", snapshot)
        return snapshot

    def _snapshot_locked(self) -> Dict[str, Any]:
        return {
            "state": self._state,
            "current_task": self._current_task,
            "current_stage": self._current_stage,
            "progress": self._progress,
            "active_scan_id": self._active_scan_id,
            "logs": list(self._logs)[-50:],
            "timeline": list(self._timeline)[-20:],
        }

    def get_status(self) -> Dict[str, Any]:
        with self._lock:
            return self._snapshot_locked()


agent_manager = AgentStateManager()
