import React from "react";
import type { Severity } from "../../types";

const STYLES: Record<Severity, { badge: string; dot: string }> = {
  Critical: {
    badge: "border-red-500/35 bg-red-500/12 text-red-200",
    dot: "bg-red-400",
  },
  High: {
    badge: "border-orange-500/35 bg-orange-500/12 text-orange-200",
    dot: "bg-orange-400",
  },
  Medium: {
    badge: "border-amber-400/35 bg-amber-400/12 text-amber-200",
    dot: "bg-amber-400",
  },
  Low: {
    badge: "border-sky-400/35 bg-sky-400/12 text-sky-200",
    dot: "bg-sky-400",
  },
  Informational: {
    badge: "border-slate-400/25 bg-slate-400/10 text-slate-300",
    dot: "bg-slate-400",
  },
};

export const SeverityBadge: React.FC<{ severity: Severity }> = ({ severity }) => {
  const s = STYLES[severity] || STYLES.Informational;
  return (
    <span
      className={`inline-flex shrink-0 items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-[11px] font-semibold tracking-wide ${s.badge}`}
    >
      <span className={`h-1.5 w-1.5 rounded-full ${s.dot}`} />
      {severity}
    </span>
  );
};
