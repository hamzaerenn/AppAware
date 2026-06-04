import React, { useEffect, useState } from "react";
import { useParams, Link } from "react-router-dom";
import api from "../utils/api";

function AssessmentResult() {
  const { id } = useParams();
  const [r, setR] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.get(`/assessments/${id}/result`)
      .then((res) => setR(res.data))
      .catch((e) => setError(e.response?.data?.error || "Yüklenemedi"))
      .finally(() => setLoading(false));
  }, [id]);

  if (loading) return <div className="page"><p className="text-muted">Yükleniyor…</p></div>;
  if (!r) return <div className="page"><p>{error}</p></div>;

  const ScoreCard = ({ label, value, accent }) => (
    <div className="card" style={{ borderTop: `3px solid ${accent}` }}>
      <div className="card__title">{label}</div>
      <div className="card__value">
        {value != null ? value : "—"}
        {value != null && <span className="text-muted text-sm" style={{ fontWeight: 500 }}>/100</span>}
      </div>
    </div>
  );

  return (
    <div className="page page--narrow">
      <Link to="/my-assessments" className="btn btn-ghost btn-sm">← Anketlerim</Link>
      <h2 style={{ marginTop: 12 }}>{r.set_name}</h2>
      <p className="text-soft">{r.category} · Tamamlanma: {r.end_time ? new Date(r.end_time).toLocaleString("tr-TR") : "—"}</p>

      <div className="grid grid-3 mt-4">
        <ScoreCard label="Toplam Skor" value={r.total_score} accent="var(--primary)" />
        <ScoreCard label="Bilgi Skoru" value={r.knowledge_score} accent="var(--success)" />
        <ScoreCard label="Davranış Skoru" value={r.behavior_score} accent="var(--warning)" />
      </div>

      <div className="card mt-4">
        <h3>Gelişim Alanları</h3>
        {r.development_areas && r.development_areas.length > 0 ? (
          <div className="mt-3 stack" style={{ gap: 8 }}>
            {r.development_areas.map((a, i) => (
              <div key={i} style={{ padding: "10px 14px", background: "var(--warning-soft)", color: "var(--warning)", borderRadius: 8, fontSize: 13.5 }}>
                ⚡ {a}
              </div>
            ))}
          </div>
        ) : (
          <div className="alert alert-success mt-3">✓ Genel olarak güçlü bir performans gösterdiniz. Bu seviyeyi koruyun!</div>
        )}
        <p className="text-xs text-muted mt-3">
          70 puan altındaki alanlar gelişim ihtiyacı olarak işaretlenir. Yöneticileriniz bu sonuçlara göre size eğitim atayabilir.
        </p>
      </div>
    </div>
  );
}

export default AssessmentResult;
