import { useApi } from "../hooks/useApi";

export function Settings() {
  const { data, error } = useApi<Record<string, unknown>>("/settings", {});
  return <><header className="page-head"><div><span className="eyebrow">ENV-MANAGED</span><h1>Settings</h1><p>MVP’de güvenlik ayarları yalnızca yerel `.env` üzerinden değiştirilir.</p></div></header>{error && <div className="error">{error}</div>}<section className="settings-grid">{Object.entries(data).map(([key, value]) => <article className="panel" key={key}><span className="eyebrow">{key.replaceAll("_", " ")}</span><strong>{Array.isArray(value) ? value.join(" · ") : String(value)}</strong></article>)}</section><section className="panel warning"><h2>Remote access kapalı</h2><p>Uygulama otomatik tunnel veya public port açmaz. Uzak erişim öncesinde `docs/REMOTE_ACCESS.md` rehberini uygulayın.</p></section></>;
}

