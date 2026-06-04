import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import api from "../utils/api";

function MyAssessments() {
  const [items, setItems] = useState([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.get("/assessments/my")
      .then((r) => setItems(r.data))
      .catch((e) => setError(e.response?.data?.error || "Yüklenemedi"))
      .finally(() => setLoading(false));
  }, []);

  return (
    <div className="page page--narrow">
      <div className="page-header">
        <div><h2>Anketlerim</h2><p className="text-soft">Size atanan farkındalık ölçümleri</p></div>
      </div>
      {error && <div className="alert alert-error">{error}</div>}
      {loading ? <p className="text-muted">Yükleniyor…</p> : (
        items.length === 0 ? <p className="text-muted">Şu an atanmış anket yok.</p> :
        <div className="stack">
          {items.map((a) => {
            const done = a.status === "Completed";
            return (
              <div key={a.assessment_id} className="card" style={{ display: "flex", alignItems: "center", gap: 16 }}>
                <div style={{ fontSize: 28, width: 52, height: 52, background: done ? "var(--success-soft)" : "var(--primary-soft)", borderRadius: 12, display: "grid", placeItems: "center" }}>
                  {done ? "✓" : "📋"}
                </div>
                <div style={{ flex: 1 }}>
                  <div className="font-semibold" style={{ fontSize: 15 }}>
                    {a.set_name}
                    <span className={`badge ${done ? "badge-success" : "badge-warning"}`} style={{ marginLeft: 10 }}>
                      {done ? "Tamamlandı" : "Devam ediyor"}
                    </span>
                  </div>
                  <div className="text-sm text-soft mt-2">
                    {a.category || "—"}{a.total_score != null && ` · Skorunuz: ${a.total_score}/100`}
                  </div>
                  {a.description && <div className="text-sm text-soft mt-2">{a.description}</div>}
                </div>
                <div>
                  {done ? (
                    <Link to={`/assessments/${a.assessment_id}/result`} className="btn btn-secondary">Sonucu Gör</Link>
                  ) : (
                    <Link to={`/assessments/${a.assessment_id}`} className="btn btn-primary">Başla / Devam</Link>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}

export default MyAssessments;
