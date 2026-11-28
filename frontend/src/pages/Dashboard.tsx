import React, { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { motion } from "framer-motion";
import {
  AlertTriangle,
  ArrowRight,
  CheckCircle2,
  Play,
  Radar,
  Shield,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import { api, getApiErrorMessage } from "../services/api";
import { useAgent } from "../store/agentContext";
import type { DashboardStats } from "../types";
import { GlassCard } from "../components/common/GlassCard";
import { SkeletonBlock } from "../components/common/LoadingState";
import { SeverityBadge } from "../components/common/SeverityBadge";
import { ScanActivityChart, VulnerabilityDistributionChart } from "../components/charts/SecurityCharts";
import { RebuildTarget, useIntro } from "../components/layout/IntroExperience";
import { BugHunterRobot } from "../components/robot/BugHunterRobot";

export const Dashboard: React.FC = () => {
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);
  const [launchingDemo, setLaunchingDemo] = useState(false);
  const { effectiveRobotState, agentStatus, lastScanEvent } = useAgent();
  const { active: introActive, stage: introStage } = useIntro();
  const navigate = useNavigate();

  const loadStats = async () => {
    setLoadError(null);
    setLoading(true);
    try {
      const data = await api.getDashboardStats();
      setStats(data);
    } catch {
      setLoadError("Dashboard data could not be loaded. Check your connection and try again.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadStats();
  }, [lastScanEvent]);

  const handleDemoScan = async () => {
    setActionError(null);
    setLaunchingDemo(true);
    try {
      const scan = await api.startScan({
        scan_type: "demo",
        target: "demo",
        authorized: true,
        enable_semgrep: true,
        enable_bandit: true,
        enable_ai: true,
      });
      navigate(`/scanner?scanId=${scan.id}`);
    } catch (err: unknown) {
      setActionError(getApiErrorMessage(err, "Could not start the demo scan."));
    } finally {
      setLaunchingDemo(false);
    }
  };

  const kpis = [
    {
      label: "Total Scans",
      value: stats?.total_scans ?? "—",
      icon: Radar,
      accent: "text-[#00E5FF]",
    },
    {
      label: "Vulnerabilities Found",
      value: stats?.vulnerabilities_discovered ?? "—",
      icon: Shield,
      accent: "text-[#8B5CF6]",
    },
    {
      label: "Open Critical",
      value: stats?.critical_findings ?? "—",
      icon: AlertTriangle,
      accent: "text-red-400",
    },
    {
      label: "Resolved Findings",
      value: stats?.resolved_findings ?? "—",
      icon: CheckCircle2,
      accent: "text-emerald-400",
    },
    {
      label: "Security Score",
      value: stats ? `${stats.security_score}%` : "—",
      icon: ShieldCheck,
      accent: "text-[#00E5FF]",
    },
  ];

  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.25 }}
      className="page-shell page-shell--dashboard space-y-6"
    >
      {/* Dashboard introduction */}
      <RebuildTarget stage={12} className="dashboard-hero-build">
        <section className="dashboard-hero">
          <div className="dashboard-hero-copy">
            <div>
              <div className="dashboard-kicker">
                <Sparkles className="h-3.5 w-3.5" />
                Defensive AI · Security operations
              </div>
              <h1 className="dashboard-hero-title">
                Your AI-powered security command center.
              </h1>
              <p className="dashboard-hero-description">
                Find weaknesses, understand exposure, and move from evidence to action—with local-first analysis and
                non-destructive testing.
              </p>
              <div className="dashboard-hero-actions">
                <button
                  onClick={handleDemoScan}
                  disabled={launchingDemo}
                  className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-[#00E5FF] to-[#2563EB] px-5 py-2.5 text-sm font-semibold text-[#070910] transition hover:brightness-110 disabled:opacity-60"
                >
                  <Play className="h-4 w-4 fill-current" />
                  {launchingDemo ? "Starting Demo Scan..." : "Run One-Click Demo Scan"}
                </button>
                <Link
                  to="/scanner"
                  className="inline-flex items-center gap-2 rounded-xl border border-slate-300/80 bg-white/80 px-4 py-2.5 text-sm font-medium text-slate-700 transition hover:border-[#00E5FF]/50 hover:bg-white"
                >
                  Scan a project
                  <ArrowRight className="h-4 w-4" />
                </Link>
              </div>
            </div>
            <div className="dashboard-hero-status">
              <span className="inline-flex min-w-0 items-center gap-2">
                <span className="status-pulse h-2 w-2 shrink-0 rounded-full bg-[#00E5FF]" />
                <span className="truncate">{agentStatus.current_task}</span>
              </span>
              <span className="shrink-0 font-mono">{agentStatus.progress}%</span>
            </div>
          </div>
          <div className="dashboard-robot-panel">
            <div className="dashboard-robot-meta">
              <span>BugHunter / Sentinel 01</span>
              <strong>{effectiveRobotState.replace("_", " ")}</strong>
            </div>
            <RebuildTarget stage={13} className="dashboard-robot-stage">
              {(!introActive || introStage >= 13) && (
                <BugHunterRobot
                  state={effectiveRobotState}
                  height={300}
                  trackingEnabled={!introActive || introStage >= 13}
                  interactiveHint={false}
                />
              )}
            </RebuildTarget>
          </div>
        </section>
      </RebuildTarget>

      {/* KPI Cards */}
      <div className="grid grid-cols-2 gap-4 md:grid-cols-3 xl:grid-cols-5">
        {kpis.map(({ label, value, icon: Icon, accent }, index) => (
          <RebuildTarget
            key={label}
            stage={14 + index}
            className="dashboard-kpi-build"
          >
            <GlassCard hover className="dashboard-kpi h-full p-4">
              <div className="flex items-center justify-between">
                <span className="dashboard-kpi-label">{label}</span>
                <Icon className={`h-4 w-4 ${accent}`} />
              </div>
              <div className="dashboard-kpi-value mt-3 min-h-8">
                {loading ? <SkeletonBlock className="mt-1 h-6 w-16" /> : value}
              </div>
            </GlassCard>
          </RebuildTarget>
        ))}
      </div>

      {(loadError || actionError) && (
        <div
          role="alert"
          className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-amber-400/20 bg-amber-500/[0.06] px-4 py-3 text-sm text-amber-100"
        >
          <span>{actionError || loadError}</span>
          {loadError && (
            <button
              type="button"
              onClick={loadStats}
              className="rounded-lg border border-amber-300/20 px-3 py-1.5 text-xs font-semibold text-amber-100 transition hover:bg-amber-300/10"
            >
              Retry
            </button>
          )}
        </div>
      )}

      {/* Charts */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        <RebuildTarget
          stage={19}
          className="dashboard-chart-build lg:col-span-5"
        >
          <GlassCard>
            <div className="mb-4 flex items-center justify-between">
              <div>
                <h2 className="font-display text-lg font-semibold">Vulnerability Distribution</h2>
                <p className="text-xs text-[#8792A8]">Findings grouped by severity across persisted scans</p>
              </div>
            </div>
            {loading ? (
              <SkeletonBlock className="h-64 w-full rounded-xl" />
            ) : (
              <VulnerabilityDistributionChart data={stats?.severity_distribution || []} />
            )}
          </GlassCard>
        </RebuildTarget>

        <RebuildTarget
          stage={20}
          className="dashboard-chart-build lg:col-span-7"
        >
          <GlassCard>
            <div className="mb-4 flex items-center justify-between">
              <div>
                <h2 className="font-display text-lg font-semibold">Scan Activity & Security Score</h2>
                <p className="text-xs text-[#8792A8]">Recent scan posture vs. findings count</p>
              </div>
            </div>
            {loading ? (
              <SkeletonBlock className="h-64 w-full rounded-xl" />
            ) : stats && stats.scan_activity.length > 0 ? (
              <ScanActivityChart data={stats.scan_activity} />
            ) : (
              <div className="flex h-64 items-center justify-center rounded-xl border border-dashed border-white/10 bg-white/[0.015] px-6 text-center text-sm text-[#8792A8]">
                No scan activity yet. Launch the Demo Scan above to inspect sample telemetry.
              </div>
            )}
          </GlassCard>
        </RebuildTarget>
      </div>

      {/* Recent Scans & Latest Findings */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        <RebuildTarget
          stage={21}
          className="dashboard-activity-build lg:col-span-7"
        >
          <GlassCard>
            <div className="mb-4 flex items-center justify-between">
              <h2 className="font-display text-lg font-semibold">Recent Scans</h2>
              <Link to="/reports" className="text-xs font-medium text-[#00E5FF] hover:underline">
                View Reports
              </Link>
            </div>
            <div className="space-y-2.5">
              {loading ? (
                Array.from({ length: 3 }).map((_, index) => (
                  <SkeletonBlock key={index} className="h-[58px] w-full rounded-xl" />
                ))
              ) : stats?.recent_scans.length ? (
                stats.recent_scans.map((s) => (
                  <div
                    key={s.id}
                    onClick={() => navigate(`/scanner?scanId=${s.id}`)}
                    className="flex cursor-pointer items-center justify-between rounded-xl border border-white/[0.06] bg-white/[0.02] px-3.5 py-3 transition hover:border-[#00E5FF]/35"
                  >
                    <div className="min-w-0 pr-3">
                      <div className="flex items-center gap-2">
                        <span className="truncate text-sm font-medium text-[#F5F7FF]">{s.target}</span>
                        {s.is_demo && (
                          <span className="rounded bg-[#8B5CF6]/20 px-1.5 py-0.5 text-[10px] font-semibold text-violet-300">
                            DEMO
                          </span>
                        )}
                      </div>
                      <div className="mt-0.5 text-xs text-[#8792A8]">
                        {s.scan_type.toUpperCase()} · {s.findings_count} finding(s) · {s.status}
                      </div>
                    </div>
                    <div className="text-right font-mono text-sm font-semibold text-[#00E5FF]">
                      {s.security_score}%
                    </div>
                  </div>
                ))
              ) : (
                <p className="py-6 text-center text-sm text-[#8792A8]">No scans recorded yet.</p>
              )}
            </div>
          </GlassCard>
        </RebuildTarget>

        <RebuildTarget
          stage={22}
          className="dashboard-activity-build lg:col-span-5"
        >
          <GlassCard>
            <div className="mb-4 flex items-center justify-between">
              <h2 className="font-display text-lg font-semibold">Latest Security Findings</h2>
              <Link to="/vulnerabilities" className="text-xs font-medium text-[#00E5FF] hover:underline">
                Open Vulnerability Center
              </Link>
            </div>
            <div className="space-y-2.5">
              {loading ? (
                Array.from({ length: 3 }).map((_, index) => (
                  <SkeletonBlock key={index} className="h-[58px] w-full rounded-xl" />
                ))
              ) : stats?.latest_findings.length ? (
                stats.latest_findings.map((f) => (
                  <div
                    key={f.id}
                    onClick={() => navigate("/vulnerabilities")}
                    className="flex cursor-pointer items-center justify-between gap-3 rounded-xl border border-white/[0.06] bg-white/[0.02] px-3.5 py-3 transition hover:border-[#00E5FF]/35"
                  >
                    <div className="min-w-0">
                      <div className="flex items-center gap-2">
                        <span className="font-mono text-xs font-semibold text-[#00E5FF]">{f.finding_code}</span>
                        <span className="truncate text-sm font-medium text-[#F5F7FF]">{f.title}</span>
                      </div>
                      <div className="mt-0.5 truncate text-xs text-[#8792A8]">
                        {f.file_or_endpoint} · {f.tool}
                      </div>
                    </div>
                    <SeverityBadge severity={f.severity} />
                  </div>
                ))
              ) : (
                <p className="py-6 text-center text-sm text-[#8792A8]">No findings recorded yet.</p>
              )}
            </div>
          </GlassCard>
        </RebuildTarget>
      </div>
    </motion.div>
  );
};
