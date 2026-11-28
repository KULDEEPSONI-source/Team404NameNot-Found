import React, { useEffect, useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { motion } from "framer-motion";
import { FolderSearch, Play, ShieldAlert, Square, UploadCloud, FileCode2 } from "lucide-react";
import { api, getApiErrorMessage } from "../services/api";
import type { ScanDetail } from "../types";
import { GlassCard } from "../components/common/GlassCard";
import { PageHeader } from "../components/common/PageHeader";

export const Scanner: React.FC = () => {
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();

  const [mode, setMode] = useState<"dir" | "zip">("dir");
  const [dirPath, setDirPath] = useState("");
  const [zipFile, setZipFile] = useState<File | null>(null);
  const [authorized, setAuthorized] = useState(true);
  const [enableSemgrep, setEnableSemgrep] = useState(true);
  const [enableBandit, setEnableBandit] = useState(true);
  const [enableAi, setEnableAi] = useState(true);

  const [inspectedFiles, setInspectedFiles] = useState<{ relative_path: string; extension: string; size_bytes: number }[]>([]);
  const [resolvedPath, setResolvedPath] = useState<string>("");
  const [activeScan, setActiveScan] = useState<ScanDetail | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const scanIdParam = searchParams.get("scanId");

  useEffect(() => {
    if (!scanIdParam) return;
    let timer: number | null = null;
    const poll = async () => {
      try {
        const detail = await api.getScan(scanIdParam);
        setActiveScan(detail);
        if (detail.status === "queued" || detail.status === "running" || detail.status === "analysing") {
          timer = window.setTimeout(poll, 1000);
        }
      } catch {
        // ignore
      }
    };
    poll();
    return () => {
      if (timer) window.clearTimeout(timer);
    };
  }, [scanIdParam]);

  const handleInspectDir = async () => {
    setError(null);
    if (!dirPath.trim()) {
      setError("Enter a directory path before inspecting.");
      return;
    }
    try {
      const res = await api.inspectDirectory(dirPath.trim());
      setResolvedPath(res.resolved_path);
      setInspectedFiles(res.files);
    } catch (err: unknown) {
      setError(getApiErrorMessage(err, "Could not inspect directory."));
    }
  };

  const handleStartScan = async () => {
    setError(null);
    const selectedMode = mode;
    const selectedZip = zipFile;
    if (selectedMode === "dir" && !dirPath.trim()) {
      setError("Enter a directory path before starting a scan.");
      return;
    }
    if (!authorized) {
      setError("Confirm ownership or written permission before starting a source scan.");
      return;
    }
    setBusy(true);
    try {
      let summary;
      if (selectedMode === "dir") {
        summary = await api.startScan({
          scan_type: "code",
          target: dirPath.trim(),
          authorized,
          enable_semgrep: enableSemgrep,
          enable_bandit: enableBandit,
          enable_ai: enableAi,
        });
      } else {
        if (!selectedZip) {
          setError("Please select a .zip archive first.");
          return;
        }
        const fd = new FormData();
        fd.append("file", selectedZip);
        fd.append("authorized", String(authorized));
        fd.append("enable_semgrep", String(enableSemgrep));
        fd.append("enable_bandit", String(enableBandit));
        fd.append("enable_ai", String(enableAi));
        summary = await api.uploadZipAndScan(fd);
      }
      navigate(`/scanner?scanId=${summary.id}`);
    } catch (err: unknown) {
      setError(getApiErrorMessage(err, "Failed to start scan."));
    } finally {
      setBusy(false);
    }
  };

  const handleDemoScan = async () => {
    setError(null);
    setBusy(true);
    try {
      const summary = await api.startScan({
        scan_type: "demo",
        target: "demo",
        authorized: true,
        enable_semgrep: enableSemgrep,
        enable_bandit: enableBandit,
        enable_ai: enableAi,
      });
      navigate(`/scanner?scanId=${summary.id}`);
    } catch (err: unknown) {
      setError(getApiErrorMessage(err, "Demo scan failed."));
    } finally {
      setBusy(false);
    }
  };

  const handleStopScan = async () => {
    if (!activeScan) return;
    setError(null);
    try {
      const stopped = await api.stopScan(activeScan.id);
      setActiveScan((prev) => (prev ? { ...prev, ...stopped } : null));
    } catch (err: unknown) {
      setError(getApiErrorMessage(err, "Could not stop the active scan."));
    }
  };

  const isRunning = activeScan && ["queued", "running", "analysing"].includes(activeScan.status);
  const hasResults = activeScan && ["completed", "partial"].includes(activeScan.status);

  return (
    <motion.div initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} className="page-shell page-shell--scanner space-y-6">
      <PageHeader
        accent="cobalt"
        eyebrow="Source assurance / Static analysis"
        title="Source Code Security Scanner"
        subtitle="AST, configuration, secret, dependency, Bandit, and Semgrep analysis—without executing project code."
        actions={
          <button
            onClick={handleDemoScan}
            disabled={busy}
            className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-[#8B5CF6] to-[#2563EB] px-4 py-2.5 text-sm font-semibold text-white transition hover:brightness-110 disabled:opacity-60"
          >
            <Play className="h-4 w-4 fill-current" />
            One-Click Demo Scan
          </button>
        }
      />

      {error && (
        <div className="rounded-xl border border-red-500/40 bg-red-500/10 px-4 py-3 text-sm text-red-200">{error}</div>
      )}

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        <GlassCard className="space-y-5 lg:col-span-7">
          <div className="flex gap-2">
            <button
              onClick={() => setMode("dir")}
              className={`flex items-center gap-2 rounded-xl px-4 py-2 text-sm font-medium transition ${
                mode === "dir"
                  ? "border border-[#00E5FF]/50 bg-[#00E5FF]/15 text-[#00E5FF]"
                  : "border border-white/10 text-[#8792A8]"
              }`}
            >
              <FolderSearch className="h-4 w-4" />
              Local Directory
            </button>
            <button
              onClick={() => setMode("zip")}
              className={`flex items-center gap-2 rounded-xl px-4 py-2 text-sm font-medium transition ${
                mode === "zip"
                  ? "border border-[#00E5FF]/50 bg-[#00E5FF]/15 text-[#00E5FF]"
                  : "border border-white/10 text-[#8792A8]"
              }`}
            >
              <UploadCloud className="h-4 w-4" />
              Upload ZIP Archive
            </button>
          </div>

          {mode === "dir" ? (
            <div className="space-y-3">
              <label className="block text-xs font-medium uppercase tracking-wider text-[#8792A8]">
                Local Project Directory Path
              </label>
              <div className="flex gap-2">
                <input
                  value={dirPath}
                  onChange={(e) => setDirPath(e.target.value)}
                  placeholder="e.g. C:\Users\sahde\OneDrive\Desktop\hackthon\backend\demo_target"
                  className="w-full rounded-xl border border-white/15 bg-[#070910] px-3.5 py-2.5 text-sm text-[#F5F7FF] focus:border-[#00E5FF] focus:outline-none"
                />
                <button
                  type="button"
                  onClick={handleInspectDir}
                  className="shrink-0 rounded-xl border border-white/15 bg-white/[0.05] px-4 py-2.5 text-sm font-medium hover:border-[#00E5FF]/40"
                >
                  Inspect Files
                </button>
              </div>
            </div>
          ) : (
            <div className="space-y-3">
              <label className="block text-xs font-medium uppercase tracking-wider text-[#8792A8]">
                Source Code ZIP Archive (Max 25 MB)
              </label>
              <input
                type="file"
                accept=".zip"
                onChange={(e) => setZipFile(e.target.files?.[0] || null)}
                className="w-full rounded-xl border border-dashed border-[#00E5FF]/35 bg-[#070910]/70 p-4 text-sm text-[#8792A8] file:mr-4 file:rounded-lg file:border-0 file:bg-[#00E5FF]/20 file:px-3 file:py-1.5 file:text-xs file:font-semibold file:text-[#00E5FF]"
              />
            </div>
          )}

          <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
            {[
              { label: "Enable Bandit", checked: enableBandit, onChange: setEnableBandit },
              { label: "Enable Semgrep", checked: enableSemgrep, onChange: setEnableSemgrep },
              { label: "Ollama AI Guidance", checked: enableAi, onChange: setEnableAi },
            ].map((opt) => (
              <label
                key={opt.label}
                className="flex cursor-pointer items-center gap-2.5 rounded-xl border border-white/10 bg-white/[0.02] px-3 py-2.5 text-xs font-medium"
              >
                <input
                  type="checkbox"
                  checked={opt.checked}
                  onChange={(e) => opt.onChange(e.target.checked)}
                  className="accent-[#00E5FF]"
                />
                {opt.label}
              </label>
            ))}
          </div>

          <label className="flex cursor-pointer items-start gap-2.5 rounded-xl border border-amber-400/25 bg-amber-500/5 p-3 text-xs text-amber-100">
            <input
              type="checkbox"
              checked={authorized}
              onChange={(e) => setAuthorized(e.target.checked)}
              className="mt-0.5 accent-[#00E5FF]"
            />
            <span>
              I confirm I own or have explicit written permission to analyze this source code. Uploaded code is never
              executed.
            </span>
          </label>

          <div className="flex flex-wrap gap-3">
            <button
              onClick={handleStartScan}
              disabled={busy || Boolean(isRunning)}
              className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-[#00E5FF] to-[#2563EB] px-5 py-2.5 text-sm font-semibold text-[#070910] hover:brightness-110 disabled:opacity-50"
            >
              <Play className="h-4 w-4 fill-current" />
              {busy ? "Starting..." : "Start Security Analysis"}
            </button>
            {isRunning && (
              <button
                onClick={handleStopScan}
                className="inline-flex items-center gap-2 rounded-xl border border-red-500/40 bg-red-500/15 px-4 py-2.5 text-sm font-semibold text-red-300 hover:bg-red-500/25"
              >
                <Square className="h-4 w-4 fill-current" />
                Stop Active Scan
              </button>
            )}
          </div>
        </GlassCard>

        {/* Live Progress & Scan Result Panel */}
        <GlassCard className="space-y-4 lg:col-span-5">
          <h2 className="font-display text-lg font-semibold">Live Scan Telemetry</h2>
          {activeScan ? (
            <div className="space-y-4">
              <div className="rounded-xl border border-white/10 bg-[#070910]/70 p-3.5 text-xs">
                <div className="text-[#8792A8]">Target</div>
                <div className="mt-0.5 break-all font-medium text-[#F5F7FF]">{activeScan.target}</div>
                <div className="mt-2 flex items-center justify-between">
                  <span className="text-[#8792A8]">Stage: {activeScan.current_stage}</span>
                  <span className="font-semibold uppercase text-[#00E5FF]">{activeScan.status}</span>
                </div>
              </div>

              <div>
                <div className="mb-1.5 flex justify-between text-xs">
                  <span className="text-[#8792A8]">Progress</span>
                  <span className="font-mono text-[#00E5FF]">{activeScan.progress}%</span>
                </div>
                <div className="h-2.5 w-full overflow-hidden rounded-full bg-white/10">
                  <div
                    className="h-full rounded-full bg-gradient-to-r from-[#00E5FF] to-[#8B5CF6] transition-all duration-300"
                    style={{ width: `${activeScan.progress}%` }}
                  />
                </div>
              </div>

              <div className="grid grid-cols-3 gap-2.5 text-center">
                <div className="rounded-xl border border-white/10 bg-white/[0.02] p-2.5">
                  <div className="text-[11px] text-[#8792A8]">Files</div>
                  <div className="font-display text-lg font-bold">{activeScan.files_scanned}</div>
                </div>
                <div className="rounded-xl border border-white/10 bg-white/[0.02] p-2.5">
                  <div className="text-[11px] text-[#8792A8]">Findings</div>
                  <div className="font-display text-lg font-bold text-[#8B5CF6]">{activeScan.findings_count}</div>
                </div>
                <div className="rounded-xl border border-white/10 bg-white/[0.02] p-2.5">
                  <div className="text-[11px] text-[#8792A8]">Score</div>
                  <div className="font-display text-lg font-bold text-[#00E5FF]">{activeScan.security_score}%</div>
                </div>
              </div>

              {activeScan.summary && (
                <p className="rounded-xl border border-white/10 bg-white/[0.02] p-3 text-xs leading-relaxed text-[#8792A8]">
                  {activeScan.summary}
                </p>
              )}

              {hasResults && (
                <div className="flex flex-wrap gap-2">
                  <button
                    onClick={() => navigate(`/vulnerabilities?scanId=${activeScan.id}`)}
                    className="inline-flex items-center gap-1.5 rounded-xl bg-[#00E5FF]/15 px-3.5 py-2 text-xs font-semibold text-[#00E5FF] hover:bg-[#00E5FF]/25"
                  >
                    <ShieldAlert className="h-3.5 w-3.5" />
                    Inspect Findings
                  </button>
                  <button
                    onClick={() => navigate("/reports")}
                    className="rounded-xl border border-white/15 px-3.5 py-2 text-xs font-medium text-[#F5F7FF] hover:border-[#00E5FF]/40"
                  >
                    Export Report
                  </button>
                </div>
              )}
            </div>
          ) : (
            <p className="text-sm text-[#8792A8]">
              Select a local directory, upload a ZIP archive, or run the One-Click Demo Scan to watch live analysis.
            </p>
          )}
        </GlassCard>
      </div>

      {inspectedFiles.length > 0 && (
        <GlassCard>
          <div className="mb-3 flex items-center justify-between">
            <h2 className="flex items-center gap-2 font-display text-base font-semibold">
              <FileCode2 className="h-4 w-4 text-[#00E5FF]" />
              Discovered Source Files ({inspectedFiles.length})
            </h2>
            <span className="font-mono text-xs text-[#8792A8]">{resolvedPath}</span>
          </div>
          <div className="grid max-h-60 grid-cols-1 gap-2 overflow-y-auto sm:grid-cols-2 lg:grid-cols-3">
            {inspectedFiles.map((f) => (
              <div
                key={f.relative_path}
                className="flex items-center justify-between rounded-lg border border-white/[0.07] bg-white/[0.02] px-3 py-2 text-xs"
              >
                <span className="truncate font-mono text-[#F5F7FF]">{f.relative_path}</span>
                <span className="ml-2 shrink-0 text-[#8792A8]">{f.size_bytes} B</span>
              </div>
            ))}
          </div>
        </GlassCard>
      )}
    </motion.div>
  );
};
