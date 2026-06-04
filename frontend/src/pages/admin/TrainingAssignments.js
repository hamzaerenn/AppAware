import React, { useEffect, useState } from "react";
import api from "../../utils/api";

function TrainingAssignments() {
  const [items, setItems] = useState([]);
  const [contents, setContents] = useState([]);
  const [users, setUsers] = useState([]);
  const [showAssign, setShowAssign] = useState(false);
  const [contentId, setContentId] = useState("");
  const [selectedUsers, setSelectedUsers] = useState([]);
  const [reason, setReason] = useState("Manuel atama");
  const [autoMsg, setAutoMsg] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [autoLoading, setAutoLoading] = useState(false);

  const load = async () => {
    setLoading(true);
    try {
      const [a, c, u] = await Promise.all([
        api.get("/training-assignments/"), api.get("/training-content/"), api.get("/users/"),
      ]);
      setItems(a.data); setContents(c.data); setUsers(u.data);
    } catch (e) { setError(e.response?.data?.error || "Yüklenemedi"); }
    finally { setLoading(false); }
  };
  useEffect(() => { load(); }, []);

  const toggleUser = (id) => setSelectedUsers((cur) => cur.includes(id) ? cur.filter((x) => x !== id) : [...cur, id]);

  const submit = async (e) => {
    e.preventDefault(); setError("");
    if (!contentId || selectedUsers.length === 0) { setError("İçerik ve en az bir kullanıcı seçin"); return; }
    try {
      await api.post("/training-assignments/", { content_id: parseInt(contentId), user_ids: selectedUsers, assigned_reason: reason });
      setShowAssign(false); setContentId(""); setSelectedUsers([]); setReason("Manuel atama"); load();
    } catch (err) { setError(err.response?.data?.error || "Atama başarısız"); }
  };

  const autoAssign = async () => {
    if (!window.confirm("Zayıf alanlardaki kullanıcılara otomatik eğitim atanacak. Devam edilsin mi?")) return;
    setAutoLoading(true); setAutoMsg(""); setError("");
    try {
      const r = await api.post("/training-assignments/auto");
      setAutoMsg(`✓ ${r.data.created} eğitim ataması oluşturuldu (${r.data.evaluated} değerlendirildi, ${r.data.skipped_users} atlandı)`);
      load();
    } catch (err) { setError(err.response?.data?.error || "Otomatik atama başarısız"); }
    finally { setAutoLoading(false); }
  };

  const remove = async (id) => {
    if (!window.confirm("Bu atamayı silmek istediğinize emin misiniz?")) return;
    try { await api.delete(`/training-assignments/${id}`); load(); }
    catch (err) { setError(err.response?.data?.error || "Silinemedi"); }
  };

  return (
    <div className="page">
      <div className="page-header">
        <div><h2>Eğitim Atamaları</h2><p className="text-soft">Manuel veya otomatik (zayıf alan bazlı) atama (YGB 3.2.4.3.1)</p></div>
        <div className="flex gap-2">
          <button className="btn btn-secondary" onClick={autoAssign} disabled={autoLoading}>{autoLoading ? "Atanıyor…" : "⚡ Otomatik Ata"}</button>
          <button className="btn btn-primary" onClick={() => setShowAssign(true)}>+ Manuel Atama</button>
        </div>
      </div>
      {autoMsg && <div className="alert alert-success">{autoMsg}</div>}
      {error && <div className="alert alert-error">{error}</div>}

      {loading ? <p className="text-muted">Yükleniyor…</p> : (
        <div className="table-wrap">
          <table className="table">
            <thead><tr><th>ID</th><th>Kullanıcı</th><th>Eğitim</th><th>Tip</th><th>Sebep</th><th>İlerleme</th><th>Durum</th><th></th></tr></thead>
            <tbody>
              {items.map((a) => (
                <tr key={a.assignment_id}>
                  <td className="text-muted">{a.assignment_id}</td>
                  <td className="font-semibold">{a.username}</td>
                  <td>{a.title}</td>
                  <td><span className="badge badge-info">{a.content_type}</span></td>
                  <td className="text-soft">{a.assigned_reason || "—"}</td>
                  <td>
                    <div className="progress-row" style={{ minWidth: 140 }}>
                      <div className="progress" style={{ maxWidth: 100 }}>
                        <div className="progress__fill" style={{ width: `${a.progress}%` }} />
                      </div>
                      <span className="text-xs font-semibold">{a.progress}%</span>
                    </div>
                  </td>
                  <td><span className={`badge ${a.completion_status ? "badge-success" : "badge-warning"}`}>{a.completion_status ? "Tamamlandı" : "Devam"}</span></td>
                  <td className="text-right"><button className="btn btn-danger btn-sm" onClick={() => remove(a.assignment_id)}>Sil</button></td>
                </tr>
              ))}
              {items.length === 0 && <tr><td colSpan="8" className="empty">Henüz atama yok</td></tr>}
            </tbody>
          </table>
        </div>
      )}

      {showAssign && (
        <div className="modal-overlay" onClick={() => setShowAssign(false)}>
          <form className="modal modal--wide" onClick={(e) => e.stopPropagation()} onSubmit={submit}>
            <div className="modal__header"><h3>Manuel Eğitim Ataması</h3></div>
            <div className="modal__body">
              <label>Eğitim İçeriği</label>
              <select value={contentId} onChange={(e) => setContentId(e.target.value)} required>
                <option value="">— Seç —</option>
                {contents.map((c) => <option key={c.content_id} value={c.content_id}>{c.title} ({c.content_type})</option>)}
              </select>
              <label>Atama Sebebi</label>
              <input value={reason} onChange={(e) => setReason(e.target.value)} />
              <label>Kullanıcılar</label>
              <div style={{ border: "1px solid var(--border)", borderRadius: 8, padding: 8, maxHeight: 240, overflowY: "auto" }}>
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

export default TrainingAssignments;
