import { NavLink, Outlet, useNavigate } from "react-router-dom";
import { clearToken } from "../api/client";

const links = [
  ["/", "Dashboard"], ["/chat", "Chat"], ["/processes", "Processes"],
  ["/files", "Files"], ["/projects", "Projects"], ["/approvals", "Approvals"],
  ["/audit", "Audit Logs"], ["/settings", "Settings"],
];

export function Layout() {
  const navigate = useNavigate();
  return <div className="shell">
    <aside className="sidebar">
      <div className="brand"><span className="brand-mark">M</span><div><strong>MehmetOS</strong><small>SECURE AGENT</small></div></div>
      <nav>{links.map(([to, label]) => <NavLink key={to} to={to} end={to === "/"}>{label}</NavLink>)}</nav>
      <div className="security-stamp"><span className="pulse" /> Localhost · Strict mode</div>
      <button className="ghost" onClick={() => { clearToken(); navigate("/login"); }}>Oturumu kapat</button>
    </aside>
    <main className="content"><Outlet /></main>
  </div>;
}

