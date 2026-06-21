import { useState } from "react";
import { api } from "../api/client";
import { useApi } from "../hooks/useApi";
import type { ApiEnvelope, ProcessInfo } from "../types";

export function Processes() {
  const { data, error, refresh } = useApi<ApiEnvelope<ProcessInfo[]>>("/system/processes", { type: "answer", message: "", tool_results: [[]] });
  const [notice, setNotice] = useState(""); const rows = data.tool_results?.[0] || [];
  async function requestKill(pid: number) { try { const r = await api<ApiEnvelope>(`/system/processes/${pid}/kill-request`, { method: "POST" }); setNotice(r.message); } catch (e) { setNotice(e instanceof Error ? e.message : "İstek başarısız"); } }
  return <><header className="page-head"><div><span className="eyebrow">READ ONLY INVENTORY</span><h1>Processes</h1><p>Sistem süreçleri korunur; sonlandırma her zaman approval ister.</p></div><button className="ghost" onClick={refresh}>Yenile</button></header>{error && <div className="error">{error}</div>}{notice && <div className="notice">{notice}</div>}<section className="panel table-wrap"><table><thead><tr><th>Process</th><th>PID</th><th>CPU</th><th>RAM</th><th>Durum</th><th /></tr></thead><tbody>{rows.map(p => <tr key={p.pid}><td><strong>{p.name}</strong><small>{p.username}</small></td><td>{p.pid}</td><td>{p.cpu_percent}%</td><td>{p.memory_percent}%</td><td>{p.protected ? <span className="badge">Protected</span> : "User"}</td><td>{!p.protected && <button className="small danger" onClick={() => requestKill(p.pid)}>Kill request</button>}</td></tr>)}</tbody></table></section></>;
}

