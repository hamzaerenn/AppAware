import React, { useEffect, useState } from "react";
import api from "../../utils/api";

const SOURCE_OPTIONS = ["SIEM", "DLP", "EDR", "MANUAL"];
const CATEGORY_OPTIONS = ["Phishing Click", "Unauthorized Access", "Data Leak", "Malware", "Policy Violation", "Other"];
const empty = { user_id: "", source_system: "MANUAL", event_category: "Other", severity: 1, occurence_date: "" };

function RiskIndicators() {
  const [items, setItems] = useState([]);
  const [users, setUsers] = useState([]);
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState({ ...empty });
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  const load = async () => {
    setLoading(true);
    try {
      const [r, u] = await Promise.all([api.get("/risk-indicators/"), api.get("/users/")]);
      setItems(r.data); setUsers(u.data);
    } catch (e) { setError(e.response?.data?.error || "Yüklenemedi"); }
    finally { setLoading(false); }
  };
  useEffect(() => { load(); }, []);

  const submit = async (e) => {
    e.preventDefault(); setError("");
    try {
      await api.post("/risk-indicators/", {
        user_id: parseInt(form.user_id),
        source_system: form.source_system,
        event_category: form.event_category,
        severity: parseInt(form.severity),
        occurence_date: form.occurence_date || null,
      });
      setShowForm(false); setForm({ ...empty }); load();
    } catch (err) { setError(err.response?.data?.error || "Kayıt başarısız"); }
  };

  const remove = async (id) => {
    if (!window.confirm("Bu kaydı silmek istediğinize emin misiniz?")) return;
    try { await api.delete(`/risk-indicators/${id}`); load(); }
    catch (err) { setError(err.response?.data?.error || "Silinemedi"); }
  };

  return (
    <div className="page">
      <div className="page-header">
        <div><h2>Risk Olayları</h2><p className="text-soft">DSEA simülasyonu — SIEM / DLP / EDR olayları</p></div>
        <button className="btn btn-primary" onClick={() => setShowForm(true)}>+ Yeni Olay</button>
      </div>
      {error && <div className="alert alert-error">{error}</div>}
      {loading ? <p className="text-muted">Yükleniyor…</p> : (
        <div className="table-wrap">
          <table className="table">
            <thead><tr><th>ID</th><th>Kullanıcı</th><th>Departman</th><th>Kaynak</th><th>Kategori</th><th>Şiddet</th><th>Tarih</th><th></th></tr></thead>
            <tbody>
              {items.map((r) => (
                <tr key={r.indicator_id}>
                  <td className="text-muted">{r.indicator_id}</td>
                  <td className="font-semibold">{r.username}</td>
                  <td className="text-soft">{r.department_name || "—"}</td>
                  <td><span className="badge badge-info">{r.source_system}</span></td>
                  <td className="text-soft">{r.event_category}</td>
                  <td><span className={`badge sev-${r.severity}`}>{r.severity}</span></td>
                  <td className="text-soft">{r.occurence_date ? new Date(r.occurence_date).toLocaleString("tr-TR") : "—"}</td>
                  <td className="text-right"><button className="btn btn-danger btn-sm" onClick={() => remove(r.indicator_id)}>Sil</button></td>
                </tr>
              ))}
              {items.length === 0 && <tr><td colSpan="8" className="empty">Henüz risk olayı yok</td></tr>}
            </tbody>
          </table>
        </div>
      )}

      {showForm && (
        <div className="modal-overlay" onClick={() => setShowForm(false)}>
          <form className="modal" onClick={(e) => e.stopPropagation()} onSubmit={submit}>
            <div className="modal__header"><h3>Yeni Risk Olayı</h3></div>
            <div className="modal__body">
              <label>Kullanıcı</label>
              <select value={form.user_id} onChange={(e) => setForm({ ...form, user_id: e.target.value })} required>
                <option value="">— Seç —</option>
                {users.map((u) => <option key={u.user_id} value={u.user_id}>{u.username} ({u.department_name || "—"})</option>)}
              </select>
              <label>Kaynak Sistem</label>
              <select value={form.source_system} onChange={(e) => setForm({ ...form, source_system: e.target.value })}>
                {SOURCE_OPTIONS.map((x) => <option key={x} value={x}>{x}</option>)}
              </select>
              <label>Olay Kategorisi</label>
              <select value={form.event_category} onChange={(e) => setForm({ ...form, event_category: e.target.value })}>
                {CATEGORY_OPTIONS.map((x) => <option key={x} value={x}>{x}</option>)}
              </select>
              <label>Şiddet (1-5)</label>
              <input type="number" min="1" max="5" value={form.severity} onChange={(e) => setForm({ ...form, severity: e.target.value })} required />
              <label>Olay Tarihi (boş = şimdi)</label>
              <input type="datetime-local" value={form.occurence_date} onChange={(e) => setForm({ ...form, occurence_date: e.target.value })} />
            </div>
            <div className="modal__actions">
              <button type="button" className="btn btn-secondary" onClick={() => setShowForm(false)}>İptal</button>
              <button type="submit" className="btn btn-primary">Kaydet</button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}

export default RiskIndicators;
