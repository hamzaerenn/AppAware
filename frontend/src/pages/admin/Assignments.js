import React, { useEffect, useState } from "react";
import api from "../../utils/api";

function Assignments() {
  const [assessments, setAssessments] = useState([]);
  const [users, setUsers] = useState([]);
  const [sets, setSets] = useState([]);
  const [showAssign, setShowAssign] = useState(false);
  const [setId, setSetId] = useState("");
  const [selectedUsers, setSelectedUsers] = useState([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  const load = async () => {
    setLoading(true);
    try {
      const [a, u, s] = await Promise.all([
        api.get("/assessments/"), api.get("/users/"), api.get("/question-sets/"),
      ]);
      setAssessments(a.data); setUsers(u.data);
      setSets(s.data.filter((x) => x.is_active));
    } catch (e) { setError(e.response?.data?.error || "Yüklenemedi"); }
    finally { setLoading(false); }
  };
  useEffect(() => { load(); }, []);

  const toggleUser = (id) => setSelectedUsers((cur) => cur.includes(id) ? cur.filter((x) => x !== id) : [...cur, id]);

  const submitAssign = async (e) => {
    e.preventDefault(); setError("");
    if (!setId || selectedUsers.length === 0) { setError("Soru seti ve en az bir kullanıcı seçin"); return; }
    try {
      await api.post("/assessments/assign", { set_id: parseInt(setId), user_ids: selectedUsers });
      setShowAssign(false); setSetId(""); setSelectedUsers([]); load();
    } catch (err) { setError(err.response?.data?.error || "Atama başarısız"); }
  };

  return (
    <div className="page">
      <div className="page-header">
        <div><h2>Anket Atamaları</h2><p className="text-soft">Soru setlerini kullanıcılara ata, sonuçları takip et</p></div>
        <button className="btn btn-primary" onClick={() => setShowAssign(true)}>+ Yeni Atama</button>
      </div>
      {error && <div className="alert alert-error">{error}</div>}
      {loading ? <p className="text-muted">Yükleniyor…</p> : (
        <div className="table-wrap">
          <table className="table">
            <thead><tr><th>ID</th><th>Kullanıcı</th><th>Soru Seti</th><th>Durum</th><th>Toplam</th><th>Bilgi / Davranış</th><th>Bitiş</th></tr></thead>
            <tbody>
              {assessments.map((a) => (
                <tr key={a.assessment_id}>
                  <td className="text-muted">{a.assessment_id}</td>
                  <td className="font-semibold">{a.username}</td>
                  <td className="text-soft">{a.set_name}</td>
                  <td><span className={`badge ${a.status === "Completed" ? "badge-success" : "badge-warning"}`}>{a.status === "Completed" ? "Tamamlandı" : "Devam ediyor"}</span></td>
                  <td>{a.total_score != null ? <span className="font-semibold">{a.total_score}</span> : "—"}</td>
                  <td className="text-soft">{a.knowledge_score != null ? `${a.knowledge_score} / ${a.behavior_score}` : "—"}</td>
                  <td className="text-soft">{a.end_time ? new Date(a.end_time).toLocaleString("tr-TR") : "—"}</td>
                </tr>
              ))}
              {assessments.length === 0 && <tr><td colSpan="7" className="empty">Henüz atama yok</td></tr>}
            </tbody>
          </table>
        </div>
      )}

      {showAssign && (
        <div className="modal-overlay" onClick={() => setShowAssign(false)}>
          <form className="modal modal--wide" onClick={(e) => e.stopPropagation()} onSubmit={submitAssign}>
            <div className="modal__header"><h3>Yeni Anket Ataması</h3></div>
            <div className="modal__body">
              <label>Soru Seti</label>
              <select value={setId} onChange={(e) => setSetId(e.target.value)} required>
                <option value="">— Seç —</option>
                {sets.map((q) => <option key={q.set_id} value={q.set_id}>{q.set_name} ({q.question_count} soru)</option>)}
              </select>
              <label>Kullanıcılar (çoklu seçim)</label>
              <div style={{ border: "1px solid var(--border)", borderRadius: 8, padding: 8, maxHeight: 280, overflowY: "auto" }}>
                {users.map((u) => (
                  <label key={u.user_id} className="checkbox-row" style={{ padding: "6px 4px", marginTop: 0 }}>
                    <input type="checkbox" checked={selectedUsers.includes(u.user_id)} onChange={() => toggleUser(u.user_id)} />
                    <span>{u.username} <span className="text-xs text-muted">({u.role_name} · {u.department_name || "—"})</span></span>
                  </label>
                ))}
              </div>
            </div>
            <div className="modal__actions">
              <button type="button" className="btn btn-secondary" onClick={() => setShowAssign(false)}>İptal</button>
              <button type="submit" className="btn btn-primary">Ata</button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}

export default Assignments;
