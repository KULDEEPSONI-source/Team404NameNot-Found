import React from "react";

export const CyberSpinner: React.FC<{ label?: string; size?: "sm" | "md" }> = ({
  label,
  size = "md",
}) => {
  const dim = size === "sm" ? "h-4 w-4" : "h-5 w-5";
  return (
    <span className="inline-flex items-center gap-2.5">
      <span className={`relative inline-flex ${dim}`}>
        <span className="absolute inset-0 animate-spin rounded-full border-2 border-[#00E5FF]/20 border-t-[#00E5FF]" />
        <span
          className="absolute inset-1 animate-spin rounded-full border border-[#8B5CF6]/20 border-b-[#8B5CF6]"
          style={{ animationDirection: "reverse", animationDuration: "1.4s" }}
        />
      </span>
      {label && <span className="text-xs font-medium text-[#8792A8]">{label}</span>}
    </span>
  );
};

export const SkeletonBlock: React.FC<{ className?: string }> = ({ className = "h-4 w-full" }) => (
  <div className={`skeleton-shimmer rounded-lg ${className}`} />
);

export const DashboardSkeleton: React.FC = () => (
  <div className="space-y-6">
    <div className="grid grid-cols-2 gap-4 md:grid-cols-3 xl:grid-cols-5">
      {Array.from({ length: 5 }).map((_, i) => (
        <div key={i} className="glass-panel rounded-2xl p-4 space-y-3">
          <SkeletonBlock className="h-3 w-24" />
          <SkeletonBlock className="h-7 w-16" />
        </div>
      ))}
    </div>
    <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
      <div className="glass-panel rounded-2xl p-5 space-y-4">
        <SkeletonBlock className="h-5 w-44" />
        <SkeletonBlock className="h-52 w-full rounded-xl" />
      </div>
      <div className="glass-panel rounded-2xl p-5 space-y-4">
        <SkeletonBlock className="h-5 w-48" />
        <SkeletonBlock className="h-52 w-full rounded-xl" />
      </div>
    </div>
  </div>
);
