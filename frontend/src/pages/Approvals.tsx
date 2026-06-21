import { api } from "../api/client";
import { ApprovalCard } from "../components/ApprovalCard";
import { useApi } from "../hooks/useApi";
import type { Approval } from "../types";

export function Approvals() {
  const { data, error, refresh } = useApi<Approval[]>("/approvals", []);
  async function act(id: string, action: "approve" | "reject") { await api(`/approvals/${id}/${action}`, { method: "POST" }); await refresh(); }
  return <><header className="page-head"><div><span className="eyebrow">HUMAN-IN-THE-LOOP</span><h1>Approvals</h1><p>Parametre hash’i onay ile yürütme arasında değişikliği engeller.</p></div><button className="ghost" onClick={refresh}>Yenile</button></header>{error && <div className="error">{error}</div>}<section className="approval-grid">{data.map(item => <ApprovalCard key={item.id} item={item} onApprove={item.status === "pending" ? () => act(item.id, "approve") : undefined} onReject={item.status === "pending" ? () => act(item.id, "reject") : undefined}/>)}</section>{data.length === 0 && <div className="empty panel">Approval kaydı yok.</div>}</>;
}

