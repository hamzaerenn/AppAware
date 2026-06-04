import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import api from "../../utils/api";

function QuestionSets() {
  const navigate = useNavigate();
  const [items, setItems] = useState([]);
  const [editing, setEditing] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  const load = async () => {
    setLoading(true);
    try { const r = await api.get("/question-sets/"); setItems(r.data); }
    catch (e) { setError(e.response?.data?.error || "Yüklenemedi"); }
    finally { setLoading(false); }
  };
  useEffect(() => { load(); }, []);

  const save = async (e) => {
    e.preventDefault(); setError("");
    try {
      const payload = {
        set_name: editing.set_name,
        description: editing.description || "",
        category: editing.category || "",
        is_active: editing.is_active !== false,
      };
      if (editing.set_id) await api.put(`/question-sets/${editing.set_id}`, payload);
      else await api.post("/question-sets/", payload);
      setEditing(null); load();
    } catch (err) { setError(err.response?.data?.error || "Kayıt başarısız"); }
  };

  const remove = async (id) => {
    if (!window.confirm("Bu soru setini silmek istediğinize emin misiniz?")) return;
    try { await api.delete(`/question-sets/${id}`); load(); }
    catch (err) { setError(err.response?.data?.error || "Silinemedi"); }
  };

  return (
    <div className="page">
      <div className="page-header">
        <div><h2>Soru Setleri</h2><p className="text-soft">Anket / ölçüm kampanyaları</p></div>
        <button className="btn btn-primary" onClick={() => setEditing({ set_name: "", is_active: true })}>+ Yeni Soru Seti</button>
      </div>
      {error && <div className="alert alert-error">{error}</div>}
      {loading ? <p className="text-muted">Yükleniyor…</p> : (
        <div className="table-wrap">
          <table className="table">
            <thead><tr><th>ID</th><th>Ad</th><th>Kategori</th><th>Soru</th><th>Durum</th><th className="text-right">İşlemler</th></tr></thead>
            <tbody>
              {items.map((q) => (
                <tr key={q.set_id}>
                  <td className="text-muted">{q.set_id}</td>
                  <td className="font-semibold">{q.set_name}</td>
                  <td className="text-soft">{q.category || "—"}</td>
                  <td><span className="badge badge-muted">{q.question_count} soru</span></td>
                  <td><span className={`badge ${q.is_active ? "badge-success" : "badge-muted"}`}>{q.is_active ? "Aktif" : "Pasif"}</span></td>
                  <td className="text-right">
                    <button className="btn btn-secondary btn-sm" onClick={() => navigate(`/admin/question-sets/${q.set_id}`)}>Sorular</button>
                    <button className="btn btn-ghost btn-sm" onClick={() => setEditing(q)}>Düzenle</button>
                    <button className="btn btn-danger btn-sm" onClick={() => remove(q.set_id)}>Sil</button>
                  </td>
                </tr>
              ))}
              {items.length === 0 && <tr><td colSpan="6" className="empty">Henüz soru seti yok</td></tr>}
            </tbody>
          </table>
        </div>
      )}

      {editing && (
        <div className="modal-overlay" onClick={() => setEditing(null)}>
          <form className="modal" onClick={(e) => e.stopPropagation()} onSubmit={save}>
            <div className="modal__header"><h3>{editing.set_id ? "Soru Setini Düzenle" : "Yeni Soru Seti"}</h3></div>
            <div className="modal__body">
              <label>Ad</label>
              <input value={editing.set_name || ""} onChange={(e) => setEditing({ ...editing, set_name: e.target.value })} required />
              <label>Kategori</label>
              <input value={editing.category || ""} onChange={(e) => setEditing({ ...editing, category: e.target.value })} placeholder="Oltalama, Parola Güvenliği..." />
              <label>Açıklama</label>
              <textarea value={editing.description || ""} onChange={(e) => setEditing({ ...editing, description: e.target.value })} />
              <label className="checkbox-row" style={{ marginTop: 16 }}>
                <input type="checkbox" checked={editing.is_active !== false} onChange={(e) => setEditing({ ...editing, is_active: e.target.checked })} />
                Aktif
              </label>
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

export default QuestionSets;
