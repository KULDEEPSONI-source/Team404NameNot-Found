import { API_BASE_URL } from "./api";

export type LiveEventMessage = {
  type: "agent_status" | "agent_log" | "scan_progress";
  data: Record<string, unknown>;
};

export function connectLiveEventStream(
  onMessage: (msg: LiveEventMessage) => void,
  onStatusChange?: (connected: boolean) => void
): () => void {
  const wsAddress = new URL(API_BASE_URL);
  if (wsAddress.protocol !== "http:" && wsAddress.protocol !== "https:") {
    throw new Error("VITE_API_URL must use HTTP or HTTPS.");
  }
  wsAddress.protocol = wsAddress.protocol === "https:" ? "wss:" : "ws:";
  wsAddress.pathname = "/ws/events";
  wsAddress.search = "";
  wsAddress.hash = "";
  const wsUrl = wsAddress.toString();

  let ws: WebSocket | null = null;
  let closed = false;
  let reconnectTimer: number | null = null;
  let stableConnectionTimer: number | null = null;
  let reconnectAttempts = 0;
  const maxReconnectAttempts = 5;

  const scheduleReconnect = () => {
    if (closed || reconnectTimer !== null || reconnectAttempts >= maxReconnectAttempts) return;
    const delay = Math.min(2500 * 2 ** reconnectAttempts, 30000);
    reconnectAttempts += 1;
    reconnectTimer = window.setTimeout(() => {
      reconnectTimer = null;
      connect();
    }, delay);
  };

  const connect = () => {
    if (closed) return;
    try {
      ws = new WebSocket(wsUrl);
      ws.onopen = () => {
        onStatusChange?.(true);
        stableConnectionTimer = window.setTimeout(() => {
          reconnectAttempts = 0;
          stableConnectionTimer = null;
        }, 30000);
      };
      ws.onmessage = (evt) => {
        try {
          const parsed = JSON.parse(evt.data) as LiveEventMessage;
          onMessage(parsed);
        } catch {
          // ignore malformed frames
        }
      };
      ws.onclose = () => {
        onStatusChange?.(false);
        if (stableConnectionTimer !== null) {
          window.clearTimeout(stableConnectionTimer);
          stableConnectionTimer = null;
        }
        scheduleReconnect();
      };
      ws.onerror = () => {
        ws?.close();
      };
    } catch {
      onStatusChange?.(false);
      scheduleReconnect();
    }
  };

  connect();

  return () => {
    closed = true;
    if (reconnectTimer !== null) window.clearTimeout(reconnectTimer);
    if (stableConnectionTimer !== null) window.clearTimeout(stableConnectionTimer);
    ws?.close();
  };
}
