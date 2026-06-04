import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import api from "../utils/api";
import { saveSession } from "../utils/auth";

function Login() {
  const navigate = useNavigate();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError(""); setLoading(true);
    try {
      const res = await api.post("/auth/login", { username, password });
      saveSession(res.data.token, res.data.user);
      navigate("/");
    } catch (err) {
      setError(err.response?.data?.error || "Erişim reddedildi");
    } finally { setLoading(false); }
  };

  return (
    <div className="login-wrap">
      <form className="login-card" onSubmit={handleSubmit}>
        <div className="login-card__brand">
          <div className="login-card__logo">A</div>
          <div>
            <h1>App<span style={{ color: "var(--accent)" }}>Aware</span></h1>
            <div className="login-card__sub">SEC.AWARENESS // v1.0</div>
          </div>
        </div>

        <div className="mono text-xs text-muted" style={{ marginBottom: 18, letterSpacing: "0.05em" }}>
          $ &gt; secure_authenticate --user
        </div>

        <label htmlFor="u">Kullanıcı Adı</label>
        <input id="u" type="text" value={username} onChange={(e) => setUsername(e.target.value)} autoFocus required autoComplete="username" />

        <label htmlFor="p">Parola</label>
        <input id="p" type="password" value={password} onChange={(e) => setPassword(e.target.value)} required autoComplete="current-password" />

        {error && <div className="alert alert-error mt-3">{error}</div>}

        <button type="submit" className="btn btn-primary btn-lg w-full mt-4" disabled={loading}>
          {loading ? "Bağlanıyor..." : "▶  Sisteme Giriş"}
        </button>

        <div className="login-card__hint">
          demo: <strong>admin</strong> / <strong>Admin123!</strong>
        </div>
      </form>
    </div>
  );
}

export default Login;
