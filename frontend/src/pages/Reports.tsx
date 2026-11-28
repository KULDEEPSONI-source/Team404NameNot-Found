import React, { useEffect, useState } from "react";
import { motion } from "framer-motion";
import { Download, FileCode, FileJson, FileText } from "lucide-react";
import { api } from "../services/api";
import type { ScanDetail, ScanSummary } from "../types";
import { GlassCard } from "../components/common/GlassCard";
import { PageHeader } from "../components/common/PageHeader";

export const Reports: React.FC = () => {
  const [scans, setScans] = useState<ScanSummary[]>([]);
  const [selectedDetail, setSelectedDetail] = useState<ScanDetail | null>(null);

  useEffect(() => {
    api
      .listScans()
      .then(async (list) => {
        setScans(list);
        if (list.length > 0) {
          const detail = await api.getScan(list[0].id);
          setSelectedDetail(detail);
        }
      })
      .catch(() => {});
  }, []);

  const selectScan = async (id: string) => {
    const detail = await api.getScan(id);
    setSelectedDetail(detail);
  };

  return (
    <motion.div initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} className="page-shell page-shell--reports space-y-6">
      <PageHeader
        accent="cobalt"
        eyebrow="Assurance / Executive & technical"
        title="Security Reports"
        subtitle="Review persisted scan outcomes and export evidence-rich executive and technical reports in PDF, HTML, or JSON."
      />

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        <GlassCard className="space-y-2.5 lg:col-span-5">
          <h2 className="mb-2 font-display text-lg font-semibold">Available Scan Reports</h2>
          {scans.length === 0 ? (
            <p className="py-8 text-center text-sm text-[#8792A8]">
              No scans recorded yet. Run a Demo Scan or Source Scan first.
            </p>
          ) : (
            scans.map((s) => (
              <button
                key={s.id}
                onClick={() => selectScan(s.id)}
                className={`w-full rounded-xl border p-3.5 text-left transition ${
                  selectedDetail?.id === s.id
                    ? "border-[#00E5FF]/50 bg-[#00E5FF]/10"
                    : "border-white/[0.06] bg-white/[0.02] hover:border-white/20"
                }`}
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="truncate text-sm font-semibold">{s.target}</span>
                  <span className="font-mono text-xs text-[#00E5FF]">{s.security_score}%</span>
                </div>
                <div className="mt-1 flex items-center justify-between text-xs text-[#8792A8]">
                  <span>
                    {s.scan_type.toUpperCase()} · {s.findings_count} findings
                  </span>
                  <span>{new Date(s.created_at).toLocaleString()}</span>
                </div>
              </button>
            ))
          )}
        </GlassCard>

        <GlassCard className="space-y-5 lg:col-span-7">
          {selectedDetail ? (
            <>
              <div className="flex flex-wrap items-start justify-between gap-3 border-b border-white/10 pb-4">
                <div className="min-w-0">
                  <h2 className="break-words font-display text-xl font-bold">{selectedDetail.target}</h2>
                  <p className="mt-1 break-words text-xs text-[#8792A8]">
                    Scan ID: <span className="break-all font-mono">{selectedDetail.id}</span> · Status: {selectedDetail.status}
                  </p>
                </div>
                <div className="flex flex-wrap gap-2">
                  <a
                    href={api.reportUrl(selectedDetail.id, "pdf")}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-1.5 rounded-xl bg-gradient-to-r from-[#00E5FF] to-[#2563EB] px-3.5 py-2 text-xs font-semibold text-[#070910] hover:brightness-110"
                  >
                    <Download className="h-3.5 w-3.5" />
                    PDF Report
                  </a>
                  <a
                    href={api.reportUrl(selectedDetail.id, "html")}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-1.5 rounded-xl border border-[#8B5CF6]/40 bg-[#8B5CF6]/15 px-3.5 py-2 text-xs font-semibold text-violet-200 hover:bg-[#8B5CF6]/25"
                  >
                    <FileCode className="h-3.5 w-3.5" />
                    HTML Report
                  </a>
                  <a
                    href={api.reportUrl(selectedDetail.id, "json")}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-1.5 rounded-xl border border-white/15 bg-white/[0.04] px-3.5 py-2 text-xs font-semibold text-[#F5F7FF] hover:border-[#00E5FF]/40"
                  >
                    <FileJson className="h-3.5 w-3.5" />
                    JSON Export
                  </a>
                </div>
              </div>

              {selectedDetail.is_demo && (
                <div className="rounded-xl border border-[#8B5CF6]/40 bg-[#8B5CF6]/10 px-4 py-2.5 text-xs text-violet-200">
                  Demo Notice: This report documents findings from BugHunter&apos;s intentionally vulnerable local demo
                  application.
                </div>
              )}

              <div>
                <h3 className="text-xs font-semibold uppercase tracking-wider text-[#8792A8]">Executive Summary</h3>
                <p className="mt-1.5 text-sm leading-relaxed text-[#F5F7FF]">
                  {selectedDetail.summary || "Scan summary pending."}
                </p>
              </div>

              <div>
                <h3 className="mb-2 text-xs font-semibold uppercase tracking-wider text-[#8792A8]">
                  Severity Breakdown
                </h3>
                <div className="grid grid-cols-2 gap-3 sm:grid-cols-5">
                  {["Critical", "High", "Medium", "Low", "Informational"].map((sev) => (
                    <div key={sev} className="rounded-xl border border-white/10 bg-[#070910]/60 p-3 text-center">
                      <div className="text-[11px] text-[#8792A8]">{sev}</div>
                      <div className="mt-1 font-display text-xl font-bold text-[#00E5FF]">
                        {selectedDetail.severity_breakdown[sev] ?? 0}
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              <div className="grid grid-cols-1 gap-3 text-xs text-[#8792A8] sm:grid-cols-2">
                <div className="rounded-xl border border-white/10 bg-white/[0.02] p-3">
                  Started: {selectedDetail.started_at ? new Date(selectedDetail.started_at).toLocaleString() : "N/A"}
                </div>
                <div className="rounded-xl border border-white/10 bg-white/[0.02] p-3">
                  Completed:{" "}
                  {selectedDetail.completed_at ? new Date(selectedDetail.completed_at).toLocaleString() : "N/A"}
                </div>
              </div>
            </>
          ) : (
            <div className="flex h-64 flex-col items-center justify-center gap-2 text-sm text-[#8792A8]">
              <FileText className="h-7 w-7 text-[#00E5FF]/50" />
              Select a scan to preview and export PDF, HTML, or JSON reports.
            </div>
          )}
        </GlassCard>
      </div>
    </motion.div>
  );
};
