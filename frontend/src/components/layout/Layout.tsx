import React, { useEffect, useRef, useState } from "react";
import { NavLink, useLocation } from "react-router-dom";
import { AnimatePresence, motion } from "framer-motion";
import {
  Activity,
  Bot,
  ChevronLeft,
  ChevronRight,
  Code2,
  FileText,
  GitBranch,
  GlobeLock,
  LayoutDashboard,
  Menu,
  Settings,
  ShieldAlert,
  ShieldCheck,
  X,
} from "lucide-react";
import { useAgent } from "../../store/agentContext";
import { BugHunterRobot } from "../robot/BugHunterRobot";
import { RebuildTarget, useIntro } from "./IntroExperience";

const NAV_ITEMS = [
  { to: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { to: "/agent", label: "AI Agent", icon: Bot },
  { to: "/scanner", label: "Code Scanner", icon: Code2 },
  { to: "/api-security", label: "API Security Lab", icon: GlobeLock },
  { to: "/workflows", label: "Workflow Explorer", icon: GitBranch },
  { to: "/vulnerabilities", label: "Vulnerabilities", icon: ShieldAlert },
  { to: "/reports", label: "Reports", icon: FileText },
  { to: "/settings", label: "Settings", icon: Settings },
];

export const Layout: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [mobileOpen, setMobileOpen] = useState(false);
  const [collapsed, setCollapsed] = useState(false);
  const appRef = useRef<HTMLDivElement>(null);
  const { agentStatus, connected, effectiveRobotState } = useAgent();
  const { active: introActive, stage: introStage } = useIntro();
  const location = useLocation();

  const currentNav = NAV_ITEMS.find((n) => location.pathname.startsWith(n.to)) || NAV_ITEMS[0];
  const isAgentPage = location.pathname.startsWith("/agent");
  const isDashboardPage = location.pathname.startsWith("/dashboard") || location.pathname === "/";
  const reachedStage = (requiredStage: number) => !introActive || introStage >= requiredStage;

  useEffect(() => {
    if (!mobileOpen) return;
    const closeOnEscape = (event: KeyboardEvent) => {
      if (event.key === "Escape") setMobileOpen(false);
    };
    window.addEventListener("keydown", closeOnEscape);
    return () => window.removeEventListener("keydown", closeOnEscape);
  }, [mobileOpen]);

  useEffect(() => {
    setMobileOpen(false);
  }, [location.pathname]);

  useEffect(() => {
    const mobileViewport = window.matchMedia("(max-width: 1023px)").matches;
    setMobileOpen(introActive && mobileViewport && introStage >= 2 && introStage <= 10);
  }, [introActive, introStage]);

  useEffect(() => {
    const app = appRef.current;
    if (!app) return;
    if (introActive) {
      app.setAttribute("inert", "");
    } else {
      app.removeAttribute("inert");
    }
  }, [introActive]);

  const statusDot =
    effectiveRobotState === "vulnerability_found"
      ? "bg-red-400 shadow-[0_0_8px_#f87171]"
      : effectiveRobotState === "scanning"
      ? "bg-cyan-400 shadow-[0_0_8px_#00E5FF] animate-pulse"
      : effectiveRobotState === "analysing"
      ? "bg-violet-400 shadow-[0_0_8px_#8B5CF6] animate-pulse"
      : effectiveRobotState === "completed"
      ? "bg-emerald-400 shadow-[0_0_8px_#34d399]"
      : "bg-cyan-400/80";

  const renderSidebar = (isCompact: boolean) => (
    <div className="flex h-full flex-col justify-between p-3.5">
      <div>
        {/* Brand Header */}
        <div className={`mb-6 flex items-center ${isCompact ? "justify-center" : "justify-between px-1.5"}`}>
          <div className="flex items-center gap-3 overflow-hidden">
            <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl border border-[#00E5FF]/35 bg-gradient-to-br from-[#00E5FF]/20 via-[#2563EB]/15 to-[#8B5CF6]/20">
              <ShieldCheck className="h-4 w-4 text-[#00E5FF]" />
            </div>
            {!isCompact && (
              <div className="min-w-0">
                <div className="font-display text-base font-bold tracking-tight text-[#F5F7FF]">
                  Bug<span className="text-[#00E5FF]">Hunter</span>
                </div>
                <div className="whitespace-nowrap text-[9px] font-medium uppercase tracking-[0.13em] text-[#8792A8]">
                  AI SecOps Platform
                </div>
              </div>
            )}
          </div>
          {!isCompact && (
            <button
              onClick={() => setCollapsed(true)}
              title="Collapse sidebar"
              className="hidden rounded-lg border border-white/[0.08] p-1 text-[#8792A8] transition hover:border-white/20 hover:text-[#F5F7FF] lg:inline-flex"
            >
              <ChevronLeft className="h-4 w-4" />
            </button>
          )}
        </div>

        {isCompact && (
          <div className="mb-4 flex justify-center">
            <button
              onClick={() => setCollapsed(false)}
              title="Expand sidebar"
              className="rounded-lg border border-white/[0.08] p-1.5 text-[#8792A8] transition hover:border-white/20 hover:text-[#F5F7FF]"
            >
              <ChevronRight className="h-4 w-4" />
            </button>
          </div>
        )}

        {/* Navigation Links with Framer Motion shared active indicator */}
        <nav aria-label="Primary navigation" className="space-y-1">
          {NAV_ITEMS.map(({ to, label, icon: Icon }, index) => {
            const isActive = location.pathname.startsWith(to);
            return (
              <RebuildTarget
                key={to}
                stage={index + 3}
                className="nav-build-target"
              >
                <NavLink
                  to={to}
                  title={isCompact ? label : undefined}
                  aria-current={isActive ? "page" : undefined}
                  onClick={() => setMobileOpen(false)}
                  className={`group relative flex items-center ${
                    isCompact ? "justify-center px-2.5" : "gap-3 px-3"
                  } rounded-xl py-2.5 text-sm font-medium transition-colors ${
                    isActive ? "text-[#F5F7FF]" : "text-[#8792A8] hover:text-[#F5F7FF]"
                  }`}
                >
                  {isActive && (
                    <motion.span
                      layoutId="sidebarActivePill"
                      transition={{ type: "spring", stiffness: 380, damping: 32 }}
                      className="absolute inset-0 rounded-xl border border-[#00E5FF]/30 bg-gradient-to-r from-[#00E5FF]/14 via-[#2563EB]/10 to-transparent"
                    />
                  )}
                  {!isActive && (
                    <span className="absolute inset-0 rounded-xl border border-transparent transition group-hover:border-white/[0.06] group-hover:bg-white/[0.03]" />
                  )}
                  <Icon
                    className={`relative z-10 h-4 w-4 shrink-0 transition-transform duration-200 group-hover:scale-110 ${
                      isActive ? "text-[#00E5FF]" : ""
                    }`}
                  />
                  {!isCompact && <span className="relative z-10 truncate">{label}</span>}
                </NavLink>
              </RebuildTarget>
            );
          })}
        </nav>
      </div>

      {/* Agent Live Status Pill */}
      {isCompact ? (
        <div className="flex justify-center" title={`Agent: ${effectiveRobotState}`}>
          <div className="flex h-10 w-10 items-center justify-center rounded-xl border border-white/10 bg-white/[0.03]">
            <span className={`h-2.5 w-2.5 rounded-full ${statusDot}`} />
          </div>
        </div>
      ) : (
        <div className="glass-panel rounded-xl p-3 text-xs">
          <div className="mb-1.5 flex items-center justify-between gap-2">
            <span className="flex items-center gap-2 font-medium text-[#F5F7FF]">
              <span className={`h-2 w-2 rounded-full ${statusDot}`} />
              <span className="capitalize">{effectiveRobotState.replace("_", " ")}</span>
            </span>
            <span
              className={`rounded-full px-2 py-0.5 text-[10px] font-semibold ${
                connected ? "bg-emerald-500/15 text-emerald-300" : "bg-amber-500/15 text-amber-300"
              }`}
            >
              {connected ? "LIVE" : "SYNC"}
            </span>
          </div>
          <p className="line-clamp-2 text-[11px] leading-relaxed text-[#8792A8]">{agentStatus.current_task}</p>
          {agentStatus.progress > 0 && agentStatus.progress < 100 && (
            <div className="mt-2 h-1.5 w-full overflow-hidden rounded-full bg-white/10">
              <div
                className="h-full rounded-full bg-gradient-to-r from-[#00E5FF] to-[#8B5CF6] transition-all duration-300"
                style={{ width: `${agentStatus.progress}%` }}
              />
            </div>
          )}
        </div>
      )}
    </div>
  );

  return (
    <div
      ref={appRef}
      className={`cyber-bg relative min-h-screen text-[#F5F7FF] ${isAgentPage ? "agent-route" : ""}`}
      aria-hidden={introActive}
    >
      {/* Soft ambient depth */}
      <div className="pointer-events-none fixed inset-0 z-0 overflow-hidden">
        <div className="aurora-layer-cyan absolute inset-0" />
        <div className="aurora-layer-violet absolute inset-0" />
      </div>

      {/* Desktop Collapsible Sidebar */}
      <motion.aside
        initial={false}
        animate={{ opacity: reachedStage(2) ? 1 : 0, x: reachedStage(2) ? 0 : -8 }}
        transition={{ duration: 0.42, ease: [0.22, 1, 0.36, 1] }}
        data-swarm-id={2}
        data-building={introActive && introStage === 2 ? "true" : "false"}
        aria-hidden={introActive && !reachedStage(2)}
        className={`rebuild-item sidebar-shell fixed inset-y-0 left-0 z-30 hidden border-r border-white/[0.07] backdrop-blur-xl transition-all duration-300 lg:block ${
          collapsed ? "w-[76px]" : "w-64"
        }`}
      >
        {renderSidebar(collapsed)}
      </motion.aside>

      {/* Mobile Topbar */}
      <motion.header
        initial={false}
        animate={{ opacity: reachedStage(11) ? 1 : 0, y: reachedStage(11) ? 0 : -6 }}
        transition={{ duration: 0.4, ease: [0.22, 1, 0.36, 1] }}
        data-swarm-id={11}
        data-building={introActive && introStage === 11 ? "true" : "false"}
        aria-hidden={introActive && !reachedStage(11)}
        className="rebuild-item sticky top-0 z-30 flex items-center justify-between border-b border-white/[0.08] bg-[#070910]/90 px-4 py-3 backdrop-blur-xl lg:hidden"
      >
        <div className="flex items-center gap-2.5">
          <ShieldCheck className="h-5 w-5 text-[#00E5FF]" />
          <span className="font-display text-base font-bold">
            Bug<span className="text-[#00E5FF]">Hunter</span>
          </span>
        </div>
        <div className="flex items-center gap-3">
          <span className="flex items-center gap-1.5 rounded-full border border-white/10 bg-white/[0.03] px-2.5 py-1 text-[11px] text-[#8792A8]">
            <Activity className="h-3 w-3 text-[#00E5FF]" />
            <span className="capitalize">{effectiveRobotState.replace("_", " ")}</span>
          </span>
          <button
            onClick={() => setMobileOpen(!mobileOpen)}
            className="rounded-lg border border-white/10 p-1.5 text-[#F5F7FF]"
            aria-label="Toggle Menu"
            aria-expanded={mobileOpen}
            aria-controls="mobile-navigation"
          >
            {mobileOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
          </button>
        </div>
      </motion.header>

      {/* Mobile Drawer */}
      <AnimatePresence>
        {mobileOpen && (
          <div className="fixed inset-0 z-40 flex lg:hidden">
            <motion.aside
              id="mobile-navigation"
              aria-label="Mobile navigation"
              data-swarm-id={2}
              data-building={introActive && introStage === 2 ? "true" : "false"}
              initial={introActive ? false : { x: "-100%" }}
              animate={{ x: 0 }}
              exit={{ x: "-100%" }}
              transition={{ duration: introActive ? 0 : 0.22, ease: [0.22, 1, 0.36, 1] }}
              className="rebuild-item sidebar-shell relative z-10 w-64 border-r border-white/10 shadow-2xl backdrop-blur-xl"
            >
              {renderSidebar(false)}
            </motion.aside>
            <motion.button
              type="button"
              aria-label="Close navigation"
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              transition={{ duration: 0.18 }}
              className="absolute inset-0 bg-black/65 backdrop-blur-sm"
              onClick={() => setMobileOpen(false)}
            />
          </div>
        )}
      </AnimatePresence>

      {/* Main Content Shell */}
      <div
        className={`relative z-10 flex min-h-screen flex-col transition-all duration-300 ${
          collapsed ? "lg:pl-[76px]" : "lg:pl-64"
        }`}
      >
        {/* Subtle Desktop Utility Bar */}
        <motion.div
          initial={false}
          animate={{ opacity: reachedStage(11) ? 1 : 0, y: reachedStage(11) ? 0 : -6 }}
          transition={{ duration: 0.4, ease: [0.22, 1, 0.36, 1] }}
          data-swarm-id={11}
          data-building={introActive && introStage === 11 ? "true" : "false"}
          aria-hidden={introActive && !reachedStage(11)}
          className="utility-strip rebuild-item hidden items-center justify-between border-b px-8 py-3 backdrop-blur-md lg:flex"
        >
          <div className="flex items-center gap-2 text-xs text-[#8792A8]">
            <span className="font-medium text-[#F5F7FF]/70">BugHunter</span>
            <span>/</span>
            <span className="font-medium text-[#00E5FF]">{currentNav.label}</span>
          </div>
          <div className="flex items-center gap-3 text-xs">
            <span className="inline-flex items-center gap-2 rounded-full border border-white/[0.08] bg-white/[0.02] px-3 py-1 text-[#8792A8]">
              <span className={`h-1.5 w-1.5 rounded-full ${statusDot}`} />
              <span>Agent:</span>
              <span className="font-medium capitalize text-[#F5F7FF]">
                {effectiveRobotState.replace("_", " ")}
              </span>
            </span>
            <span
              className={`rounded-full border px-2.5 py-1 text-[11px] font-medium ${
                connected
                  ? "border-emerald-500/25 bg-emerald-500/10 text-emerald-300"
                  : "border-amber-500/25 bg-amber-500/10 text-amber-300"
              }`}
            >
              {connected ? "WebSocket Live" : "Reconnecting"}
            </span>
          </div>
        </motion.div>

        {!isDashboardPage && (
          <motion.section
            initial={false}
            animate={{ opacity: reachedStage(12) ? 1 : 0, y: reachedStage(12) ? 0 : 10 }}
            transition={{ duration: 0.42, ease: [0.22, 1, 0.36, 1] }}
            data-swarm-id={12}
            data-building={introActive && introStage === 12 ? "true" : "false"}
            aria-hidden={introActive && !reachedStage(12)}
            className="rebuild-item mx-auto w-full max-w-[1440px] px-4 pt-5 sm:px-6 lg:px-8"
          >
            <div className="spotlight-grid grid grid-cols-1 gap-4 lg:grid-cols-12">
              <div className="spotlight-copy glass-panel flex min-h-[220px] flex-col justify-between rounded-2xl p-5 sm:p-6 lg:col-span-7">
                <div>
                  <div className="mb-3 inline-flex items-center gap-2 rounded-full border border-[#00E5FF]/25 bg-[#00E5FF]/10 px-3 py-1 text-[11px] font-semibold uppercase tracking-[0.14em] text-[#00E5FF]">
                    <span className={`h-2 w-2 rounded-full ${statusDot}`} />
                    Autonomous Security Agent
                  </div>
                  <h2 className="font-display text-2xl font-bold tracking-tight text-[#F5F7FF] sm:text-3xl">
                    BugHunter Sentinel
                  </h2>
                  <p className="mt-2 max-w-2xl text-sm leading-relaxed text-[#8792A8]">
                    {agentStatus.current_task}
                  </p>
                </div>
                <div className="mt-5">
                  <div className="mb-2 flex items-center justify-between text-xs text-[#8792A8]">
                    <span>{agentStatus.current_stage}</span>
                    <span className="font-mono">{agentStatus.progress}%</span>
                  </div>
                  <div className="h-1.5 overflow-hidden rounded-full bg-slate-200/80">
                    <div
                      className="h-full rounded-full bg-gradient-to-r from-[#00E5FF] to-[#2563EB] transition-all duration-300"
                      style={{ width: `${agentStatus.progress}%` }}
                    />
                  </div>
                </div>
              </div>
              <RebuildTarget stage={13} className="spotlight-robot relative min-h-[220px] overflow-hidden rounded-2xl border border-white/70 lg:col-span-5">
                {(!introActive || reachedStage(13)) && (
                  <motion.div
                    initial={{ opacity: 0, scale: 0.84, y: 12 }}
                    animate={{ opacity: 1, scale: 1, y: 0 }}
                    transition={{ duration: 0.8, ease: [0.22, 1, 0.36, 1] }}
                    className="relative z-10"
                  >
                    <BugHunterRobot
                      state={effectiveRobotState}
                      height={260}
                      trackingEnabled={!introActive || reachedStage(13)}
                      interactiveHint={false}
                    />
                  </motion.div>
                )}
              </RebuildTarget>
            </div>
          </motion.section>
        )}

        <motion.main
          initial={false}
          animate={{ opacity: isDashboardPage || reachedStage(12) ? 1 : 0 }}
          transition={{ duration: 0.42, ease: [0.22, 1, 0.36, 1] }}
          aria-hidden={introActive && !isDashboardPage && !reachedStage(12)}
          className="mx-auto w-full max-w-[1440px] flex-1 px-4 py-6 sm:px-6 lg:px-8"
        >
          {children}
        </motion.main>
      </div>
    </div>
  );
};
