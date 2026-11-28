import React from "react";

export const GlassCard: React.FC<{
  children: React.ReactNode;
  className?: string;
  hover?: boolean;
  elevated?: boolean;
}> = ({ children, className = "", hover = false, elevated = false }) => (
  <div
    className={`${elevated ? "glass-panel-elevated" : "glass-panel"} rounded-2xl p-5 ${
      hover ? "glass-panel-hover" : ""
    } ${className}`}
  >
    {children}
  </div>
);
