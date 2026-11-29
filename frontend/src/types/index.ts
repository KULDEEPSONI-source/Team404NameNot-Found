export type RobotState = "idle" | "scanning" | "analysing" | "vulnerability_found" | "completed";

export type Severity = "Critical" | "High" | "Medium" | "Low" | "Informational";

export type FindingStatus = "open" | "resolved" | "ignored" | "false_positive";

export interface AgentLogEntry {
  timestamp: string;
  level: string;
  stage: string;
  message: string;
}

export interface AgentTimelineEntry {
  timestamp: string;
  state: RobotState;
  stage: string;
  task: string;
  progress: number;
}

export interface AgentStatus {
  state: RobotState;
  current_task: string;
  current_stage: string;
  progress: number;
  active_scan_id: string | null;
  logs: AgentLogEntry[];
  timeline: AgentTimelineEntry[];
  stats?: {
    total_scans: number;
    total_findings: number;
    open_critical: number;
  };
}

export interface ScanSummary {
  id: string;
  scan_type: string;
  target: string;
  status: string;
  progress: number;
  current_stage: string;
  files_scanned: number;
  endpoints_discovered: number;
  security_score: number;
  ai_enriched: boolean;
  ai_model: string | null;
  is_demo: boolean;
  findings_count: number;
  critical_count: number;
  high_count: number;
  created_at: string;
  started_at: string | null;
  completed_at: string | null;
}

export interface ScanDetail extends ScanSummary {
  summary: string | null;
  error_message: string | null;
  config: Record<string, unknown>;
  severity_breakdown: Record<string, number>;
}

export interface Finding {
  id: string;
  finding_code: string;
  scan_id: string;
  title: string;
  category: string;
  severity: Severity;
  confidence: string;
  cwe_id: string | null;
  tool: string;
  file_or_endpoint: string;
  line_number: number | null;
  description: string;
  evidence: string;
  reproduction: string;
  remediation: string;
  fix_code_example: string | null;
  ai_explanation: string | null;
  status: FindingStatus;
  is_demo: boolean;
  created_at: string;
}

export interface DashboardStats {
  total_scans: number;
  vulnerabilities_discovered: number;
  critical_findings: number;
  resolved_findings: number;
  security_score: number;
  severity_distribution: { name: string; value: number }[];
  scan_activity: { id: string; label: string; findings: number; score: number; is_demo: boolean }[];
  recent_scans: {
    id: string;
    scan_type: string;
    target: string;
    status: string;
    progress: number;
    security_score: number;
    findings_count: number;
    is_demo: boolean;
    created_at: string;
  }[];
  latest_findings: {
    id: string;
    finding_code: string;
    title: string;
    severity: Severity;
    confidence: string;
    file_or_endpoint: string;
    tool: string;
    status: FindingStatus;
    is_demo: boolean;
    created_at: string;
  }[];
  agent_status: AgentStatus;
}

export interface EndpointCheckResult {
  url: string;
  path: string;
  method: string;
  status_code: number;
  content_type: string | null;
  response_time_ms: number;
  missing_security_headers: string[];
  present_security_headers: Record<string, string>;
  auth_required_observed: boolean | null;
  input_validation_notes: string[];
  findings_created: number;
}

export interface ApiDiscoverResponse {
  scan_id: string;
  target_url: string;
  endpoints_discovered: number;
  endpoints: EndpointCheckResult[];
  findings_count: number;
  summary: string;
}

export interface WorkflowGraphNode {
  id: string;
  label: string;
  node_type: string;
  url: string;
  status_code: number | null;
}

export interface WorkflowGraphEdge {
  source: string;
  target: string;
  label: string;
  suspicious: boolean;
}

export interface WorkflowSession {
  id: string;
  scan_id: string | null;
  target_url: string;
  status: string;
  pages_visited: number;
  links_discovered: number;
  forms_found: number;
  suspicious_transitions: number;
  is_demo: boolean;
  nodes: WorkflowGraphNode[];
  edges: WorkflowGraphEdge[];
  observations: {
    page_url: string;
    title: string;
    links_count: number;
    forms_count: number;
    notes: string[];
    suspicious: boolean;
  }[];
  test_cases: {
    id: string;
    name: string;
    steps: string[];
    expected_safe_behavior: string;
    observed_behavior: string;
    status: string;
  }[];
  error_message: string | null;
  created_at: string;
  completed_at: string | null;
}

export interface SettingsData {
  ollama_base_url: string;
  ollama_model: string;
  ollama_enabled: boolean;
  ai_provider: string;
  ai_model: string;
  ai_available: boolean;
  ai_status: string;
  allowed_hosts: string[];
  allow_localhost_only: boolean;
  scan_timeout_seconds: number;
  ollama_available: boolean;
  available_models: string[];
  semgrep_available: boolean;
  bandit_available: boolean;
  playwright_available: boolean;
}
