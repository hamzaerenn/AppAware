import React, { useEffect, useState } from "react";
import api from "../../utils/api";

const emptyForm = { username: "", email: "", password: "", role_id: "", department_id: "", status: true };

function Users() {
  const [items, setItems] = useState([]);
  const [roles, setRoles] = useState([]);
  const [departments, setDepartments] = useState([]);
  const [editing, setEditing] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  const load = async () => {
    setLoading(true);
    try {
      const [u, r, d] = await Promise.all([api.get("/users/"), api.get("/roles/"), api.get("/departments/")]);
      setItems(u.data); setRoles(r.data); setDepartments(d.data);
    } catch (e) { setError(e.response?.data?.error || "Yüklenemedi"); }
    finally { setLoading(false); }
  };
  useEffect(() => { load(); }, []);

  const openNew = () => setEditing({ ...emptyForm });
  const openEdit = (u) => setEditing({
    user_id: u.user_id, username: u.username, email: u.email, password: "",
    role_id: u.role_id || "", department_id: u.department_id || "", status: !!u.status,
  });

  const save = async (e) => {
    e.preventDefault(); setError("");
    try {
      const payload = {
        username: editing.username,
        email: editing.email,
        role_id: editing.role_id ? parseInt(editing.role_id) : null,
        department_id: editing.department_id ? parseInt(editing.department_id) : null,
        status: editing.status,
      };
      if (editing.password) payload.password = editing.password;
      if (editing.user_id) await api.put(`/users/${editing.user_id}`, payload);
      else await api.post("/users/", payload);
      setEditing(null); load();
    } catch (err) { setError(err.response?.data?.error || "Kayıt başarısız"); }
  };

  const remove = async (id) => {
    if (!window.confirm("Bu kullanıcıyı silmek istediğinize emin misiniz?")) return;
    try { await api.delete(`/users/${id}`); load(); }
    catch (err) { setError(err.response?.data?.error || "Silinemedi"); }
  };

  const isNew = editing && !editing.user_id;
  const roleBadge = (name) => {
    const map = { admin: "badge-danger", manager: "badge-warning", user: "badge-info" };
    return <span className={`badge ${map[name] || "badge-muted"}`}>{name || "—"}</span>;
  };

  return (
    <div className="page">
      <div className="page-header">
        <div><h2>Kullanıcılar</h2><p className="text-soft">Kullanıcı, rol ve departman yönetimi</p></div>
        <button className="btn btn-primary" onClick={openNew}>+ Yeni Kullanıcı</button>
      </div>
      {error && <div className="alert alert-error">{error}</div>}
      {loading ? <p className="text-muted">Yükleniyor…</p> : (
        <div className="table-wrap">
          <table className="table">
            <thead><tr><th>ID</th><th>Kullanıcı</th><th>E-posta</th><th>Rol</th><th>Departman</th><th>Durum</th><th className="text-right">İşlemler</th></tr></thead>
            <tbody>
              {items.map((u) => (
                <tr key={u.user_id}>
                  <td className="text-muted">{u.user_id}</td>
                  <td className="font-semibold">{u.username}</td>
                  <td className="text-soft">{u.email}</td>
                  <td>{roleBadge(u.role_name)}</td>
                  <td className="text-soft">{u.department_name || "—"}</td>
                  <td><span className={`badge ${u.status ? "badge-success" : "badge-muted"}`}>{u.status ? "Aktif" : "Pasif"}</span></td>
                  <td className="text-right">
                    <button className="btn btn-ghost btn-sm" onClick={() => openEdit(u)}>Düzenle</button>
                    <button className="btn btn-danger btn-sm" onClick={() => remove(u.user_id)}>Sil</button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {editing && (
        <div className="modal-overlay" onClick={() => setEditing(null)}>
          <form className="modal" onClick={(e) => e.stopPropagation()} onSubmit={save}>
            <div className="modal__header"><h3>{isNew ? "Yeni Kullanıcı" : "Kullanıcıyı Düzenle"}</h3></div>
            <div className="modal__body">
              <label>Kullanıcı Adı</label>
              <input value={editing.username} onChange={(e) => setEditing({ ...editing, username: e.target.value })} required />
              <label>E-posta</label>
              <input type="email" value={editing.email} onChange={(e) => setEditing({ ...editing, email: e.target.value })} required />
              <label>{isNew ? "Parola" : "Yeni Parola (boş bırakılırsa değişmez)"}</label>
              <input type="password" value={editing.password} onChange={(e) => setEditing({ ...editing, password: e.target.value })} required={isNew} minLength={isNew ? 8 : undefined} />
              <label>Rol</label>
              <select value={editing.role_id} onChange={(e) => setEditing({ ...editing, role_id: e.target.value })} required>
                <option value="">— Seç —</option>
                {roles.map((r) => <option key={r.role_id} value={r.role_id}>{r.role_name}</option>)}
              </select>
              <label>Departman</label>
              <select value={editing.department_id} onChange={(e) => setEditing({ ...editing, department_id: e.target.value })}>
                <option value="">— Yok —</option>
                {departments.map((d) => <option key={d.department_id} value={d.department_id}>{d.department_name}</option>)}
              </select>
              {!isNew && (
                <label className="checkbox-row" style={{ marginTop: 16 }}>
                  <input type="checkbox" checked={editing.status} onChange={(e) => setEditing({ ...editing, status: e.target.checked })} />
                  Aktif
                </label>
              )}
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

export default Users;
