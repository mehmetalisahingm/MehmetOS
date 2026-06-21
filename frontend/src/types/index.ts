export interface ApiEnvelope<T = unknown> {
  type: "answer" | "approval_required";
  message: string;
  tool_results?: T[];
  approval?: Approval;
}

export interface Approval {
  id: string;
  action_type?: string;
  tool_name?: string;
  summary: string;
  risk_level: string;
  params?: Record<string, unknown>;
  status?: string;
  expires_at: string;
  created_at?: string;
  reversible?: boolean;
}

export interface SystemStatus {
  cpu_percent: number;
  memory: { percent: number; used_bytes: number; total_bytes: number };
  disk: { percent: number; used_bytes: number; total_bytes: number };
  uptime_seconds: number;
  uptime_human: string;
  process_count: number;
}

export interface ProcessInfo {
  pid: number;
  name: string;
  username?: string;
  cpu_percent: number;
  memory_percent: number;
  protected: boolean;
}

