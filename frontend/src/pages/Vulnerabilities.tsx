import React, { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { motion } from "framer-motion";
import { Search, ShieldAlert } from "lucide-react";
import { api } from "../services/api";
import type { Finding, FindingStatus } from "../types";
import { GlassCard } from "../components/common/GlassCard";
import { SeverityBadge } from "../components/common/SeverityBadge";
import { PageHeader } from "../components/common/PageHeader";

const SEVERITIES = ["All", "Critical", "High", "Medium", "Low", "Informational"];
const STATUSES = ["all", "open", "resolved", "ignored", "false_positive"];

export const Vulnerabilities: React.FC = () => {
  const [searchParams] = useSearchParams();
  const scanIdFilter = searchParams.get("scanId") || undefined;

  const [findings, setFindings] = useState<Finding[]>([]);
  const [selected, setSelected] = useState<Finding | null>(null);
  const [severity, setSeverity] = useState("All");
  const [status, setStatus] = useState("all");
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);

  const load = async () => {
    setLoading(true);
    try {
      const data = await api.listFindings({
        severity: severity === "All" ? undefined : severity,
        status: status === "all" ? undefined : status,
        scan_id: scanIdFilter,
        search: search.trim() || undefined,
      });
      setFindings(data);
      if (data.length > 0 && (!selected || !data.some((d) => d.id === selected.id))) {
        setSelected(data[0]);
      } else if (data.length === 0) {
        setSelected(null);
      }
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, [severity, status, scanIdFilter]);

  const handleStatusChange = async (id: string, nextStatus: FindingStatus) => {
    const updated = await api.updateFindingStatus(id, nextStatus);
    setFindings((prev) => prev.map((f) => (f.id === id ? updated : f)));
    if (selected?.id === id) setSelected(updated);
  };

  return (
    <motion.div initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} className="page-shell page-shell--vulnerabilities space-y-6">
      <PageHeader
        accent="orange"
        eyebrow="Exposure / Evidence & response"
        title="Vulnerability Center"
        subtitle="Evidence-backed findings, CWE mappings, reproduction notes, and remediation guidance from persisted scans."
      />

      {/* Filters */}
      <GlassCard className="flex flex-wrap items-center gap-3 p-4">
        <div className="relative min-w-[220px] flex-1">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-[#8792A8]" />
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && load()}
            placeholder="Search by ID, title, CWE, file or endpoint..."
            className="w-full rounded-xl border border-white/15 bg-[#070910] py-2 pl-9 pr-3 text-sm focus:border-[#00E5FF] focus:outline-none"
          />
        </div>
        <select
          value={severity}
          onChange={(e) => setSeverity(e.target.value)}
          className="rounded-xl border border-white/15 bg-[#070910] px-3 py-2 text-xs font-medium focus:border-[#00E5FF] focus:outline-none"
        >
          {SEVERITIES.map((s) => (
            <option key={s} value={s}>
              Severity: {s}
            </option>
          ))}
        </select>
        <select
          value={status}
          onChange={(e) => setStatus(e.target.value)}
          className="rounded-xl border border-white/15 bg-[#070910] px-3 py-2 text-xs font-medium focus:border-[#00E5FF] focus:outline-none"
        >
          {STATUSES.map((s) => (
            <option key={s} value={s}>
              Status: {s}
            </option>
          ))}
        </select>
        <button
          onClick={load}
          className="rounded-xl bg-[#00E5FF]/15 px-4 py-2 text-xs font-semibold text-[#00E5FF] hover:bg-[#00E5FF]/25"
        >
          Apply
        </button>
      </GlassCard>

      <div className="grid grid-cols-1 gap-6 xl:grid-cols-12">
        {/* Findings List */}
        <GlassCard className="max-h-[700px] overflow-y-auto p-3 xl:col-span-5">
          {loading ? (
            <p className="p-6 text-center text-sm text-[#8792A8]">Loading findings...</p>
          ) : findings.length === 0 ? (
            <div className="p-8 text-center text-sm text-[#8792A8]">
              <ShieldAlert className="mx-auto mb-2 h-6 w-6 text-[#00E5FF]/60" />
              No findings match the current filter.
            </div>
          ) : (
            <div className="space-y-2">
              {findings.map((f) => (
                <button
                  key={f.id}
                  onClick={() => setSelected(f)}
                  className={`w-full rounded-xl border p-3.5 text-left transition ${
                    selected?.id === f.id
                      ? "border-[#00E5FF]/50 bg-[#00E5FF]/10"
                      : "border-white/[0.06] bg-white/[0.02] hover:border-white/20"
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-mono text-xs font-bold text-[#00E5FF]">{f.finding_code}</span>
                    <SeverityBadge severity={f.severity} />
                  </div>
                  <div className="mt-1.5 text-sm font-semibold text-[#F5F7FF]">{f.title}</div>
                  <div className="mt-1 flex items-center justify-between text-[11px] text-[#8792A8]">
                    <span className="truncate font-mono">
                      {f.file_or_endpoint}
                      {f.line_number ? `:${f.line_number}` : ""}
                    </span>
                    <span className="ml-2 uppercase">{f.status}</span>
                  </div>
                </button>
              ))}
            </div>
          )}
        </GlassCard>

        {/* Finding Detail Inspector */}
        <GlassCard className="xl:col-span-7">
          {selected ? (
            <div className="space-y-4">
              <div className="flex flex-wrap items-start justify-between gap-3 border-b border-white/10 pb-4">
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-mono text-sm font-bold text-[#00E5FF]">{selected.finding_code}</span>
                    <SeverityBadge severity={selected.severity} />
                    <span className="rounded-full border border-white/15 px-2.5 py-0.5 text-xs text-[#8792A8]">
                      Confidence: {selected.confidence}
                    </span>
                    {selected.cwe_id && (
                      <span className="rounded-full border border-[#8B5CF6]/40 bg-[#8B5CF6]/15 px-2.5 py-0.5 text-xs text-violet-200">
                        {selected.cwe_id}
                      </span>
                    )}
                    {selected.is_demo && (
                      <span className="rounded-full bg-[#8B5CF6]/20 px-2.5 py-0.5 text-[11px] font-semibold text-violet-300">
                        DEMO SAMPLE TARGET
                      </span>
                    )}
                  </div>
                  <h2 className="mt-2 font-display text-xl font-bold">{selected.title}</h2>
                  <p className="mt-1 font-mono text-xs text-[#8792A8]">
                    Target: {selected.file_or_endpoint}
                    {selected.line_number ? ` (Line ${selected.line_number})` : ""} · Tool: {selected.tool}
                  </p>
                </div>

                <select
                  value={selected.status}
                  onChange={(e) => handleStatusChange(selected.id, e.target.value as FindingStatus)}
                  className="rounded-xl border border-white/15 bg-[#070910] px-3 py-1.5 text-xs font-semibold text-[#F5F7FF]"
                >
                  <option value="open">Open</option>
                  <option value="resolved">Resolved</option>
                  <option value="ignored">Ignored</option>
                  <option value="false_positive">False Positive</option>
                </select>
              </div>

              <div>
                <h3 className="text-xs font-semibold uppercase tracking-wider text-[#8792A8]">Technical Explanation</h3>
                <p className="mt-1 text-sm leading-relaxed text-[#F5F7FF]">{selected.description}</p>
              </div>

              <div>
                <h3 className="text-xs font-semibold uppercase tracking-wider text-[#8792A8]">Verified Evidence</h3>
                <pre className="mt-1 overflow-x-auto rounded-xl border border-white/10 bg-[#05070E] p-3 font-mono text-xs text-cyan-200">
                  {selected.evidence}
                </pre>
              </div>

              <div>
                <h3 className="text-xs font-semibold uppercase tracking-wider text-[#8792A8]">
                  Reproduction (Authorized Environment)
                </h3>
                <p className="mt-1 text-sm text-[#8792A8]">{selected.reproduction}</p>
              </div>

              <div>
                <h3 className="text-xs font-semibold uppercase tracking-wider text-[#8792A8]">Recommended Fix</h3>
                <p className="mt-1 text-sm text-emerald-200">{selected.remediation}</p>
                {selected.fix_code_example && (
                  <pre className="mt-2 overflow-x-auto rounded-xl border border-emerald-500/25 bg-[#05070E] p-3 font-mono text-xs text-emerald-300">
                    {selected.fix_code_example}
                  </pre>
                )}
              </div>

              {selected.ai_explanation && (
                <div className="rounded-xl border border-[#8B5CF6]/30 bg-[#8B5CF6]/10 p-3.5">
                  <div className="text-xs font-semibold uppercase tracking-wider text-violet-300">
                    AI / Remediation Guidance
                  </div>
                  <p className="mt-1 text-xs leading-relaxed text-[#F5F7FF]">{selected.ai_explanation}</p>
                </div>
              )}
            </div>
          ) : (
            <div className="flex h-64 items-center justify-center text-sm text-[#8792A8]">
              Select a finding from the list to inspect technical evidence and remediation code.
            </div>
          )}
        </GlassCard>
      </div>
    </motion.div>
  );
};
