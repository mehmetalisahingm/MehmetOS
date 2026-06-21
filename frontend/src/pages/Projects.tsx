import { FormEvent, useState } from "react";
import { api } from "../api/client";
import type { ApiEnvelope } from "../types";

export function Projects() {
  const [path, setPath] = useState(""); const [result, setResult] = useState<unknown>(); const [notice, setNotice] = useState("");
  async function analyze(e: FormEvent) { e.preventDefault(); try { const r = await api<ApiEnvelope>("/projects/analyze", { method: "POST", body: JSON.stringify({ project_path: path }) }); setResult(r.tool_results?.[0]); setNotice(""); } catch (err) { setNotice(err instanceof Error ? err.message : "Hata"); } }
  async function tests() { try { const r = await api<ApiEnvelope>("/projects/run-tests-request", { method: "POST", body: JSON.stringify({ project_path: path }) }); setNotice(`${r.message} Approval: ${r.approval?.id || "—"}`); } catch (err) { setNotice(err instanceof Error ? err.message : "Hata"); } }
  return <><header className="page-head"><div><span className="eyebrow">SAFE METADATA</span><h1>Projects</h1><p>Proje tipini analiz edin; test çalıştırmayı ayrı olarak onaya gönderin.</p></div></header><section className="panel"><form className="filter-form" onSubmit={analyze}><input value={path} onChange={e => setPath(e.target.value)} placeholder="İzinli proje yolu" required/><button>Analiz et</button><button type="button" className="danger" onClick={tests} disabled={!path}>Pytest onayı iste</button></form>{notice && <div className="notice">{notice}</div>}{result !== undefined && <pre className="result">{JSON.stringify(result, null, 2)}</pre>}</section></>;
}
