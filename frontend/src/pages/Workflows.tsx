import React, { useEffect, useState } from "react";
import { motion } from "framer-motion";
import { GitBranch, Play } from "lucide-react";
import { api, getApiErrorMessage } from "../services/api";
import type { WorkflowSession } from "../types";
import { GlassCard } from "../components/common/GlassCard";
import { WorkflowGraphView } from "../components/charts/WorkflowGraphView";
import { PageHeader } from "../components/common/PageHeader";

export const Workflows: React.FC = () => {
  const [targetUrl, setTargetUrl] = useState("http://127.0.0.1:8000/demo-target/");
  const [maxPages, setMaxPages] = useState(8);
  const [safeFormValidation, setSafeFormValidation] = useState(true);
  const [authorized, setAuthorized] = useState(true);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [session, setSession] = useState<WorkflowSession | null>(null);
  const [history, setHistory] = useState<WorkflowSession[]>([]);

  useEffect(() => {
    api
      .listWorkflows()
      .then((list) => {
        setHistory(list);
        if (list.length > 0 && !session) setSession(list[0]);
      })
      .catch(() => {});
  }, []);

  const handleStart = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    if (!authorized) {
      setError("Confirm that this target is local or explicitly authorized before exploration.");
      return;
    }
    setLoading(true);
    try {
      const res = await api.startWorkflow({
        target_url: targetUrl,
        authorized,
        max_pages: maxPages,
        safe_form_validation: safeFormValidation,
        enable_ai: true,
      });
      setSession(res);
      setHistory((prev) => [res, ...prev.filter((w) => w.id !== res.id)]);
    } catch (err: unknown) {
      setError(getApiErrorMessage(err, "Workflow exploration failed."));
    } finally {
      setLoading(false);
    }
  };

  return (
    <motion.div initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} className="page-shell page-shell--workflows space-y-6">
      <PageHeader
        accent="violet"
        eyebrow="Browser assurance / Journey mapping"
        title="Playwright Workflow Explorer"
        subtitle="Explore authorized local applications to map pages, links, forms, and risky transitions without destructive submissions."
      />

      {error && (
        <div className="rounded-xl border border-red-500/40 bg-red-500/10 px-4 py-3 text-sm text-red-200">{error}</div>
      )}

      <GlassCard>
        <form onSubmit={handleStart} className="space-y-4">
          <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
            <div className="md:col-span-2">
              <label className="mb-1.5 block text-xs uppercase tracking-wider text-[#8792A8]">
                Authorized Local Start URL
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
                Max Pages (1-25)
              </label>
              <input
                type="number"
                min={1}
                max={25}
                value={maxPages}
                onChange={(e) => setMaxPages(Number(e.target.value))}
                className="w-full rounded-xl border border-white/15 bg-[#070910] px-3.5 py-2.5 text-sm focus:border-[#00E5FF] focus:outline-none"
              />
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-6">
            <label className="flex cursor-pointer items-center gap-2 text-xs">
              <input
                type="checkbox"
                checked={safeFormValidation}
                onChange={(e) => setSafeFormValidation(e.target.checked)}
                className="accent-[#00E5FF]"
              />
              Inspect forms & generate safe validation test cases
            </label>
            <label className="flex cursor-pointer items-center gap-2 text-xs text-amber-200">
              <input
                type="checkbox"
                checked={authorized}
                onChange={(e) => setAuthorized(e.target.checked)}
                className="accent-[#00E5FF]"
              />
              Target is local / explicitly authorized for automated exploration
            </label>
          </div>

          <div className="flex flex-wrap gap-3">
            <button
              type="submit"
              disabled={loading}
              className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-[#00E5FF] to-[#2563EB] px-5 py-2.5 text-sm font-semibold text-[#070910] hover:brightness-110 disabled:opacity-60"
            >
              <Play className="h-4 w-4 fill-current" />
              {loading ? "Exploring with Playwright..." : "Start Workflow Exploration"}
            </button>
            <button
              type="button"
              onClick={() => setTargetUrl("http://127.0.0.1:8000/demo-target/")}
              className="rounded-xl border border-white/15 px-4 py-2.5 text-xs font-medium text-[#8792A8] hover:text-[#F5F7FF]"
            >
              Use Built-in Demo Target
            </button>
          </div>
        </form>
      </GlassCard>

      {session && (
        <>
          <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
            <GlassCard className="p-4">
              <div className="text-xs text-[#8792A8]">Pages Visited</div>
              <div className="mt-1 font-display text-2xl font-bold">{session.pages_visited}</div>
            </GlassCard>
            <GlassCard className="p-4">
              <div className="text-xs text-[#8792A8]">Links Discovered</div>
              <div className="mt-1 font-display text-2xl font-bold text-[#00E5FF]">{session.links_discovered}</div>
            </GlassCard>
            <GlassCard className="p-4">
              <div className="text-xs text-[#8792A8]">Forms Identified</div>
              <div className="mt-1 font-display text-2xl font-bold text-[#8B5CF6]">{session.forms_found}</div>
            </GlassCard>
            <GlassCard className="p-4">
              <div className="text-xs text-[#8792A8]">Suspicious Transitions</div>
              <div className="mt-1 font-display text-2xl font-bold text-red-400">
                {session.suspicious_transitions}
              </div>
            </GlassCard>
          </div>

          <GlassCard className="space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="flex items-center gap-2 font-display text-lg font-semibold">
                <GitBranch className="h-4 w-4 text-[#00E5FF]" />
                Workflow Transition Graph
              </h2>
              {session.error_message && (
                <span className="text-xs text-red-300">Error: {session.error_message}</span>
              )}
            </div>
            <WorkflowGraphView nodes={session.nodes} edges={session.edges} />
          </GlassCard>

          <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
            <GlassCard>
              <h2 className="mb-3 font-display text-lg font-semibold">Page & Form Observations</h2>
              <div className="space-y-3">
                {session.observations.map((obs, idx) => (
                  <div
                    key={idx}
                    className={`rounded-xl border p-3.5 text-xs ${
                      obs.suspicious ? "border-red-500/35 bg-red-500/5" : "border-white/10 bg-white/[0.02]"
                    }`}
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-semibold text-[#F5F7FF]">{obs.title}</span>
                      <span className="text-[#8792A8]">
                        {obs.links_count} links · {obs.forms_count} forms
                      </span>
                    </div>
                    <div className="mt-0.5 truncate font-mono text-[11px] text-[#00E5FF]">{obs.page_url}</div>
                    <ul className="mt-2 list-disc space-y-1 pl-4 text-[#8792A8]">
                      {obs.notes.map((n, i) => (
                        <li key={i}>{n}</li>
                      ))}
                    </ul>
                  </div>
                ))}
              </div>
            </GlassCard>

            <GlassCard>
              <h2 className="mb-3 font-display text-lg font-semibold">Reproducible Safe Test Cases</h2>
              <div className="space-y-3">
                {session.test_cases.map((tc) => (
                  <div key={tc.id} className="rounded-xl border border-white/10 bg-white/[0.02] p-3.5 text-xs">
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-mono font-semibold text-[#00E5FF]">
                        {tc.id} · {tc.name}
                      </span>
                      <span
                        className={`rounded-full px-2 py-0.5 text-[10px] font-semibold uppercase ${
                          tc.status === "warning"
                            ? "bg-amber-500/20 text-amber-200"
                            : "bg-emerald-500/20 text-emerald-300"
                        }`}
                      >
                        {tc.status}
                      </span>
                    </div>
                    <p className="mt-1.5 text-[#8792A8]">
                      <strong className="text-[#F5F7FF]">Observed:</strong> {tc.observed_behavior}
                    </p>
                  </div>
                ))}
              </div>
            </GlassCard>
          </div>
        </>
      )}

      {history.length > 1 && (
        <GlassCard>
          <h2 className="mb-3 font-display text-base font-semibold">Previous Workflow Sessions</h2>
          <div className="flex flex-wrap gap-2">
            {history.map((w) => (
              <button
                key={w.id}
                onClick={() => setSession(w)}
                className={`rounded-xl border px-3 py-1.5 text-xs ${
                  session?.id === w.id
                    ? "border-[#00E5FF] bg-[#00E5FF]/15 text-[#00E5FF]"
                    : "border-white/10 bg-white/[0.02] text-[#8792A8]"
                }`}
              >
                {w.target_url} ({w.pages_visited}p)
              </button>
            ))}
          </div>
        </GlassCard>
      )}
    </motion.div>
  );
};
