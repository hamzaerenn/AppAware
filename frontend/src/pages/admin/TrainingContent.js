import React, { useEffect, useState } from "react";
import api from "../../utils/api";

const TYPES = ["Article", "Video", "PDF", "SCORM", "Quiz"];
const empty = { title: "", content_type: "Article", url_path: "", duration: 5, target_role_id: "" };

function TrainingContent() {
  const [items, setItems] = useState([]);
  const [roles, setRoles] = useState([]);
  const [editing, setEditing] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  const load = async () => {
    setLoading(true);
    try {
      const [c, r] = await Promise.all([api.get("/training-content/"), api.get("/roles/")]);
      setItems(c.data); setRoles(r.data);
    } catch (e) { setError(e.response?.data?.error || "Yüklenemedi"); }
    finally { setLoading(false); }
  };
  useEffect(() => { load(); }, []);

  const save = async (e) => {
    e.preventDefault(); setError("");
    try {
      const payload = {
        title: editing.title, content_type: editing.content_type,
        url_path: editing.url_path || "",
        duration: parseInt(editing.duration) || 0,
        target_role_id: editing.target_role_id ? parseInt(editing.target_role_id) : null,
      };
      if (editing.content_id) await api.put(`/training-content/${editing.content_id}`, payload);
      else await api.post("/training-content/", payload);
      setEditing(null); load();
    } catch (err) { setError(err.response?.data?.error || "Kayıt başarısız"); }
  };

  const remove = async (id) => {
    if (!window.confirm("Bu eğitim içeriğini silmek istediğinize emin misiniz?")) return;
    try { await api.delete(`/training-content/${id}`); load(); }
    catch (err) { setError(err.response?.data?.error || "Silinemedi"); }
  };

  return (
    <div className="page">
      <div className="page-header">
        <div><h2>Eğitim İçerikleri</h2><p className="text-soft">Mikro öğrenme modülleri (YGB 3.2.4)</p></div>
        <button className="btn btn-primary" onClick={() => setEditing({ ...empty })}>+ Yeni İçerik</button>
      </div>
      {error && <div className="alert alert-error">{error}</div>}
      {loading ? <p className="text-muted">Yükleniyor…</p> : (
        <div className="table-wrap">
          <table className="table">
            <thead><tr><th>ID</th><th>Başlık</th><th>Tip</th><th>Süre</th><th>Hedef Rol</th><th>Bağlantı</th><th className="text-right">İşlemler</th></tr></thead>
            <tbody>
              {items.map((c) => (
                <tr key={c.content_id}>
                  <td className="text-muted">{c.content_id}</td>
                  <td className="font-semibold">{c.title}</td>
                  <td><span className="badge badge-info">{c.content_type}</span></td>
                  <td className="text-soft">{c.duration} dk</td>
                  <td className="text-soft">{c.target_role_name || "Tüm roller"}</td>
                  <td>{c.url_path ? <a href={c.url_path} target="_blank" rel="noreferrer">Aç →</a> : "—"}</td>
                  <td className="text-right">
                    <button className="btn btn-ghost btn-sm" onClick={() => setEditing(c)}>Düzenle</button>
                    <button className="btn btn-danger btn-sm" onClick={() => remove(c.content_id)}>Sil</button>
                  </td>
                </tr>
              ))}
              {items.length === 0 && <tr><td colSpan="7" className="empty">Henüz eğitim içeriği yok</td></tr>}
            </tbody>
          </table>
        </div>
      )}

      {editing && (
        <div className="modal-overlay" onClick={() => setEditing(null)}>
          <form className="modal" onClick={(e) => e.stopPropagation()} onSubmit={save}>
            <div className="modal__header"><h3>{editing.content_id ? "İçeriği Düzenle" : "Yeni Eğitim İçeriği"}</h3></div>
            <div className="modal__body">
              <label>Başlık</label>
              <input value={editing.title || ""} onChange={(e) => setEditing({ ...editing, title: e.target.value })} required />
              <label>Tip</label>
              <select value={editing.content_type} onChange={(e) => setEditing({ ...editing, content_type: e.target.value })}>
                {TYPES.map((t) => <option key={t} value={t}>{t}</option>)}
              </select>
              <label>URL / Bağlantı</label>
              <input value={editing.url_path || ""} onChange={(e) => setEditing({ ...editing, url_path: e.target.value })} placeholder="https://..." />
              <label>Süre (dakika)</label>
              <input type="number" min="0" value={editing.duration || 0} onChange={(e) => setEditing({ ...editing, duration: e.target.value })} />
              <label>Hedef Rol</label>
              <select value={editing.target_role_id || ""} onChange={(e) => setEditing({ ...editing, target_role_id: e.target.value })}>
                <option value="">— Tüm roller —</option>
                {roles.map((r) => <option key={r.role_id} value={r.role_id}>{r.role_name}</option>)}
              </select>
            </div>
            <div className="modal__actions">
              <button type="button" className="btn btn-secondary" onClick={() => setEditing(null)}>İptal</button>
              <button type="submit" className="btn btn-primary">Kaydet</button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}

export default TrainingContent;
