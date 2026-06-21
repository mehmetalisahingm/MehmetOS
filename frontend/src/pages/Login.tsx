import { FormEvent, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { api, setToken } from "../api/client";

export function Login() {
  const [setup, setSetup] = useState(false);
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const navigate = useNavigate();
  useEffect(() => { api<{ setup_required: boolean }>("/auth/setup-status").then(x => setSetup(x.setup_required)).catch(e => setError(e.message)); }, []);
  async function submit(event: FormEvent) {
    event.preventDefault(); setError("");
    try {
      const result = await api<{ access_token: string }>(setup ? "/auth/setup" : "/auth/login", { method: "POST", body: JSON.stringify({ username, password }) });
      setToken(result.access_token); navigate("/");
    } catch (err) { setError(err instanceof Error ? err.message : "Giriş başarısız"); }
  }
  return <main className="login-page"><section className="login-card">
    <div className="brand large"><span className="brand-mark">M</span><div><strong>MehmetOS</strong><small>SECURE PERSONAL AGENT</small></div></div>
    <h1>{setup ? "Güvenli ilk kurulum" : "Yönetim paneli"}</h1>
    <p>{setup ? "İlk ve tek yönetici hesabını oluşturun. Parola en az 12 karakter olmalıdır." : "Yerel MehmetOS oturumunuzu açın."}</p>
    <form onSubmit={submit}><label>Kullanıcı adı<input value={username} onChange={e => setUsername(e.target.value)} minLength={3} required autoComplete="username" /></label><label>Parola<input type="password" value={password} onChange={e => setPassword(e.target.value)} minLength={12} required autoComplete={setup ? "new-password" : "current-password"} /></label>{error && <div className="error">{error}</div>}<button type="submit">{setup ? "Yönetici oluştur" : "Giriş yap"}</button></form>
    <div className="security-stamp"><span className="pulse" /> 127.0.0.1 · Dış ağa kapalı</div>
  </section></main>;
}

