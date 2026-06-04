import React, { useEffect, useState } from "react";
import api from "../utils/api";

function MyTrainings() {
  const [items, setItems] = useState([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  const load = async () => {
    setLoading(true);
    try { const r = await api.get("/training-assignments/my"); setItems(r.data); }
    catch (e) { setError(e.response?.data?.error || "Yüklenemedi"); }
    finally { setLoading(false); }
  };
  useEffect(() => { load(); }, []);

  const setProgress = async (aid, progress) => {
    try { await api.put(`/training-assignments/${aid}/progress`, { progress }); load(); }
    catch (e) { setError(e.response?.data?.error || "Güncellenemedi"); }
  };

  return (
    <div className="page page--narrow">
      <div className="page-header">
        <div><h2>Eğitimlerim</h2><p className="text-soft">Atanan mikro öğrenme modülleri ve ilerleme durumu</p></div>
      </div>
      {error && <div className="alert alert-error">{error}</div>}
      {loading ? <p className="text-muted">Yükleniyor…</p> : (
        items.length === 0 ? <p className="text-muted">Şu an atanmış eğitim yok.</p> :
        <div className="stack">
          {items.map((a) => (
            <div key={a.assignment_id} className="card" style={{ display: "flex", gap: 16 }}>
              <div style={{ fontSize: 28, width: 52, height: 52, background: a.completion_status ? "var(--success-soft)" : "var(--info-soft)", borderRadius: 12, display: "grid", placeItems: "center", flexShrink: 0 }}>
                {a.completion_status ? "✓" : "🎓"}
              </div>
              <div style={{ flex: 1 }}>
                <div className="font-semibold" style={{ fontSize: 15 }}>
                  {a.title}
                  {a.completion_status && <span className="badge badge-success" style={{ marginLeft: 10 }}>Tamamlandı</span>}
                </div>
                <div className="text-sm text-soft mt-2">
                  <span className="badge badge-info">{a.content_type}</span>
                  <span style={{ marginLeft: 8 }}>{a.duration} dk</span>
                  {a.assigned_reason && <span style={{ marginLeft: 8 }}>· Sebep: <em>{a.assigned_reason}</em></span>}
                </div>
                <div className="mt-3">
                  <div className="progress" style={{ maxWidth: "100%" }}>
                    <div className={`progress__fill ${a.completion_status ? "progress__fill--success" : ""}`} style={{ width: `${a.progress}%` }} />
                  </div>
                  <div className="text-xs text-muted mt-2">İlerleme: {a.progress}%</div>
                </div>
              </div>
              <div className="flex gap-2" style={{ flexDirection: "column", justifyContent: "center", minWidth: 160 }}>
                {a.url_path && <a href={a.url_path} target="_blank" rel="noreferrer" className="btn btn-primary btn-sm">İçeriği Aç →</a>}
                {!a.completion_status && (
                  <>
                    {a.progress < 50 && <button className="btn btn-secondary btn-sm" onClick={() => setProgress(a.assignment_id, 50)}>%50 işaretle</button>}
                    <button className="btn btn-success btn-sm" onClick={() => setProgress(a.assignment_id, 100)}>Tamamla</button>
                  </>
                )}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

export default MyTrainings;
