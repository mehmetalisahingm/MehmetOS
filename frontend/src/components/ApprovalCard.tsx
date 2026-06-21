import type { Approval } from "../types";

export function ApprovalCard({ item, onApprove, onReject }: { item: Approval; onApprove?: () => void; onReject?: () => void }) {
  return <article className="approval-card">
    <div className="row between"><span className="risk">{item.risk_level}</span><span className="status">{item.status || "pending"}</span></div>
    <h3>{item.summary}</h3>
    <dl><dt>Tool</dt><dd>{item.tool_name || item.action_type || "—"}</dd><dt>Geri alınabilir</dt><dd>{item.reversible ? "Evet" : "Hayır / garanti değil"}</dd><dt>Son geçerlilik</dt><dd>{new Date(item.expires_at).toLocaleString("tr-TR")}</dd></dl>
    {item.params && <pre>{JSON.stringify(item.params, null, 2)}</pre>}
    {onApprove && onReject && <div className="row"><button className="danger" onClick={onApprove}>Onayla ve çalıştır</button><button className="ghost" onClick={onReject}>Reddet</button></div>}
  </article>;
}

