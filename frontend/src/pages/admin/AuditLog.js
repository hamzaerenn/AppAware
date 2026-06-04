import React, { useEffect, useState } from "react";
import api from "../../utils/api";

const TYPE_BADGE = {
  LOGIN_SUCCESS: "badge-success",
  LOGIN_FAILED: "badge-danger",
  LOGIN_LOCKED: "badge-warning",
};

function AuditLog() {
  const [items, setItems] = useState([]);
  const [filter, setFilter] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  const load = async () => {
    setLoading(true);
    try {
      const url = filter ? `/audit/?event_type=${filter}` : "/audit/";
      const r = await api.get(url); setItems(r.data);
    } catch (e) { setError(e.response?.data?.error || "Yüklenemedi"); }
    finally { setLoading(false); }
  };
  useEffect(() => { load(); }, [filter]);  // eslint-disable-line

  return (
    <div className="page">
      <div className="page-header">
        <div><h2>Denetim İzleri</h2><p className="text-soft">YGB 3.2.1.3 — Tüm giriş denemelerinin kaydı</p></div>
        <select value={filter} onChange={(e) => setFilter(e.target.value)} style={{ width: 220 }}>
          <option value="">Tüm olaylar</option>
          <option value="LOGIN_SUCCESS">Başarılı Giriş</option>
          <option value="LOGIN_FAILED">Başarısız Giriş</option>
          <option value="LOGIN_LOCKED">Kilitlenme</option>
        </select>
      </div>
      {error && <div className="alert alert-error">{error}</div>}
      {loading ? <p className="text-muted">Yükleniyor…</p> : (
        <div className="table-wrap">
          <table className="table">
            <thead><tr><th>Tarih</th><th>Olay</th><th>Kullanıcı</th><th>IP</th><th>User-Agent</th><th>Detay</th></tr></thead>
            <tbody>
              {items.map((r) => (
                <tr key={r.audit_id}>
                  <td className="text-soft">{new Date(r.created_at).toLocaleString("tr-TR")}</td>
                  <td><span className={`badge ${TYPE_BADGE[r.event_type] || "badge-muted"}`}>{r.event_type}</span></td>
                  <td className="font-semibold">{r.username || "—"}</td>
                  <td className="text-soft">{r.ip_address || "—"}</td>
                  <td className="text-xs text-muted" style={{ maxWidth: 280, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{r.user_agent || "—"}</td>
                  <td className="text-soft">{r.detail || "—"}</td>
                </tr>
              ))}
              {items.length === 0 && <tr><td colSpan="6" className="empty">Kayıt yok</td></tr>}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

export default AuditLog;
