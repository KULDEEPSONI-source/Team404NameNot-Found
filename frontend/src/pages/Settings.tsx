import React, { useEffect, useState } from "react";
import { motion } from "framer-motion";
import { CheckCircle2, Cpu, Play, Save, Shield, XCircle } from "lucide-react";
import { api, getApiErrorMessage } from "../services/api";
import type { SettingsData } from "../types";
import { GlassCard } from "../components/common/GlassCard";
import { useIntro } from "../components/layout/IntroExperience";
import { PageHeader } from "../components/common/PageHeader";

export const Settings: React.FC = () => {
  const { playIntro } = useIntro();
  const [data, setData] = useState<SettingsData | null>(null);
  const [allowedHostsInput, setAllowedHostsInput] = useState("");
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.getSettings().then((res) => {
      setData(res);
      setAllowedHostsInput(res.allowed_hosts.join(", "));
    }).catch((err: unknown) => setError(getApiErrorMessage(err, "Could not load backend configuration.")));
  }, []);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!data) return;
    setSaving(true);
    setMessage(null);
    setError(null);
    try {
      const hosts = allowedHostsInput
        .split(",")
        .map((h) => h.trim())
        .filter(Boolean);
      const updated = await api.updateSettings({
        ollama_base_url: data.ollama_base_url,
        ollama_model: data.ollama_model,
        ollama_enabled: data.ollama_enabled,
        allowed_hosts: hosts,
        allow_localhost_only: data.allow_localhost_only,
        scan_timeout_seconds: data.scan_timeout_seconds,
      });
      setData(updated);
      setAllowedHostsInput(updated.allowed_hosts.join(", "));
      setMessage("Configuration saved and applied.");
    } catch (err: unknown) {
      setError(getApiErrorMessage(err, "Failed to save settings."));
    } finally {
      setSaving(false);
    }
  };

  if (!data) {
    return (
      <div className="p-8 text-sm text-[#8792A8]">
        {error ? <div className="text-red-200">{error}</div> : "Loading platform configuration..."}
      </div>
    );
  }

  const capBadge = (label: string, available: boolean) => (
    <div className="flex items-center justify-between rounded-xl border border-white/10 bg-[#070910]/60 px-3.5 py-2.5 text-xs">
      <span className="font-medium text-[#F5F7FF]">{label}</span>
      {available ? (
        <span className="inline-flex items-center gap-1 text-emerald-400">
          <CheckCircle2 className="h-3.5 w-3.5" /> Available
        </span>
      ) : (
        <span className="inline-flex items-center gap-1 text-amber-300">
          <XCircle className="h-3.5 w-3.5" /> Fallback / Not Installed
        </span>
      )}
    </div>
  );

  return (
    <motion.div initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} className="page-shell page-shell--settings space-y-6">
      <PageHeader
        accent="cyan"
        eyebrow="Platform / Local configuration"
        title="Platform Settings"
        subtitle="Manage local AI enrichment, target authorization guardrails, and scanner runtime limits."
      />

      {message && (
        <div className="rounded-xl border border-emerald-500/40 bg-emerald-500/10 px-4 py-3 text-sm text-emerald-200">
          {message}
        </div>
      )}
      {error && (
        <div className="rounded-xl border border-red-500/40 bg-red-500/10 px-4 py-3 text-sm text-red-200">{error}</div>
      )}

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        <GlassCard className="lg:col-span-7">
          <form onSubmit={handleSave} className="space-y-5">
            <h2 className="flex items-center gap-2 font-display text-lg font-semibold">
              <Cpu className="h-4 w-4 text-[#00E5FF]" />
              AI Provider & Security Guardrails
            </h2>

            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <div>
                <label className="mb-1.5 block text-xs uppercase tracking-wider text-[#8792A8]">
                  Local Ollama Base URL
                </label>
                <input
                  value={data.ollama_base_url}
                  onChange={(e) => setData({ ...data, ollama_base_url: e.target.value })}
                  className="w-full rounded-xl border border-white/15 bg-[#070910] px-3.5 py-2.5 text-sm focus:border-[#00E5FF] focus:outline-none"
                />
              </div>
              <div>
                <label className="mb-1.5 block text-xs uppercase tracking-wider text-[#8792A8]">
                  Local Ollama Model Name
                </label>
                <input
                  value={data.ollama_model}
                  onChange={(e) => setData({ ...data, ollama_model: e.target.value })}
                  className="w-full rounded-xl border border-white/15 bg-[#070910] px-3.5 py-2.5 text-sm focus:border-[#00E5FF] focus:outline-none"
                />
                {data.ai_provider === "ollama" && data.available_models.length > 0 && (
                  <div className="mt-1.5 flex flex-wrap gap-1.5">
                    {data.available_models.map((m) => (
                      <button
                        type="button"
                        key={m}
                        onClick={() => setData({ ...data, ollama_model: m })}
                        className="rounded bg-white/10 px-2 py-0.5 font-mono text-[10px] text-[#00E5FF] hover:bg-white/20"
                      >
                        {m}
                      </button>
                    ))}
                  </div>
                )}
              </div>
            </div>

            <div>
              <label className="mb-1.5 block text-xs uppercase tracking-wider text-[#8792A8]">
                Allowlisted Target Hosts (comma-separated)
              </label>
              <input
                value={allowedHostsInput}
                onChange={(e) => setAllowedHostsInput(e.target.value)}
                className="w-full rounded-xl border border-white/15 bg-[#070910] px-3.5 py-2.5 text-sm focus:border-[#00E5FF] focus:outline-none"
              />
            </div>

            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <div>
                <label className="mb-1.5 block text-xs uppercase tracking-wider text-[#8792A8]">
                  Scan Timeout (seconds)
                </label>
                <input
                  type="number"
                  min={15}
                  max={600}
                  value={data.scan_timeout_seconds}
                  onChange={(e) => setData({ ...data, scan_timeout_seconds: Number(e.target.value) })}
                  className="w-full rounded-xl border border-white/15 bg-[#070910] px-3.5 py-2.5 text-sm focus:border-[#00E5FF] focus:outline-none"
                />
              </div>
            </div>

            <div className="space-y-2.5">
              <label className="flex cursor-pointer items-center gap-2.5 text-xs">
                <input
                  type="checkbox"
                  checked={data.ollama_enabled}
                  onChange={(e) => setData({ ...data, ollama_enabled: e.target.checked })}
                  className="accent-[#00E5FF]"
                />
                Enable AI finding explanations (uses deterministic guidance if the provider is unavailable)
              </label>
              <label className="flex cursor-pointer items-center gap-2.5 text-xs">
                <input
                  type="checkbox"
                  checked={data.allow_localhost_only}
                  onChange={(e) => setData({ ...data, allow_localhost_only: e.target.checked })}
                  className="accent-[#00E5FF]"
                />
                Restrict API Lab & Playwright browser exploration strictly to localhost
              </label>
            </div>
            <p className="text-xs leading-relaxed text-[#8792A8]">
              Hosted AI is configured with backend-only environment variables. API keys are never sent to this page or
              exposed through Vite variables.
            </p>

            <button
              type="submit"
              disabled={saving}
              className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-[#00E5FF] to-[#2563EB] px-5 py-2.5 text-sm font-semibold text-[#070910] hover:brightness-110 disabled:opacity-60"
            >
              <Save className="h-4 w-4" />
              {saving ? "Saving..." : "Save Configuration"}
            </button>
          </form>
        </GlassCard>

        <GlassCard className="space-y-3 lg:col-span-5">
          <h2 className="mb-2 flex items-center gap-2 font-display text-lg font-semibold">
            <Shield className="h-4 w-4 text-[#8B5CF6]" />
            Runtime Tool Capabilities
          </h2>
          {capBadge(`AI Provider (${data.ai_provider})`, data.ai_available)}
          <p className="rounded-xl border border-white/10 bg-[#070910]/60 px-3.5 py-2.5 text-xs leading-relaxed text-[#8792A8]">
            {data.ai_status} Active model: {data.ai_model || "not configured"}.
          </p>
          {capBadge("Bandit Python Analyzer", data.bandit_available)}
          {capBadge("Semgrep Pattern Engine", data.semgrep_available)}
          {capBadge("Playwright Browser Engine", data.playwright_available)}
          <p className="pt-2 text-xs leading-relaxed text-[#8792A8]">
            When optional CLI tools or Ollama are unavailable on the host, BugHunter automatically continues using its
            built-in AST, secret, dependency, and deterministic remediation engines.
          </p>
          <div className="border-t border-white/10 pt-4">
            <h3 className="text-sm font-semibold">Interface introduction</h3>
            <p className="mt-1 text-xs leading-relaxed text-[#8792A8]">
              Replay the workspace construction sequence. You can skip it at any time.
            </p>
            <button
              type="button"
              onClick={playIntro}
              className="mt-3 inline-flex items-center gap-2 rounded-xl border border-white/15 bg-white/[0.04] px-3.5 py-2 text-xs font-medium text-[#F5F7FF] transition hover:border-[#00E5FF]/40"
            >
              <Play className="h-3.5 w-3.5" />
              Replay introduction
            </button>
          </div>
        </GlassCard>
      </div>
    </motion.div>
  );
};
