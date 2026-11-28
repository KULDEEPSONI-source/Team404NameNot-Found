import React, { createContext, useContext, useEffect, useState } from "react";
import { api } from "../services/api";
import { connectLiveEventStream } from "../services/websocket";
import type { AgentLogEntry, AgentStatus, RobotState } from "../types";

interface AgentContextValue {
  agentStatus: AgentStatus;
  connected: boolean;
  lastScanEvent: Record<string, unknown> | null;
  refreshAgent: () => Promise<void>;
  previewRobotState: (state: RobotState | null) => void;
  effectiveRobotState: RobotState;
}

const DEFAULT_STATUS: AgentStatus = {
  state: "idle",
  current_task: "Standby — Ready for authorized security analysis",
  current_stage: "Idle",
  progress: 0,
  active_scan_id: null,
  logs: [],
  timeline: [],
};

const AgentContext = createContext<AgentContextValue | null>(null);

export const AgentProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [agentStatus, setAgentStatus] = useState<AgentStatus>(DEFAULT_STATUS);
  const [connected, setConnected] = useState(false);
  const [lastScanEvent, setLastScanEvent] = useState<Record<string, unknown> | null>(null);
  const [overrideState, setOverrideState] = useState<RobotState | null>(null);

  const refreshAgent = async () => {
    try {
      const data = await api.getAgentStatus();
      setAgentStatus(data);
    } catch {
      // backend may still be starting
    }
  };

  useEffect(() => {
    refreshAgent();
    const disconnect = connectLiveEventStream(
      (msg) => {
        if (msg.type === "agent_status") {
          setAgentStatus((prev) => ({ ...prev, ...(msg.data as unknown as AgentStatus) }));
        } else if (msg.type === "agent_log") {
          const log = msg.data as unknown as AgentLogEntry;
          setAgentStatus((prev) => ({
            ...prev,
            logs: [...prev.logs.slice(-49), log],
          }));
        } else if (msg.type === "scan_progress") {
          setLastScanEvent(msg.data);
        }
      },
      (isConnected) => setConnected(isConnected)
    );
    return disconnect;
  }, []);

  const effectiveRobotState = overrideState ?? agentStatus.state;

  return (
    <AgentContext.Provider
      value={{
        agentStatus,
        connected,
        lastScanEvent,
        refreshAgent,
        previewRobotState: setOverrideState,
        effectiveRobotState,
      }}
    >
      {children}
    </AgentContext.Provider>
  );
};

export function useAgent() {
  const ctx = useContext(AgentContext);
  if (!ctx) throw new Error("useAgent must be used inside AgentProvider");
  return ctx;
}
