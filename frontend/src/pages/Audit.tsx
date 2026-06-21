import { useApi } from "../hooks/useApi";

export function Audit() {
  const { data, error, refresh } = useApi<Record<string, unknown>[]>("/audit/logs", []);
  return <><header className="page-head"><div><span className="eyebrow">IMMUTABLE-STYLE EVENT TRAIL</span><h1>Audit Logs</h1><p>Kim, neyi, hangi risk seviyesiyle ve hangi sonuçla yaptı?</p></div><button className="ghost" onClick={refresh}>Yenile</button></header>{error && <div className="error">{error}</div>}<section className="panel table-wrap"><table><thead><tr><th>Zaman</th><th>Action</th><th>Risk</th><th>Status</th><th>Özet</th><th>Süre</th></tr></thead><tbody>{data.map((row, i) => <tr key={String(row.id || i)}><td>{new Date(String(row.timestamp)).toLocaleString("tr-TR")}</td><td>{String(row.action_type)}</td><td><span className="badge">{String(row.risk_level)}</span></td><td>{String(row.status)}</td><td>{String(row.summary)}</td><td>{row.duration_ms ? `${row.duration_ms} ms` : "—"}</td></tr>)}</tbody></table></section></>;
}

