import React, { useEffect, useState } from "react";
import api from "../../utils/api";

function Departments() {
  const [items, setItems] = useState([]);
  const [error, setError] = useState("");
  const [editing, setEditing] = useState(null);
  const [loading, setLoading] = useState(true);

  const load = async () => {
    setLoading(true);
    try { const r = await api.get("/departments/"); setItems(r.data); }
    catch (e) { setError(e.response?.data?.error || "Yüklenemedi"); }
    finally { setLoading(false); }
  };
  useEffect(() => { load(); }, []);

  const save = async (e) => {
    e.preventDefault(); setError("");
    try {
      const payload = {
        department_name: editing.department_name,
        parent_department_id: editing.parent_department_id || null,
        manager_id: editing.manager_id || null,
      };
      if (editing.department_id) await api.put(`/departments/${editing.department_id}`, payload);
      else await api.post("/departments/", payload);
      setEditing(null); load();
    } catch (err) { setError(err.response?.data?.error || "Kayıt başarısız"); }
  };

  const remove = async (id) => {
    if (!window.confirm("Bu departmanı silmek istediğinize emin misiniz?")) return;
    try { await api.delete(`/departments/${id}`); load(); }
    catch (err) { setError(err.response?.data?.error || "Silinemedi"); }
  };

  return (
    <div className="page">
      <div className="page-header">
        <div><h2>Departmanlar</h2><p className="text-soft">Kurumsal hiyerarşiyi yönet</p></div>
        <button className="btn btn-primary" onClick={() => setEditing({ department_name: "" })}>+ Yeni Departman</button>
      </div>
      {error && <div className="alert alert-error">{error}</div>}
      {loading ? <p className="text-muted">Yükleniyor…</p> : (
        <div className="table-wrap">
          <table className="table">
            <thead><tr><th>ID</th><th>Ad</th><th>Üst Departman</th><th className="text-right">İşlemler</th></tr></thead>
            <tbody>
              {items.map((d) => (
                <tr key={d.department_id}>
                  <td className="text-muted">{d.department_id}</td>
                  <td className="font-semibold">{d.department_name}</td>
                  <td className="text-soft">{d.parent_name || "—"}</td>
                  <td className="text-right">
                    <button className="btn btn-ghost btn-sm" onClick={() => setEditing(d)}>Düzenle</button>
                    <button className="btn btn-danger btn-sm" onClick={() => remove(d.department_id)}>Sil</button>
                  </td>
                </tr>
              ))}
              {items.length === 0 && <tr><td colSpan="4" className="empty">Henüz departman yok</td></tr>}
            </tbody>
          </table>
        </div>
      )}

      {editing && (
        <div className="modal-overlay" onClick={() => setEditing(null)}>
          <form className="modal" onClick={(e) => e.stopPropagation()} onSubmit={save}>
            <div className="modal__header"><h3>{editing.department_id ? "Departmanı Düzenle" : "Yeni Departman"}</h3></div>
            <div className="modal__body">
              <label>Ad</label>
              <input value={editing.department_name || ""} onChange={(e) => setEditing({ ...editing, department_name: e.target.value })} required />
              <label>Üst Departman</label>
              <select value={editing.parent_department_id || ""} onChange={(e) => setEditing({ ...editing, parent_department_id: e.target.value ? parseInt(e.target.value) : null })}>
                <option value="">— Yok —</option>
                {items.filter((d) => d.department_id !== editing.department_id).map((d) => (
                  <option key={d.department_id} value={d.department_id}>{d.department_name}</option>
                ))}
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

export default Departments;
