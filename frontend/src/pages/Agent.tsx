import React from "react";
import { motion } from "framer-motion";
import { Activity, Cpu, RefreshCw, Terminal } from "lucide-react";
import { GlassCard } from "../components/common/GlassCard";
import { PageHeader } from "../components/common/PageHeader";
import { useAgent } from "../store/agentContext";
import type { RobotState } from "../types";

const ROBOT_STATES: { state: RobotState; label: string }[] = [
  { state: "idle", label: "Idle" },
  { state: "scanning", label: "Scanning" },
  { state: "analysing", label: "Analysing" },
  { state: "vulnerability_found", label: "Vuln Found" },
  { state: "completed", label: "Completed" },
];

export const Agent: React.FC = () => {
  const { agentStatus, effectiveRobotState, previewRobotState, refreshAgent } = useAgent();

  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.25 }}
      className="page-shell page-shell--agent space-y-6"
    >
      <PageHeader
        accent="cyan"
        eyebrow="Autonomous operations / Live telemetry"
        title="AI Agent Control Room"
        subtitle="Real-time agent telemetry synchronized with the platform's static, API, and workflow engines."
        actions={
          <button
            onClick={refreshAgent}
            className="inline-flex items-center gap-2 rounded-xl border border-slate-300/80 bg-white/80 px-3.5 py-2.5 text-sm font-medium text-slate-700 transition hover:border-[#00E5FF]/40 hover:bg-white"
          >
            <RefreshCw className="h-3.5 w-3.5" />
            Sync Agent State
          </button>
        }
      />

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        {/* The shared 3D face is emphasized behind this live state panel. */}
        <GlassCard className="flex flex-col justify-between lg:col-span-6">
          <div className="flex items-center justify-between border-b border-white/10 pb-3">
            <div className="flex items-center gap-2 text-sm font-semibold">
              <Cpu className="h-4 w-4 text-[#00E5FF]" />
              Robot Control & State Telemetry
            </div>
            <span className="rounded-full border border-[#00E5FF]/35 bg-[#00E5FF]/10 px-2.5 py-0.5 text-xs font-semibold uppercase text-[#00E5FF]">
              {effectiveRobotState.replace("_", " ")}
            </span>
          </div>

          <div className="my-4 flex min-h-[170px] items-center justify-between gap-5 rounded-xl border border-white/10 bg-white/[0.03] px-5 py-4">
            <div>
              <div className="text-[11px] font-semibold uppercase tracking-[0.16em] text-[#8792A8]">
                Shared 3D sentinel
              </div>
              <div className="mt-2 text-lg font-semibold capitalize">{effectiveRobotState.replace("_", " ")}</div>
              <p className="mt-1 max-w-xs text-xs leading-relaxed text-[#8792A8]">
                Cursor-responsive optical tracking is active across the workspace.
              </p>
            </div>
            <div className="flex h-14 w-14 shrink-0 items-center justify-center rounded-full border border-[#00E5FF]/25 bg-[#00E5FF]/10">
              <Activity className="h-6 w-6 text-[#00E5FF]" />
            </div>
          </div>

          {/* Interactive State Preview Bar */}
          <div className="border-t border-white/10 pt-3">
            <div className="mb-2 flex items-center justify-between text-xs text-[#8792A8]">
              <span>Test Robot Expression (or follow live backend)</span>
              <button
                onClick={() => previewRobotState(null)}
                className="text-[#00E5FF] hover:underline"
              >
                Follow Live Backend
              </button>
            </div>
            <div className="flex flex-wrap gap-2">
              {ROBOT_STATES.map((item) => (
                <button
                  key={item.state}
                  onClick={() => previewRobotState(item.state)}
                  className={`rounded-lg border px-2.5 py-1 text-xs font-medium transition ${
                    effectiveRobotState === item.state
                      ? "border-[#00E5FF] bg-[#00E5FF]/15 text-[#00E5FF]"
                      : "border-white/10 bg-white/[0.02] text-[#8792A8] hover:text-[#F5F7FF]"
                  }`}
                >
                  {item.label}
                </button>
              ))}
            </div>
          </div>
        </GlassCard>

        {/* Agent Task, Stage, Progress & Stats */}
        <div className="space-y-6 lg:col-span-6">
          <GlassCard>
            <h2 className="mb-4 flex items-center gap-2 font-display text-lg font-semibold">
              <Activity className="h-4 w-4 text-[#8B5CF6]" />
              Current Analysis Stage
            </h2>
            <div className="space-y-4">
              <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                <div className="rounded-xl border border-white/10 bg-[#070910]/60 p-3.5">
                  <div className="text-[11px] uppercase tracking-wider text-[#8792A8]">Active Stage</div>
                  <div className="mt-1 font-medium text-[#00E5FF]">{agentStatus.current_stage}</div>
                </div>
                <div className="rounded-xl border border-white/10 bg-[#070910]/60 p-3.5">
                  <div className="text-[11px] uppercase tracking-wider text-[#8792A8]">Backend State</div>
                  <div className="mt-1 font-medium uppercase text-[#F5F7FF]">{agentStatus.state}</div>
                </div>
              </div>

              <div className="rounded-xl border border-white/10 bg-[#070910]/60 p-3.5">
                <div className="text-[11px] uppercase tracking-wider text-[#8792A8]">Current Task</div>
                <div className="mt-1 text-sm text-[#F5F7FF]">{agentStatus.current_task}</div>
              </div>

              <div>
                <div className="mb-1.5 flex justify-between text-xs">
                  <span className="text-[#8792A8]">Pipeline Progress</span>
                  <span className="font-mono text-[#00E5FF]">{agentStatus.progress}%</span>
                </div>
                <div className="h-2.5 w-full overflow-hidden rounded-full bg-white/10">
                  <div
                    className="h-full rounded-full bg-gradient-to-r from-[#00E5FF] via-[#2563EB] to-[#8B5CF6] transition-all duration-300"
                    style={{ width: `${agentStatus.progress}%` }}
                  />
                </div>
              </div>

              {agentStatus.stats && (
                <div className="grid grid-cols-3 gap-3 pt-1">
                  <div className="rounded-xl border border-white/10 bg-white/[0.02] p-3 text-center">
                    <div className="text-[11px] text-[#8792A8]">Total Scans</div>
                    <div className="mt-1 font-display text-xl font-bold">{agentStatus.stats.total_scans}</div>
                  </div>
                  <div className="rounded-xl border border-white/10 bg-white/[0.02] p-3 text-center">
                    <div className="text-[11px] text-[#8792A8]">Findings</div>
                    <div className="mt-1 font-display text-xl font-bold text-[#00E5FF]">
                      {agentStatus.stats.total_findings}
                    </div>
                  </div>
                  <div className="rounded-xl border border-white/10 bg-white/[0.02] p-3 text-center">
                    <div className="text-[11px] text-[#8792A8]">Open Critical</div>
                    <div className="mt-1 font-display text-xl font-bold text-red-400">
                      {agentStatus.stats.open_critical}
                    </div>
                  </div>
                </div>
              )}
            </div>
          </GlassCard>

          {/* Activity Timeline */}
          <GlassCard>
            <h2 className="mb-3 font-display text-lg font-semibold">Activity Timeline</h2>
            <div className="max-h-56 space-y-2.5 overflow-y-auto pr-1">
              {agentStatus.timeline.length ? (
                [...agentStatus.timeline].reverse().map((item, idx) => (
                  <div
                    key={idx}
                    className="flex items-start gap-3 rounded-lg border border-white/[0.06] bg-white/[0.02] px-3 py-2 text-xs"
                  >
                    <span className="mt-1 h-2 w-2 shrink-0 rounded-full bg-[#00E5FF]" />
                    <div className="min-w-0 flex-1">
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-semibold text-[#F5F7FF]">{item.stage}</span>
                        <span className="font-mono text-[10px] text-[#8792A8]">
                          {new Date(item.timestamp).toLocaleTimeString()}
                        </span>
                      </div>
                      <p className="mt-0.5 text-[#8792A8]">{item.task}</p>
                    </div>
                  </div>
                ))
              ) : (
                <p className="text-xs text-[#8792A8]">No timeline transitions yet. Run a scan to observe stages.</p>
              )}
            </div>
          </GlassCard>
        </div>
      </div>

      {/* Live Execution Logs */}
      <GlassCard>
        <h2 className="mb-3 flex items-center gap-2 font-display text-lg font-semibold">
          <Terminal className="h-4 w-4 text-[#00E5FF]" />
          Agent Execution Logs
        </h2>
        <div className="terminal-panel max-h-64 overflow-y-auto rounded-xl border border-white/10 bg-[#05070E] p-4 font-mono text-xs">
          {agentStatus.logs.length ? (
            agentStatus.logs.map((log, i) => (
              <div key={i} className="mb-1.5 flex gap-3 leading-relaxed">
                <span className="shrink-0 text-[#8792A8]">{new Date(log.timestamp).toLocaleTimeString()}</span>
                <span
                  className={`shrink-0 uppercase ${
                    log.level === "error"
                      ? "text-red-400"
                      : log.level === "warning"
                      ? "text-amber-300"
                      : log.level === "success"
                      ? "text-emerald-400"
                      : "text-[#00E5FF]"
                  }`}
                >
                  [{log.stage}]
                </span>
                <span className="text-[#F5F7FF]">{log.message}</span>
              </div>
            ))
          ) : (
            <div className="text-[#8792A8]">Waiting for agent logs...</div>
          )}
        </div>
      </GlassCard>
    </motion.div>
  );
};
