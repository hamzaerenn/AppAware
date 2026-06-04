import React, { useEffect, useState } from "react";
import api from "../utils/api";

function Dashboard() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [calculating, setCalculating] = useState(false);
  const [awarenessW, setAwarenessW] = useState(0.6);

  const load = async () => {
    setLoading(true);
    try { const r = await api.get("/maturity/latest"); setData(r.data); }
    catch (e) { setError(e.response?.data?.error || "Yüklenemedi"); }
    finally { setLoading(false); }
  };
  useEffect(() => { load(); }, []);

  const recalculate = async () => {
    setCalculating(true); setError("");
    try {
      await api.post("/maturity/calculate", { awareness_weight: awarenessW, risk_weight: 1 - awarenessW });
      await load();
    } catch (e) { setError(e.response?.data?.error || "Hesaplama başarısız"); }
    finally { setCalculating(false); }
  };

  if (loading) return <div className="page"><p className="mono text-muted">$ loading...</p></div>;

  const totalEvents = (data?.risk_breakdown || []).reduce((s, r) => s + parseInt(r.cnt), 0);
  const corp = data?.corporate_score || 0;

  return (
    <div className="page">
      <div className="page-header">
        <div>
          <div className="mono text-xs" style={{ color: "var(--accent)", letterSpacing: "0.1em", textTransform: "uppercase" }}>// maturity_engine</div>
          <h2 style={{ marginTop: 4 }}>Kurumsal Olgunluk</h2>
          <p className="text-soft mono text-xs">
            {data?.last_calculated ? `last_calc=${new Date(data.last_calculated).toISOString()}` : "no_data"}
          </p>
        </div>
        <div style={{ display: "flex", alignItems: "center", gap: 12, background: "var(--bg-elevated)", border: "1px solid var(--border)", borderRadius: 8, padding: "10px 14px" }}>
          <span className="mono text-xs text-muted">aw=<span style={{ color: "var(--accent)" }}>{(awarenessW * 100).toFixed(0)}</span> rw=<span style={{ color: "var(--violet)" }}>{((1 - awarenessW) * 100).toFixed(0)}</span></span>
          <input type="range" min="0" max="1" step="0.1" value={awarenessW} onChange={(e) => setAwarenessW(parseFloat(e.target.value))} style={{ width: 120 }} />
          <button className="btn btn-primary btn-sm" onClick={recalculate} disabled={calculating}>
            {calculating ? "exec..." : "▶ recompute"}
          </button>
        </div>
      </div>

      {error && <div className="alert alert-error">{error}</div>}

      <div className="grid grid-3">
        <BigGauge value={corp} label="Kurumsal Olgunluk" />
        <Stat label="Hesaplanan Kullanıcı" value={data?.user_count || 0} accent="var(--lime)" />
        <Stat label="Risk Olayı (90 gün)" value={totalEvents} accent="var(--rose)" />
      </div>

      <div className="grid grid-2 mt-4">
        <Section title="Departman Skorları" tag="depts">
          {(!data?.departments || data.departments.length === 0) ? (
            <p className="text-muted text-sm mono">// no data</p>
          ) : (
            <table className="table">
              <thead><tr><th>Departman</th><th>Kullanıcı</th><th>Skor</th></tr></thead>
              <tbody>
                {data.departments.map((d) => (
                  <tr key={d.department_id}>
                    <td className="font-semibold">{d.department_name}</td>
                    <td className="mono text-soft">{d.user_count}</td>
                    <td><Bar value={parseFloat(d.dept_score) || 0} /></td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </Section>

        <Section title="Risk Kategorileri" tag="dsea / 90d">
          {(!data?.risk_breakdown || data.risk_breakdown.length === 0) ? (
            <p className="text-muted text-sm mono">// no events</p>
          ) : (
            <table className="table">
              <thead><tr><th>Kategori</th><th>Olay</th><th>Severity Σ</th></tr></thead>
              <tbody>
                {data.risk_breakdown.map((r, i) => (
                  <tr key={i}>
                    <td>{r.event_category}</td>
                    <td className="mono text-soft">{r.cnt}</td>
                    <td><span className="badge badge-warning">{r.sev_total}</span></td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </Section>
      </div>

      <Section className="mt-4" title="Kullanıcı Skorları" tag="weakest_first">
        {(!data?.users || data.users.length === 0) ? (
          <p className="text-muted text-sm mono">// run recompute to populate</p>
        ) : (
          <table className="table">
            <thead><tr><th>Kullanıcı</th><th>Departman</th><th style={{ width: "40%" }}>Olgunluk</th></tr></thead>
            <tbody>
              {data.users.map((u) => (
                <tr key={u.maturity_id}>
                  <td className="font-semibold">{u.username}</td>
                  <td className="text-soft">{u.department_name || "—"}</td>
                  <td><Bar value={parseFloat(u.integrated_score) || 0} /></td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Section>
    </div>
  );
}

function Stat({ label, value, suffix, accent }) {
  return (
    <div className="card" style={{ position: "relative", overflow: "hidden" }}>
      <div style={{ position: "absolute", top: 0, left: 0, right: 0, height: 2, background: accent, opacity: 0.8 }} />
      <div className="card__title">{label}</div>
      <div className="card__value" style={{ color: accent }}>{value}{suffix && <span className="text-muted text-sm">{suffix}</span>}</div>
    </div>
  );
}

function BigGauge({ value, label }) {
  const v = Math.max(0, Math.min(100, value));
  const color = v >= 75 ? "var(--lime)" : v >= 50 ? "var(--amber)" : "var(--rose)";
  return (
    <div className="card card--padded-lg" style={{ display: "flex", alignItems: "center", gap: 22, position: "relative", overflow: "hidden", borderColor: "var(--border-glow)", boxShadow: "var(--shadow-glow)" }}>
      <div style={{ position: "relative", width: 110, height: 110 }}>
        <svg viewBox="0 0 36 36" style={{ width: "100%", height: "100%", transform: "rotate(-90deg)" }}>
          <path d="M18 2.0845 a 15.9155 15.9155 0 0 1 0 31.831 a 15.9155 15.9155 0 0 1 0 -31.831"
            fill="none" stroke="var(--bg-muted)" strokeWidth="3" />
          <path d="M18 2.0845 a 15.9155 15.9155 0 0 1 0 31.831 a 15.9155 15.9155 0 0 1 0 -31.831"
            fill="none" stroke={color} strokeWidth="3" strokeDasharray={`${v}, 100`} strokeLinecap="round"
            style={{ filter: `drop-shadow(0 0 6px ${color})`, transition: "stroke-dasharray 0.4s ease" }} />
        </svg>
        <div style={{ position: "absolute", inset: 0, display: "grid", placeItems: "center" }}>
          <div className="mono" style={{ fontSize: 24, fontWeight: 700, color: color }}>{v.toFixed(0)}</div>
        </div>
      </div>
      <div>
        <div className="card__title">{label}</div>
        <div className="mono" style={{ fontSize: 26, fontWeight: 700, marginTop: 4, color }}>
          {v.toFixed(1)}<span className="text-muted text-sm" style={{ fontWeight: 400 }}>/100</span>
        </div>
        <div className="mono text-xs text-soft mt-2" style={{ letterSpacing: "0.05em" }}>
          status: {v >= 75 ? "OPTIMAL" : v >= 50 ? "WARNING" : "CRITICAL"}
        </div>
      </div>
    </div>
  );
}

function Section({ title, tag, children, className }) {
  return (
    <div className={`card ${className || ""}`}>
      <div className="flex items-center justify-between" style={{ marginBottom: 12 }}>
        <h3>{title}</h3>
        {tag && <span className="mono text-xs text-muted" style={{ letterSpacing: "0.08em" }}>// {tag}</span>}
      </div>
      {children}
    </div>
  );
}

function Bar({ value }) {
  const v = Math.max(0, Math.min(100, value));
  const cls = v >= 75 ? "progress__fill--success" : v >= 50 ? "progress__fill--warning" : "progress__fill--danger";
  return (
    <div className="progress-row">
      <div className="progress" style={{ maxWidth: "100%" }}>
        <div className={`progress__fill ${cls}`} style={{ width: `${v}%` }} />
      </div>
      <div className="progress-row__value">{v.toFixed(1)}</div>
    </div>
  );
}

export default Dashboard;
