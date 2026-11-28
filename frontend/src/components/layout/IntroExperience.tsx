import React, { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { MousePointer2, ShieldCheck } from "lucide-react";

interface IntroContextValue {
  active: boolean;
  stage: number;
  staticMode: boolean;
  playIntro: () => void;
  finishIntro: () => void;
}

interface BuildBounds {
  left: number;
  top: number;
  width: number;
  height: number;
}

interface Point {
  x: number;
  y: number;
}

interface SwarmAgent {
  label: string;
  color: string;
  start: Point;
  entry: Point;
}

const IntroContext = createContext<IntroContextValue | null>(null);
const FINAL_STAGE = 22;
const INTRO_FINISH_MS = 22000;
const INTRO_MILESTONES = [
  [0, 1],
  [1000, 2],
  [2000, 3],
  [3000, 4],
  [4000, 5],
  [5000, 6],
  [6000, 7],
  [7000, 8],
  [8000, 9],
  [9000, 10],
  [10000, 11],
  [11000, 12],
  [12000, 13],
  [13000, 14],
  [14000, 15],
  [15000, 16],
  [16000, 17],
  [17000, 18],
  [18000, 19],
  [19000, 20],
  [20000, 21],
  [21000, 22],
] as const;

const SWARM_AGENTS: SwarmAgent[] = [
  { label: "CORE-01", color: "#245BFF", start: { x: -0.02, y: 0.18 }, entry: { x: 0.15, y: 0.24 } },
  { label: "GRID-02", color: "#43DFFF", start: { x: 1.02, y: 0.16 }, entry: { x: 0.84, y: 0.22 } },
  { label: "TRACE-03", color: "#6F91FF", start: { x: 0.04, y: 1.03 }, entry: { x: 0.2, y: 0.76 } },
  { label: "FORM-04", color: "#43DFFF", start: { x: 0.96, y: 1.02 }, entry: { x: 0.8, y: 0.75 } },
  { label: "LINK-05", color: "#FFFFFF", start: { x: -0.03, y: 0.48 }, entry: { x: 0.34, y: 0.38 } },
  { label: "SYNC-06", color: "#43DFFF", start: { x: 1.03, y: 0.52 }, entry: { x: 0.66, y: 0.39 } },
  { label: "PIXEL-07", color: "#6F91FF", start: { x: 0.28, y: -0.04 }, entry: { x: 0.4, y: 0.24 } },
  { label: "BUILD-08", color: "#FFFFFF", start: { x: 0.72, y: 1.04 }, entry: { x: 0.6, y: 0.75 } },
  { label: "SCAN-09", color: "#43DFFF", start: { x: 0.5, y: -0.04 }, entry: { x: 0.5, y: 0.19 } },
  { label: "EDGE-10", color: "#245BFF", start: { x: 0.5, y: 1.04 }, entry: { x: 0.5, y: 0.8 } },
  { label: "NODE-11", color: "#FFFFFF", start: { x: -0.04, y: 0.82 }, entry: { x: 0.3, y: 0.59 } },
  { label: "FLOW-12", color: "#43DFFF", start: { x: 1.04, y: 0.8 }, entry: { x: 0.7, y: 0.6 } },
  { label: "MESH-13", color: "#6F91FF", start: { x: 0.18, y: 1.04 }, entry: { x: 0.38, y: 0.53 } },
  { label: "READY-14", color: "#FFFFFF", start: { x: 0.82, y: -0.04 }, entry: { x: 0.62, y: 0.52 } },
];

const OUTER_SLOTS: Point[] = [
  { x: -0.035, y: 0.08 },
  { x: 0.28, y: -0.04 },
  { x: 0.72, y: -0.04 },
  { x: 1.035, y: 0.08 },
  { x: 1.035, y: 0.92 },
  { x: 0.72, y: 1.04 },
  { x: 0.28, y: 1.04 },
  { x: -0.035, y: 0.92 },
];

const INNER_SLOTS: Point[] = [
  { x: 0.25, y: 0.28 },
  { x: 0.5, y: 0.24 },
  { x: 0.75, y: 0.28 },
  { x: 0.25, y: 0.68 },
  { x: 0.5, y: 0.72 },
  { x: 0.75, y: 0.68 },
];

function prefersReducedMotion() {
  return (
    typeof window !== "undefined" &&
    typeof window.matchMedia === "function" &&
    window.matchMedia("(prefers-reduced-motion: reduce)").matches
  );
}

function initialIntroState() {
  return !prefersReducedMotion();
}

function slotPosition(bounds: BuildBounds, slot: Point): Point {
  return {
    x: bounds.left + bounds.width * slot.x,
    y: bounds.top + bounds.height * slot.y,
  };
}

function getAgentRoute(
  index: number,
  stage: number,
  bounds: BuildBounds | null,
  viewport: { width: number; height: number }
) {
  const agent = SWARM_AGENTS[index];
  const toViewport = (point: Point) => ({ x: point.x * viewport.width, y: point.y * viewport.height });

  if (!bounds || stage < 2) {
    return [toViewport(agent.entry)];
  }

  if (index < OUTER_SLOTS.length) {
    return [0, 1, 2].map((step) => slotPosition(bounds, OUTER_SLOTS[(index + step) % OUTER_SLOTS.length]));
  }

  const slot = index - OUTER_SLOTS.length;
  return [0, 1, 2].map((step) => slotPosition(bounds, INNER_SLOTS[(slot + step) % INNER_SLOTS.length]));
}

export const RebuildTarget: React.FC<{
  stage: number;
  children: React.ReactNode;
  className?: string;
}> = ({ stage: buildStage, children, className = "" }) => {
  const { active, stage } = useIntro();
  const visible = !active || stage >= buildStage;
  const building = active && stage === buildStage;

  return (
    <motion.div
      data-swarm-id={buildStage}
      data-building={building ? "true" : "false"}
      data-built={visible ? "true" : "false"}
      aria-hidden={!visible}
      initial={false}
      animate={{
        opacity: visible ? 1 : 0,
        clipPath: visible ? "inset(0 0% 0 0)" : "inset(0 100% 0 0)",
      }}
      transition={{ duration: 0.72, ease: [0.22, 1, 0.36, 1] }}
      className={`rebuild-item ${className}`}
    >
      {children}
    </motion.div>
  );
};

const SwarmField: React.FC<{ stage: number }> = ({ stage }) => {
  const [viewport, setViewport] = useState({ width: window.innerWidth, height: window.innerHeight });
  const [targetBounds, setTargetBounds] = useState<BuildBounds | null>(null);

  useEffect(() => {
    const updateTarget = () => {
      const bounds = Array.from(document.querySelectorAll<HTMLElement>(`[data-swarm-id="${stage}"]`))
        .map((element) => element.getBoundingClientRect())
        .find((rect) => rect.width > 0 && rect.height > 0);

      setViewport({ width: window.innerWidth, height: window.innerHeight });
      setTargetBounds(
        bounds
          ? { left: bounds.left, top: bounds.top, width: bounds.width, height: bounds.height }
          : null
      );
    };

    updateTarget();
    const frame = window.requestAnimationFrame(updateTarget);
    window.addEventListener("resize", updateTarget);
    return () => {
      window.cancelAnimationFrame(frame);
      window.removeEventListener("resize", updateTarget);
    };
  }, [stage]);

  const routes = SWARM_AGENTS.map((_, index) => getAgentRoute(index, stage, targetBounds, viewport));
  const targetCenter = targetBounds
    ? {
        x: targetBounds.left + targetBounds.width / 2,
        y: targetBounds.top + targetBounds.height / 2,
      }
    : null;

  return (
    <div className="swarm-field" aria-hidden="true">
      {targetBounds && targetCenter && (
        <>
          <svg
            className="swarm-connections"
            viewBox={`0 0 ${viewport.width} ${viewport.height}`}
            preserveAspectRatio="none"
          >
            {routes.slice(0, 8).map((route, index) => (
              <line
                key={`link-${index}`}
                className="swarm-link"
                x1={route[0].x}
                y1={route[0].y}
                x2={targetCenter.x}
                y2={targetCenter.y}
              />
            ))}
          </svg>
          <div
            className="swarm-scan-ring"
            style={{ left: targetCenter.x, top: targetCenter.y }}
          />
        </>
      )}
      {SWARM_AGENTS.map((agent, index) => {
        const start = {
          left: agent.start.x * viewport.width,
          top: agent.start.y * viewport.height,
        };
        const route = routes[index];
        const animatePosition = route.length > 1
          ? { left: route.map((point) => point.x), top: route.map((point) => point.y), opacity: 1 }
          : { left: route[0].x, top: route[0].y, opacity: 1 };

        return (
          <motion.div
            key={agent.label}
            className="swarm-cursor"
            initial={{ ...start, opacity: 0 }}
            animate={animatePosition}
            transition={{
              duration: 0.46 + (index % 5) * 0.055,
              delay: (index % 4) * 0.018,
              ease: [0.22, 1, 0.36, 1],
            }}
            style={{ color: agent.color }}
          >
            <span className="swarm-cursor-aura" />
            <span className="swarm-cursor-trail" />
            <MousePointer2 className="swarm-pointer" />
            <span className="swarm-agent-tag">{agent.label}</span>
            <i className="swarm-particle swarm-particle-one" />
            <i className="swarm-particle swarm-particle-two" />
            <i className="swarm-particle swarm-particle-three" />
          </motion.div>
        );
      })}
    </div>
  );
};

export const IntroProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [shouldPlayInitially] = useState(initialIntroState);
  const [active, setActive] = useState(shouldPlayInitially);
  const [stage, setStage] = useState(shouldPlayInitially ? 0 : FINAL_STAGE);
  const [staticMode, setStaticMode] = useState(false);
  const [runId, setRunId] = useState(0);

  const finishIntro = useCallback(() => {
    setStage(FINAL_STAGE);
    setStaticMode(false);
    setActive(false);
  }, []);

  const playIntro = useCallback(() => {
    const reducedMotion = prefersReducedMotion();
    setStaticMode(reducedMotion);
    setStage(reducedMotion ? FINAL_STAGE : 0);
    setRunId((current) => current + 1);
    setActive(true);
  }, []);

  useEffect(() => {
    if (!active) return;
    if (staticMode) {
      const timer = window.setTimeout(finishIntro, 1800);
      return () => window.clearTimeout(timer);
    }

    const timers = INTRO_MILESTONES.map(([delay, nextStage]) =>
      window.setTimeout(() => setStage(nextStage), delay)
    );
    timers.push(window.setTimeout(finishIntro, INTRO_FINISH_MS));
    return () => timers.forEach((timer) => window.clearTimeout(timer));
  }, [active, finishIntro, runId, staticMode]);

  const contextValue = useMemo(
    () => ({ active, stage, staticMode, playIntro, finishIntro }),
    [active, stage, staticMode, playIntro, finishIntro]
  );
  const overlayColor = staticMode
    ? "rgba(248, 249, 251, 0.98)"
    : stage < 2
    ? "rgba(248, 249, 251, 1)"
    : "rgba(248, 249, 251, 0.06)";

  return (
    <IntroContext.Provider value={contextValue}>
      {children}
      <AnimatePresence>
        {(active || staticMode) && (
          <motion.div
            key={`intro-${runId}`}
            className={`fixed inset-0 z-[100] overflow-hidden ${active ? "" : "pointer-events-none"}`}
            initial={{ opacity: 1 }}
            animate={{ opacity: 1, backgroundColor: overlayColor }}
            exit={{ opacity: 0 }}
            transition={{ duration: 0.18, ease: "linear" }}
            aria-label="BugHunter interface reconstruction"
          >
            {!staticMode && stage >= 1 && <SwarmField stage={stage} />}

            {!staticMode && stage === 1 && (
              <motion.div
                className="absolute left-1/2 top-[43%] z-20 flex -translate-x-1/2 -translate-y-1/2 items-center gap-3"
                initial={{ opacity: 0, scale: 0.86, y: 10 }}
                animate={{ opacity: 1, scale: 1, y: 0 }}
                transition={{ duration: 0.62, ease: [0.22, 1, 0.36, 1] }}
              >
                <RebuildTarget stage={1} className="intro-brand-build">
                  <span className="flex h-12 w-12 items-center justify-center rounded-2xl border border-[#245BFF]/20 bg-white/90 shadow-xl">
                    <ShieldCheck className="h-6 w-6 text-[#245BFF]" />
                  </span>
                  <span className="font-display text-2xl font-bold tracking-tight text-slate-800">
                    BugHunter<span className="text-[#245BFF]">.</span>
                  </span>
                </RebuildTarget>
              </motion.div>
            )}

            {staticMode ? (
              <div className="absolute inset-0 z-30 flex items-center justify-center px-6 text-center">
                <div className="max-w-sm rounded-3xl border border-slate-200 bg-white/95 p-8 shadow-xl">
                  <p className="text-xs font-semibold uppercase tracking-[0.18em] text-slate-500">BugHunter</p>
                  <h2 className="mt-3 text-xl font-semibold text-slate-800">Security workspace ready</h2>
                  <p className="mt-2 text-sm leading-relaxed text-slate-500">
                    The animated reconstruction is minimized because reduced motion is enabled.
                  </p>
                  <button
                    type="button"
                    onClick={finishIntro}
                    className="mt-5 rounded-xl bg-slate-800 px-4 py-2 text-sm font-medium text-white"
                  >
                    Continue
                  </button>
                </div>
              </div>
            ) : stage >= 1 ? (
              <button
                type="button"
                onClick={finishIntro}
                className="absolute right-5 top-5 z-30 rounded-full border border-slate-300/80 bg-white/90 px-3.5 py-2 text-xs font-medium text-slate-600 shadow-sm transition hover:bg-white hover:text-slate-900"
              >
                Skip reconstruction
              </button>
            ) : null}
          </motion.div>
        )}
      </AnimatePresence>
    </IntroContext.Provider>
  );
};

export function useIntro() {
  const context = useContext(IntroContext);
  if (!context) throw new Error("useIntro must be used within IntroProvider");
  return context;
}
