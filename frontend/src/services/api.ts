import axios from "axios";
import type {
  AgentStatus,
  ApiDiscoverResponse,
  DashboardStats,
  Finding,
  FindingStatus,
  ScanDetail,
  ScanSummary,
  SettingsData,
  WorkflowSession,
} from "../types";

const configuredApiUrl = import.meta.env.VITE_API_URL?.trim();
const apiUrl = configuredApiUrl || (import.meta.env.DEV ? "http://127.0.0.1:8000" : "");

if (!apiUrl) {
  throw new Error("VITE_API_URL must be configured for production.");
}

export const API_BASE_URL = apiUrl.replace(/\/+$/, "").replace(/\/api$/i, "");

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 60000,
});

export function getApiErrorMessage(error: unknown, fallback: string): string {
  if (!axios.isAxiosError(error)) return fallback;

  const detail: unknown = error.response?.data?.detail;
  if (typeof detail === "string" && detail.trim()) return detail;
  if (Array.isArray(detail)) {
    const messages = detail
      .map((item: unknown) => {
        if (typeof item === "string") return item;
        if (!item || typeof item !== "object" || !("msg" in item) || typeof item.msg !== "string") return "";
        const location =
          "loc" in item && Array.isArray(item.loc)
            ? item.loc.filter((part) => part !== "body").join(".")
            : "";
        return location ? `${location}: ${item.msg}` : item.msg;
      })
      .filter(Boolean);
    if (messages.length) return messages.join("; ");
  }
  return fallback;
}

export const api = {
  health: () => apiClient.get("/api/health").then((r) => r.data),
  getDashboardStats: () => apiClient.get<DashboardStats>("/api/dashboard/stats").then((r) => r.data),
  getAgentStatus: () => apiClient.get<AgentStatus>("/api/agent/status").then((r) => r.data),

  inspectDirectory: (path: string) =>
    apiClient
      .post<{ resolved_path: string; total_files: number; files: { relative_path: string; extension: string; size_bytes: number }[] }>(
        "/api/scans/inspect-directory",
        { path }
      )
      .then((r) => r.data),

  startScan: (payload: {
    scan_type: "code" | "demo";
    target: string;
    project_name?: string;
    authorized: boolean;
    enable_semgrep?: boolean;
    enable_bandit?: boolean;
    enable_ai?: boolean;
  }) => apiClient.post<ScanSummary>("/api/scans", payload).then((r) => r.data),

  uploadZipAndScan: (formData: FormData) =>
    apiClient
      .post<ScanSummary>("/api/scans/upload-zip", formData, {
        headers: { "Content-Type": "multipart/form-data" },
      })
      .then((r) => r.data),

  listScans: () => apiClient.get<ScanSummary[]>("/api/scans").then((r) => r.data),
  getScan: (scanId: string) => apiClient.get<ScanDetail>(`/api/scans/${scanId}`).then((r) => r.data),
  stopScan: (scanId: string) => apiClient.post<ScanSummary>(`/api/scans/${scanId}/stop`).then((r) => r.data),

  listFindings: (params?: { severity?: string; status?: string; scan_id?: string; search?: string }) =>
    apiClient.get<Finding[]>("/api/findings", { params }).then((r) => r.data),
  getFinding: (id: string) => apiClient.get<Finding>(`/api/findings/${id}`).then((r) => r.data),
  updateFindingStatus: (id: string, status: FindingStatus) =>
    apiClient.patch<Finding>(`/api/findings/${id}/status`, { status }).then((r) => r.data),

  discoverApi: (payload: {
    target_url: string;
    authorized: boolean;
    openapi_url?: string;
    candidate_paths?: string[];
    test_account_header?: string;
    test_account_token?: string;
    run_safe_input_checks?: boolean;
    enable_ai?: boolean;
  }) => apiClient.post<ApiDiscoverResponse>("/api/api-security/discover", payload).then((r) => r.data),

  startWorkflow: (payload: {
    target_url: string;
    authorized: boolean;
    max_pages?: number;
    safe_form_validation?: boolean;
    enable_ai?: boolean;
  }) => apiClient.post<WorkflowSession>("/api/workflows/start", payload).then((r) => r.data),
  listWorkflows: () => apiClient.get<WorkflowSession[]>("/api/workflows").then((r) => r.data),
  getWorkflow: (id: string) => apiClient.get<WorkflowSession>(`/api/workflows/${id}`).then((r) => r.data),

  getSettings: () => apiClient.get<SettingsData>("/api/settings").then((r) => r.data),
  updateSettings: (payload: Omit<SettingsData, "ai_provider" | "ai_model" | "ai_available" | "ai_status" | "ollama_available" | "available_models" | "semgrep_available" | "bandit_available" | "playwright_available">) =>
    apiClient.put<SettingsData>("/api/settings", payload).then((r) => r.data),

  reportUrl: (scanId: string, format: "json" | "html" | "pdf") =>
    `${API_BASE_URL}/api/reports/${scanId}/${format}`,
};
