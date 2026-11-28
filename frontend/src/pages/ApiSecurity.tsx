import React, { useState } from "react";
import { motion } from "framer-motion";
import { GlobeLock, Play, ShieldCheck } from "lucide-react";
import { api, getApiErrorMessage } from "../services/api";
import type { ApiDiscoverResponse } from "../types";
import { GlassCard } from "../components/common/GlassCard";
import { PageHeader } from "../components/common/PageHeader";

export const ApiSecurity: React.FC = () => {
  const [targetUrl, setTargetUrl] = useState("http://127.0.0.1:8000/demo-target");
  const [openapiUrl, setOpenapiUrl] = useState("");
  const [candidatePaths, setCandidatePaths] = useState("health, api/health, api/items, profile, login");
  const [testHeader, setTestHeader] = useState("");
  const [testToken, setTestToken] = useState("");
  const [authorized, setAuthorized] = useState(true);
  const [safeInputChecks, setSafeInputChecks] = useState(true);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<ApiDiscoverResponse | null>(null);

  const handleRun = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    if (!authorized) {
      setError("Confirm that this target is local or explicitly authorized before inspection.");
      return;
    }
    setLoading(true);
    try {
      const data = await api.discoverApi({
        target_url: targetUrl,
        authorized,
        openapi_url: openapiUrl.trim() || undefined,
        candidate_paths: candidatePaths
          .split(",")
          .map((s) => s.trim())
          .filter(Boolean),
        test_account_header: testHeader.trim() || undefined,
        test_account_token: testToken.trim() || undefined,
        run_safe_input_checks: safeInputChecks,
        enable_ai: true,
      });
      setResult(data);
    } catch (err: unknown) {
      setError(getApiErrorMessage(err, "API inspection failed."));
    } finally {
      setLoading(false);
    }
  };

  return (
    <motion.div initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} className="page-shell page-shell--api space-y-6">
      <PageHeader
        accent="cyan"
        eyebrow="Surface mapping / Authorized targets"
        title="API Security Lab"
        subtitle="Discover local routes, validate security headers, inspect controlled authentication, and check input boundaries safely."
      />

      {error && (
        <div className="rounded-xl border border-red-500/40 bg-red-500/10 px-4 py-3 text-sm text-red-200">{error}</div>
      )}

      <GlassCard>
        <form onSubmit={handleRun} className="space-y-4">
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
            <div>
              <label className="mb-1.5 block text-xs uppercase tracking-wider text-[#8792A8]">
                Authorized Local Application URL
              </label>
              <input
                value={targetUrl}
                onChange={(e) => setTargetUrl(e.target.value)}
                className="w-full rounded-xl border border-white/15 bg-[#070910] px-3.5 py-2.5 text-sm focus:border-[#00E5FF] focus:outline-none"
                required
              />
            </div>
            <div>
              <label className="mb-1.5 block text-xs uppercase tracking-wider text-[#8792A8]">
                OpenAPI / Swagger URL (Optional)
              </label>
              <input
                value={openapiUrl}
                onChange={(e) => setOpenapiUrl(e.target.value)}
                placeholder="http://127.0.0.1:8000/openapi.json"
                className="w-full rounded-xl border border-white/15 bg-[#070910] px-3.5 py-2.5 text-sm focus:border-[#00E5FF] focus:outline-none"
              />
            </div>
          </div>

          <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
            <div className="md:col-span-1">
              <label className="mb-1.5 block text-xs uppercase tracking-wider text-[#8792A8]">
                Candidate Paths (comma-separated)
              </label>
              <input
                value={candidatePaths}
                onChange={(e) => setCandidatePaths(e.target.value)}
                className="w-full rounded-xl border border-white/15 bg-[#070910] px-3.5 py-2.5 text-sm focus:border-[#00E5FF] focus:outline-none"
              />
            </div>
            <div>
              <label className="mb-1.5 block text-xs uppercase tracking-wider text-[#8792A8]">
                Controlled Test Header (Optional)
              </label>
              <input
                value={testHeader}
                onChange={(e) => setTestHeader(e.target.value)}
                placeholder="Authorization"
                className="w-full rounded-xl border border-white/15 bg-[#070910] px-3.5 py-2.5 text-sm focus:border-[#00E5FF] focus:outline-none"
              />
            </div>
            <div>
              <label className="mb-1.5 block text-xs uppercase tracking-wider text-[#8792A8]">
                Controlled Test Token (Optional)
              </label>
              <input
                value={testToken}
                onChange={(e) => setTestToken(e.target.value)}
                placeholder="Bearer demo-test-token"
                className="w-full rounded-xl border border-white/15 bg-[#070910] px-3.5 py-2.5 text-sm focus:border-[#00E5FF] focus:outline-none"
              />
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-6">
            <label className="flex cursor-pointer items-center gap-2 text-xs text-[#F5F7FF]">
              <input
                type="checkbox"
                checked={safeInputChecks}
                onChange={(e) => setSafeInputChecks(e.target.checked)}
                className="accent-[#00E5FF]"
              />
              Run non-destructive query boundary validation
            </label>
            <label className="flex cursor-pointer items-center gap-2 text-xs text-amber-200">
              <input
                type="checkbox"
                checked={authorized}
                onChange={(e) => setAuthorized(e.target.checked)}
                className="accent-[#00E5FF]"
              />
              Target is local / explicitly authorized for testing
            </label>
          </div>

          <div className="flex flex-wrap gap-3">
            <button
              type="submit"
              disabled={loading}
              className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-[#00E5FF] to-[#2563EB] px-5 py-2.5 text-sm font-semibold text-[#070910] hover:brightness-110 disabled:opacity-60"
            >
              <Play className="h-4 w-4 fill-current" />
              {loading ? "Inspecting Endpoints..." : "Discover & Assess API"}
            </button>
            <button
              type="button"
              onClick={() => setTargetUrl("http://127.0.0.1:8000/demo-target")}
              className="rounded-xl border border-white/15 px-4 py-2.5 text-xs font-medium text-[#8792A8] hover:text-[#F5F7FF]"
            >
              Use Built-in Demo Target
            </button>
          </div>
        </form>
      </GlassCard>

      {result && (
        <GlassCard className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h2 className="flex items-center gap-2 font-display text-lg font-semibold">
                <GlobeLock className="h-4 w-4 text-[#00E5FF]" />
                Discovered Endpoints ({result.endpoints_discovered})
              </h2>
              <p className="text-xs text-[#8792A8]">{result.summary}</p>
            </div>
            <span className="rounded-full border border-[#00E5FF]/35 bg-[#00E5FF]/10 px-3 py-1 text-xs font-semibold text-[#00E5FF]">
              {result.findings_count} finding(s) recorded
            </span>
          </div>

          <div className="overflow-x-auto">
            <table className="table-surface w-full min-w-[720px] text-left text-xs">
              <thead>
                <tr className="border-b border-white/10 text-[#8792A8]">
                  <th className="py-2.5 pr-4">Method</th>
                  <th className="py-2.5 pr-4">Path</th>
                  <th className="py-2.5 pr-4">Status</th>
                  <th className="py-2.5 pr-4">Latency</th>
                  <th className="py-2.5 pr-4">Missing Headers</th>
                  <th className="py-2.5">Validation & Auth Notes</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-white/[0.06]">
                {result.endpoints.map((ep, i) => (
                  <tr key={i} className="hover:bg-white/[0.02]">
                    <td className="py-3 pr-4 font-mono font-semibold text-[#00E5FF]">{ep.method}</td>
                    <td className="py-3 pr-4 font-mono text-[#F5F7FF]">{ep.path}</td>
                    <td className="py-3 pr-4">
                      <span
                        className={`rounded px-2 py-0.5 font-mono ${
                          ep.status_code >= 500
                            ? "bg-red-500/20 text-red-300"
                            : ep.status_code >= 400
                            ? "bg-amber-500/20 text-amber-200"
                            : "bg-emerald-500/20 text-emerald-300"
                        }`}
                      >
                        {ep.status_code}
                      </span>
                    </td>
                    <td className="py-3 pr-4 text-[#8792A8]">{ep.response_time_ms} ms</td>
                    <td className="py-3 pr-4">
                      {ep.missing_security_headers.length > 0 ? (
                        <div className="flex flex-wrap gap-1">
                          {ep.missing_security_headers.map((h) => (
                            <span key={h} className="rounded bg-amber-500/15 px-1.5 py-0.5 text-[10px] text-amber-200">
                              {h}
                            </span>
                          ))}
                        </div>
                      ) : (
                        <span className="inline-flex items-center gap-1 text-emerald-400">
                          <ShieldCheck className="h-3.5 w-3.5" /> OK
                        </span>
                      )}
                    </td>
                    <td className="py-3 text-[#8792A8]">
                      {ep.auth_required_observed === false && (
                        <div className="text-red-300">Returned 200 without auth</div>
                      )}
                      {ep.input_validation_notes.map((n, idx) => (
                        <div key={idx}>{n}</div>
                      ))}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </GlassCard>
      )}
    </motion.div>
  );
};
