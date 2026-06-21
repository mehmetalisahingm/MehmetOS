import { FormEvent, useState } from "react";
import { api } from "../api/client";
import type { ApiEnvelope } from "../types";

export function Files() {
  const [root, setRoot] = useState(""); const [query, setQuery] = useState(""); const [rows, setRows] = useState<Record<string, unknown>[]>([]); const [error, setError] = useState("");
  async function search(e: FormEvent) { e.preventDefault(); try { const params = new URLSearchParams({ query }); if (root) params.set("root", root); const r = await api<ApiEnvelope<Record<string, unknown>[]>>(`/files/search?${params}`); setRows(r.tool_results?.[0] || []); setError(""); } catch (err) { setError(err instanceof Error ? err.message : "Hata"); } }
  async function list() { try { const r = await api<ApiEnvelope<Record<string, unknown>[]>>(`/files/list?path=${encodeURIComponent(root)}`); setRows(r.tool_results?.[0] || []); setError(""); } catch (err) { setError(err instanceof Error ? err.message : "Hata"); } }
  return <><header className="page-head"><div><span className="eyebrow">ALLOWED ROOTS ONLY</span><h1>Files</h1><p>Path traversal, symlink kaçışı ve secret dosyalar merkezi policy ile engellenir.</p></div></header><section className="panel"><form className="filter-form" onSubmit={search}><input value={root} onChange={e => setRoot(e.target.value)} placeholder="C:\Users\...\Documents"/><input value={query} onChange={e => setQuery(e.target.value)} placeholder="Dosya adı veya *.py" required/><button>Ara</button><button type="button" className="ghost" onClick={list}>Klasörü listele</button></form>{error && <div className="error">{error}</div>}<div className="file-list">{rows.map((r, i) => <div key={i}><strong>{String(r.name || "item")}</strong><span>{String(r.path || "")}</span><small>{r.is_directory ? "Directory" : "File"}</small></div>)}</div></section></>;
}

