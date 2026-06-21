import { StatCard } from "../components/StatCard";
import { useApi } from "../hooks/useApi";
import type { ApiEnvelope, SystemStatus } from "../types";

const empty: SystemStatus = { cpu_percent: 0, memory: { percent: 0, used_bytes: 0, total_bytes: 0 }, disk: { percent: 0, used_bytes: 0, total_bytes: 0 }, uptime_seconds: 0, uptime_human: "—", process_count: 0 };
const gb = (n: number) => `${(n / 1024 ** 3).toFixed(1)} GB`;

export function Dashboard() {
  const { data, loading, error, refresh } = useApi<ApiEnvelope<SystemStatus>>("/system/status", { type: "answer", message: "", tool_results: [empty] });
  const status = data.tool_results?.[0] || empty;
  return <><header className="page-head"><div><span className="eyebrow">SYSTEM OVERVIEW</span><h1>Dashboard</h1><p>Bu cihazın salt-okunur çalışma durumu.</p></div><button className="ghost" onClick={refresh}>Yenile</button></header>{error && <div className="error">{error}</div>}
    <section className="stats"><StatCard label="CPU" value={`${status.cpu_percent.toFixed(1)}%`} detail="Anlık kullanım"/><StatCard label="RAM" value={`${status.memory.percent.toFixed(1)}%`} detail={`${gb(status.memory.used_bytes)} / ${gb(status.memory.total_bytes)}`} tone="violet"/><StatCard label="Disk" value={`${status.disk.percent.toFixed(1)}%`} detail={`${gb(status.disk.used_bytes)} / ${gb(status.disk.total_bytes)}`} tone="amber"/><StatCard label="Processes" value={String(status.process_count)} detail="Çalışan süreç" tone="green"/></section>
    <section className="panel"><div className="row between"><div><span className="eyebrow">SECURITY POSTURE</span><h2>Güvenli varsayılanlar aktif</h2></div><span className="badge ok">STRICT</span></div><div className="checks"><span>✓ Localhost bind</span><span>✓ Approval gate</span><span>✓ Command allowlist</span><span>✓ Audit logging</span><span>✓ Secret masking</span><span>✓ Path isolation</span></div><p className="muted">Uptime: {loading ? "yükleniyor" : status.uptime_human}</p></section>
  </>;
}

