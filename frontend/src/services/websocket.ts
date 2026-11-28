export type LiveEventMessage = {
  type: "agent_status" | "agent_log" | "scan_progress";
  data: Record<string, unknown>;
};

export function connectLiveEventStream(
  onMessage: (msg: LiveEventMessage) => void,
  onStatusChange?: (connected: boolean) => void
): () => void {
  const apiBase = import.meta.env.VITE_API_BASE_URL as string | undefined;
  const wsUrl = apiBase
    ? `${apiBase.replace(/^http/, "ws")}/ws/events`
    : `${window.location.protocol === "https:" ? "wss" : "ws"}://${window.location.host}/ws/events`;

  let ws: WebSocket | null = null;
  let closed = false;
  let reconnectTimer: number | null = null;

  const connect = () => {
    if (closed) return;
    try {
      ws = new WebSocket(wsUrl);
      ws.onopen = () => onStatusChange?.(true);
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
        if (!closed) {
          reconnectTimer = window.setTimeout(connect, 2500);
        }
      };
      ws.onerror = () => {
        ws?.close();
      };
    } catch {
      onStatusChange?.(false);
      if (!closed) {
        reconnectTimer = window.setTimeout(connect, 3000);
      }
    }
  };

  connect();

  return () => {
    closed = true;
    if (reconnectTimer) window.clearTimeout(reconnectTimer);
    ws?.close();
  };
}
