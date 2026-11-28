import React from "react";

export const PageHeader: React.FC<{
  accent?: "cobalt" | "cyan" | "violet" | "orange";
  eyebrow?: string;
  title: string;
  subtitle: string;
  actions?: React.ReactNode;
}> = ({ accent = "cobalt", eyebrow, title, subtitle, actions }) => (
  <header className="page-header" data-accent={accent}>
    <div className="page-header-copy">
      {eyebrow && (
        <div className="page-header-eyebrow">
          {eyebrow}
        </div>
      )}
      <h1 className="page-heading">{title}</h1>
      <p className="page-subtitle">{subtitle}</p>
    </div>
    {actions && <div className="page-header-actions">{actions}</div>}
  </header>
);
