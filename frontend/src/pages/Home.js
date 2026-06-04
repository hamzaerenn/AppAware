import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import api from "../utils/api";

function Home() {
  const [me, setMe] = useState(null);
  const [assessments, setAssessments] = useState([]);
  const [trainings, setTrainings] = useState([]);
  const [error, setError] = useState("");

  useEffect(() => {
    Promise.all([
      api.get("/auth/me"),
      api.get("/assessments/my").catch(() => ({ data: [] })),
      api.get("/training-assignments/my").catch(() => ({ data: [] })),
    ]).then(([m, a, t]) => {
      setMe(m.data); setAssessments(a.data); setTrainings(t.data);
    }).catch((e) => setError(e.response?.data?.error || "Hata"));
  }, []);

  const pendingA = assessments.filter((a) => a.status !== "Completed");
  const pendingT = trainings.filter((t) => !t.completion_status);
  const lastScore = assessments.find((a) => a.total_score != null);

  return (
    <div className="page page--narrow">
      {error && <div className="alert alert-error">{error}</div>}

      {me && (
        <div className="hero">
          <div className="hero__eyebrow">// session_active</div>
          <div className="hero__title">{me.username}</div>
          <p className="hero__sub">
            {me.department_name ? `${me.department_name} · ` : ""}
            <span className="mono" style={{ color: "var(--accent)" }}>{me.role_name}</span>
          </p>
        </div>
      )}

      <div className="grid grid-3 mt-6">
        <Stat icon="◧" label="Bekleyen Anket" value={pendingA.length} accent="var(--amber)" />
        <Stat icon="◐" label="Bekleyen Eğitim" value={pendingT.length} accent="var(--violet)" />
        <Stat icon="◈" label="Son Skor" value={lastScore?.total_score != null ? lastScore.total_score : "—"}
          suffix={lastScore?.total_score != null ? "/100" : ""} accent="var(--lime)" />
      </div>

      {me?.role_name !== "admin" && (
        <div className="grid grid-2 mt-4">
          <PanelLink to="/my-assessments" icon="◧" title="Anketlerim"
            desc={pendingA.length > 0 ? `${pendingA.length} bekleyen ölçüm` : "Aktif anket yok"} />
          <PanelLink to="/my-trainings" icon="◐" title="Eğitimlerim"
            desc={pendingT.length > 0 ? `${pendingT.length} eğitim bekliyor` : "Tüm eğitimler tamam"} />
        </div>
      )}
    </div>
  );
}

function Stat({ icon, label, value, suffix, accent }) {
  return (
    <div className="card" style={{ borderColor: "var(--border)", position: "relative", overflow: "hidden" }}>
      <div style={{ position: "absolute", top: 0, left: 0, right: 0, height: 2, background: accent, opacity: 0.7 }} />
      <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
        <span className="mono" style={{ fontSize: 18, color: accent }}>{icon}</span>
        <div className="card__title">{label}</div>
      </div>
      <div className="card__value" style={{ color: accent }}>
        {value}{suffix && <span className="text-muted text-sm" style={{ fontWeight: 400 }}>{suffix}</span>}
      </div>
    </div>
  );
}

function PanelLink({ to, icon, title, desc }) {
  return (
    <Link to={to} className="card" style={{ display: "flex", alignItems: "center", gap: 16, textDecoration: "none", color: "inherit" }}>
      <div className="mono" style={{ fontSize: 26, width: 52, height: 52, background: "var(--bg-muted)", borderRadius: 10, display: "grid", placeItems: "center", color: "var(--accent)" }}>{icon}</div>
      <div style={{ flex: 1 }}>
        <div className="font-semibold" style={{ fontSize: 15 }}>{title}</div>
        <div className="text-soft text-sm">{desc}</div>
      </div>
      <span className="mono" style={{ color: "var(--accent)", fontSize: 18 }}>→</span>
    </Link>
  );
}

export default Home;
